import os

from app.config.supabase import get_supabase_auth


def enviar_confirmacion_registro(correo: str, contrasena: str) -> None:
    origen = os.getenv("FRONTEND_URL", "http://localhost:5173").rstrip("/")
    get_supabase_auth().auth.sign_up({
        "email": correo,
        "password": contrasena,
        "options": {"email_redirect_to": f"{origen}/registro"},
    })
