from app.repositories.historial_repository import (
    HistorialRepository
)


class HistorialService:

    @staticmethod
    def listar_pagos():

        pagos = HistorialRepository.listar_pagos()

        ids_responsables = set()

        for pago in pagos:

            compra = pago.get("compra") or {}

            registrado_por = compra.get("registrado_por")
            confirmado_por = pago.get("confirmado_por")

            if registrado_por:
                ids_responsables.add(registrado_por)

            if confirmado_por:
                ids_responsables.add(confirmado_por)

        responsables = (
            HistorialRepository.obtener_responsables(
                ids_responsables
            )
        )

        operaciones = []

        for pago in pagos:

            compra = pago.get("compra") or {}
            cliente = compra.get("cliente") or {}

            registrado_por = compra.get("registrado_por")
            confirmado_por = pago.get("confirmado_por")

            operaciones.append({
                "id_consulta": pago["id_consulta"],
                "id_compra": pago["id_compra"],
                "precio": pago["precio"],
                "estado_pago": pago["estado_pago"],
                "estado_consulta": pago["estado_consulta"],
                "fecha_pago": pago.get("fecha_pago"),
                "fecha_compra": compra.get("fecha_compra"),
                "canal": compra.get("canal"),
                "lugar_compra": compra.get("lugar_compra"),
                "medio_pago": pago.get("medio_pago"),
                "numero_operacion": pago.get("numero_operacion"),
                "tiene_voucher": bool(pago.get("voucher_url")),
                "cliente": cliente.get("usuario"),
                "registrado_por": responsables.get(
                    registrado_por
                ),
                "confirmado_por": responsables.get(
                    confirmado_por
                )
            })

        return operaciones