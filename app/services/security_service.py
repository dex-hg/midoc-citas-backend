from functools import wraps

from flask import request, jsonify, g

from app.config.supabase import (
    get_supabase,
    get_supabase_admin
)

from app.config.permisos import obtener_perfiles
from app.config.rendimiento import medir


class SecurityService:

    @staticmethod
    def obtener_usuario(token):

        # ==========================================
        # VALIDACIÓN DEL TOKEN
        # ==========================================

        with medir("auth.token"):

            respuesta = get_supabase().auth.get_user(
                token
            )

        auth_user = respuesta.user

        if not auth_user or not auth_user.email_confirmed_at:
            return None

        admin = get_supabase_admin()

        # ==========================================
        # CONSULTA DEL USUARIO
        # ==========================================

        with medir("auth.usuario"):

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

        # ==========================================
        # CONSULTA DEL ROL
        # ==========================================

        with medir("auth.rol"):

            respuesta_rol = (
                admin.table("rol")
                .select("nombre")
                .eq("id_rol", usuario["id_rol"])
                .single()
                .execute()
            )

        rol = respuesta_rol.data["nombre"]

        usuario["rol"] = rol
        usuario["rol_principal"] = rol
        usuario["perfiles"] = obtener_perfiles(rol)

        return usuario


# ==========================================
# DECORADOR DE AUTENTICACIÓN Y AUTORIZACIÓN
# ==========================================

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

            # ======================================
            # VALIDACIÓN DE IDENTIDAD
            # ======================================

            try:

                with medir("auth.identidad_total"):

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

            # ======================================
            # VALIDACIÓN DE PERMISOS
            # ======================================

            with medir("auth.permisos"):

                rol_principal = usuario["rol_principal"]
                perfiles = usuario["perfiles"]

                perfil_operativo = rol_principal

                if roles:

                    if rol_principal in roles:

                        perfil_operativo = rol_principal

                    elif (
                        len(roles) == 1
                        and roles[0] in perfiles
                    ):

                        perfil_operativo = roles[0]

                    else:

                        return jsonify({
                            "error": "No tienes permisos"
                        }), 403

            # ======================================
            # VALIDACIÓN DEL PERFIL CLIENTE
            # ======================================

            if perfil_operativo == "CLIENTE":

                try:

                    with medir("auth.perfil_cliente"):

                        cliente = (
                            get_supabase_admin()
                            .table("cliente")
                            .select("id_cliente")
                            .eq(
                                "id_usuario",
                                usuario["id_usuario"]
                            )
                            .limit(1)
                            .execute()
                        )

                    if not cliente.data:

                        return jsonify({
                            "error": "Perfil cliente no disponible"
                        }), 403

                    usuario["id_cliente"] = (
                        cliente.data[0]["id_cliente"]
                    )

                except Exception:

                    return jsonify({
                        "error": "No se pudo validar el perfil"
                    }), 503

            usuario["perfil_operativo"] = perfil_operativo

            g.usuario = usuario

            # ======================================
            # EJECUCIÓN DEL ENDPOINT
            # ======================================

            with medir("endpoint.ejecucion"):

                return funcion(*args, **kwargs)

        return wrapper

    return decorador