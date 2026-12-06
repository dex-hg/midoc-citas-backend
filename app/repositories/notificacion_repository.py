from datetime import datetime, timezone, timedelta

from app.config.supabase import get_supabase_admin


class NotificacionRepository:

    @staticmethod
    def obtener_pendientes(limite=10):

        respuesta = (
            get_supabase_admin()
            .rpc(
                "obtener_notificaciones_pendientes",
                {"p_limite": limite}
            )
            .execute()
        )

        return respuesta.data or []

    @staticmethod
    def obtener_cita(id_cita):

        respuesta = (
            get_supabase_admin()
            .table("cita")
            .select(
                "id_cita,fecha_inicio,fecha_fin,estado,"
                "sede(nombre,direccion),"
                "doctor("
                "usuario(nombres,apellidos),"
                "especialidad(nombre)"
                "),"
                "consulta("
                "precio,estado_pago,"
                "compra(cliente(usuario("
                "nombres,apellidos,correo"
                ")))"
                ")"
            )
            .eq("id_cita", id_cita)
            .limit(1)
            .execute()
        )

        return respuesta.data[0] if respuesta.data else None

    @staticmethod
    def actualizar(id_notificacion, datos):

        return (
            get_supabase_admin()
            .table("notificacion_email")
            .update(datos)
            .eq("id_notificacion", id_notificacion)
            .eq("estado", "PROCESANDO")
            .execute()
        )

    @staticmethod
    def marcar_enviada(id_notificacion, message_id):

        return NotificacionRepository.actualizar(
            id_notificacion,
            {
                "estado": "ENVIADA",
                "fecha_enviada": datetime.now(
                    timezone.utc
                ).isoformat(),
                "message_id": message_id,
                "ultimo_error": None
            }
        )

    @staticmethod
    def marcar_anulada(id_notificacion):

        return NotificacionRepository.actualizar(
            id_notificacion,
            {"estado": "ANULADA"}
        )

    @staticmethod
    def registrar_error(
        id_notificacion,
        intentos,
        error,
        reintentar=False
    ):

        datos = {
            "ultimo_error": str(error)[:500]
        }

        if intentos >= 3 or not reintentar:

            datos["estado"] = "ERROR"

        else:

            datos["estado"] = "PENDIENTE"

            datos["fecha_programada"] = (
                datetime.now(timezone.utc)
                + timedelta(minutes=5 * intentos)
            ).isoformat()

        return NotificacionRepository.actualizar(
            id_notificacion,
            datos
        )