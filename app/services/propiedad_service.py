from app.config.supabase import get_supabase_admin


class PropiedadService:

    @staticmethod
    def consulta_pertenece(id_usuario, id_consulta):

        respuesta = (
            get_supabase_admin()
            .table("consulta")
            .select(
                "id_consulta,"
                "compra!inner("
                "cliente!inner(id_usuario)"
                ")"
            )
            .eq("id_consulta", id_consulta)
            .eq(
                "compra.cliente.id_usuario",
                id_usuario
            )
            .limit(1)
            .execute()
        )

        return bool(respuesta.data)

    @staticmethod
    def cita_pertenece(id_usuario, id_cita):

        respuesta = (
            get_supabase_admin()
            .table("cita")
            .select(
                "id_cita,"
                "consulta!inner("
                "compra!inner("
                "cliente!inner(id_usuario)"
                ")"
                ")"
            )
            .eq("id_cita", id_cita)
            .eq(
                "consulta.compra.cliente.id_usuario",
                id_usuario
            )
            .limit(1)
            .execute()
        )

        return bool(respuesta.data)