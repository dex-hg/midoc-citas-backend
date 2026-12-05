"""Inicia MiDoc para ensayar el registro en localhost con Supabase."""

import argparse
import json
import os
import re
from urllib.parse import urlencode, urlsplit

from flask import abort, make_response, render_template_string, request

from app import create_app
from app.config.supabase import get_supabase_admin
from app.services.email_service import enviar_confirmacion_registro
from tests.registro_directo import (
    CAMPO_CONTACTO_DEMO,
    DOMINIO_DEMO,
    MARCA_DEMO,
    registrar_cuenta_demo,
)


def crear_demo(*, registro_directo=False):
    origen = os.getenv("FRONTEND_URL", "http://localhost:5173").rstrip("/")
    partes = urlsplit(origen)
    if partes.scheme != "http" or partes.hostname not in ("localhost", "127.0.0.1"):
        raise ValueError("FRONTEND_URL debe ser el origen local de React para la demostración")

    aplicacion = create_app()
    aplicacion.config["TRUSTED_HOSTS"] = ["localhost", "127.0.0.1"]

    if registro_directo:
        @aplicacion.before_request
        def exigir_acceso_local():
            if request.remote_addr not in {"127.0.0.1", "::1"}:
                abort(403)

        aplicacion.extensions["registro_directo_demo"] = registrar_cuenta_demo
        return aplicacion

    enlaces = {}

    def entregar_confirmacion(correo, contrasena):
        if correo.rpartition("@")[2] != DOMINIO_DEMO:
            enviar_confirmacion_registro(correo, contrasena)
            return

        confirmacion = get_supabase_admin().auth.admin.generate_link({
            "type": "signup",
            "email": correo,
            "password": contrasena,
        })
        parametros = urlencode({"token_hash": confirmacion.properties.hashed_token})
        enlaces[correo] = f"{origen}/registro#{parametros}"

    aplicacion.extensions["enviar_confirmacion_registro"] = entregar_confirmacion

    @aplicacion.get("/demo/correo")
    def bandeja():
        documento = render_template_string(
            """<!doctype html>
            <html lang="es">
              <head><meta charset="utf-8"><title>Buzón de prueba MiDoc</title></head>
              <body>
                <main>
                  <h1>Buzón de prueba MiDoc</h1>
                  {% for correo, enlace in correos %}
                    <p>{{ correo }} · <a rel="noreferrer" href="{{ enlace }}">Confirmar correo</a></p>
                  {% else %}
                    <p>Completa el formulario de registro para recibir el enlace.</p>
                  {% endfor %}
                </main>
              </body>
            </html>""",
            correos=list(enlaces.items())[::-1],
        )
        respuesta = make_response(documento)
        respuesta.headers["Cache-Control"] = "no-store"
        return respuesta

    return aplicacion


def verificar_cuenta(dni):
    if not re.fullmatch(r"[0-9]{8}", dni):
        raise ValueError("Ingresa un DNI de 8 dígitos")

    supabase = get_supabase_admin()
    respuesta = (
        supabase.table("usuario")
        .select(
            "id_usuario,dni,nombres,apellidos,telefono,correo,activo,fecha_registro,auth_user_id,"
            "rol!usuario_id_rol_fkey(nombre),cliente(id_cliente,fecha_nacimiento)"
        )
        .eq("dni", dni)
        .like("correo", f"%@{DOMINIO_DEMO}")
        .limit(2)
        .execute()
    )
    if len(respuesta.data) != 1:
        raise ValueError("No se encontró una única cuenta de demostración para ese DNI")

    usuario = respuesta.data[0]
    cliente = usuario.pop("cliente")
    if isinstance(cliente, list):
        cliente = cliente[0] if len(cliente) == 1 else None
    rol = usuario.pop("rol")
    identidad = usuario.pop("auth_user_id")
    if not cliente or not identidad or not usuario["activo"] or not rol or rol["nombre"] != "CLIENTE":
        raise ValueError("La cuenta no está vinculada con un cliente activo")

    cuenta_auth = supabase.auth.admin.get_user_by_id(identidad).user
    if not cuenta_auth or cuenta_auth.email != usuario["correo"] or not cuenta_auth.email_confirmed_at:
        raise ValueError("Supabase Auth no tiene el correo confirmado para esta cuenta")

    detalle = {**usuario, **cliente, "rol": rol["nombre"], "correo_confirmado": True}
    if cuenta_auth.app_metadata.get(MARCA_DEMO) is True:
        detalle["correo_contacto"] = cuenta_auth.user_metadata.get(CAMPO_CONTACTO_DEMO)
        detalle["correo_contacto_confirmado"] = False
    return detalle


if __name__ == "__main__":
    argumentos = argparse.ArgumentParser(description=__doc__)
    argumentos.add_argument("--verificar", metavar="DNI", help="Consulta la cuenta sintética en Supabase")
    argumentos.add_argument("--registro-directo", action="store_true", help="Crea cuentas de ensayo sin enviar correo")
    opciones = argumentos.parse_args()
    if opciones.verificar:
        try:
            print(json.dumps(verificar_cuenta(opciones.verificar), ensure_ascii=False, indent=2))
        except ValueError as error:
            argumentos.exit(1, f"{error}\n")
    else:
        aplicacion = crear_demo(registro_directo=opciones.registro_directo)
        aplicacion.run(host="127.0.0.1", port=int(os.getenv("PORT", 5000)), debug=False)
