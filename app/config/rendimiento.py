import logging
from contextlib import contextmanager
from time import perf_counter

from flask import g, request, has_request_context


logger = logging.getLogger("midoc.rendimiento")


@contextmanager
def medir(nombre):

    inicio = perf_counter()

    try:
        yield

    finally:

        duracion = (
            perf_counter() - inicio
        ) * 1000

        if has_request_context():

            mediciones = getattr(
                g,
                "mediciones_rendimiento",
                None
            )

            if mediciones is not None:
                mediciones.append(
                    (nombre, duracion)
                )


def configurar_rendimiento(app):

    logger.setLevel(logging.INFO)

    if not logger.handlers:

        handler = logging.StreamHandler()

        handler.setFormatter(
            logging.Formatter(
                "[RENDIMIENTO] %(message)s"
            )
        )

        logger.addHandler(handler)

    logger.propagate = False

    @app.before_request
    def iniciar_medicion():

        g.inicio_peticion = perf_counter()
        g.mediciones_rendimiento = []

    @app.after_request
    def finalizar_medicion(response):

        inicio = getattr(
            g,
            "inicio_peticion",
            None
        )

        if inicio is None:
            return response

        duracion = (
            perf_counter() - inicio
        ) * 1000

        mediciones = getattr(
            g,
            "mediciones_rendimiento",
            []
        )

        ruta = (
            request.url_rule.rule
            if request.url_rule
            else "ruta_desconocida"
        )

        detalle = " | ".join(
            f"{nombre}={tiempo:.2f}ms"
            for nombre, tiempo in mediciones
        )

        logger.info(
            "%s %s | HTTP %s | TOTAL=%.2fms | %s",
            request.method,
            ruta,
            response.status_code,
            duracion,
            detalle or "Sin mediciones internas"
        )

        response.headers["Server-Timing"] = (
            f"total;dur={duracion:.2f}"
        )

        return response