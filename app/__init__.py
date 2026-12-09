import os

from flask import Flask, jsonify, request
from flask_cors import CORS

from app.config.rendimiento import configurar_rendimiento

from app.routes.auth_routes import auth_bp
from app.routes.cliente_routes import cliente_bp
from app.routes.doctor_routes import doctor_bp
from app.routes.recepcion_routes import recepcion_bp
from app.routes.promotor_routes import promotor_bp
from app.routes.pago_routes import pago_bp
from app.routes.administrador_routes import administrador_bp
from app.routes.cuenta_routes import cuenta_bp
from app.routes.historial_routes import historial_bp
from app.routes.sesion_routes import sesion_bp
from app.routes.logout_routes import logout_bp


def create_app():

    app = Flask(__name__)

    # ==========================================
    # INSTRUMENTACIÓN DE RENDIMIENTO
    # ==========================================

    configurar_rendimiento(app)

    # ==========================================
    # CONFIGURACIÓN CORS
    # ==========================================

    frontend_url = os.getenv(
        "FRONTEND_URL",
        "http://localhost:5173"
    )

    CORS(
        app,
        resources={
            r"/api/*": {
                "origins": frontend_url,
                "expose_headers": [
                    "Server-Timing"
                ]
            }
        }
    )

    @app.after_request
    def evitar_cache_http_autenticada(respuesta):
        if request.headers.get("Authorization"):
            respuesta.headers["Cache-Control"] = "private, no-store"
        return respuesta

    # ==========================================
    # REGISTRO DE BLUEPRINTS
    # ==========================================

    app.register_blueprint(auth_bp)
    app.register_blueprint(cliente_bp)
    app.register_blueprint(doctor_bp)
    app.register_blueprint(recepcion_bp)
    app.register_blueprint(promotor_bp)
    app.register_blueprint(pago_bp)
    app.register_blueprint(administrador_bp)
    app.register_blueprint(cuenta_bp)
    app.register_blueprint(historial_bp)
    app.register_blueprint(sesion_bp)
    app.register_blueprint(logout_bp)

    # ==========================================
    # HEALTH CHECK
    # ==========================================

    @app.get("/api/health")
    def health():
        return jsonify({
            "status": "ok",
            "message": "MiDoc Backend funcionando correctamente"
        }), 200

    return app