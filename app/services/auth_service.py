import os
import re

from app.config.supabase import get_supabase
from app.config.permisos import obtener_perfiles
from app.repositories.usuario_repository import UsuarioRepository


class AuthService:

    @staticmethod
    def validar_dni(dni):

        if not isinstance(dni, str) or not dni.strip():
            return {
                "valido": False,
                "mensaje": "El DNI es obligatorio"
            }

        dni = dni.strip()

        if not re.fullmatch(r"[0-9]{8}", dni):
            return {
                "valido": False,
                "mensaje": "El DNI debe contener 8 dígitos"
            }

        return {
            "valido": True,
            "mensaje": "DNI válido"
        }

    @staticmethod
    def validar_correo(correo):

        if not isinstance(correo, str) or not correo.strip():
            return {
                "valido": False,
                "mensaje": "El correo es obligatorio"
            }

        correo = correo.strip().lower()

        if (
            len(correo) > 254
            or not re.fullmatch(
                r"[^@\s]+@[^@\s]+\.[^@\s]+",
                correo
            )
        ):
            return {
                "valido": False,
                "mensaje": "Correo electrónico inválido"
            }

        dominio = correo.rsplit("@", 1)[-1]

        if (
            dominio.endswith((
                ".example",
                ".invalid",
                ".test",
                ".localhost"
            ))
            or dominio in (
                "example.com",
                "example.org",
                "example.net",
                "localhost"
            )
        ):
            return {
                "valido": False,
                "mensaje": "Ingresa un correo electrónico válido"
            }

        return {
            "valido": True,
            "mensaje": "Correo válido"
        }

    @staticmethod
    def validar_password(password):

        if not isinstance(password, str) or not password:
            return {
                "valido": False,
                "mensaje": "La contraseña es obligatoria"
            }

        if len(password) < 8:
            return {
                "valido": False,
                "mensaje": (
                    "La contraseña debe tener al menos "
                    "8 caracteres"
                )
            }

        if len(password.encode("utf-8")) > 72:
            return {
                "valido": False,
                "mensaje": "La contraseña es demasiado larga"
            }

        if not re.search(r"[A-Z]", password):
            return {
                "valido": False,
                "mensaje": (
                    "La contraseña debe contener "
                    "una letra mayúscula"
                )
            }

        if not re.search(r"[a-z]", password):
            return {
                "valido": False,
                "mensaje": (
                    "La contraseña debe contener "
                    "una letra minúscula"
                )
            }

        if not re.search(r"[0-9]", password):
            return {
                "valido": False,
                "mensaje": (
                    "La contraseña debe contener "
                    "al menos un número"
                )
            }

        return {
            "valido": True,
            "mensaje": "Contraseña válida"
        }

    @staticmethod
    def obtener_perfiles_por_rol(rol):

        return list(obtener_perfiles(rol))

    @staticmethod
    def obtener_estado_registro(dni):

        resultado = AuthService.validar_dni(dni)

        if not resultado["valido"]:
            return resultado

        usuario = UsuarioRepository.buscar_por_dni(
            dni.strip()
        )

        if usuario is None:

            estado = "CLIENTE_NUEVO"

        elif usuario.get("auth_user_id"):

            estado = "CUENTA_ACTIVA"

        else:

            estado = "CLIENTE_PREEXISTENTE"

        return {
            "valido": True,
            "estado": estado
        }

    @staticmethod
    def enviar_codigo_registro(correo, contrasena):

        resultado_correo = AuthService.validar_correo(
            correo
        )

        if not resultado_correo["valido"]:
            return resultado_correo

        resultado_password = AuthService.validar_password(
            contrasena
        )

        if not resultado_password["valido"]:
            return resultado_password

        correo = correo.strip().lower()

        frontend_url = os.getenv(
            "FRONTEND_URL",
            "http://localhost:5173"
        ).rstrip("/")

        supabase = get_supabase()

        respuesta = supabase.auth.sign_up({
            "email": correo,
            "password": contrasena,
            "options": {
                "email_redirect_to": (
                    f"{frontend_url}/registro"
                )
            }
        })

        # El registro exige confirmación por correo.
        # No se debe entregar una sesión inmediata.

        if respuesta.session is not None:

            try:
                supabase.auth.sign_out()
            except Exception:
                pass

            return {
                "valido": False,
                "mensaje": (
                    "No se pudo iniciar la verificación "
                    "del correo electrónico"
                )
            }

        return {
            "valido": True,
            "mensaje": (
                "Si el correo permite continuar con el "
                "registro, recibirás un enlace de confirmación. "
                "Si ya confirmaste tu correo, selecciona "
                "'Ya confirmé mi correo'."
            )
        }