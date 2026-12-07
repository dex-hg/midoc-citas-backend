from functools import wraps
from flask import Blueprint, jsonify, request, g, current_app
from postgrest.exceptions import APIError

from app.services.security_service import requiere_autenticacion
from app.services.administrador_service import AdministradorService


administrador_bp = Blueprint(
    "administrador",
    __name__,
    url_prefix="/api/admin"
)


def manejar_errores(funcion):
    @wraps(funcion)
    def wrapper(*args, **kwargs):
        try:
            return funcion(*args, **kwargs)

        except ValueError as error:
            return jsonify({"error": str(error)}), 400

        except LookupError as error:
            return jsonify({"error": str(error)}), 404

        except APIError as error:
            if error.code == "23505":
                return jsonify({
                    "error": "El DNI o correo ya se encuentra registrado."
                }), 409

            if error.code == "P0001":
                return jsonify({
                    "error": "La operación incumple una regla administrativa."
                }), 409

            current_app.logger.error(
                "Error administrativo de base de datos: %s",
                error.code
            )

            return jsonify({
                "error": "No se pudo completar la operación."
            }), 500

        except Exception:
            current_app.logger.error(
                "Error interno del módulo administrativo."
            )

            return jsonify({
                "error": "No se pudo completar la operación."
            }), 500

    return wrapper


def obtener_body():
    datos = request.get_json(silent=True)

    if not isinstance(datos, dict):
        raise ValueError("Se requiere un objeto JSON válido.")

    return datos


@administrador_bp.get("/health")
def health():
    return jsonify({
        "modulo": "administrador",
        "status": "ok"
    })


@administrador_bp.get("/dashboard")
@requiere_autenticacion("ADMINISTRADOR")
@manejar_errores
def dashboard():
    return jsonify(AdministradorService.dashboard())


@administrador_bp.get("/usuarios")
@requiere_autenticacion("ADMINISTRADOR")
@manejar_errores
def usuarios():
    return jsonify(AdministradorService.listar_usuarios())


@administrador_bp.post("/personal")
@requiere_autenticacion("ADMINISTRADOR")
@manejar_errores
def crear_personal():
    return jsonify(
        AdministradorService.crear_personal(obtener_body())
    ), 201


@administrador_bp.put("/personal/<int:id_usuario>")
@requiere_autenticacion("ADMINISTRADOR")
@manejar_errores
def actualizar_personal(id_usuario):
    return jsonify(
        AdministradorService.actualizar_personal(
            id_usuario,
            obtener_body(),
            g.usuario
        )
    )


@administrador_bp.patch("/personal/<int:id_usuario>/estado")
@requiere_autenticacion("ADMINISTRADOR")
@manejar_errores
def cambiar_estado(id_usuario):
    return jsonify(
        AdministradorService.cambiar_estado(
            id_usuario,
            obtener_body().get("activo"),
            g.usuario
        )
    )


@administrador_bp.get("/doctores")
@requiere_autenticacion("ADMINISTRADOR")
@manejar_errores
def doctores():
    return jsonify(AdministradorService.listar_doctores())


@administrador_bp.get("/horarios")
@requiere_autenticacion("ADMINISTRADOR")
@manejar_errores
def horarios():
    return jsonify(AdministradorService.listar_horarios())


@administrador_bp.post("/horarios")
@requiere_autenticacion("ADMINISTRADOR")
@manejar_errores
def crear_horario():
    return jsonify(
        AdministradorService.guardar_horario(obtener_body())
    ), 201


@administrador_bp.put("/horarios/<int:id_horario>")
@requiere_autenticacion("ADMINISTRADOR")
@manejar_errores
def actualizar_horario(id_horario):
    return jsonify(
        AdministradorService.guardar_horario(
            obtener_body(),
            id_horario
        )
    )


@administrador_bp.get("/especialidades")
@requiere_autenticacion("ADMINISTRADOR")
@manejar_errores
def especialidades():
    return jsonify(AdministradorService.listar_especialidades())


@administrador_bp.get("/sedes")
@requiere_autenticacion("ADMINISTRADOR")
@manejar_errores
def sedes():
    return jsonify(AdministradorService.listar_sedes())


@administrador_bp.get("/citas")
@requiere_autenticacion("ADMINISTRADOR")
@manejar_errores
def citas():
    return jsonify(
        AdministradorService.listar_citas(
            request.args.get("fecha"),
            request.args.get("idSede", type=int)
        )
    )