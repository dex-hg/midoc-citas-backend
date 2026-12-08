from app.config.supabase import get_supabase_admin
from app.config.rendimiento import medir


class HistorialRepository:

    @staticmethod
    def listar_pagos():
        supabase = get_supabase_admin()
        resultados = []
        limite = 500
        pagina = 0

        while True:
            with medir("historial.listar_pagos"):
                datos = (
                    supabase.table("v_historial_pagos_administrador")
                    .select(
                        "id_consulta,id_compra,precio,estado_pago,"
                        "estado_consulta,fecha_pago,fecha_compra,"
                        "canal,lugar_compra,medio_pago,numero_operacion,"
                        "tiene_voucher,cliente,registrado_por,confirmado_por"
                    )
                    .order("fecha_pago", desc=True, nullsfirst=False)
                    .order("id_consulta", desc=True)
                    .range(pagina * limite, (pagina + 1) * limite - 1)
                    .execute()
                    .data
                )
            resultados.extend(datos)
            if len(datos) < limite:
                break
            pagina += 1

        return resultados
