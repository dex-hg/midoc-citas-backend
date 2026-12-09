from collections.abc import Mapping

from flask import (
    Blueprint,
    abort,
    current_app,
    g,
    jsonify,
    request
)

from jwt import InvalidTokenError, PyJWKClientError, PyJWKClientConnectionError
from supabase_auth.errors import AuthApiError
from werkzeug.exceptions import HTTPException

from app.services.security_service import SecurityService

from app.services.doctor_service import (
    CambioEstadoDoctorNoPermitido,
    CitaDoctorNoEncontrada,
    ErrorValidacionDoctor,
    RepositorioDoctorNoDisponible,
    ServicioDoctor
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


@doctor_bp.get("/health")
def consultar_salud():

    return jsonify({
        "modulo": "doctores",
        "status": "ok"
    }), 200


def _obtener_doctor_autenticado():

    # Contexto inyectado exclusivamente por las pruebas.
    if current_app.testing:

        usuario = getattr(
            g,
            "usuario_autenticado",
            None
        )

        if isinstance(usuario, Mapping):

            if (
                usuario.get("rol") != "DOCTOR"
                or usuario.get("activo") is not True
            ):
                abort(
                    403,
                    description="Cuenta no autorizada"
                )

            try:

                return ServicioDoctor.validar_identificador(
                    usuario.get("id_doctor"),
                    "identificador del doctor"
                )

            except ErrorValidacionDoctor:

                abort(
                    403,
                    description="Doctor no valido"
                )

    # Autenticacion real mediante Supabase.
    cabecera = request.headers.get(
        "Authorization", ""
    )

    partes = cabecera.split()

    if (
        len(partes) != 2
        or partes[0].lower() != "bearer"
    ):
        abort(
            401,
            description="Se requiere autenticacion"
        )

    try:

        usuario = SecurityService.obtener_usuario(
            partes[1]
        )

    except PyJWKClientConnectionError as error:
        raise RepositorioDoctorNoDisponible("Autenticación no disponible") from error
    except AuthApiError as error:
        if error.status not in (400, 401, 403, 404):
            raise RepositorioDoctorNoDisponible("Autenticación no disponible") from error
        abort(401, description="Sesion invalida")
    except (InvalidTokenError, PyJWKClientError):
        abort(401, description="Sesion invalida")
    except Exception as error:
        raise RepositorioDoctorNoDisponible("No se pudo validar la sesión") from error

    if not isinstance(usuario, Mapping):

        abort(
            401,
            description="Sesion invalida"
        )

    if (
        usuario.get("rol") != "DOCTOR"
        or request.headers.get("X-MiDoc-Perfil", "DOCTOR") != "DOCTOR"
        or usuario.get("activo") is not True
    ):

        abort(
            403,
            description="Cuenta no autorizada"
        )

    id_doctor = usuario.get("id_doctor")

    if not id_doctor:

        abort(
            403,
            description="No existe un doctor asociado"
        )

    return str(id_doctor)


def _obtener_filtros():

    if set(request.args) - {
        "fecha", "estado"
    }:

        raise ErrorValidacionDoctor(
            "Solo se permiten los filtros fecha y estado"
        )

    if any(
        len(request.args.getlist(nombre)) != 1
        for nombre in request.args
    ):

        raise ErrorValidacionDoctor(
            "Cada filtro debe enviarse una sola vez"
        )

    return {
        "fecha": request.args.get("fecha"),
        "estado": request.args.get("estado")
    }


def _obtener_servicio():

    servicio = current_app.extensions.get(
        "servicio_doctor"
    )

    if servicio is None:

        if current_app.testing:

            return ServicioDoctor()

        return ServicioDoctor(
            AgendaDoctorRepository()
        )

    if not isinstance(servicio, ServicioDoctor):

        raise RuntimeError(
            "Servicio de doctor mal configurado"
        )

    return servicio


def _obtener_estado():

    if request.args:

        raise ErrorValidacionDoctor(
            "Esta operacion no acepta parametros en la URL"
        )

    if not request.is_json:

        abort(
            415,
            description=(
                "Envia un cuerpo JSON con "
                "Content-Type application/json"
            )
        )

    datos = request.get_json(silent=True)

    if (
        not isinstance(datos, dict)
        or set(datos) != {"estado"}
    ):

        raise ErrorValidacionDoctor(
            "El cuerpo JSON debe contener unicamente estado"
        )

    return datos["estado"]


@doctor_bp.get("/agenda")
def consultar_agenda():

    id_doctor = _obtener_doctor_autenticado()

    filtros = _obtener_filtros()

    resultado = (
        _obtener_servicio().consultar_agenda(
            id_doctor,
            **filtros
        )
    )

    return jsonify(resultado), 200


@doctor_bp.get("/citas")
def consultar_citas():

    id_doctor = _obtener_doctor_autenticado()

    filtros = _obtener_filtros()

    resultado = (
        _obtener_servicio().consultar_citas(
            id_doctor,
            **filtros
        )
    )

    return jsonify(resultado), 200


@doctor_bp.post("/citas/<id_cita>/preparar-estado")
def preparar_estado_cita(id_cita):

    id_doctor = _obtener_doctor_autenticado()

    estado = _obtener_estado()

    resultado = (
        _obtener_servicio().preparar_estado_cita(
            id_doctor,
            id_cita,
            estado
        )
    )

    return jsonify(resultado), 200


@doctor_bp.post("/citas/<int:id_cita>/resultado")
def registrar_resultado(id_cita):

    id_doctor = _obtener_doctor_autenticado()

    estado = _obtener_estado()

    resultado = ResultadoDoctorService.registrar(
        id_doctor,
        id_cita,
        estado
    )

    return jsonify(resultado), 200


@doctor_bp.errorhandler(ErrorValidacionDoctor)
@doctor_bp.errorhandler(CitaDoctorNoEncontrada)
@doctor_bp.errorhandler(CambioEstadoDoctorNoPermitido)
@doctor_bp.errorhandler(RepositorioDoctorNoDisponible)
def manejar_error_doctor(error):

    errores = {
        ErrorValidacionDoctor: (
            400,
            "SOLICITUD_INVALIDA"
        ),
        CitaDoctorNoEncontrada: (
            404,
            "CITA_NO_ENCONTRADA"
        ),
        CambioEstadoDoctorNoPermitido: (
            409,
            "CAMBIO_ESTADO_NO_PERMITIDO"
        ),
        RepositorioDoctorNoDisponible: (
            503,
            "ALMACENAMIENTO_NO_DISPONIBLE"
        )
    }

    estado_http, codigo = next(
        detalles
        for tipo_error, detalles in errores.items()
        if isinstance(error, tipo_error)
    )

    return jsonify({
        "error": str(error),
        "codigo": codigo
    }), estado_http


@doctor_bp.errorhandler(HTTPException)
def manejar_error_http(error):

    return jsonify({
        "error": error.description,
        "codigo": f"HTTP_{error.code}"
    }), error.code


@doctor_bp.errorhandler(Exception)
def manejar_error_inesperado(error):

    current_app.logger.exception(
        "Error inesperado en el modulo de doctor"
    )

    return jsonify({
        "error": (
            "No se pudo completar la operacion del doctor."
        ),
        "codigo": "ERROR_INTERNO"
    }), 500