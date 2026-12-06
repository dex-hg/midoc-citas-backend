from flask import (
    Blueprint,
    jsonify,
    request,
    g,
    current_app
)

from app.services.security_service import (
    requiere_autenticacion
)

from app.services.doctor_service import (
    ServicioDoctor,
    ErrorValidacionDoctor,
    CitaDoctorNoEncontrada,
    CambioEstadoDoctorNoPermitido,
    RepositorioDoctorNoDisponible
)

from app.repositories.agenda_doctor_repository import (
    AgendaDoctorRepository
)

from app.services.resultado_doctor_service import (
    ResultadoDoctorService
)


doctor_bp = Blueprint(
    "doctor",
    __name__,
    url_prefix="/api/doctores"
)


def obtener_doctor():

    id_doctor = (
        AgendaDoctorRepository.obtener_id_doctor(
            g.usuario["id_usuario"]
        )
    )

    if not id_doctor:
        raise PermissionError(
            "No existe un doctor asociado a la cuenta"
        )

    return id_doctor


def obtener_servicio():

    servicio = current_app.extensions.get(
        "servicio_doctor"
    )

    if servicio is not None:
        return servicio

    return ServicioDoctor(
        AgendaDoctorRepository()
    )


def obtener_filtros():

    if set(request.args) - {
        "fecha", "estado"
    }:
        raise ErrorValidacionDoctor(
            "Filtros invalidos"
        )

    if any(
        len(request.args.getlist(nombre)) != 1
        for nombre in request.args
    ):
        raise ErrorValidacionDoctor(
            "Filtros duplicados"
        )

    return {
        "fecha": request.args.get("fecha"),
        "estado": request.args.get("estado")
    }


def obtener_estado():

    datos = request.get_json(silent=True)

    if (
        not isinstance(datos, dict)
        or set(datos) != {"estado"}
    ):
        raise ErrorValidacionDoctor(
            "Debes proporcionar el estado"
        )

    return datos["estado"]


@doctor_bp.get("/health")
def consultar_salud():
    return jsonify({
        "modulo": "doctores",
        "status": "ok"
    }), 200


@doctor_bp.get("/agenda")
@requiere_autenticacion("DOCTOR")
def consultar_agenda():

    resultado = obtener_servicio().consultar_agenda(
        obtener_doctor(),
        **obtener_filtros()
    )

    return jsonify(resultado), 200


@doctor_bp.get("/citas")
@requiere_autenticacion("DOCTOR")
def consultar_citas():

    resultado = obtener_servicio().consultar_citas(
        obtener_doctor(),
        **obtener_filtros()
    )

    return jsonify(resultado), 200


@doctor_bp.post("/citas/<int:id_cita>/preparar-estado")
@requiere_autenticacion("DOCTOR")
def preparar_estado_cita(id_cita):

    resultado = (
        obtener_servicio().preparar_estado_cita(
            obtener_doctor(),
            id_cita,
            obtener_estado()
        )
    )

    return jsonify(resultado), 200


@doctor_bp.post("/citas/<int:id_cita>/resultado")
@requiere_autenticacion("DOCTOR")
def registrar_resultado(id_cita):

    resultado = ResultadoDoctorService.registrar(
        obtener_doctor(),
        id_cita,
        obtener_estado()
    )

    return jsonify(resultado), 200


@doctor_bp.errorhandler(ErrorValidacionDoctor)
def error_validacion(error):
    return jsonify({
        "error": str(error)
    }), 400


@doctor_bp.errorhandler(CitaDoctorNoEncontrada)
def error_cita(error):
    return jsonify({
        "error": str(error)
    }), 404


@doctor_bp.errorhandler(CambioEstadoDoctorNoPermitido)
def error_estado(error):
    return jsonify({
        "error": str(error)
    }), 409


@doctor_bp.errorhandler(RepositorioDoctorNoDisponible)
def error_repositorio(error):
    return jsonify({
        "error": str(error)
    }), 503


@doctor_bp.errorhandler(PermissionError)
def error_permiso(error):
    return jsonify({
        "error": str(error)
    }), 403