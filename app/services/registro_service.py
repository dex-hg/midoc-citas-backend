import logging
from datetime import date

from postgrest.exceptions import APIError
from supabase import AuthApiError

from app.config.supabase import get_supabase_auth
from app.repositories.usuario_repository import UsuarioRepository
from app.services.auth_service import AuthService
from app.services.email_service import enviar_confirmacion_registro


bitacora = logging.getLogger(__name__)


def _normalizar_perfil(datos_cliente):
    if not isinstance(datos_cliente, dict):
        raise ValueError("Faltan los datos del cliente")

    campos = {
        "dni": (8, "DNI"),
        "correo": (150, "correo electrónico"),
        "nombres": (100, "nombres"),
        "apellidos": (100, "apellidos"),
        "telefono": (20, "teléfono"),
        "fechaNacimiento": (10, "fecha de nacimiento"),
    }
    perfil = {}
    for campo, (maximo, etiqueta) in campos.items():
        valor = datos_cliente.get(campo)
        if not isinstance(valor, str) or not valor.strip():
            raise ValueError(f"Completa el campo {etiqueta}")
        perfil[campo] = valor.strip()
        if len(perfil[campo]) > maximo:
            raise ValueError(f"El campo {etiqueta} supera los {maximo} caracteres")

    perfil["correo"] = perfil["correo"].lower()
    for resultado in (AuthService.validar_dni(perfil["dni"]), AuthService.validar_correo(perfil["correo"])):
        if not resultado["valido"]:
            raise ValueError(resultado["mensaje"])

    try:
        fecha = date.fromisoformat(perfil["fechaNacimiento"])
        if fecha > date.today() or fecha.isoformat() != perfil["fechaNacimiento"]:
            raise ValueError("Fecha fuera de rango")
    except ValueError as error:
        raise ValueError("Fecha de nacimiento inválida") from error

    return perfil


def _correo_usuario(usuario):
    return (usuario.get("correo") or "").strip().lower()


def _rol_usuario(usuario):
    return (usuario.get("rol") or {}).get("nombre")


def _resolver_confirmacion(perfil, access_token, token_confirmacion, contrasena):
    autenticacion = get_supabase_auth().auth
    if access_token:
        return autenticacion.get_user(access_token.strip()).user
    if token_confirmacion:
        return autenticacion.verify_otp({"token_hash": token_confirmacion.strip(), "type": "signup"}).user
    return autenticacion.sign_in_with_password({
        "email": perfil["correo"],
        "password": contrasena,
    }).user


class RegistroService:

    @staticmethod
    def validar_solicitud(datos_cliente, contrasena):
        perfil = _normalizar_perfil(datos_cliente)
        resultado = AuthService.validar_password(contrasena)
        if not resultado["valido"]:
            raise ValueError(resultado["mensaje"])
        return perfil

    @staticmethod
    def iniciar(datos_cliente, contrasena, enviar_confirmacion=enviar_confirmacion_registro):
        try:
            perfil = RegistroService.validar_solicitud(datos_cliente, contrasena)
        except ValueError as error:
            return {"error": str(error)}, 400

        try:
            usuario = UsuarioRepository.buscar_por_dni(perfil["dni"])
            if usuario and (
                usuario["auth_user_id"]
                or not usuario["activo"]
                or _rol_usuario(usuario) != "CLIENTE"
                or _correo_usuario(usuario) != perfil["correo"]
            ):
                return {"error": "El DNI o el correo ya están en uso. Prueba iniciar sesión."}, 409

            cuenta_correo = UsuarioRepository.buscar_por_correo(perfil["correo"])
            if cuenta_correo and cuenta_correo["dni"] != perfil["dni"]:
                return {"error": "El DNI o el correo ya están en uso. Prueba iniciar sesión."}, 409

            enviar_confirmacion(perfil["correo"], contrasena)
            return {"mensaje": "Abre el enlace de confirmación en el navegador donde iniciaste tu registro."}, 200
        except AuthApiError as error:
            if error.status == 429:
                return {"error": "Espera antes de solicitar otro enlace de confirmación."}, 429
            if error.code in {"user_already_exists", "email_exists"}:
                return {"mensaje": "Si ya confirmaste tu correo, puedes completar el registro con tu contraseña."}, 200
            if error.code in {"weak_password", "validation_failed", "email_address_invalid"}:
                return {"error": "Revisa el correo y los requisitos de la contraseña."}, 400
            bitacora.warning("Supabase no emitió la confirmación (%s)", error.code)
        except Exception as error:
            bitacora.warning("No se pudo iniciar el registro (%s)", type(error).__name__)

        return {"error": "No se pudo enviar la confirmación. Inténtalo nuevamente."}, 503

    @staticmethod
    def crear_cuenta(access_token, datos_cliente, *, token_confirmacion=None, contrasena=None):
        try:
            perfil = _normalizar_perfil(datos_cliente)
        except ValueError as error:
            return {"creado": False, "mensaje": str(error)}, 400

        credenciales = (access_token, token_confirmacion, contrasena)
        if sum(valor is not None for valor in credenciales) != 1 or any(
            valor is not None and (not isinstance(valor, str) or not valor.strip())
            for valor in credenciales
        ):
            return {"creado": False, "mensaje": "Debes confirmar tu correo primero"}, 401

        try:
            identidad = _resolver_confirmacion(perfil, access_token, token_confirmacion, contrasena)
        except AuthApiError as error:
            if error.code == "email_not_confirmed":
                return {"creado": False, "mensaje": "Debes confirmar tu correo primero"}, 403
            if error.status == 429:
                return {"creado": False, "mensaje": "Espera antes de volver a intentarlo."}, 429
            if error.status in (400, 401, 403, 404, 422):
                return {"creado": False, "mensaje": "El enlace o la contraseña no son válidos."}, 401
            bitacora.warning("No se pudo verificar la confirmación (%s)", error.code)
            return {"creado": False, "mensaje": "No se pudo comprobar la confirmación."}, 503
        except Exception as error:
            bitacora.warning("No se pudo verificar la confirmación (%s)", type(error).__name__)
            return {"creado": False, "mensaje": "No se pudo comprobar la confirmación."}, 503

        if not identidad or not identidad.email_confirmed_at:
            return {"creado": False, "mensaje": "Debes confirmar tu correo"}, 403
        if (identidad.email or "").strip().lower() != perfil["correo"]:
            return {"creado": False, "mensaje": "El correo no coincide con la cuenta verificada"}, 403

        return RegistroService.guardar_perfil(identidad.id, perfil)

    @staticmethod
    def guardar_perfil(identidad, perfil):
        exito = {"creado": True, "mensaje": "Cuenta creada correctamente"}
        conflicto = {"creado": False, "mensaje": "El DNI o el correo ya están en uso."}, 409

        try:
            existente = UsuarioRepository.buscar_por_auth_id(str(identidad))
            if existente:
                if (
                    existente["dni"] == perfil["dni"]
                    and _correo_usuario(existente) == perfil["correo"]
                    and existente["activo"]
                    and _rol_usuario(existente) == "CLIENTE"
                    and existente["cliente"]
                ):
                    return exito, 200
                return conflicto

            if UsuarioRepository.registrar_cliente(identidad, perfil):
                return exito, 201
        except APIError as error:
            if error.code in {"23505", "P0001"}:
                return conflicto
            bitacora.warning("Supabase no guardó el perfil (%s)", error.code)
        except Exception as error:
            bitacora.warning("No se pudo guardar el perfil (%s)", type(error).__name__)

        return {"creado": False, "mensaje": "No se pudo guardar la cuenta. Inténtalo nuevamente."}, 503
