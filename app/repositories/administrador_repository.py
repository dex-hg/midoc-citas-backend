from app.config.supabase import get_supabase_admin


class AdministradorRepository:

    @staticmethod
    def contar(tabla, filtros=None):

        consulta = (
            get_supabase_admin()
            .table(tabla)
            .select("*", count="exact", head=True)
        )

        for campo, valor in (filtros or {}).items():
            consulta = consulta.eq(campo, valor)

        return consulta.execute().count or 0

    @staticmethod
    def listar_usuarios():

        return (
            get_supabase_admin()
            .table("usuario")
            .select(
                "id_usuario,dni,nombres,apellidos,"
                "correo,telefono,activo,"
                "fecha_registro,rol(nombre)"
            )
            .order("id_usuario")
            .execute()
        ).data

    @staticmethod
    def listar_doctores():

        return (
            get_supabase_admin()
            .table("doctor")
            .select(
                "id_doctor,id_usuario,"
                "usuario(nombres,apellidos,activo),"
                "especialidad(nombre),sede(nombre)"
            )
            .order("id_doctor")
            .execute()
        ).data

    @staticmethod
    def listar_horarios():

        return (
            get_supabase_admin()
            .table("horario_medico")
            .select("*")
            .order("id_doctor")
            .order("dia_semana")
            .execute()
        ).data

    @staticmethod
    def listar_especialidades():

        return (
            get_supabase_admin()
            .table("especialidad")
            .select("*")
            .order("nombre")
            .execute()
        ).data

    @staticmethod
    def listar_sedes():

        return (
            get_supabase_admin()
            .table("sede")
            .select("*")
            .order("nombre")
            .execute()
        ).data