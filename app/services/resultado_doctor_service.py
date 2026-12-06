from app.services.doctor_service import (
    ServicioDoctor,
    ErrorValidacionDoctor,
    CambioEstadoDoctorNoPermitido
)

from app.repositories.agenda_doctor_repository import (
    AgendaDoctorRepository
)


class ResultadoDoctorService:

    @staticmethod
    def registrar(id_doctor, id_cita, estado):

        repositorio = AgendaDoctorRepository()

        servicio = ServicioDoctor(repositorio)

        estado = servicio.validar_estado(estado)

        if estado not in (
            "ATENDIDA",
            "NO_ASISTIO"
        ):
            raise ErrorValidacionDoctor(
                "Resultado de atencion invalido"
            )

        servicio.preparar_estado_cita(
            id_doctor,
            id_cita,
            estado
        )

        try:

            resultado = repositorio.registrar_resultado(
                id_doctor,
                id_cita,
                estado
            )

        except Exception as error:

            raise CambioEstadoDoctorNoPermitido(
                "No se pudo registrar el resultado. "
                "Verifica la hora, el pago y el estado de la cita."
            ) from error

        if resultado != "REGISTRADA":
            raise CambioEstadoDoctorNoPermitido(
                "El resultado no pudo ser confirmado"
            )

        return {
            "exito": True,
            "id_cita": str(id_cita),
            "estado": estado,
            "persistido": True
        }