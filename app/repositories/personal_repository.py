from app.config.supabase import get_supabase_admin


class PersonalRepository:

    @staticmethod
    def buscar_cliente(dni):
        respuesta = (
            get_supabase_admin()
            .table("cliente")
            .select(
                "id_cliente,fecha_nacimiento,"
                "usuario!inner(id_usuario,dni,nombres,"
                "apellidos,correo,telefono,activo)"
            )
            .eq("usuario.dni", dni)
            .eq("usuario.activo", True)
            .limit(1)
            .execute()
        )

        return respuesta.data[0] if respuesta.data else None

    @staticmethod
    def listar_citas(inicio, fin, id_sede=None):
        consulta = (
            get_supabase_admin()
            .table("cita")
            .select(
                "*,sede(nombre),"
                "doctor(usuario(nombres,apellidos),"
                "especialidad(nombre)),"
                "consulta(estado_pago,precio,"
                "compra(cliente(usuario(dni,nombres,apellidos))))"
            )
            .gte("fecha_inicio", inicio)
            .lt("fecha_inicio", fin)
        )

        if id_sede is not None:
            consulta = consulta.eq("id_sede", id_sede)

        return consulta.order("fecha_inicio").execute().data

    @staticmethod
    def registrar_compra(
        id_cliente,
        id_usuario,
        precio,
        canal
    ):
        return (
            get_supabase_admin()
            .rpc(
                "registrar_compra_consulta",
                {
                    "p_id_cliente": id_cliente,
                    "p_id_usuario": id_usuario,
                    "p_precio": precio,
                    "p_canal": canal
                }
            )
            .execute()
        ).data

    @staticmethod
    def confirmar_pago(id_consulta, id_usuario):
        return (
            get_supabase_admin()
            .rpc(
                "midoc_confirmar_pago_presencial",
                {
                    "p_consulta": id_consulta,
                    "p_actor": id_usuario
                }
            )
            .execute()
        ).data

    @staticmethod
    def crear_cliente(datos):
        return get_supabase_admin().rpc("midoc_crear_cliente", datos).execute().data
