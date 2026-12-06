from flask import (
    Blueprint,
    jsonify,
    request,
    current_app
)

from app.services.security_service import (
    requiere_autenticacion
)

from app.services.cuenta_service import CuentaService


cuenta_bp = Blueprint(
    "cuenta",
    __name__,
    url_prefix="/api/cuentas"
)


@cuenta_bp.post("/personal/<int:id_usuario>/invitar")
@requiere_autenticacion("ADMINISTRADOR")
def invitar_personal(id_usuario):

    datos = request.get_json(silent=True)

    if not isinstance(datos, dict):
        return jsonify({
            "error": "Datos invalidos"
        }), 400

    try:

        resultado = CuentaService.invitar_personal(
            id_usuario,
            datos.get("correo")
        )

        return jsonify(resultado), 200

    except ValueError as error:

        return jsonify({
            "error": str(error)
        }), 400

    except LookupError as error:

        return jsonify({
            "error": str(error)
        }), 404

    except Exception:

        current_app.logger.warning(
            "Error durante la invitacion del personal"
        )

        return jsonify({
            "error": (
                "No se pudo completar la invitacion. "
                "Contacta al administrador."
            )
        }), 502


@cuenta_bp.post("/recuperar")
def recuperar_contrasena():

    datos = request.get_json(silent=True)

    if not isinstance(datos, dict):
        return jsonify({
            "error": "Datos invalidos"
        }), 400

    try:

        resultado = CuentaService.recuperar_contrasena(
            datos.get("dni")
        )

        return jsonify(resultado), 200

    except ValueError as error:

        return jsonify({
            "error": str(error)
        }), 400

    except Exception:

        current_app.logger.warning(
            "Error durante la recuperacion de cuenta"
        )

        return jsonify({
            "mensaje": (
                "Si existe una cuenta activa asociada "
                "al DNI, recibiras un enlace para "
                "restablecer tu contraseña."
            )
        }), 200