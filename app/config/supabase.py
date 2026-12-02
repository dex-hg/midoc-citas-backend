import os

from dotenv import load_dotenv
from supabase import Client, ClientOptions, create_client


load_dotenv()


def _crear_cliente(clave: str | None) -> Client:
    url = os.getenv("SUPABASE_URL")
    if not url or not clave:
        raise ValueError("Falta configurar la conexión a Supabase")

    return create_client(
        url,
        clave,
        ClientOptions(persist_session=False, auto_refresh_token=False),
    )


def get_supabase() -> Client:
    return _crear_cliente(os.getenv("SUPABASE_KEY"))


def get_supabase_auth() -> Client:
    clave = os.getenv("SUPABASE_AUTH_KEY") or os.getenv("SUPABASE_KEY")
    return _crear_cliente(clave)


def get_supabase_admin() -> Client:
    clave = os.getenv("SUPABASE_SERVICE_ROLE_KEY") or os.getenv("SUPABASE_KEY")
    return _crear_cliente(clave)
