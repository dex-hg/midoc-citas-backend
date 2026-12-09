from app.config.supabase import get_supabase_admin


class PagoRepository:

    @staticmethod
    def obtener_consulta(id_consulta):

        respuesta = (
            get_supabase_admin()
            .table("consulta")
            .select(
                "id_consulta,estado_pago,"
                "estado_consulta,fecha_vencimiento,"
                "numero_operacion,voucher_url,compra(canal,registrado_por)"
            )
            .eq("id_consulta", id_consulta)
            .limit(1)
            .execute()
        )

        return respuesta.data[0] if respuesta.data else None

    @staticmethod
    def subir_voucher(ruta, contenido):

        return (
            get_supabase_admin()
            .storage
            .from_("vouchers")
            .upload(
                path=ruta,
                file=contenido,
                file_options={
                    "content-type": "image/jpeg",
                    "upsert": "false"
                }
            )
        )

    @staticmethod
    def eliminar_voucher(ruta):

        return (
            get_supabase_admin()
            .storage
            .from_("vouchers")
            .remove([ruta])
        )

    @staticmethod
    def confirmar_pago_bcp(
        id_consulta,
        id_usuario,
        numero_operacion,
        ruta_voucher
    ):

        return (
            get_supabase_admin()
            .rpc(
                "midoc_confirmar_pago_bcp",
                {
                    "p_id_consulta": id_consulta,
                    "p_id_usuario": id_usuario,
                    "p_numero_operacion": numero_operacion,
                    "p_voucher_url": ruta_voucher
                }
            )
            .execute()
        ).data

    @staticmethod
    def obtener_evidencia(id_consulta):

        respuesta = (
            get_supabase_admin()
            .table("consulta")
            .select(
                "id_consulta,estado_pago,"
                "numero_operacion,voucher_url,"
                "medio_pago,fecha_pago,confirmado_por,"
                "compra(registrado_por)"
            )
            .eq("id_consulta", id_consulta)
            .limit(1)
            .execute()
        )

        return respuesta.data[0] if respuesta.data else None

    @staticmethod
    def generar_url_temporal(ruta):

        respuesta = (
            get_supabase_admin()
            .storage
            .from_("vouchers")
            .create_signed_url(ruta, 300)
        )

        return respuesta.get("signedURL")