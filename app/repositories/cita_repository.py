from flask import g, has_request_context

from app.config.supabase import get_supabase_admin


class CitaRepository:

    @staticmethod
    def opera_como_cliente():

        if not has_request_context():
            return False

        usuario = getattr(g, "usuario", {})

        return (
            usuario.get("perfil_operativo") == "CLIENTE"
        )

    @staticmethod
    def buscar_por_id(id_cita):

        respuesta = (
            get_supabase_admin()
            .table("cita")
            .select("*")
            .eq("id_cita", id_cita)
            .limit(1)
            .execute()
        )

        return respuesta.data[0] if respuesta.data else None

    @staticmethod
    def listar_por_cliente(id_cliente):

        supabase = get_supabase_admin()

        compras = (
            supabase.table("compra")
            .select("id_compra")
            .eq("id_cliente", id_cliente)
            .execute()
        ).data

        ids_compras = [
            compra["id_compra"]
            for compra in compras
        ]

        if not ids_compras:
            return []

        consultas = (
            supabase.table("consulta")
            .select("id_consulta")
            .in_("id_compra", ids_compras)
            .execute()
        ).data

        ids_consultas = [
            consulta["id_consulta"]
            for consulta in consultas
        ]

        if not ids_consultas:
            return []

        return (
            supabase.table("cita")
            .select(
                "*,sede(nombre,direccion),"
                "doctor(id_doctor,"
                "usuario(nombres,apellidos),"
                "especialidad(nombre)),"
                "consulta(precio,estado_pago,"
                "fecha_vencimiento)"
            )
            .in_("id_consulta", ids_consultas)
            .order("fecha_inicio", desc=True)
            .execute()
        ).data

    @staticmethod
    def reprogramar(
        id_cita,
        id_usuario,
        fecha_nueva,
        causa,
        motivo=None
    ):

        parametros = {
            "p_id_cita": id_cita,
            "p_id_usuario": id_usuario,
            "p_fecha_nueva": fecha_nueva,
            "p_motivo": motivo
        }

        if CitaRepository.opera_como_cliente():

            funcion = "reprogramar_cita_cliente"

        else:

            funcion = "reprogramar_cita"
            parametros["p_causa"] = causa

        respuesta = (
            get_supabase_admin()
            .rpc(funcion, parametros)
            .execute()
        )

        return respuesta.data

    @staticmethod
    def agendar(
        id_consulta,
        id_doctor,
        id_usuario,
        fecha_inicio
    ):

        funcion = (
            "agendar_cita_cliente"
            if CitaRepository.opera_como_cliente()
            else "agendar_cita"
        )

        return (
            get_supabase_admin()
            .rpc(
                funcion,
                {
                    "p_id_consulta": id_consulta,
                    "p_id_doctor": id_doctor,
                    "p_id_usuario": id_usuario,
                    "p_fecha_inicio": fecha_inicio
                }
            )
            .execute()
        ).data

    @staticmethod
    def cancelar(
        id_cita,
        id_usuario,
        causa,
        motivo=None
    ):

        parametros = {
            "p_id_cita": id_cita,
            "p_id_usuario": id_usuario,
            "p_motivo": motivo
        }

        if CitaRepository.opera_como_cliente():

            funcion = "cancelar_cita_cliente"

        else:

            funcion = "cancelar_cita"
            parametros["p_causa"] = causa

        return (
            get_supabase_admin()
            .rpc(funcion, parametros)
            .execute()
        ).data