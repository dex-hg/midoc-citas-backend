import re

from io import BytesIO
from uuid import uuid4
from datetime import datetime, timezone, timedelta

from PIL import Image, ImageOps
from postgrest.exceptions import APIError

from app.repositories.pago_repository import PagoRepository


class PagoService:

    MAX_BYTES = 5 * 1024 * 1024
    MAX_PIXELES = 20_000_000

    @staticmethod
    def validar_voucher(archivo):

        if not archivo or not archivo.filename:
            raise ValueError("Adjunta el voucher del POS")

        contenido = archivo.read(
            PagoService.MAX_BYTES + 1
        )

        if not contenido:
            raise ValueError("El archivo esta vacio")

        if len(contenido) > PagoService.MAX_BYTES:
            raise ValueError("El voucher supera los 5 MB")

        try:

            with Image.open(BytesIO(contenido)) as imagen:

                if imagen.format not in (
                    "JPEG", "PNG", "WEBP"
                ):
                    raise ValueError("Formato no permitido")

                if (
                    imagen.width * imagen.height
                    > PagoService.MAX_PIXELES
                ):
                    raise ValueError("Imagen demasiado grande")

                imagen = ImageOps.exif_transpose(imagen)
                imagen = imagen.convert("RGB")
                imagen.thumbnail((2400, 2400))

                salida = BytesIO()

                imagen.save(
                    salida,
                    format="JPEG",
                    quality=90
                )

                resultado = salida.getvalue()

                if len(resultado) > PagoService.MAX_BYTES:
                    raise ValueError("Imagen demasiado grande")

                return resultado

        except ValueError:
            raise

        except Exception:
            raise ValueError(
                "El voucher no es una imagen valida"
            )

    @staticmethod
    def confirmar_pago(
        usuario,
        id_consulta,
        numero_operacion,
        archivo
    ):

        perfil = usuario.get(
            "perfil_operativo",
            usuario["rol"]
        )

        if perfil != "PROMOTOR_BCP":
            raise PermissionError(
                "Operacion no autorizada"
            )

        if usuario["rol"] not in (
            "PROMOTOR_BCP",
            "ADMINISTRADOR"
        ):
            raise PermissionError(
                "Operacion no autorizada"
            )

        if not isinstance(numero_operacion, str):
            raise ValueError(
                "Numero de operacion obligatorio"
            )

        numero_operacion = numero_operacion.strip()

        if not re.fullmatch(
            r"[A-Za-z0-9-]{1,50}",
            numero_operacion
        ):
            raise ValueError(
                "Numero de operacion invalido"
            )

        consulta = PagoRepository.obtener_consulta(
            id_consulta
        )

        if not consulta:
            raise LookupError(
                "Consulta no encontrada"
            )

        compra = consulta["compra"]

        if (
            compra["canal"] != "BCP"
            or compra["registrado_por"]
            != usuario["id_usuario"]
        ):
            raise PermissionError(
                "Compra no autorizada"
            )

        if consulta["estado_pago"] == "PAGADA":
            if consulta.get("numero_operacion") == numero_operacion and consulta.get("voucher_url"):
                return {"exito": True, "id_consulta": id_consulta, "estado_pago": "PAGADA"}
            raise ValueError(
                "La consulta ya esta pagada"
            )

        if consulta["estado_consulta"] not in (
            "DISPONIBLE",
            "AGENDADA"
        ):
            raise ValueError(
                "Consulta no disponible"
            )

        hoy = datetime.now(
            timezone(timedelta(hours=-5))
        ).date().isoformat()

        if consulta["fecha_vencimiento"] < hoy:
            raise ValueError(
                "Consulta vencida"
            )

        contenido = PagoService.validar_voucher(
            archivo
        )

        ruta = (
            f"consultas/{id_consulta}/"
            f"{uuid4().hex}.jpg"
        )

        PagoRepository.subir_voucher(
            ruta,
            contenido
        )

        try:
            resultado = PagoRepository.confirmar_pago_bcp(
                id_consulta, usuario["id_usuario"], numero_operacion, ruta
            )
        except APIError as error:
            # A PostgreSQL rejection confirms the transaction was rolled back.
            if error.code in ("22023", "23505", "23514", "42501", "P0001", "P0002"):
                PagoService.limpiar_voucher_rechazado(ruta)
            raise

        if not isinstance(resultado, dict) or resultado.get("exito") is not True:
            # The returned state can be ambiguous. Preserve evidence until reconciled.
            raise ValueError("No se pudo verificar el registro del pago")

        if resultado.get("reutilizado"):
            PagoService.limpiar_voucher_rechazado(ruta)
        return resultado

    @staticmethod
    def limpiar_voucher_rechazado(ruta):
        try:
            PagoRepository.eliminar_voucher(ruta)
        except Exception:
            from flask import current_app
            current_app.logger.warning("No se pudo eliminar un voucher rechazado")

    @staticmethod
    def obtener_voucher(usuario, id_consulta):

        evidencia = PagoRepository.obtener_evidencia(
            id_consulta
        )

        if not evidencia:
            raise LookupError(
                "Consulta no encontrada"
            )

        perfil = usuario.get("perfil_operativo", usuario["rol"])
        if perfil == "PROMOTOR_BCP":

            if (
                evidencia["compra"]["registrado_por"]
                != usuario["id_usuario"]
            ):
                raise PermissionError(
                    "Compra no autorizada"
                )

        elif perfil not in (
            "RECEPCION",
            "ADMINISTRADOR"
        ):
            raise PermissionError(
                "Operacion no autorizada"
            )

        ruta = evidencia.pop("voucher_url", None)

        evidencia.pop("compra", None)

        if not ruta:
            raise LookupError(
                "No existe voucher registrado"
            )

        evidencia["voucherUrl"] = (
            PagoRepository.generar_url_temporal(ruta)
        )

        return evidencia