from jwt import InvalidTokenError
from supabase_auth.errors import AuthApiError

from flask import Blueprint, jsonify, request

from app.config.supabase import get_supabase
from app.services.security_service import SecurityService


sesion_bp = Blueprint(
    "sesion",
    __name__,
    url_prefix="/api/auth"
)


@sesion_bp.post("/refresh")
def renovar_sesion():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "error": "Datos invalidos"
        }), 400

    refresh_token = data.get("refreshToken")

    if (
        not isinstance(refresh_token, str)
        or not refresh_token.strip()
        or len(refresh_token) > 8192
    ):
        return jsonify({
            "error": "Token de renovacion invalido"
        }), 400

    try:

        supabase = get_supabase()

        respuesta = supabase.auth.refresh_session(
            refresh_token
        )

        sesion = respuesta.session

        if not sesion:
            return jsonify({
                "error": "Sesion expirada"
            }), 401

        usuario = SecurityService.obtener_usuario(
            sesion.access_token, respuesta.user
        )

        if not usuario:
            return jsonify({
                "error": "Cuenta no autorizada"
            }), 401

        resultado = jsonify({
            "accessToken": sesion.access_token,
            "refreshToken": sesion.refresh_token,
            "usuario": {
                "idUsuario": usuario["id_usuario"],
                "dni": usuario["dni"],
                "nombres": usuario["nombres"],
                "apellidos": usuario["apellidos"],
                "rol": usuario["rol"],
                "perfiles": usuario["perfiles"]
            }
        })

        resultado.headers["Cache-Control"] = "no-store"

        return resultado, 200

    except (AuthApiError, InvalidTokenError) as error:
        if isinstance(error, AuthApiError) and error.status not in (400, 401, 403, 404):
            return jsonify({"error": "Autenticación no disponible"}), 503
        return jsonify({"error": "Sesion expirada"}), 401

    except Exception:

        return jsonify({
            "error": "No se pudo renovar la sesion"
        }), 503