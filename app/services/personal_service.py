import re

from datetime import datetime, date, timedelta, timezone
from app.repositories.personal_repository import PersonalRepository
from app.repositories.consulta_repository import ConsultaRepository
from app.repositories.cita_repository import CitaRepository
from app.repositories.doctor_repository import DoctorRepository
from app.services.disponibilidad_service import DisponibilidadService


class PersonalService:

    LIMA = timezone(timedelta(hours=-5))

    @staticmethod
    def buscar_cliente(dni):

        if not isinstance(dni, str) or not re.fullmatch(
            r"[0-9]{8}", dni
        ):
            raise ValueError("El DNI debe tener ocho digitos")

        cliente = PersonalRepository.buscar_cliente(dni)

        if not cliente:
            raise LookupError("Cliente no encontrado")

        return {
            "cliente": cliente,
            "consultas": ConsultaRepository.listar_por_cliente(
                cliente["id_cliente"]
            ),
            "citas": CitaRepository.listar_por_cliente(
                cliente["id_cliente"]
            )
        }

    @staticmethod
    def registrar_compra(usuario, data):

        id_cliente = PersonalService.validar_id(
            data.get("idCliente")
        )

        precio = data.get("precio")

        if type(precio) not in (int, float) or precio not in (
            30, 38, 65
        ):
            raise ValueError("Precio invalido")

        perfil = usuario.get(
            "perfil_operativo",
            usuario["rol"]
        )

        if perfil not in (
            "PROMOTOR_BCP",
            "RECEPCION"
        ):
            raise ValueError("Perfil no autorizado")

        canal = (
            "BCP"
            if perfil == "PROMOTOR_BCP"
            else "CLINICA"
        )

        return PersonalRepository.registrar_compra(
            id_cliente,
            usuario["id_usuario"],
            precio,
            canal
        )

    @staticmethod
    def confirmar_pago(usuario, id_consulta):

        perfil = usuario.get(
            "perfil_operativo",
            usuario["rol"]
        )

        if perfil not in (
            "RECEPCION",
            "ADMINISTRADOR"
        ):
            raise ValueError("Perfil no autorizado")

        return PersonalRepository.confirmar_pago(
            PersonalService.validar_id(id_consulta),
            usuario["id_usuario"]
        )

    @staticmethod
    def listar_sedes():
        return DoctorRepository.listar_sedes()

    @staticmethod
    def listar_especialidades(id_sede):
        return DoctorRepository.listar_especialidades(
            PersonalService.validar_id(id_sede)
        )

    @staticmethod
    def disponibilidad(id_sede, id_especialidad, fecha):
        return DisponibilidadService.obtener_disponibilidad(
            PersonalService.validar_id(id_sede),
            PersonalService.validar_id(id_especialidad),
            fecha
        )

    @staticmethod
    def validar_id(valor):

        if isinstance(valor, bool):
            raise ValueError("Identificador invalido")

        if not isinstance(valor, (int, str)):
            raise ValueError("Identificador invalido")

        try:
            resultado = int(valor)
        except (TypeError, ValueError):
            raise ValueError("Identificador invalido")

        if resultado <= 0:
            raise ValueError("Identificador invalido")

        return resultado

    @staticmethod
    def validar_fecha(valor):

        if not isinstance(valor, str):
            raise ValueError("Fecha invalida")

        try:
            fecha = datetime.fromisoformat(
                valor.replace("Z", "+00:00")
            )
        except ValueError:
            raise ValueError("Fecha invalida")

        if fecha.tzinfo is None:
            raise ValueError("La fecha requiere zona horaria")

        return fecha.isoformat()

    @staticmethod
    def agendar(usuario, data):

        return CitaRepository.agendar(
            PersonalService.validar_id(
                data.get("idConsulta")
            ),
            PersonalService.validar_id(
                data.get("idDoctor")
            ),
            usuario["id_usuario"],
            PersonalService.validar_fecha(
                data.get("fechaInicio")
            )
        )

    @staticmethod
    def validar_causa(usuario, data):

        causa = data.get("causa", "CLIENTE")
        motivo = data.get("motivo")

        perfil = usuario.get(
            "perfil_operativo",
            usuario["rol"]
        )

        if causa not in (
            "CLIENTE",
            "CLINICA",
            "PERSONAL"
        ):
            raise ValueError("Causa invalida")

        if perfil not in (
            "PROMOTOR_BCP",
            "RECEPCION",
            "ADMINISTRADOR"
        ):
            raise ValueError("Perfil no autorizado")

        if (
            perfil == "PROMOTOR_BCP"
            and causa != "CLIENTE"
        ):
            raise ValueError("Causa no autorizada")

        if motivo is not None and not isinstance(motivo, str):
            raise ValueError("Motivo invalido")

        if motivo is not None:
            motivo = motivo.strip() or None

        return causa, motivo

    @staticmethod
    def reprogramar(usuario, id_cita, data):

        causa, motivo = PersonalService.validar_causa(
            usuario, data
        )

        return CitaRepository.reprogramar(
            PersonalService.validar_id(id_cita),
            usuario["id_usuario"],
            PersonalService.validar_fecha(
                data.get("fechaNueva")
            ),
            causa,
            motivo
        )

    @staticmethod
    def cancelar(usuario, id_cita, data):

        causa, motivo = PersonalService.validar_causa(
            usuario, data
        )

        return CitaRepository.cancelar(
            PersonalService.validar_id(id_cita),
            usuario["id_usuario"],
            causa,
            motivo
        )

    @staticmethod
    def listar_citas(fecha, id_sede=None):

        try:
            dia = date.fromisoformat(fecha)
        except (TypeError, ValueError):
            raise ValueError("Fecha invalida")

        if id_sede is not None:
            id_sede = PersonalService.validar_id(id_sede)

        inicio = datetime(
            dia.year,
            dia.month,
            dia.day,
            tzinfo=PersonalService.LIMA
        )

        fin = inicio + timedelta(days=1)

        return PersonalRepository.listar_citas(
            inicio.isoformat(),
            fin.isoformat(),
            id_sede
        )