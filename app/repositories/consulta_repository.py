from app.config.supabase import get_supabase_admin


class ConsultaRepository:

    @staticmethod
    def obtener_cliente(id_usuario):
        respuesta = (
            get_supabase_admin()
            .table("cliente")
            .select("*")
            .eq("id_usuario", id_usuario)
            .limit(1)
            .execute()
        )

        return respuesta.data[0] if respuesta.data else None

    @staticmethod
    def listar_por_cliente(id_cliente):

        supabase = get_supabase_admin()

        supabase.rpc(
            "actualizar_consultas_vencidas"
        ).execute()

        return supabase.rpc(
            "midoc_consultas_cliente", {"p_id_cliente": id_cliente}
        ).execute().data

    @staticmethod
    def buscar_por_id(id_consulta):
        respuesta = (
            get_supabase_admin()
            .table("consulta")
            .select("*,compra(*)")
            .eq("id_consulta", id_consulta)
            .limit(1)
            .execute()
        )

        return respuesta.data[0] if respuesta.data else None