from datetime import (
    datetime,
    date,
    time,
    timedelta,
    timezone
)

from app.repositories.doctor_repository import (
    DoctorRepository
)


class DisponibilidadService:

    LIMA = timezone(timedelta(hours=-5))

    @staticmethod
    def obtener_disponibilidad(
        id_sede,
        id_especialidad,
        fecha
    ):

        try:
            dia = date.fromisoformat(fecha)
        except (ValueError, TypeError):
            raise ValueError("Fecha invalida")

        ahora = datetime.now(
            DisponibilidadService.LIMA
        )

        if dia < ahora.date():
            raise ValueError(
                "No puedes seleccionar fechas pasadas"
            )

        doctores = DoctorRepository.listar_doctores(
            id_sede,
            id_especialidad
        )

        inicio_dia = datetime.combine(
            dia,
            time.min,
            tzinfo=DisponibilidadService.LIMA
        )

        fin_dia = inicio_dia + timedelta(days=1)

        resultado = []

        for doctor in doctores:

            id_doctor = doctor["id_doctor"]

            duracion = timedelta(
                minutes=doctor["especialidad"][
                    "duracion_minutos"
                ]
            )

            horarios = DoctorRepository.obtener_horarios(
                id_doctor,
                dia.isoformat(),
                dia.isoweekday()
            )

            ocupadas = DoctorRepository.obtener_citas_ocupadas(
                id_doctor,
                inicio_dia.isoformat(),
                fin_dia.isoformat()
            )

            intervalos = [
                (
                    datetime.fromisoformat(
                        cita["fecha_inicio"].replace(
                            "Z", "+00:00"
                        )
                    ),
                    datetime.fromisoformat(
                        cita["fecha_fin"].replace(
                            "Z", "+00:00"
                        )
                    )
                )
                for cita in ocupadas
            ]

            disponibles = {}

            for horario in horarios:

                inicio = datetime.combine(
                    dia,
                    time.fromisoformat(
                        horario["hora_inicio"]
                    ),
                    tzinfo=DisponibilidadService.LIMA
                )

                fin = datetime.combine(
                    dia,
                    time.fromisoformat(
                        horario["hora_fin"]
                    ),
                    tzinfo=DisponibilidadService.LIMA
                )

                while inicio + duracion <= fin:

                    fin_cita = inicio + duracion

                    ocupado = any(
                        inicio < fin_ocupado
                        and fin_cita > inicio_ocupado
                        for inicio_ocupado, fin_ocupado
                        in intervalos
                    )

                    if inicio > ahora and not ocupado:

                        disponibles[inicio.isoformat()] = {
                            "hora": inicio.strftime("%H:%M"),
                            "fechaInicio": inicio.isoformat(),
                            "fechaFin": fin_cita.isoformat()
                        }

                    inicio += duracion

            if disponibles:

                usuario = doctor["usuario"]

                resultado.append({
                    "idDoctor": id_doctor,
                    "nombreDoctor": (
                        usuario["nombres"] + " "
                        + usuario["apellidos"]
                    ),
                    "especialidad": doctor[
                        "especialidad"
                    ]["nombre"],
                    "horarios": sorted(
                        disponibles.values(),
                        key=lambda h: h["fechaInicio"]
                    )
                })

        return resultado