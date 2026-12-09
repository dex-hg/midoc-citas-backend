from functools import wraps

from flask import request, jsonify, g

from jwt import InvalidTokenError, PyJWKClientError, PyJWKClientConnectionError
from supabase_auth.errors import AuthApiError

from app.config.jwt_supabase import verificar_identidad
from app.repositories.usuario_repository import UsuarioRepository

from app.config.permisos import obtener_perfiles
from app.config.rendimiento import medir


class SecurityService:

    @staticmethod
    def obtener_usuario(token, usuario_verificado=None):

        with medir("auth.token"):
            auth_id, session_id = verificar_identidad(token, usuario_verificado)

        with medir("auth.usuario_rol"):
            usuario = UsuarioRepository.obtener_contexto_sesion(
                auth_id, session_id
            )

        if not usuario:
            return None

        perfiles = obtener_perfiles(usuario["rol"])
        if not perfiles:
            return None

        if usuario.get("id_cliente") is None and usuario["rol"] != "CLIENTE":
            perfiles = [perfil for perfil in perfiles if perfil != "CLIENTE"]

        usuario["rol_principal"] = usuario["rol"]
        usuario["perfiles"] = perfiles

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

            except (InvalidTokenError, PyJWKClientError, AuthApiError) as error:
                if isinstance(error, PyJWKClientConnectionError) or (
                    isinstance(error, AuthApiError)
                    and error.status not in (400, 401, 403, 404)
                ):
                    return jsonify({"error": "Autenticación no disponible"}), 503
                return jsonify({"error": "Sesion invalida"}), 401
            except Exception:
                return jsonify({"error": "No se pudo validar la sesion"}), 503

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

                solicitado = request.headers.get("X-MiDoc-Perfil")
                if solicitado:
                    perfil_operativo = solicitado
                elif roles and rol_principal not in roles and len(roles) == 1:
                    perfil_operativo = roles[0]

                if perfil_operativo not in perfiles or (
                    roles and perfil_operativo not in roles
                ):
                    return jsonify({"error": "No tienes permisos"}), 403

                if perfil_operativo == "CLIENTE" and not usuario.get("id_cliente"):
                    return jsonify({"error": "Perfil cliente no disponible"}), 403

            usuario["perfil_operativo"] = perfil_operativo

            g.usuario = usuario

            # ======================================
            # EJECUCIÓN DEL ENDPOINT
            # ======================================

            with medir("endpoint.ejecucion"):

                return funcion(*args, **kwargs)

        return wrapper

    return decorador