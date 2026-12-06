import os
import httpx

from dotenv import load_dotenv

load_dotenv()


class EmailService:

    API_URL = "https://api.brevo.com/v3/smtp/email"

    def __init__(self):
        self.api_key = os.getenv("BREVO_API_KEY")
        self.sender_email = os.getenv("BREVO_SENDER_EMAIL")
        self.sender_name = os.getenv("BREVO_SENDER_NAME", "MiDoc")

        if not self.api_key or not self.sender_email:
            raise ValueError(
                "Falta la configuracion de Brevo en .env"
            )

    def enviar_correo(
        self,
        destinatario: str,
        asunto: str,
        contenido_html: str
    ) -> dict:

        headers = {
            "accept": "application/json",
            "api-key": self.api_key,
            "content-type": "application/json"
        }

        payload = {
            "sender": {
                "name": self.sender_name,
                "email": self.sender_email
            },
            "to": [
                {"email": destinatario}
            ],
            "subject": asunto,
            "htmlContent": contenido_html
        }

        try:
            response = httpx.post(
                self.API_URL,
                headers=headers,
                json=payload,
                timeout=15.0
            )

            response.raise_for_status()

            return {
                "exito": True,
                "message_id": response.json().get("messageId")
            }

        except httpx.HTTPStatusError as error:
            return {
                "exito": False,
                "error": "Brevo rechazo el envio",
                "status_code": error.response.status_code
            }

        except httpx.RequestError:
            return {
                "exito": False,
                "error": "No se pudo conectar con Brevo"
            }