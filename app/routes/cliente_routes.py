from uuid import UUID

from postgrest.exceptions import APIError

from app.services.personal_service import PersonalService
from app.repositories.consulta_repository import ConsultaRepository
from datetime import datetime

from flask import Blueprint, jsonify, request, g

from app.services.seguridad_cliente import (
    requiere_titularidad
)
from app.services.security_service import (
    requiere_autenticacion
)
from app.services.cliente_service import (
    ClienteService
)
from app.services.disponibilidad_service import (
    DisponibilidadService
)
from app.repositories.doctor_repository import (
    DoctorRepository
)
from app.repositories.cita_repository import (
    CitaRepository
)


cliente_bp = Blueprint(
    "cliente",
    __name__,
    url_prefix="/api/cliente"
)


@cliente_bp.get("/health")
def health():
    return jsonify({
        "modulo": "cliente",
        "status": "ok"
    })


@cliente_bp.get("/perfil")
@requiere_autenticacion("CLIENTE")
def perfil():
    try:
        cliente = ClienteService.obtener_cliente(
            g.usuario["id_usuario"]
        )

        return jsonify({
            "usuario": {
                "idUsuario": g.usuario["id_usuario"],
                "dni": g.usuario["dni"],
                "nombres": g.usuario["nombres"],
                "apellidos": g.usuario["apellidos"],
                "correo": g.usuario["correo"],
                "telefono": g.usuario.get("telefono")
            },
            "cliente": cliente
        })

    except ValueError as error:
        return jsonify({"error": str(error)}), 404

    except Exception:
        return jsonify({
            "error": "No se pudo obtener el perfil"
        }), 500


@cliente_bp.get("/consultas")
@requiere_autenticacion("CLIENTE")
def consultas():
    try:
        resultado = ConsultaRepository.listar_por_cliente(
            g.usuario["id_cliente"]
        )

        return jsonify(resultado), 200

    except Exception:
        return jsonify({
            "error": "No se pudieron obtener las consultas"
        }), 500


@cliente_bp.get("/citas")
@requiere_autenticacion("CLIENTE")
def citas():
    try:
        resultado = CitaRepository.listar_por_cliente(
            g.usuario["id_cliente"]
        )

        return jsonify(resultado), 200

    except Exception:
        return jsonify({
            "error": "No se pudieron obtener las citas"
        }), 500


@cliente_bp.get("/sedes")
@requiere_autenticacion("CLIENTE")
def sedes():
    try:
        return jsonify(
            DoctorRepository.listar_sedes()
        ), 200

    except Exception:
        return jsonify({
            "error": "No se pudieron obtener las sedes"
        }), 500


@cliente_bp.get("/especialidades")
@requiere_autenticacion("CLIENTE")
def especialidades():

    id_sede = request.args.get(
        "idSede", type=int
    )

    if not id_sede or id_sede <= 0:
        return jsonify({
            "error": "Selecciona una sede"
        }), 400

    try:
        return jsonify(
            DoctorRepository.listar_especialidades(
                id_sede
            )
        ), 200

    except Exception:
        return jsonify({
            "error": "No se pudieron obtener las especialidades"
        }), 500


@cliente_bp.get("/disponibilidad")
@requiere_autenticacion("CLIENTE")
def disponibilidad():

    id_sede = request.args.get(
        "idSede", type=int
    )

    id_especialidad = request.args.get(
        "idEspecialidad", type=int
    )

    fecha = request.args.get("fecha")

    if (
        not id_sede
        or id_sede <= 0
        or not id_especialidad
        or id_especialidad <= 0
        or not fecha
    ):
        return jsonify({
            "error": "Completa los filtros"
        }), 400

    try:
        resultado = (
            DisponibilidadService.obtener_disponibilidad(
                id_sede,
                id_especialidad,
                fecha
            )
        )

        return jsonify(resultado), 200

    except ValueError as error:
        return jsonify({
            "error": str(error)
        }), 400

    except Exception:
        return jsonify({
            "error": "No se pudo obtener la disponibilidad"
        }), 500


@cliente_bp.get("/tarifa-web")
@requiere_autenticacion("CLIENTE")
def tarifa_web():
    id_sede = request.args.get("idSede", type=int)
    id_especialidad = request.args.get("idEspecialidad", type=int)
    if not id_sede or id_sede <= 0 or not id_especialidad or id_especialidad <= 0:
        return jsonify({"error": "Selecciona sede y especialidad"}), 400

    especialidad = next((
        item for item in DoctorRepository.listar_especialidades(id_sede)
        if item["id_especialidad"] == id_especialidad
    ), None)
    if not especialidad:
        return jsonify({"error": "Especialidad no disponible"}), 404
    return jsonify({"precio": DoctorRepository.obtener_tarifa_web(especialidad["nombre"])})


@cliente_bp.post("/citas/web")
@requiere_autenticacion("CLIENTE")
def agendar_web():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "Datos de reserva inválidos"}), 400
    try:
        solicitud = str(UUID(data["solicitud"]))
        precio = data["precio"]
        if type(precio) not in (float, int) or precio not in (30, 38, 65):
            raise ValueError("Precio inválido")
        parametros = {
            "p_actor": g.usuario["id_usuario"],
            "p_solicitud": solicitud,
            "p_sede": PersonalService.validar_id(data["idSede"]),
            "p_especialidad": PersonalService.validar_id(data["idEspecialidad"]),
            "p_doctor": PersonalService.validar_id(data["idDoctor"]),
            "p_inicio": PersonalService.validar_fecha(data["fechaInicio"]),
            "p_precio": precio,
        }
    except (KeyError, ValueError, TypeError, AttributeError):
        return jsonify({"error": "Datos de reserva inválidos"}), 400

    try:
        return jsonify(CitaRepository.reservar_web(parametros)), 201
    except APIError as error:
        if error.code in ("22023", "23P01", "23505", "P0002"):
            return jsonify({
                "error": "La tarifa o el horario cambió. Vuelve a consultar disponibilidad."
            }), 409
        return jsonify({"error": "No se pudo verificar la reserva. Reintenta la misma operación."}), 503
    except Exception:
        return jsonify({"error": "No se pudo verificar la reserva. Reintenta la misma operación."}), 503


@cliente_bp.post("/citas")
@requiere_autenticacion("CLIENTE")
@requiere_titularidad("consulta")
def agendar():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "error": "Datos invalidos"
        }), 400

    try:
        id_consulta = data["idConsulta"]
        id_doctor = data["idDoctor"]

        if (
            type(id_consulta) is not int
            or type(id_doctor) is not int
        ):
            raise ValueError()

        fecha = datetime.fromisoformat(
            data["fechaInicio"].replace(
                "Z", "+00:00"
            )
        )

        if fecha.tzinfo is None:
            raise ValueError()

        if id_consulta <= 0 or id_doctor <= 0:
            raise ValueError()

    except (
        ValueError,
        KeyError,
        TypeError,
        AttributeError
    ):
        return jsonify({
            "error": "Datos de reserva invalidos"
        }), 400

    try:
        resultado = CitaRepository.agendar(
            id_consulta,
            id_doctor,
            g.usuario["id_usuario"],
            fecha.isoformat()
        )

        return jsonify(resultado), 201

    except Exception:
        return jsonify({
            "error": (
                "No se pudo reservar. "
                "Verifica la disponibilidad "
                "y vigencia de tu consulta."
            )
        }), 409


@cliente_bp.post("/citas/<int:id_cita>/reprogramar")
@requiere_autenticacion("CLIENTE")
@requiere_titularidad("cita")
def reprogramar(id_cita):

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "error": "Datos invalidos"
        }), 400

    motivo = data.get("motivo")

    if motivo is not None and not isinstance(motivo, str):
        return jsonify({
            "error": "Motivo invalido"
        }), 400

    try:
        resultado = ClienteService.reprogramar_cita(
            id_usuario=g.usuario["id_usuario"],
            id_cita=id_cita,
            fecha_nueva=data.get("fechaNueva"),
            motivo=motivo
        )

        return jsonify(resultado), 200

    except ValueError as error:
        return jsonify({
            "error": str(error)
        }), 400

    except Exception as error:

        mensajes_permitidos = [
            "Se alcanzo el limite de dos reprogramaciones",
            "La consulta estara vencida",
            "Horario medico no disponible",
            "La cita ya ha iniciado",
            "La cita no puede reprogramarse",
            "Debe seleccionar otro horario",
            "La nueva fecha debe ser futura"
        ]

        mensaje = next(
            (
                m for m in mensajes_permitidos
                if m in str(error)
            ),
            "No se pudo reprogramar la cita"
        )

        return jsonify({"error": mensaje}), 409


@cliente_bp.post("/citas/<int:id_cita>/cancelar")
@requiere_autenticacion("CLIENTE")
@requiere_titularidad("cita")
def cancelar(id_cita):

    data = request.get_json(silent=True)

    if data is None:
        data = {}

    if not isinstance(data, dict):
        return jsonify({
            "error": "Datos invalidos"
        }), 400

    motivo = data.get("motivo")

    if motivo is not None and not isinstance(motivo, str):
        return jsonify({
            "error": "Motivo invalido"
        }), 400

    try:
        resultado = CitaRepository.cancelar(
            id_cita,
            g.usuario["id_usuario"],
            "CLIENTE",
            motivo
        )

        return jsonify(resultado), 200

    except Exception:
        return jsonify({
            "error": "No se pudo cancelar la cita"
        }), 409