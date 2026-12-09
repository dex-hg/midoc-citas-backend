from app.config.supabase import get_supabase_admin


class UsuarioRepository:

    CAMPOS = (
        "id_usuario,dni,nombres,apellidos,"
        "telefono,correo,auth_user_id,id_rol,activo"
    )

    @staticmethod
    def buscar_por_dni(dni):
        respuesta = (
            get_supabase_admin()
            .table("usuario")
            .select(UsuarioRepository.CAMPOS)
            .eq("dni", dni)
            .limit(1)
            .execute()
        )

        return respuesta.data[0] if respuesta.data else None

    @staticmethod
    def buscar_por_correo(correo):
        respuesta = (
            get_supabase_admin()
            .table("usuario")
            .select(UsuarioRepository.CAMPOS)
            .eq("correo", correo.strip().lower())
            .limit(1)
            .execute()
        )

        return respuesta.data[0] if respuesta.data else None

    @staticmethod
    def buscar_por_auth_id(auth_user_id):
        respuesta = (
            get_supabase_admin()
            .table("usuario")
            .select(UsuarioRepository.CAMPOS)
            .eq("auth_user_id", str(auth_user_id))
            .limit(1)
            .execute()
        )

        return respuesta.data[0] if respuesta.data else None

    @staticmethod
    def buscar_por_id(id_usuario):
        respuesta = (
            get_supabase_admin()
            .table("usuario")
            .select(UsuarioRepository.CAMPOS)
            .eq("id_usuario", id_usuario)
            .limit(1)
            .execute()
        )

        return respuesta.data[0] if respuesta.data else None

    @staticmethod
    def obtener_rol(id_rol):
        respuesta = (
            get_supabase_admin()
            .table("rol")
            .select("nombre")
            .eq("id_rol", id_rol)
            .single()
            .execute()
        )

        return respuesta.data["nombre"]

    @staticmethod
    def obtener_contexto_sesion(auth_id, session_id):
        return get_supabase_admin().rpc(
            "midoc_contexto_sesion",
            {"p_auth_id": auth_id, "p_session_id": session_id},
        ).execute().data
