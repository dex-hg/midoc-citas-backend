from app.repositories.administrador_repository import (
    AdministradorRepository
)

from app.services.personal_service import (
    PersonalService
)


class AdministradorService:

    @staticmethod
    def dashboard():

        repo = AdministradorRepository

        return {
            "usuarios": repo.contar("usuario"),
            "clientes": repo.contar("cliente"),
            "doctores": repo.contar("doctor"),
            "sedes": repo.contar(
                "sede", {"activa": True}
            ),
            "especialidades": repo.contar(
                "especialidad", {"activa": True}
            ),
            "consultas": repo.contar("consulta"),
            "pagosPendientes": repo.contar(
                "consulta",
                {"estado_pago": "PENDIENTE"}
            ),
            "pagosConfirmados": repo.contar(
                "consulta",
                {"estado_pago": "PAGADA"}
            ),
            "citasAgendadas": repo.contar(
                "cita", {"estado": "AGENDADA"}
            ),
            "citasAtendidas": repo.contar(
                "cita", {"estado": "ATENDIDA"}
            ),
            "citasCanceladas": repo.contar(
                "cita", {"estado": "CANCELADA"}
            ),
            "citasNoAsistidas": repo.contar(
                "cita", {"estado": "NO_ASISTIO"}
            )
        }

    @staticmethod
    def listar_usuarios():
        return AdministradorRepository.listar_usuarios()

    @staticmethod
    def listar_doctores():
        return AdministradorRepository.listar_doctores()

    @staticmethod
    def listar_horarios():
        return AdministradorRepository.listar_horarios()

    @staticmethod
    def listar_especialidades():
        return AdministradorRepository.listar_especialidades()

    @staticmethod
    def listar_sedes():
        return AdministradorRepository.listar_sedes()

    @staticmethod
    def listar_citas(fecha, id_sede=None):
        return PersonalService.listar_citas(
            fecha,
            id_sede
        )