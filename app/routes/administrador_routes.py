from flask import (
    Blueprint,
    jsonify,
    request
)

from app.services.security_service import (
    requiere_autenticacion
)

from app.services.administrador_service import (
    AdministradorService
)


administrador_bp = Blueprint(
    "administrador",
    __name__,
    url_prefix="/api/admin"
)


@administrador_bp.get("/health")
def health():
    return jsonify({
        "modulo": "administrador",
        "status": "ok"
    }), 200


@administrador_bp.get("/dashboard")
@requiere_autenticacion("ADMINISTRADOR")
def dashboard():
    return jsonify(
        AdministradorService.dashboard()
    )


@administrador_bp.get("/usuarios")
@requiere_autenticacion("ADMINISTRADOR")
def usuarios():
    return jsonify(
        AdministradorService.listar_usuarios()
    )


@administrador_bp.get("/doctores")
@requiere_autenticacion("ADMINISTRADOR")
def doctores():
    return jsonify(
        AdministradorService.listar_doctores()
    )


@administrador_bp.get("/horarios")
@requiere_autenticacion("ADMINISTRADOR")
def horarios():
    return jsonify(
        AdministradorService.listar_horarios()
    )


@administrador_bp.get("/especialidades")
@requiere_autenticacion("ADMINISTRADOR")
def especialidades():
    return jsonify(
        AdministradorService.listar_especialidades()
    )


@administrador_bp.get("/sedes")
@requiere_autenticacion("ADMINISTRADOR")
def sedes():
    return jsonify(
        AdministradorService.listar_sedes()
    )


@administrador_bp.get("/citas")
@requiere_autenticacion("ADMINISTRADOR")
def citas():

    try:
        resultado = AdministradorService.listar_citas(
            request.args.get("fecha"),
            request.args.get("idSede", type=int)
        )

        return jsonify(resultado)

    except ValueError as error:
        return jsonify({
            "error": str(error)
        }), 400