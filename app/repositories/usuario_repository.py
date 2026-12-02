from app.config.supabase import get_supabase_admin


class UsuarioRepository:

    @staticmethod
    def buscar_por_dni(dni):
        respuesta = (
            get_supabase_admin().table("usuario")
            .select("id_usuario,dni,correo,auth_user_id,nombres,apellidos,activo,rol!usuario_id_rol_fkey(nombre)")
            .eq("dni", dni)
            .limit(1)
            .execute()
        )
        return respuesta.data[0] if respuesta.data else None

    @staticmethod
    def buscar_por_correo(correo):
        respuesta = (
            get_supabase_admin().table("usuario")
            .select("id_usuario,dni")
            .eq("correo", correo)
            .limit(1)
            .execute()
        )
        return respuesta.data[0] if respuesta.data else None

    @staticmethod
    def buscar_por_auth_id(auth_user_id):
        respuesta = (
            get_supabase_admin().table("usuario")
            .select("id_usuario,dni,correo,activo,rol!usuario_id_rol_fkey(nombre),cliente(id_cliente)")
            .eq("auth_user_id", auth_user_id)
            .limit(1)
            .execute()
        )
        return respuesta.data[0] if respuesta.data else None

    @staticmethod
    def registrar_cliente(identidad, perfil):
        return get_supabase_admin().rpc(
            "registrar_cliente_verificado",
            {
                "p_auth_user_id": str(identidad),
                "p_dni": perfil["dni"],
                "p_nombres": perfil["nombres"],
                "p_apellidos": perfil["apellidos"],
                "p_telefono": perfil["telefono"],
                "p_correo": perfil["correo"],
                "p_fecha_nacimiento": perfil["fechaNacimiento"],
            },
        ).execute().data
