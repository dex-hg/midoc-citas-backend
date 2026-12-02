import logging
import re

from supabase import AuthApiError

from app.config.supabase import get_supabase_auth
from app.repositories.usuario_repository import UsuarioRepository


bitacora = logging.getLogger(__name__)


class AuthService:

    @staticmethod
    def validar_dni(dni):
        if dni is None:
            return {"valido": False, "mensaje": "El DNI es obligatorio"}
        if not re.fullmatch(r"[0-9]{8}", str(dni).strip()):
            return {"valido": False, "mensaje": "El DNI debe contener 8 dígitos"}
        return {"valido": True, "mensaje": "DNI válido"}

    @staticmethod
    def validar_correo(correo):
        if not isinstance(correo, str) or not correo.strip():
            return {"valido": False, "mensaje": "El correo es obligatorio"}

        correo = correo.strip()
        if len(correo) > 150 or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", correo):
            return {"valido": False, "mensaje": "Correo electrónico inválido"}
        return {"valido": True, "mensaje": "Correo válido"}

    @staticmethod
    def validar_password(contrasena):
        if not isinstance(contrasena, str) or not contrasena:
            return {"valido": False, "mensaje": "La contraseña es obligatoria"}
        if len(contrasena) < 8:
            return {"valido": False, "mensaje": "La contraseña debe tener al menos 8 caracteres"}
        return {"valido": True, "mensaje": "Contraseña válida"}

    @staticmethod
    def obtener_perfiles_por_rol(rol):
        perfiles = {
            "ADMINISTRADOR": ["ADMINISTRADOR", "RECEPCION", "CLIENTE"],
            "DOCTOR": ["DOCTOR", "CLIENTE"],
            "RECEPCION": ["RECEPCION", "CLIENTE"],
            "PROMOTOR_BCP": ["PROMOTOR_BCP", "CLIENTE"],
            "CLIENTE": ["CLIENTE"],
        }
        return perfiles.get(rol, [])

    @staticmethod
    def iniciar_sesion(dni, contrasena):
        resultado_dni = AuthService.validar_dni(dni)
        if not resultado_dni["valido"]:
            return {"error": resultado_dni["mensaje"]}, 400
        if not isinstance(contrasena, str) or not contrasena:
            return {"error": "Ingresa tu contraseña"}, 400

        dni = str(dni).strip()
        credenciales_invalidas = {"error": "DNI o contraseña incorrectos"}, 401

        try:
            usuario = UsuarioRepository.buscar_por_dni(dni)
            if not usuario or not usuario["auth_user_id"] or not usuario["correo"]:
                return credenciales_invalidas

            respuesta = get_supabase_auth().auth.sign_in_with_password({
                "email": usuario["correo"].strip().lower(),
                "password": contrasena,
            })
            identidad = respuesta.user
            sesion = respuesta.session
            if not identidad or not sesion or str(identidad.id) != str(usuario["auth_user_id"]):
                return credenciales_invalidas
            if not identidad.email_confirmed_at:
                return {"error": "Primero debes confirmar tu correo"}, 403
            if not usuario["activo"]:
                return {"error": "Esta cuenta está desactivada"}, 403

            rol = (usuario["rol"] or {}).get("nombre")
            perfiles = AuthService.obtener_perfiles_por_rol(rol)
            if not perfiles:
                return {"error": "Tu cuenta no tiene un perfil habilitado"}, 403

            return {
                "mensaje": "Inicio de sesión exitoso",
                "accessToken": sesion.access_token,
                "refreshToken": sesion.refresh_token,
                "venceEn": sesion.expires_at,
                "usuario": {
                    "idUsuario": usuario["id_usuario"],
                    "dni": dni,
                    "nombres": usuario["nombres"],
                    "apellidos": usuario["apellidos"],
                    "rol": rol,
                    "perfiles": perfiles,
                },
            }, 200
        except AuthApiError as error:
            if error.code == "email_not_confirmed":
                return {"error": "Primero debes confirmar tu correo"}, 403
            if error.code in {"invalid_credentials", "user_not_found"}:
                return credenciales_invalidas
            if error.status == 429:
                return {"error": "Demasiados intentos. Espera antes de volver a ingresar."}, 429
            bitacora.warning("Supabase rechazó el inicio de sesión (%s)", error.code)
        except Exception as error:
            bitacora.warning("No se pudo consultar el inicio de sesión (%s)", type(error).__name__)

        return {"error": "No se pudo iniciar sesión. Inténtalo nuevamente."}, 503
