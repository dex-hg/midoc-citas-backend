from flask import Blueprint, jsonify, request

from app.config.supabase import (
    SUPABASE_URL,
    SUPABASE_KEY,
    cliente_http_supabase
)


logout_bp = Blueprint(
    "logout",
    __name__,
    url_prefix="/api/auth"
)


@logout_bp.post("/logout")
def cerrar_sesion():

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

        with cliente_http_supabase() as cliente:
            respuesta = cliente.post(
                f"{SUPABASE_URL.rstrip('/')}/auth/v1/logout",
                params={
                    "scope": "local"
                },
                headers={
                    "apikey": SUPABASE_KEY,
                    "Authorization": f"Bearer {partes[1]}"
                },
                timeout=10.0
            )

        if respuesta.status_code in (200, 204):

            resultado = jsonify({
                "exito": True,
                "mensaje": "Sesion cerrada correctamente"
            })

            resultado.headers["Cache-Control"] = "no-store"

            return resultado, 200

        if respuesta.status_code in (401, 403):

            return jsonify({
                "error": "Sesion invalida o expirada"
            }), 401

        return jsonify({
            "error": "No se pudo revocar la sesion"
        }), 502

    except Exception:

        return jsonify({
            "error": "No se pudo conectar con autenticacion"
        }), 503