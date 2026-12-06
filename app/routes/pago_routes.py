from flask import (
    Blueprint,
    request,
    jsonify,
    g,
    current_app
)

from app.services.security_service import (
    requiere_autenticacion
)

from app.services.pago_service import PagoService


pago_bp = Blueprint(
    "pago",
    __name__,
    url_prefix="/api/pagos"
)


@pago_bp.post("/bcp/<int:id_consulta>")
@requiere_autenticacion("PROMOTOR_BCP")
def confirmar_pago_bcp(id_consulta):

    if (
        request.content_length is not None
        and request.content_length > 6 * 1024 * 1024
    ):
        return jsonify({
            "error": "Archivo demasiado grande"
        }), 413

    try:

        resultado = PagoService.confirmar_pago(
            usuario=g.usuario,
            id_consulta=id_consulta,
            numero_operacion=request.form.get(
                "numeroOperacion"
            ),
            archivo=request.files.get("voucher")
        )

        return jsonify(resultado), 200

    except ValueError as error:
        return jsonify({
            "error": str(error)
        }), 400

    except PermissionError as error:
        return jsonify({
            "error": str(error)
        }), 403

    except LookupError as error:
        return jsonify({
            "error": str(error)
        }), 404

    except Exception:

        current_app.logger.warning(
            "Error registrando pago POS BCP"
        )

        return jsonify({
            "error": "No se pudo registrar el pago"
        }), 409


@pago_bp.get("/<int:id_consulta>/voucher")
@requiere_autenticacion(
    "PROMOTOR_BCP",
    "RECEPCION",
    "ADMINISTRADOR"
)
def obtener_voucher(id_consulta):

    try:

        resultado = PagoService.obtener_voucher(
            g.usuario,
            id_consulta
        )

        return jsonify(resultado), 200

    except PermissionError as error:
        return jsonify({
            "error": str(error)
        }), 403

    except LookupError as error:
        return jsonify({
            "error": str(error)
        }), 404

    except Exception:

        return jsonify({
            "error": "No se pudo obtener el voucher"
        }), 500