from functools import wraps

from flask import Blueprint, jsonify, request, g, current_app

from app.services.security_service import requiere_autenticacion
from app.services.personal_service import PersonalService


def manejar_errores(funcion):

    @wraps(funcion)
    def wrapper(*args, **kwargs):

        try:
            return funcion(*args, **kwargs)

        except ValueError as error:
            return jsonify({"error": str(error)}), 400

        except LookupError as error:
            return jsonify({"error": str(error)}), 404

        except Exception:
            current_app.logger.warning(
                "Fallo en una operacion del personal"
            )

            return jsonify({
                "error": "No se pudo completar la operacion"
            }), 409

    return wrapper


def obtener_body():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        raise ValueError("Datos invalidos")

    return data


def crear_blueprint_personal(nombre, rol, es_recepcion=False):

    bp = Blueprint(
        nombre,
        __name__,
        url_prefix=f"/api/{nombre}"
    )

    @bp.get("/health")
    def health():
        return jsonify({
            "modulo": nombre,
            "status": "ok"
        })

    @bp.get("/clientes/<dni>")
    @requiere_autenticacion(rol)
    @manejar_errores
    def buscar_cliente(dni):
        return jsonify(
            PersonalService.buscar_cliente(dni)
        )

    @bp.post("/clientes")
    @requiere_autenticacion(rol)
    @manejar_errores
    def crear_cliente():
        return jsonify(PersonalService.crear_cliente(g.usuario, obtener_body())), 201

    @bp.post("/compras")
    @requiere_autenticacion(rol)
    @manejar_errores
    def registrar_compra():
        return jsonify(
            PersonalService.registrar_compra(
                g.usuario,
                obtener_body()
            )
        ), 201

    @bp.get("/sedes")
    @requiere_autenticacion(rol)
    @manejar_errores
    def sedes():
        return jsonify(
            PersonalService.listar_sedes()
        )

    @bp.get("/especialidades")
    @requiere_autenticacion(rol)
    @manejar_errores
    def especialidades():
        return jsonify(
            PersonalService.listar_especialidades(
                request.args.get("idSede")
            )
        )

    @bp.get("/disponibilidad")
    @requiere_autenticacion(rol)
    @manejar_errores
    def disponibilidad():
        return jsonify(
            PersonalService.disponibilidad(
                request.args.get("idSede"),
                request.args.get("idEspecialidad"),
                request.args.get("fecha")
            )
        )

    @bp.post("/citas")
    @requiere_autenticacion(rol)
    @manejar_errores
    def agendar():
        return jsonify(
            PersonalService.agendar(
                g.usuario,
                obtener_body()
            )
        ), 201

    @bp.post("/citas/<int:id_cita>/reprogramar")
    @requiere_autenticacion(rol)
    @manejar_errores
    def reprogramar(id_cita):
        return jsonify(
            PersonalService.reprogramar(
                g.usuario,
                id_cita,
                obtener_body()
            )
        )

    @bp.post("/citas/<int:id_cita>/cancelar")
    @requiere_autenticacion(rol)
    @manejar_errores
    def cancelar(id_cita):
        return jsonify(
            PersonalService.cancelar(
                g.usuario,
                id_cita,
                obtener_body()
            )
        )

    if es_recepcion:

        @bp.get("/citas")
        @requiere_autenticacion(rol)
        @manejar_errores
        def listar_citas():
            return jsonify(
                PersonalService.listar_citas(
                    request.args.get("fecha"),
                    request.args.get("idSede", type=int)
                )
            )

        @bp.post("/consultas/<int:id_consulta>/confirmar-pago")
        @requiere_autenticacion(rol)
        @manejar_errores
        def confirmar_pago(id_consulta):
            return jsonify(
                PersonalService.confirmar_pago(
                    g.usuario,
                    id_consulta
                )
            )

    return bp