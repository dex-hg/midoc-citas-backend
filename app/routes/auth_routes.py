from flask import Blueprint, current_app, jsonify, request

from app.services.auth_service import AuthService
from app.services.email_service import enviar_confirmacion_registro
from app.services.registro_service import RegistroService


auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


def _datos_json():
    datos = request.get_json(silent=True)
    return datos if isinstance(datos, dict) else {}


@auth_bp.after_request
def evitar_cache(respuesta):
    respuesta.headers["Cache-Control"] = "no-store"
    return respuesta


@auth_bp.get("/health")
def salud():
    return jsonify({"modulo": "auth", "status": "ok"})


@auth_bp.post("/login")
def login():
    datos = _datos_json()
    resultado, codigo = AuthService.iniciar_sesion(datos.get("dni"), datos.get("password"))
    return jsonify(resultado), codigo


@auth_bp.post("/registro/validar-dni")
def validar_dni():
    resultado = AuthService.validar_dni(_datos_json().get("dni"))
    if not resultado["valido"]:
        return jsonify({"error": resultado["mensaje"]}), 400
    return jsonify({"mensaje": "DNI con formato válido"})


@auth_bp.get("/registro/configuracion")
def configuracion_registro():
    return jsonify({"requiereConfirmacion": "registro_directo_demo" not in current_app.extensions})


@auth_bp.post("/registro/enviar-codigo")
def enviar_codigo():
    datos = _datos_json()
    registrar_demo = current_app.extensions.get("registro_directo_demo")
    if registrar_demo is not None:
        resultado, codigo = registrar_demo(
            datos.get("datosCliente"), datos.get("contrasena"), datos.get("confirmacionContrasena")
        )
        return jsonify(resultado), codigo

    enviar_confirmacion = current_app.extensions.get("enviar_confirmacion_registro", enviar_confirmacion_registro)
    resultado, codigo = RegistroService.iniciar(
        datos.get("datosCliente"), datos.get("contrasena"), enviar_confirmacion
    )
    return jsonify(resultado), codigo


@auth_bp.post("/registro/verificar-codigo")
def verificar_codigo():
    return jsonify({
        "verificado": False,
        "mensaje": "La verificación se realiza mediante el enlace enviado por correo.",
    }), 501


@auth_bp.post("/registro/crear-cuenta")
def crear_cuenta():
    datos = _datos_json()
    resultado, codigo = RegistroService.crear_cuenta(
        datos.get("accessToken"),
        datos.get("datosCliente"),
        token_confirmacion=datos.get("tokenConfirmacion"),
        contrasena=datos.get("contrasena"),
    )
    return jsonify(resultado), codigo
