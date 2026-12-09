import atexit
import os
from functools import lru_cache

import httpx

from dotenv import load_dotenv
from flask import g, has_request_context
from supabase import create_client, Client
from supabase.lib.client_options import SyncClientOptions

from app.config.rendimiento import medir


load_dotenv()


# ==========================================
# CONFIGURACIÓN DE SUPABASE
# ==========================================

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")


@lru_cache(maxsize=1)
def _pool_http():
    pool = httpx.HTTPTransport(
        limits=httpx.Limits(max_connections=32, max_keepalive_connections=16),
    )
    atexit.register(pool.close)
    return pool


class _TransporteCompartido(httpx.BaseTransport):
    def handle_request(self, request):
        return _pool_http().handle_request(request)


def cliente_http_supabase():
    return httpx.Client(transport=_TransporteCompartido(), timeout=20.0)


def _crear_cliente(key):
    return create_client(
        SUPABASE_URL, key,
        options=SyncClientOptions(
            auto_refresh_token=False,
            httpx_client=cliente_http_supabase(),
        ),
    )


# ==========================================
# CLIENTE DE AUTENTICACIÓN
# ==========================================

def get_supabase() -> Client:

    if not SUPABASE_URL or not SUPABASE_KEY:

        raise ValueError(
            "Faltan las credenciales de Supabase en .env"
        )

    with medir("supabase.crear_cliente"):

        return _crear_cliente(SUPABASE_KEY)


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

        cliente = _crear_cliente(service_key)

    if has_request_context():

        g.supabase_admin = cliente

    return cliente