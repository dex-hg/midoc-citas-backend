from flask import Blueprint, jsonify, current_app

from app.services.security_service import (
    requiere_autenticacion
)

from app.services.historial_service import (
    HistorialService
)


historial_bp = Blueprint(
    "historial",
    __name__,
    url_prefix="/api/admin/historial"
)


@historial_bp.get("/pagos")
@requiere_autenticacion("ADMINISTRADOR")
def listar_pagos():

    try:

        respuesta = jsonify(
            HistorialService.listar_pagos()
        )

        respuesta.headers["Cache-Control"] = "no-store"

        return respuesta, 200

    except Exception:

        current_app.logger.error(
            "Error consultando historial financiero"
        )

        return jsonify({
            "error": "No se pudo consultar el historial de pagos."
        }), 500