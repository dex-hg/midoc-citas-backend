from app.config.supabase import get_supabase_admin


class AdministradorRepository:

    CAMPOS_USUARIO = (
        "id_usuario,id_rol,dni,nombres,apellidos,"
        "correo,telefono,activo,fecha_registro,"
        "auth_user_id,rol(nombre)"
    )

    # ==========================================
    # DASHBOARD ADMINISTRATIVO
    # ==========================================

    @staticmethod
    def obtener_dashboard():
        resultado = (
            get_supabase_admin()
            .rpc("obtener_dashboard_administrador", {})
            .execute()
        ).data

        if not isinstance(resultado, dict):
            raise RuntimeError(
                "Respuesta inválida del dashboard."
            )

        return resultado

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

    # ==========================================
    # GESTIÓN DE USUARIOS
    # ==========================================

    @staticmethod
    def listar_usuarios():
        return (
            get_supabase_admin()
            .table("usuario")
            .select(AdministradorRepository.CAMPOS_USUARIO)
            .order("id_usuario")
            .execute()
        ).data

    @staticmethod
    def obtener_usuario(id_usuario):
        datos = (
            get_supabase_admin()
            .table("usuario")
            .select(AdministradorRepository.CAMPOS_USUARIO)
            .eq("id_usuario", id_usuario)
            .limit(1)
            .execute()
        ).data

        return datos[0] if datos else None

    @staticmethod
    def obtener_rol(nombre):
        datos = (
            get_supabase_admin()
            .table("rol")
            .select("id_rol")
            .eq("nombre", nombre)
            .limit(1)
            .execute()
        ).data

        return datos[0]["id_rol"] if datos else None

    # ==========================================
    # GESTIÓN DEL PERSONAL
    # ==========================================

    @staticmethod
    def crear_personal(datos):
        return (
            get_supabase_admin()
            .rpc("crear_personal_administrativo", datos)
            .execute()
        ).data

    @staticmethod
    def actualizar_usuario(id_usuario, datos):
        return (
            get_supabase_admin()
            .table("usuario")
            .update(datos)
            .eq("id_usuario", id_usuario)
            .execute()
        ).data

    # ==========================================
    # GESTIÓN DE DOCTORES
    # ==========================================

    @staticmethod
    def listar_doctores():
        return (
            get_supabase_admin()
            .table("doctor")
            .select(
                "id_doctor,id_usuario,id_especialidad,id_sede,"
                "usuario(nombres,apellidos,activo),"
                "especialidad(nombre),sede(nombre)"
            )
            .order("id_doctor")
            .execute()
        ).data

    # ==========================================
    # GESTIÓN DE HORARIOS MÉDICOS
    # ==========================================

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
    def guardar_horario(datos):
        return (
            get_supabase_admin()
            .rpc("guardar_horario_administrativo", datos)
            .execute()
        ).data

    # ==========================================
    # INFRAESTRUCTURA MÉDICA
    # ==========================================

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