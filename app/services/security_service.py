from functools import wraps
from flask import request, jsonify, g

from app.config.supabase import (
    get_supabase,
    get_supabase_admin
)


class SecurityService:

    @staticmethod
    def obtener_usuario(token):
        respuesta = get_supabase().auth.get_user(token)
        auth_user = respuesta.user

        if not auth_user or not auth_user.email_confirmed_at:
            return None

        admin = get_supabase_admin()

        respuesta_usuario = (
            admin.table("usuario")
            .select(
                "id_usuario,dni,nombres,apellidos,"
                "correo,telefono,id_rol,activo,auth_user_id"
)
            .eq("auth_user_id", str(auth_user.id))
            .eq("activo", True)
            .limit(1)
            .execute()
        )

        if not respuesta_usuario.data:
            return None

        usuario = respuesta_usuario.data[0]

        respuesta_rol = (
            admin.table("rol")
            .select("nombre")
            .eq("id_rol", usuario["id_rol"])
            .single()
            .execute()
        )

        usuario["rol"] = respuesta_rol.data["nombre"]

        return usuario


def requiere_autenticacion(*roles):

    def decorador(funcion):

        @wraps(funcion)
        def wrapper(*args, **kwargs):

            authorization = request.headers.get(
                "Authorization", ""
            )

            partes = authorization.split()

            if (
                len(partes) != 2
                or partes[0].lower() != "bearer"
            ):
                return jsonify({
                    "error": "Autenticacion requerida"
                }), 401

            try:
                usuario = SecurityService.obtener_usuario(
                    partes[1]
                )

            except Exception:
                return jsonify({
                    "error": "No se pudo validar la sesion"
                }), 401

            if not usuario:
                return jsonify({
                    "error": "Sesion invalida o cuenta inactiva"
                }), 401

            if roles and usuario["rol"] not in roles:
                return jsonify({
                    "error": "No tienes permisos"
                }), 403

            g.usuario = usuario

            return funcion(*args, **kwargs)

        return wrapper

    return decorador