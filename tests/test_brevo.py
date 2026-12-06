from app.services.email_service import EmailService


if __name__ == "__main__":

    destinatario = input("Correo de prueba: ").strip()

    servicio = EmailService()

    resultado = servicio.enviar_correo(
        destinatario=destinatario,
        asunto="MiDoc | Prueba de correo",
        contenido_html="""
        <div style="font-family:Arial;padding:24px;">
            <h1 style="color:#0056b3;">MiDoc</h1>
            <h2>Conexion exitosa con Brevo</h2>
            <p>Este es un correo de prueba del backend.</p>
            <p>Equipo MiDoc</p>
        </div>
        """
    )

    print(resultado)