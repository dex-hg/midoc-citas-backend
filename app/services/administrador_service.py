import re
from datetime import date, time

from app.repositories.administrador_repository import (
    AdministradorRepository
)
from app.services.personal_service import PersonalService


class AdministradorService:

    ROLES_PERSONAL = {
        "ADMINISTRADOR",
        "PROMOTOR_BCP",
        "RECEPCION",
        "DOCTOR"
    }

    @staticmethod
    def dashboard():
        repo = AdministradorRepository

        return {
            "usuarios": repo.contar("usuario"),
            "clientes": repo.contar("cliente"),
            "doctores": repo.contar("doctor"),
            "sedes": repo.contar("sede", {"activa": True}),
            "especialidades": repo.contar(
                "especialidad", {"activa": True}
            ),
            "consultas": repo.contar("consulta"),
            "pagosPendientes": repo.contar(
                "consulta", {"estado_pago": "PENDIENTE"}
            ),
            "pagosConfirmados": repo.contar(
                "consulta", {"estado_pago": "PAGADA"}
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
    def validar_texto(valor, campo, maximo=100):
        if not isinstance(valor, str):
            raise ValueError(f"{campo} inválido.")

        valor = valor.strip()

        if not valor or len(valor) > maximo:
            raise ValueError(f"{campo} inválido.")

        return valor

    @staticmethod
    def validar_id(valor, campo):
        if type(valor) is not int or valor <= 0:
            raise ValueError(f"{campo} inválido.")

        return valor

    @staticmethod
    def validar_correo(valor):
        correo = AdministradorService.validar_texto(
            valor, "Correo", 254
        ).lower()

        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", correo):
            raise ValueError("Correo electrónico inválido.")

        return correo

    @staticmethod
    def validar_telefono(valor):
        if valor is None or valor == "":
            return None

        if not isinstance(valor, str):
            raise ValueError("Teléfono inválido.")

        valor = valor.strip()

        if not re.fullmatch(r"\+?[0-9]{7,15}", valor):
            raise ValueError("Teléfono inválido.")

        return valor

    @staticmethod
    def listar_usuarios():
        usuarios = AdministradorRepository.listar_usuarios()

        for usuario in usuarios:
            usuario["cuenta_vinculada"] = bool(
                usuario.pop("auth_user_id", None)
            )

        return usuarios

    @staticmethod
    def crear_personal(data):
        dni = data.get("dni", "")
        rol = data.get("rol", "")

        if not isinstance(dni, str) or not re.fullmatch(
            r"[0-9]{8}", dni
        ):
            raise ValueError("El DNI debe tener 8 dígitos.")

        if not isinstance(rol, str) or (
            rol not in AdministradorService.ROLES_PERSONAL
        ):
            raise ValueError("Rol de trabajador inválido.")

        id_especialidad = None
        id_sede = None

        if rol == "DOCTOR":
            id_especialidad = AdministradorService.validar_id(
                data.get("idEspecialidad"), "Especialidad"
            )

            id_sede = AdministradorService.validar_id(
                data.get("idSede"), "Sede"
            )

        return AdministradorRepository.crear_personal({
            "p_dni": dni,
            "p_nombres": AdministradorService.validar_texto(
                data.get("nombres"), "Nombres"
            ),
            "p_apellidos": AdministradorService.validar_texto(
                data.get("apellidos"), "Apellidos"
            ),
            "p_correo": AdministradorService.validar_correo(
                data.get("correo")
            ),
            "p_telefono": AdministradorService.validar_telefono(
                data.get("telefono")
            ),
            "p_rol": rol,
            "p_id_especialidad": id_especialidad,
            "p_id_sede": id_sede
        })

    @staticmethod
    def actualizar_personal(id_usuario, data, administrador):
        repo = AdministradorRepository
        usuario = repo.obtener_usuario(id_usuario)

        if not usuario:
            raise LookupError("Trabajador no encontrado.")

        rol = (usuario.get("rol") or {}).get("nombre")

        if rol not in AdministradorService.ROLES_PERSONAL:
            raise ValueError("El usuario no pertenece al personal.")

        permitidos = {"nombres", "apellidos", "telefono", "correo"}

        if not data or set(data) - permitidos:
            raise ValueError("Campos de edición inválidos.")

        cambios = {}

        for campo in ("nombres", "apellidos"):
            if campo in data:
                cambios[campo] = AdministradorService.validar_texto(
                    data[campo], campo
                )

        if "telefono" in data:
            cambios["telefono"] = (
                AdministradorService.validar_telefono(
                    data["telefono"]
                )
            )

        if "correo" in data:
            correo = AdministradorService.validar_correo(
                data["correo"]
            )

            if usuario.get("auth_user_id") and correo != usuario["correo"]:
                raise ValueError(
                    "El correo de una cuenta vinculada "
                    "debe actualizarse mediante Supabase Auth."
                )

            cambios["correo"] = correo

        repo.actualizar_usuario(id_usuario, cambios)

        return {
            "exito": True,
            "mensaje": "Trabajador actualizado correctamente."
        }

    @staticmethod
    def cambiar_estado(id_usuario, activo, administrador):
        repo = AdministradorRepository

        if type(activo) is not bool:
            raise ValueError("Estado inválido.")

        if id_usuario == administrador["id_usuario"]:
            raise ValueError(
                "No puedes modificar el estado de tu propia cuenta."
            )

        usuario = repo.obtener_usuario(id_usuario)

        if not usuario:
            raise LookupError("Trabajador no encontrado.")

        rol = (usuario.get("rol") or {}).get("nombre")

        if rol not in AdministradorService.ROLES_PERSONAL:
            raise ValueError("El usuario no pertenece al personal.")

        if rol == "ADMINISTRADOR" and not activo:
            raise ValueError(
                "La desactivación de administradores "
                "requiere un procedimiento especial."
            )

        if rol == "DOCTOR" and not activo:
            raise ValueError(
                "Antes de desactivar un médico deben "
                "gestionarse sus citas asignadas."
            )

        repo.actualizar_usuario(id_usuario, {"activo": activo})

        return {
            "exito": True,
            "mensaje": (
                "Trabajador habilitado."
                if activo else "Trabajador deshabilitado."
            )
        }

    @staticmethod
    def guardar_horario(data, id_horario=None):
        id_doctor = AdministradorService.validar_id(
            data.get("idDoctor"), "Doctor"
        )

        dia = data.get("diaSemana")
        activo = data.get("activo", True)

        if type(dia) is not int or not 1 <= dia <= 7:
            raise ValueError("Día de la semana inválido.")

        if type(activo) is not bool:
            raise ValueError("Estado inválido.")

        try:
            inicio = time.fromisoformat(data["horaInicio"])
            fin = time.fromisoformat(data["horaFin"])
            desde = date.fromisoformat(data["vigenciaDesde"])
            hasta = date.fromisoformat(data["vigenciaHasta"])
        except (KeyError, TypeError, ValueError):
            raise ValueError("Fechas u horas inválidas.")

        if inicio.tzinfo or fin.tzinfo:
            raise ValueError("Ingresa horas locales de Lima.")

        if inicio >= fin or desde > hasta:
            raise ValueError("El intervalo del horario es inválido.")

        return AdministradorRepository.guardar_horario({
            "p_id_horario": id_horario,
            "p_id_doctor": id_doctor,
            "p_dia_semana": dia,
            "p_hora_inicio": inicio.isoformat(),
            "p_hora_fin": fin.isoformat(),
            "p_vigencia_desde": desde.isoformat(),
            "p_vigencia_hasta": hasta.isoformat(),
            "p_activo": activo
        })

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
        return PersonalService.listar_citas(fecha, id_sede)