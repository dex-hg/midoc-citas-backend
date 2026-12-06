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

        compras = (
            supabase.table("compra")
            .select("*,consulta(*)")
            .eq("id_cliente", id_cliente)
            .order("fecha_compra", desc=True)
            .execute()
        ).data

        consultas = []

        for compra in compras:
            for consulta in compra.get("consulta") or []:

                consulta["fecha_compra"] = compra["fecha_compra"]
                consulta["canal"] = compra["canal"]

                conteo = (
                    supabase
                    .table("v_reprogramaciones_consulta")
                    .select("*")
                    .eq("id_consulta", consulta["id_consulta"])
                    .limit(1)
                    .execute()
                ).data

                consulta["reprogramaciones_restantes"] = (
                    conteo[0]["reprogramaciones_restantes"]
                    if conteo else 2
                )

                consultas.append(consulta)

        return consultas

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