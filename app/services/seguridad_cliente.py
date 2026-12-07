from functools import wraps

from flask import g, request, jsonify

from app.services.propiedad_service import (
    PropiedadService
)


def requiere_titularidad(tipo):

    if tipo not in ("consulta", "cita"):
        raise ValueError("Tipo de recurso invalido")

    def decorador(funcion):

        @wraps(funcion)
        def wrapper(*args, **kwargs):

            usuario = getattr(g, "usuario", None)

            if not usuario:
                return jsonify({
                    "error": "Autenticacion requerida"
                }), 401

            id_usuario = usuario["id_usuario"]

            try:

                if tipo == "consulta":

                    data = request.get_json(silent=True)

                    if not isinstance(data, dict):
                        raise ValueError()

                    id_recurso = data.get("idConsulta")

                    if type(id_recurso) is not int:
                        raise ValueError()

                else:

                    id_recurso = kwargs.get("id_cita")

                    if type(id_recurso) is not int:
                        raise ValueError()

                if id_recurso <= 0:
                    raise ValueError()

            except (ValueError, TypeError):

                return jsonify({
                    "error": "Identificador invalido"
                }), 400

            try:

                if tipo == "consulta":

                    autorizado = (
                        PropiedadService.consulta_pertenece(
                            id_usuario,
                            id_recurso
                        )
                    )

                else:

                    autorizado = (
                        PropiedadService.cita_pertenece(
                            id_usuario,
                            id_recurso
                        )
                    )

            except Exception:

                return jsonify({
                    "error": "No se pudo validar la titularidad"
                }), 503

            if not autorizado:

                return jsonify({
                    "error": "Recurso no encontrado"
                }), 404

            return funcion(*args, **kwargs)

        return wrapper

    return decorador