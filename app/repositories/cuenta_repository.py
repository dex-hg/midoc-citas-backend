from app.config.supabase import (
    get_supabase,
    get_supabase_admin
)


class CuentaRepository:

    @staticmethod
    def buscar_usuario(id_usuario):

        respuesta = (
            get_supabase_admin()
            .table("usuario")
            .select(
                "id_usuario,dni,correo,activo,"
                "auth_user_id,rol(nombre)"
            )
            .eq("id_usuario", id_usuario)
            .limit(1)
            .execute()
        )

        return respuesta.data[0] if respuesta.data else None

    @staticmethod
    def invitar_usuario(correo, redirect_url):

        respuesta = (
            get_supabase_admin()
            .auth.admin.invite_user_by_email(
                correo,
                {
                    "redirect_to": redirect_url
                }
            )
        )

        return str(respuesta.user.id)

    @staticmethod
    def vincular_usuario(
        id_usuario,
        correo,
        auth_user_id
    ):

        respuesta = (
            get_supabase_admin()
            .table("usuario")
            .update({
                "correo": correo,
                "auth_user_id": auth_user_id
            })
            .eq("id_usuario", id_usuario)
            .eq("activo", True)
            .is_("auth_user_id", "null")
            .execute()
        )

        if not respuesta.data:
            raise ValueError(
                "No se pudo vincular la cuenta"
            )

        return respuesta.data[0]["id_usuario"]

    @staticmethod
    def enviar_recuperacion(correo, redirect_url):

        return (
            get_supabase()
            .auth.reset_password_for_email(
                correo,
                {
                    "redirect_to": redirect_url
                }
            )
        )