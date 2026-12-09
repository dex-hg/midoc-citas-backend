from app.config.supabase import get_supabase_admin


class DoctorRepository:

    @staticmethod
    def listar_sedes():
        return (
            get_supabase_admin()
            .table("sede")
            .select("*")
            .eq("activa", True)
            .order("nombre")
            .execute()
        ).data

    @staticmethod
    def listar_especialidades(id_sede):

        doctores = (
            get_supabase_admin()
            .table("doctor")
            .select(
                "especialidad!inner(*),"
                "usuario!inner(activo)"
            )
            .eq("id_sede", id_sede)
            .eq("especialidad.activa", True)
            .eq("usuario.activo", True)
            .execute()
        ).data

        especialidades = {}

        for doctor in doctores:
            especialidad = doctor["especialidad"]

            especialidades[
                especialidad["id_especialidad"]
            ] = especialidad

        return sorted(
            especialidades.values(),
            key=lambda e: e["nombre"]
        )

    @staticmethod
    def listar_doctores(id_sede, id_especialidad):

        return (
            get_supabase_admin()
            .table("doctor")
            .select(
                "id_doctor,id_sede,id_especialidad,"
                "usuario!inner(nombres,apellidos,activo),"
                "especialidad!inner(nombre,duracion_minutos,activa)"
            )
            .eq("id_sede", id_sede)
            .eq("id_especialidad", id_especialidad)
            .eq("usuario.activo", True)
            .eq("especialidad.activa", True)
            .execute()
        ).data

    @staticmethod
    def obtener_horarios(id_doctor, fecha, dia_semana):

        return (
            get_supabase_admin()
            .table("horario_medico")
            .select("*")
            .eq("id_doctor", id_doctor)
            .eq("dia_semana", dia_semana)
            .eq("activo", True)
            .lte("vigencia_desde", fecha)
            .gte("vigencia_hasta", fecha)
            .execute()
        ).data

    @staticmethod
    def obtener_citas_ocupadas(
        id_doctor,
        inicio,
        fin
    ):

        return (
            get_supabase_admin()
            .table("cita")
            .select("fecha_inicio,fecha_fin")
            .eq("id_doctor", id_doctor)
            .eq("estado", "AGENDADA")
            .lt("fecha_inicio", fin)
            .gt("fecha_fin", inicio)
            .execute()
        ).data

    @staticmethod
    def obtener_datos_disponibilidad(id_sede, id_especialidad, dia, inicio, fin):
        return get_supabase_admin().rpc(
            "midoc_disponibilidad",
            {
                "p_sede": id_sede, "p_especialidad": id_especialidad,
                "p_dia": dia, "p_inicio": inicio, "p_fin": fin,
            },
        ).execute().data


    @staticmethod
    def obtener_tarifa_web(nombre):
        return get_supabase_admin().rpc(
            "midoc_tarifa_web", {"p_nombre": nombre}
        ).execute().data