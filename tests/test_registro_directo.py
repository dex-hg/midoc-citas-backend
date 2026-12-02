import unittest
from types import SimpleNamespace
from unittest.mock import patch

from supabase import AuthApiError

from app import create_app
from tests.demo_registro import crear_demo
from tests.registro_directo import CAMPO_CONTACTO_DEMO, MARCA_DEMO


PERFIL = {
    "dni": "00000042",
    "nombres": "Presentación",
    "apellidos": "MiDoc",
    "correo": "contacto@example.org",
    "telefono": "000000000",
    "fechaNacimiento": "2000-01-01",
}
CONTRASENA = "Prueba456!"
RUTA = "/api/auth/registro/enviar-codigo"


class PruebasRegistroDirecto(unittest.TestCase):
    def setUp(self):
        with patch.dict("os.environ", {"FRONTEND_URL": "http://localhost:5173"}):
            self.cliente = crear_demo(registro_directo=True).test_client()

    def solicitud(self, confirmacion=CONTRASENA):
        return {
            "datosCliente": {**PERFIL, "rol": "ADMINISTRADOR"},
            "contrasena": CONTRASENA,
            "confirmacionContrasena": confirmacion,
        }

    def test_la_configuracion_distingue_el_ensayo_del_servidor_habitual(self):
        ruta = "/api/auth/registro/configuracion"
        self.assertEqual(self.cliente.get(ruta).json, {"requiereConfirmacion": False})
        self.assertEqual(create_app().test_client().get(ruta).json, {"requiereConfirmacion": True})

    @patch("tests.registro_directo.UsuarioRepository")
    def test_el_ensayo_rechaza_una_peticion_fuera_de_localhost(self, repositorio):
        respuesta = self.cliente.post(
            RUTA, json=self.solicitud(), environ_overrides={"REMOTE_ADDR": "192.0.2.10"},
        )
        self.assertEqual(respuesta.status_code, 403)
        repositorio.buscar_por_dni.assert_not_called()

    @patch("tests.registro_directo.UsuarioRepository")
    def test_claves_distintas_se_rechazan_antes_de_contactar_supabase(self, repositorio):
        respuesta = self.cliente.post(RUTA, json=self.solicitud("PruebaDistinta!"))
        self.assertEqual(respuesta.status_code, 400)
        self.assertEqual(respuesta.json["mensaje"], "Las contraseñas no coinciden.")
        repositorio.buscar_por_dni.assert_not_called()

    @patch("tests.registro_directo.get_supabase_admin")
    @patch("tests.registro_directo.UsuarioRepository")
    def test_dni_existente_no_se_convierte_en_una_cuenta_de_ensayo(self, repositorio, supabase):
        repositorio.buscar_por_dni.return_value = {"correo": PERFIL["correo"], "auth_user_id": "original"}
        respuesta = self.cliente.post(RUTA, json=self.solicitud())

        self.assertEqual(respuesta.status_code, 409)
        supabase.assert_not_called()

    @patch("tests.registro_directo.get_supabase_admin")
    @patch("app.services.registro_service.UsuarioRepository")
    @patch("tests.registro_directo.UsuarioRepository")
    def test_guardar_usa_un_alias_y_conserva_el_correo_como_contacto(self, lectura, escritura, supabase):
        lectura.buscar_por_dni.return_value = None
        escritura.buscar_por_auth_id.return_value = None
        escritura.registrar_cliente.return_value = {"id_usuario": 10}

        def crear_identidad(datos):
            self.assertTrue(datos["email"].endswith("@example.com"))
            self.assertEqual(datos["app_metadata"], {MARCA_DEMO: True})
            self.assertEqual(datos["user_metadata"], {CAMPO_CONTACTO_DEMO: PERFIL["correo"]})
            self.assertEqual(datos["password"], CONTRASENA)
            return SimpleNamespace(user=SimpleNamespace(
                id="ensayo", email=datos["email"], email_confirmed_at="confirmado",
                app_metadata=datos["app_metadata"],
            ))

        crear_usuario = supabase.return_value.auth.admin.create_user
        crear_usuario.side_effect = crear_identidad
        respuesta = self.cliente.post(RUTA, json=self.solicitud())

        self.assertEqual(respuesta.status_code, 201)
        correo_ensayo = crear_usuario.call_args.args[0]["email"]
        escritura.registrar_cliente.assert_called_once_with("ensayo", {**PERFIL, "correo": correo_ensayo})

    @patch("tests.registro_directo.get_supabase_auth")
    @patch("tests.registro_directo.get_supabase_admin")
    @patch("app.services.registro_service.UsuarioRepository")
    @patch("tests.registro_directo.UsuarioRepository")
    def test_reintento_de_auth_exige_la_clave_original(self, lectura, escritura, admin, supabase):
        lectura.buscar_por_dni.return_value = None
        crear_usuario = admin.return_value.auth.admin.create_user
        crear_usuario.side_effect = AuthApiError("Correo existente", 422, "email_exists")
        iniciar_sesion = supabase.return_value.auth.sign_in_with_password
        iniciar_sesion.side_effect = AuthApiError("Clave incorrecta", 400, "invalid_credentials")

        respuesta = self.cliente.post(RUTA, json=self.solicitud())

        self.assertEqual(respuesta.status_code, 409)
        escritura.registrar_cliente.assert_not_called()


if __name__ == "__main__":
    unittest.main()
