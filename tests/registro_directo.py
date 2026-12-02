"""Alta de cuentas sintéticas para el ensayo local de MiDoc."""

import hashlib
import logging

from supabase import AuthApiError

from app.config.supabase import get_supabase_admin, get_supabase_auth
from app.repositories.usuario_repository import UsuarioRepository
from app.services.registro_service import RegistroService


DOMINIO_DEMO = "example.com"
MARCA_DEMO = "midoc_registro_demo"
CAMPO_CONTACTO_DEMO = "correo_contacto_demo"
bitacora = logging.getLogger(__name__)


def _correo_de_ensayo(perfil):
    identificador = f"{perfil['dni']}:{perfil['correo']}".encode()
    huella = hashlib.sha256(identificador).hexdigest()[:32]
    return f"midoc-ensayo-{huella}@{DOMINIO_DEMO}"


def _autenticar_ensayo(correo, contrasena):
    try:
        return get_supabase_auth().auth.sign_in_with_password({
            "email": correo,
            "password": contrasena,
        }).user
    except AuthApiError as error:
        if error.code in {"invalid_credentials", "user_not_found", "email_not_confirmed"}:
            return None
        raise


def _crear_identidad(correo, contacto, contrasena):
    try:
        return get_supabase_admin().auth.admin.create_user({
            "email": correo,
            "password": contrasena,
            "email_confirm": True,
            "app_metadata": {MARCA_DEMO: True},
            "user_metadata": {CAMPO_CONTACTO_DEMO: contacto},
        }).user
    except AuthApiError as error:
        if error.code not in {"email_exists", "user_already_exists"}:
            raise

    # Un reintento puede encontrar el usuario de Auth ya creado.
    return _autenticar_ensayo(correo, contrasena)


def registrar_cuenta_demo(datos_cliente, contrasena, confirmacion):
    try:
        perfil = RegistroService.validar_solicitud(datos_cliente, contrasena)
    except ValueError as error:
        return {"creado": False, "mensaje": str(error)}, 400

    if contrasena != confirmacion:
        return {"creado": False, "mensaje": "Las contraseñas no coinciden."}, 400

    contacto = perfil["correo"]
    correo = _correo_de_ensayo(perfil)
    conflicto = {"creado": False, "mensaje": "No se puede crear una cuenta de ensayo con esos datos."}, 409

    try:
        usuario = UsuarioRepository.buscar_por_dni(perfil["dni"])
        if usuario:
            if usuario["correo"] != correo or not usuario["auth_user_id"]:
                return conflicto
            identidad = _autenticar_ensayo(correo, contrasena)
            if not identidad or str(identidad.id) != str(usuario["auth_user_id"]):
                return conflicto
        else:
            identidad = _crear_identidad(correo, contacto, contrasena)

        if not (
            identidad and identidad.email == correo and identidad.email_confirmed_at
            and identidad.app_metadata.get(MARCA_DEMO) is True
        ):
            return conflicto

        return RegistroService.guardar_perfil(identidad.id, {**perfil, "correo": correo})
    except AuthApiError as error:
        if error.status == 429:
            return {"creado": False, "mensaje": "Espera unos instantes antes de volver a registrar la cuenta."}, 429
        if error.code in {"weak_password", "validation_failed"}:
            return {"creado": False, "mensaje": "Revisa los requisitos de la contraseña."}, 400
        bitacora.warning("Supabase rechazó la cuenta de ensayo (%s)", error.code)
    except Exception as error:
        bitacora.warning("No se pudo crear la cuenta de ensayo (%s)", type(error).__name__)

    return {"creado": False, "mensaje": "No se pudo guardar la cuenta. Inténtalo nuevamente."}, 503
