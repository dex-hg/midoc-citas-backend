from app.config.supabase import get_supabase_admin


class HistorialRepository:

    @staticmethod
    def listar_pagos():

        supabase = get_supabase_admin()
        resultados = []
        pagina = 0
        limite = 500

        while True:

            datos = (
                supabase.table("consulta")
                .select(
                    "id_consulta,"
                    "id_compra,"
                    "precio,"
                    "estado_pago,"
                    "fecha_pago,"
                    "estado_consulta,"
                    "numero_operacion,"
                    "medio_pago,"
                    "voucher_url,"
                    "confirmado_por,"
                    "compra("
                    "id_compra,"
                    "fecha_compra,"
                    "canal,"
                    "lugar_compra,"
                    "registrado_por,"
                    "cliente("
                    "id_cliente,"
                    "usuario(dni,nombres,apellidos)"
                    ")"
                    ")"
                )
                .eq("estado_pago", "PAGADA")
                .order("fecha_pago", desc=True, nullsfirst=False)
                .order("id_consulta", desc=True)
                .range(
                    pagina * limite,
                    (pagina + 1) * limite - 1
                )
                .execute()
                .data
            )

            resultados.extend(datos)

            if len(datos) < limite:
                break

            pagina += 1

        return resultados

    @staticmethod
    def obtener_responsables(ids):

        if not ids:
            return {}

        supabase = get_supabase_admin()
        resultados = {}

        ids = list(ids)

        for inicio in range(0, len(ids), 100):

            datos = (
                supabase.table("usuario")
                .select(
                    "id_usuario,dni,nombres,"
                    "apellidos,rol(nombre)"
                )
                .in_("id_usuario", ids[inicio:inicio + 100])
                .execute()
                .data
            )

            for usuario in datos:
                resultados[usuario["id_usuario"]] = usuario

        return resultados