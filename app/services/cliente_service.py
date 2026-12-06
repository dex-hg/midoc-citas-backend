from datetime import datetime

from app.repositories.consulta_repository import (
    ConsultaRepository
)

from app.repositories.cita_repository import (
    CitaRepository
)


class ClienteService:

    @staticmethod
    def obtener_cliente(id_usuario):

        cliente = ConsultaRepository.obtener_cliente(
            id_usuario
        )

        if not cliente:
            raise ValueError("Cliente no encontrado")

        return cliente

    @staticmethod
    def listar_consultas(id_usuario):

        cliente = ClienteService.obtener_cliente(
            id_usuario
        )

        return ConsultaRepository.listar_por_cliente(
            cliente["id_cliente"]
        )

    @staticmethod
    def listar_citas(id_usuario):

        cliente = ClienteService.obtener_cliente(
            id_usuario
        )

        return CitaRepository.listar_por_cliente(
            cliente["id_cliente"]
        )

    @staticmethod
    def reprogramar_cita(
        id_usuario,
        id_cita,
        fecha_nueva,
        motivo=None
    ):

        if not isinstance(fecha_nueva, str):
            raise ValueError("Selecciona una fecha valida")

        try:
            fecha = datetime.fromisoformat(
                fecha_nueva.replace("Z", "+00:00")
            )

            if fecha.tzinfo is None:
                raise ValueError()

        except ValueError:
            raise ValueError(
                "La fecha debe incluir la zona horaria"
            )

        return CitaRepository.reprogramar(
            id_cita=id_cita,
            id_usuario=id_usuario,
            fecha_nueva=fecha.isoformat(),
            causa="CLIENTE",
            motivo=motivo
        )