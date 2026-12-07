import re

from datetime import date, datetime
from zoneinfo import ZoneInfo
from flask import current_app

from app.config.supabase import (
    get_supabase,
    get_supabase_admin
)

from app.services.auth_service import AuthService
from app.repositories.usuario_repository import UsuarioRepository


class RegistroService:

    @staticmethod
    def error(mensaje, codigo):
        return {
            "creado": False,
            "mensaje": mensaje
        }, codigo

    @staticmethod
    def crear_cuenta(access_token, datos_cliente):

        # 1. Validar la sesión recibida.

        if (
            not isinstance(access_token, str)
            or not access_token.strip()
            or len(access_token) > 8192
        ):
            return RegistroService.error(
                "Debes confirmar tu correo primero",
                401
            )

        if not isinstance(datos_cliente, dict):
            return RegistroService.error(
                "Faltan los datos del cliente",
                400
            )

        # 2. Validar DNI.

        dni = datos_cliente.get("dni")

        if not isinstance(dni, str):
            return RegistroService.error(
                "DNI inválido",
                400
            )

        dni = dni.strip()

        resultado_dni = AuthService.validar_dni(dni)

        if not resultado_dni["valido"]:
            return RegistroService.error(
                resultado_dni["mensaje"],
                400
            )

        # 3. Validar correo.

        correo = datos_cliente.get("correo")

        if not isinstance(correo, str):
            return RegistroService.error(
                "Correo inválido",
                400
            )

        correo = correo.strip().lower()

        resultado_correo = AuthService.validar_correo(
            correo
        )

        if not resultado_correo["valido"]:
            return RegistroService.error(
                resultado_correo["mensaje"],
                400
            )

        dominio = correo.rsplit("@", 1)[-1]

        if (
            len(correo) > 254
            or dominio.endswith((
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
            return RegistroService.error(
                "Ingresa un correo electrónico válido",
                400
            )

        # 4. Validar datos personales.

        campos = {
            "nombres": 100,
            "apellidos": 100,
            "telefono": 20,
            "fechaNacimiento": 10
        }

        datos = {}

        for campo, limite in campos.items():

            valor = datos_cliente.get(campo)

            if (
                not isinstance(valor, str)
                or not valor.strip()
                or len(valor.strip()) > limite
            ):
                return RegistroService.error(
                    f"El campo {campo} es inválido",
                    400
                )

            datos[campo] = valor.strip()

        nombres = datos["nombres"]
        apellidos = datos["apellidos"]
        telefono = datos["telefono"]

        if any(
            not (
                caracter.isalpha()
                or caracter in " '-’"
            )
            for caracter in nombres + apellidos
        ):
            return RegistroService.error(
                "Los nombres y apellidos contienen "
                "caracteres inválidos",
                400
            )

        if (
            not any(c.isalpha() for c in nombres)
            or not any(c.isalpha() for c in apellidos)
        ):
            return RegistroService.error(
                "Ingresa nombres y apellidos válidos",
                400
            )

        if not re.fullmatch(
            r"(?:\+51)?9[0-9]{8}",
            telefono
        ):
            return RegistroService.error(
                "Ingresa un número celular peruano válido",
                400
            )

        # Guardar el teléfono sin prefijo internacional.

        if telefono.startswith("+51"):
            telefono = telefono[3:]

        # 5. Validar fecha de nacimiento.

        try:

            fecha_nacimiento = date.fromisoformat(
                datos["fechaNacimiento"]
            )

            hoy = datetime.now(
                ZoneInfo("America/Lima")
            ).date()

            if fecha_nacimiento > hoy:
                raise ValueError("Fecha futura")

        except (ValueError, TypeError):

            return RegistroService.error(
                "Fecha de nacimiento inválida",
                400
            )

        # 6. Validar el token directamente con Supabase.

        try:

            respuesta_auth = (
                get_supabase()
                .auth
                .get_user(access_token.strip())
            )

            auth_user = respuesta_auth.user

        except Exception:

            return RegistroService.error(
                "Sesión inválida o expirada",
                401
            )

        if auth_user is None:

            return RegistroService.error(
                "Usuario no autenticado",
                401
            )

        # 7. Exigir correo confirmado.

        if not auth_user.email_confirmed_at:

            return RegistroService.error(
                "Debes confirmar tu correo",
                403
            )

        correo_auth = (
            auth_user.email or ""
        ).strip().lower()

        if not correo_auth or correo_auth != correo:

            return RegistroService.error(
                "El correo no coincide con la "
                "cuenta verificada",
                403
            )

        auth_user_id = str(auth_user.id)

        # 8. Verificar identidad y usuario preexistente.

        try:

            usuario_vinculado = (
                UsuarioRepository.buscar_por_auth_id(
                    auth_user_id
                )
            )

            if (
                usuario_vinculado
                and usuario_vinculado["dni"] != dni
            ):
                return RegistroService.error(
                    "No se puede completar el registro",
                    409
                )

            usuario_existente = (
                UsuarioRepository.buscar_por_dni(dni)
            )

            if usuario_existente:

                if usuario_existente.get("activo") is not True:

                    return RegistroService.error(
                        "No se puede vincular esta cuenta. "
                        "Comunícate con MiDoc.",
                        403
                    )

                rol = UsuarioRepository.obtener_rol(
                    usuario_existente["id_rol"]
                )

                if rol != "CLIENTE":

                    return RegistroService.error(
                        "No se puede vincular esta cuenta. "
                        "Comunícate con MiDoc.",
                        403
                    )

                correo_existente = (
                    usuario_existente.get("correo") or ""
                ).strip().lower()

                if correo_existente != correo:

                    return RegistroService.error(
                        "No se puede vincular esta cuenta. "
                        "Comunícate con MiDoc.",
                        409
                    )

                identidad_existente = (
                    usuario_existente.get("auth_user_id")
                )

                if (
                    identidad_existente
                    and str(identidad_existente) != auth_user_id
                ):
                    return RegistroService.error(
                        "No se puede completar el registro",
                        409
                    )

            # 9. Ejecutar registro transaccional.
            # PostgreSQL vuelve a verificar las restricciones.

            respuesta = get_supabase_admin().rpc(
                "registrar_cliente_verificado",
                {
                    "p_auth_user_id": auth_user_id,
                    "p_dni": dni,
                    "p_nombres": nombres,
                    "p_apellidos": apellidos,
                    "p_telefono": telefono,
                    "p_correo": correo,
                    "p_fecha_nacimiento": (
                        fecha_nacimiento.isoformat()
                    )
                }
            ).execute()

            resultado = respuesta.data

            if (
                not isinstance(resultado, dict)
                or resultado.get("creado") is not True
                or not resultado.get("id_usuario")
                or not resultado.get("id_cliente")
            ):
                return RegistroService.error(
                    "No se pudo completar el registro",
                    500
                )

            # 10. Confirmar resultado.

            return {
                "creado": True,
                "mensaje": "Cuenta creada correctamente"
            }, 201

        except Exception as error:

            # No registrar tokens, contraseñas ni datos personales.

            current_app.logger.warning(
                "Error en registro de cliente: %s",
                type(error).__name__
            )

            return RegistroService.error(
                "No se pudo completar el registro. "
                "Comprueba los datos o comunícate con MiDoc.",
                409
            )