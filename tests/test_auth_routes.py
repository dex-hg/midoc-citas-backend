import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from supabase import AuthApiError

from app import create_app
from app.config import supabase as configuracion
from tests.demo_registro import crear_demo


PERFIL = {
    "dni": "00000001",
    "nombres": "Ensayo",
    "apellidos": "MiDoc",
    "correo": "midoc-demo-test@example.com",
    "telefono": "000000000",
    "fechaNacimiento": "2000-01-01",
}


class PruebasAuth(unittest.TestCase):
    def setUp(self):
        self.cliente = create_app().test_client()

    def test_login_rechaza_json_que_no_es_un_objeto(self):
        respuesta = self.cliente.post("/api/auth/login", json=["00000001"])
        self.assertEqual(respuesta.status_code, 400)
        self.assertEqual(respuesta.headers["Cache-Control"], "no-store")

    @patch("app.services.auth_service.get_supabase_auth")
    @patch("app.services.auth_service.UsuarioRepository")
    def test_login_rechaza_contrasena_incorrecta(self, repositorio, supabase):
        repositorio.buscar_por_dni.return_value = {
            "auth_user_id": "id-autenticacion",
            "correo": PERFIL["correo"],
        }
        supabase.return_value.auth.sign_in_with_password.side_effect = AuthApiError(
            "Credenciales inválidas", 400, "invalid_credentials"
        )
        respuesta = self.cliente.post("/api/auth/login", json={
            "dni": PERFIL["dni"],
            "password": "Clave incorrecta",
        })
        self.assertEqual(respuesta.status_code, 401)
        self.assertNotIn("accessToken", respuesta.json)

    @patch("app.services.registro_service.UsuarioRepository")
    def test_registro_rechaza_fecha_futura_antes_de_contactar_supabase(self, repositorio):
        respuesta = self.cliente.post("/api/auth/registro/enviar-codigo", json={
            "datosCliente": {**PERFIL, "fechaNacimiento": "9999-12-31"},
            "contrasena": "Prueba123!",
        })

        self.assertEqual(respuesta.status_code, 400)
        repositorio.buscar_por_dni.assert_not_called()

    @patch("app.services.registro_service.UsuarioRepository")
    def test_registro_rechaza_dni_vinculado_antes_de_enviar_correo(self, repositorio):
        repositorio.buscar_por_dni.return_value = {"auth_user_id": "id-autenticacion"}
        aplicacion = create_app()
        entregar = Mock()
        aplicacion.extensions["enviar_confirmacion_registro"] = entregar
        respuesta = aplicacion.test_client().post("/api/auth/registro/enviar-codigo", json={
            "datosCliente": PERFIL,
            "contrasena": "Prueba123!",
        })

        self.assertEqual(respuesta.status_code, 409)
        entregar.assert_not_called()

    @patch("app.services.registro_service.get_supabase_auth")
    @patch("app.services.registro_service.UsuarioRepository")
    def test_confirmacion_persiste_con_la_identidad_verificada(self, repositorio, supabase):
        repositorio.buscar_por_auth_id.return_value = None
        repositorio.registrar_cliente.return_value = {"id_usuario": 10}
        autenticacion = supabase.return_value.auth
        autenticacion.verify_otp.return_value.user = SimpleNamespace(
            id="id-autenticacion", email=PERFIL["correo"], email_confirmed_at="confirmado",
        )

        respuesta = self.cliente.post("/api/auth/registro/crear-cuenta", json={
            "datosCliente": {**PERFIL, "rol": "ADMINISTRADOR"},
            "tokenConfirmacion": "confirmacion-prueba",
        })

        self.assertEqual(respuesta.status_code, 201)
        autenticacion.verify_otp.assert_called_once_with({
            "token_hash": "confirmacion-prueba",
            "type": "signup",
        })
        repositorio.registrar_cliente.assert_called_once_with("id-autenticacion", PERFIL)

    @patch("app.services.registro_service.get_supabase_auth")
    @patch("app.services.registro_service.UsuarioRepository")
    def test_confirmacion_rechaza_correo_distinto_al_del_token(self, repositorio, supabase):
        supabase.return_value.auth.get_user.return_value.user = SimpleNamespace(
            id="id-autenticacion", email="otro@example.com", email_confirmed_at="confirmado",
        )

        respuesta = self.cliente.post("/api/auth/registro/crear-cuenta", json={
            "datosCliente": PERFIL,
            "accessToken": "token-prueba",
        })

        self.assertEqual(respuesta.status_code, 403)
        repositorio.buscar_por_auth_id.assert_not_called()
        repositorio.registrar_cliente.assert_not_called()

    @patch("app.config.supabase._crear_cliente")
    def test_clave_administrativa_usa_configuracion_compatible(self, crear_cliente):
        with patch.dict("os.environ", {
            "SUPABASE_KEY": "clave-test",
            "SUPABASE_SERVICE_ROLE_KEY": "",
        }):
            configuracion.get_supabase_admin()

        crear_cliente.assert_called_once_with("clave-test")



class PruebasCorreoDemo(unittest.TestCase):
    def setUp(self):
        with patch.dict("os.environ", {"FRONTEND_URL": "http://localhost:5173"}):
            self.cliente = crear_demo().test_client()

    @patch("tests.demo_registro.get_supabase_admin")
    @patch("app.services.registro_service.UsuarioRepository")
    def test_buzon_acepta_correo_de_prueba_sin_prefijo(self, repositorio, supabase):
        repositorio.buscar_por_dni.return_value = None
        repositorio.buscar_por_correo.return_value = None
        generar_enlace = supabase.return_value.auth.admin.generate_link
        generar_enlace.return_value.properties.hashed_token = "confirmacion-prueba"

        correo = "presentacion@example.com"
        respuesta = self.cliente.post("/api/auth/registro/enviar-codigo", json={
            "datosCliente": {**PERFIL, "correo": correo},
            "contrasena": "Prueba123!",
        })

        self.assertEqual(respuesta.status_code, 200)
        generar_enlace.assert_called_once_with({
            "type": "signup",
            "email": correo,
            "password": "Prueba123!",
        })
        self.assertIn(correo, self.cliente.get("/demo/correo").get_data(as_text=True))

    @patch("tests.demo_registro.get_supabase_admin")
    @patch("tests.demo_registro.enviar_confirmacion_registro")
    @patch("app.services.registro_service.UsuarioRepository")
    def test_otros_dominios_usan_el_envio_habitual(self, repositorio, enviar_correo, supabase):
        repositorio.buscar_por_dni.return_value = None
        repositorio.buscar_por_correo.return_value = None

        correo = "presentacion@example.org"
        respuesta = self.cliente.post("/api/auth/registro/enviar-codigo", json={
            "datosCliente": {**PERFIL, "correo": correo},
            "contrasena": "Prueba123!",
        })

        self.assertEqual(respuesta.status_code, 200)
        enviar_correo.assert_called_once_with(correo, "Prueba123!")
        supabase.assert_not_called()
        self.assertNotIn(correo, self.cliente.get("/demo/correo").get_data(as_text=True))

    @patch("app.services.registro_service.get_supabase_auth")
    @patch("app.services.registro_service.UsuarioRepository")
    def test_otro_dominio_puede_terminar_el_alta_tras_confirmar(self, repositorio, supabase):
        perfil = {**PERFIL, "correo": "presentacion@example.org"}
        supabase.return_value.auth.get_user.return_value.user = SimpleNamespace(
            id="id-autenticacion", email=perfil["correo"], email_confirmed_at="confirmado",
        )
        repositorio.buscar_por_auth_id.return_value = None
        repositorio.registrar_cliente.return_value = {"id_usuario": 10}

        respuesta = self.cliente.post("/api/auth/registro/crear-cuenta", json={
            "datosCliente": perfil,
            "accessToken": "token-prueba",
        })

        self.assertEqual(respuesta.status_code, 201)
        repositorio.registrar_cliente.assert_called_once_with("id-autenticacion", perfil)


if __name__ == "__main__":
    unittest.main()
