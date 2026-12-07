import os

from dotenv import load_dotenv
from flask import g, has_request_context
from supabase import create_client, Client

from app.config.rendimiento import medir


load_dotenv()


# ==========================================
# CONFIGURACIÓN DE SUPABASE
# ==========================================

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")


# ==========================================
# CLIENTE DE AUTENTICACIÓN
# ==========================================

def get_supabase() -> Client:

    if not SUPABASE_URL or not SUPABASE_KEY:

        raise ValueError(
            "Faltan las credenciales de Supabase en .env"
        )

    with medir("supabase.crear_cliente"):

        return create_client(
            SUPABASE_URL,
            SUPABASE_KEY
        )


# ==========================================
# CLIENTE ADMINISTRATIVO
# ==========================================

def get_supabase_admin() -> Client:

    service_key = os.getenv(
        "SUPABASE_SERVICE_ROLE_KEY"
    )

    if not SUPABASE_URL or not service_key:

        raise ValueError(
            "Falta la configuración administrativa de Supabase"
        )

    # Reutilizar el cliente administrativo
    # durante la misma petición HTTP.

    if has_request_context():

        cliente = getattr(
            g,
            "supabase_admin",
            None
        )

        if cliente is not None:

            with medir("supabase.reutilizar_cliente_admin"):

                return cliente

    # Crear el cliente únicamente cuando
    # todavía no existe en la petición actual.

    with medir("supabase.crear_cliente_admin"):

        cliente = create_client(
            SUPABASE_URL,
            service_key
        )

    if has_request_context():

        g.supabase_admin = cliente

    return cliente