import os

from app.repositories.cuenta_repository import (
    CuentaRepository
)

from app.repositories.usuario_repository import (
    UsuarioRepository
)

from app.services.auth_service import AuthService


class CuentaService:

    ROLES_PERSONAL = {
        "PROMOTOR_BCP",
        "RECEPCION",
        "DOCTOR",
        "ADMINISTRADOR"
    }

    @staticmethod
    def frontend_url():

        return os.getenv(
            "FRONTEND_URL",
            "http://localhost:5173"
        ).rstrip("/")

    @staticmethod
    def invitar_personal(id_usuario, correo):

        usuario = CuentaRepository.buscar_usuario(
            id_usuario
        )

        if not usuario:
            raise LookupError(
                "Trabajador no encontrado"
            )

        if usuario["rol"]["nombre"] not in (
            CuentaService.ROLES_PERSONAL
        ):
            raise ValueError(
                "El usuario no pertenece al personal"
            )

        if not usuario["activo"]:
            raise ValueError(
                "El trabajador esta desactivado"
            )

        if usuario["auth_user_id"]:
            raise ValueError(
                "El trabajador ya tiene una cuenta vinculada"
            )

        validacion = AuthService.validar_correo(correo)

        if not validacion["valido"]:
            raise ValueError(
                validacion["mensaje"]
            )

        correo = correo.strip().lower()

        if correo.endswith(
            (".example", ".invalid", ".test")
        ):
            raise ValueError(
                "Ingresa un correo electronico real"
            )

        existente = UsuarioRepository.buscar_por_correo(
            correo
        )

        if existente and (
            existente["id_usuario"] != id_usuario
        ):
            raise ValueError(
                "El correo pertenece a otro usuario"
            )

        auth_user_id = CuentaRepository.invitar_usuario(
            correo,
            CuentaService.frontend_url()
            + "/activar-cuenta"
        )

        CuentaRepository.vincular_usuario(
            id_usuario,
            correo,
            auth_user_id
        )

        return {
            "exito": True,
            "mensaje": "Invitacion enviada correctamente",
            "idUsuario": id_usuario
        }

    @staticmethod
    def recuperar_contrasena(dni):

        validacion = AuthService.validar_dni(dni)

        if not validacion["valido"]:
            raise ValueError(
                validacion["mensaje"]
            )

        usuario = UsuarioRepository.buscar_por_dni(
            str(dni).strip()
        )

        if (
            usuario
            and usuario.get("activo")
            and usuario.get("auth_user_id")
            and usuario.get("correo")
        ):

            CuentaRepository.enviar_recuperacion(
                usuario["correo"],
                CuentaService.frontend_url()
                + "/recuperar-contrasena"
            )

        return {
            "mensaje": (
                "Si existe una cuenta activa asociada "
                "al DNI, recibiras un enlace para "
                "restablecer tu contraseña."
            )
        }