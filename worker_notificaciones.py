import time
import logging
import argparse

from dotenv import load_dotenv

load_dotenv()

from app.services.notificacion_service import (
    NotificacionService
)


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

logger = logging.getLogger("midoc.notificaciones")


def procesar():

    try:

        resultado = (
            NotificacionService.procesar_pendientes()
        )

        logger.info(
            "Procesadas: %s | Enviadas: %s",
            resultado["procesadas"],
            resultado["enviadas"]
        )

    except Exception:

        logger.error(
            "No se pudo procesar la cola de notificaciones"
        )


def ejecutar():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--once",
        action="store_true"
    )

    args = parser.parse_args()

    logger.info(
        "Worker de notificaciones MiDoc iniciado"
    )

    if args.once:

        procesar()
        return

    try:

        while True:

            procesar()

            time.sleep(60)

    except KeyboardInterrupt:

        logger.info(
            "Worker detenido correctamente"
        )


if __name__ == "__main__":
    ejecutar()