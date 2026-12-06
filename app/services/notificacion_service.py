import os

from html import escape
from datetime import datetime, timezone, timedelta

from app.services.email_service import EmailService

from app.repositories.notificacion_repository import (
    NotificacionRepository
)


class NotificacionService:

    LIMA = timezone(timedelta(hours=-5))

    TITULOS = {
        "CONFIRMACION": "Tu cita ha sido confirmada",
        "RECORDATORIO": "Recordatorio de tu cita",
        "RECORDATORIO_24H": "Tu cita es mañana",
        "RECORDATORIO_2H": "Tu cita es en 2 horas",
        "REPROGRAMACION": "Tu cita ha sido reprogramada",
        "CANCELACION": "Tu cita ha sido cancelada"
    }

    @staticmethod
    def convertir_fecha(valor):

        return datetime.fromisoformat(
            valor.replace("Z", "+00:00")
        )

    @staticmethod
    def generar_correo(tipo, cita):

        consulta = cita["consulta"]

        paciente = consulta[
            "compra"
        ]["cliente"]["usuario"]

        doctor = cita["doctor"]["usuario"]

        sede = cita["sede"]

        especialidad = cita[
            "doctor"
        ]["especialidad"]["nombre"]

        fecha = NotificacionService.convertir_fecha(
            cita["fecha_inicio"]
        ).astimezone(NotificacionService.LIMA)

        nombre = escape(paciente["nombres"])

        nombre_doctor = escape(
            doctor["nombres"] + " "
            + doctor["apellidos"]
        )

        nombre_sede = escape(sede["nombre"])

        direccion = escape(
            sede.get("direccion")
            or "Consulta la ubicación en MiDoc"
        )

        especialidad = escape(especialidad)

        titulo = NotificacionService.TITULOS[tipo]

        precio = float(consulta["precio"])

        pagada = (
            consulta["estado_pago"] == "PAGADA"
        )

        estado_pago = (
            "Pagado" if pagada else "Pendiente"
        )

        color_pago = (
            "#15803d" if pagada else "#b45309"
        )

        frontend = escape(
            os.getenv(
                "FRONTEND_URL",
                "http://localhost:5173"
            ),
            quote=True
        )

        aviso = ""

        if tipo != "CANCELACION":

            aviso = """
                <p>
                    Recuerda llegar 20 minutos antes
                    de tu atención.
                </p>
            """

            if not pagada:

                aviso += """
                    <p style="color:#b45309;">
                        Recuerda completar el pago
                        antes de tu atención.
                    </p>
                """

        else:

            aviso = """
                <p>
                    La cita indicada ha sido cancelada.
                    Ingresa a MiDoc para consultar el
                    estado de tu consulta.
                </p>
            """

        contenido = f"""
        <!DOCTYPE html>
        <html lang="es">
        <body style="
            margin:0;
            padding:24px;
            background:#f4f6f9;
            font-family:Arial,sans-serif;
            color:#263238;
        ">

        <div style="
            max-width:600px;
            margin:auto;
            background:#ffffff;
            border-radius:12px;
            overflow:hidden;
        ">

            <div style="
                background:#1764b0;
                color:#ffffff;
                padding:24px;
                text-align:center;
            ">
                <h1 style="margin:0;">MiDoc</h1>
                <p>Tu salud, más cerca de ti</p>
            </div>

            <div style="padding:28px;">

                <h2>{titulo}</h2>

                <p>Hola, {nombre}:</p>

                <p>
                    Te compartimos la información
                    de tu cita médica.
                </p>

                <div style="
                    background:#f1f6fc;
                    padding:20px;
                    border-radius:8px;
                ">

                    <p>
                        <strong>Especialidad:</strong>
                        {especialidad}
                    </p>

                    <p>
                        <strong>Médico:</strong>
                        {nombre_doctor}
                    </p>

                    <p>
                        <strong>Fecha:</strong>
                        {fecha.strftime('%d/%m/%Y')}
                    </p>

                    <p>
                        <strong>Hora:</strong>
                        {fecha.strftime('%I:%M %p')}
                    </p>

                    <p>
                        <strong>Sede:</strong>
                        {nombre_sede}
                    </p>

                    <p>
                        <strong>Dirección:</strong>
                        {direccion}
                    </p>

                    <p>
                        <strong>Importe:</strong>
                        S/ {precio:.2f}
                    </p>

                    <p>
                        <strong>Estado del pago:</strong>
                        <span style="color:{color_pago};">
                            {estado_pago}
                        </span>
                    </p>

                </div>

                {aviso}

                <div style="
                    text-align:center;
                    margin:28px 0;
                ">

                    <a href="{frontend}" style="
                        display:inline-block;
                        background:#1764b0;
                        color:#ffffff;
                        padding:14px 28px;
                        border-radius:8px;
                        text-decoration:none;
                    ">
                        Ingresar a MiDoc
                    </a>

                </div>

                <p style="
                    font-size:12px;
                    color:#64748b;
                ">
                    Este correo ha sido generado
                    automáticamente por MiDoc.
                </p>

            </div>
        </div>
        </body>
        </html>
        """

        return f"MiDoc | {titulo}", contenido

    @staticmethod
    def procesar_notificacion(notificacion):

        repo = NotificacionRepository

        id_notificacion = notificacion[
            "id_notificacion"
        ]

        tipo = notificacion["tipo"]

        intentos = notificacion["intentos"]

        cita = repo.obtener_cita(
            notificacion["id_cita"]
        )

        if not cita or tipo not in (
            NotificacionService.TITULOS
        ):

            repo.marcar_anulada(id_notificacion)
            return False

        if tipo == "CANCELACION":

            if cita["estado"] != "CANCELADA":

                repo.marcar_anulada(id_notificacion)
                return False

        else:

            if cita["estado"] != "AGENDADA":

                repo.marcar_anulada(id_notificacion)
                return False

            fecha_actual = (
                NotificacionService.convertir_fecha(
                    cita["fecha_inicio"]
                )
            )

            fecha_original = notificacion.get(
                "fecha_cita"
            )

            if fecha_original:

                fecha_original = (
                    NotificacionService.convertir_fecha(
                        fecha_original
                    )
                )

                if fecha_original != fecha_actual:

                    repo.marcar_anulada(id_notificacion)
                    return False

            if fecha_actual <= datetime.now(timezone.utc):

                repo.marcar_anulada(id_notificacion)
                return False

        correo = cita["consulta"][
            "compra"
        ]["cliente"]["usuario"]["correo"]

        if (
            not correo
            or correo.lower().endswith(
                (".example", ".invalid", ".test")
            )
        ):

            repo.marcar_anulada(id_notificacion)
            return False

        asunto, contenido = (
            NotificacionService.generar_correo(
                tipo,
                cita
            )
        )

        resultado = EmailService().enviar_correo(
            correo,
            asunto,
            contenido
        )

        if resultado.get("exito"):

            repo.marcar_enviada(
                id_notificacion,
                resultado.get("message_id")
            )

            return True

        status = resultado.get("status")

        repo.registrar_error(
            id_notificacion,
            intentos,
            "Brevo no confirmó el envío",
            reintentar=(status == 429)
        )

        return False

    @staticmethod
    def procesar_pendientes():

        pendientes = (
            NotificacionRepository.obtener_pendientes()
        )

        enviadas = 0

        for notificacion in pendientes:

            try:

                if NotificacionService.procesar_notificacion(
                    notificacion
                ):
                    enviadas += 1

            except Exception:

                NotificacionRepository.registrar_error(
                    notificacion["id_notificacion"],
                    notificacion["intentos"],
                    "Error interno de procesamiento"
                )

        return {
            "procesadas": len(pendientes),
            "enviadas": enviadas
        }