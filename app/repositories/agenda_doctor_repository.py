from datetime import datetime

from app.config.supabase import get_supabase_admin

from app.services.doctor_service import (
    CitaDoctor,
    ZONA_HORARIA_LIMA,
    RepositorioDoctorNoDisponible
)


class AgendaDoctorRepository:

    CAMPOS = (
        "id_cita,id_doctor,fecha_inicio,"
        "duracion_minutos,estado,"
        "sede(nombre),"
        "doctor(especialidad(nombre)),"
        "consulta(compra(cliente("
        "usuario(nombres,apellidos))))"
    )

    @staticmethod
    def obtener_id_doctor(id_usuario):

        respuesta = (
            get_supabase_admin()
            .table("doctor")
            .select("id_doctor")
            .eq("id_usuario", id_usuario)
            .limit(1)
            .execute()
        )

        if not respuesta.data:
            return None

        return respuesta.data[0]["id_doctor"]

    @staticmethod
    def convertir(registro):

        fecha = datetime.fromisoformat(
            registro["fecha_inicio"].replace(
                "Z", "+00:00"
            )
        ).astimezone(ZONA_HORARIA_LIMA)

        paciente = registro[
            "consulta"
        ]["compra"]["cliente"]["usuario"]

        return CitaDoctor(
            id_cita=str(registro["id_cita"]),
            id_doctor=str(registro["id_doctor"]),
            paciente=(
                paciente["nombres"] + " "
                + paciente["apellidos"]
            ),
            especialidad=registro[
                "doctor"
            ]["especialidad"]["nombre"],
            sede=registro["sede"]["nombre"],
            fecha=fecha.date(),
            hora=fecha.time().replace(tzinfo=None),
            duracion_minutos=registro["duracion_minutos"],
            estado=registro["estado"]
        )

    def listar_citas(self, id_doctor):

        try:
            respuesta = (
                get_supabase_admin()
                .table("cita")
                .select(self.CAMPOS)
                .eq("id_doctor", int(id_doctor))
                .order("fecha_inicio")
                .execute()
            )

            return [
                self.convertir(registro)
                for registro in respuesta.data
            ]

        except Exception as error:
            raise RepositorioDoctorNoDisponible(
                "No se pudo consultar la agenda medica"
            ) from error

    def obtener_cita(self, id_doctor, id_cita):

        try:
            respuesta = (
                get_supabase_admin()
                .table("cita")
                .select(self.CAMPOS)
                .eq("id_doctor", int(id_doctor))
                .eq("id_cita", int(id_cita))
                .limit(1)
                .execute()
            )

            if not respuesta.data:
                return None

            return self.convertir(
                respuesta.data[0]
            )

        except Exception as error:
            raise RepositorioDoctorNoDisponible(
                "No se pudo consultar la cita"
            ) from error

    @staticmethod
    def registrar_resultado(
        id_doctor,
        id_cita,
        estado
    ):

        return (
            get_supabase_admin()
            .rpc(
                "registrar_resultado_cita_doctor",
                {
                    "p_id_doctor": int(id_doctor),
                    "p_id_cita": int(id_cita),
                    "p_estado": estado
                }
            )
            .execute()
        ).data