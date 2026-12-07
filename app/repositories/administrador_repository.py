from app.config.supabase import get_supabase_admin
from app.config.rendimiento import medir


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

        with medir("admin.dashboard"):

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

        with medir("admin.contar"):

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

        with medir("admin.listar_usuarios"):

            return (
                get_supabase_admin()
                .table("usuario")
                .select(
                    AdministradorRepository.CAMPOS_USUARIO
                )
                .order("id_usuario")
                .execute()
            ).data

    @staticmethod
    def obtener_usuario(id_usuario):

        with medir("admin.obtener_usuario"):

            datos = (
                get_supabase_admin()
                .table("usuario")
                .select(
                    AdministradorRepository.CAMPOS_USUARIO
                )
                .eq("id_usuario", id_usuario)
                .limit(1)
                .execute()
            ).data

        return datos[0] if datos else None

    @staticmethod
    def obtener_rol(nombre):

        with medir("admin.obtener_rol"):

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

        with medir("admin.crear_personal"):

            return (
                get_supabase_admin()
                .rpc("crear_personal_administrativo", datos)
                .execute()
            ).data

    @staticmethod
    def actualizar_usuario(id_usuario, datos):

        with medir("admin.actualizar_usuario"):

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

        with medir("admin.listar_doctores"):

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

        with medir("admin.listar_horarios"):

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

        with medir("admin.guardar_horario"):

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

        with medir("admin.listar_especialidades"):

            return (
                get_supabase_admin()
                .table("especialidad")
                .select("*")
                .order("nombre")
                .execute()
            ).data

    @staticmethod
    def listar_sedes():

        with medir("admin.listar_sedes"):

            return (
                get_supabase_admin()
                .table("sede")
                .select("*")
                .order("nombre")
                .execute()
            ).data