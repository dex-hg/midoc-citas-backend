from unittest.mock import Mock
from uuid import uuid4

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import ec

from app import create_app
from app.config import jwt_supabase
from app.repositories.cita_repository import CitaRepository
from app.repositories.usuario_repository import UsuarioRepository
from app.services.security_service import SecurityService


URL = "https://midoc.test"
AUTH_ID = str(uuid4())
SESSION_ID = str(uuid4())


@pytest.fixture
def identidad(monkeypatch):
    monkeypatch.setattr(jwt_supabase, "SUPABASE_URL", URL)
    jwt_supabase.cliente_jwks.cache_clear()
    cliente = jwt_supabase.cliente_jwks(f"{URL}/auth/v1")
    claves = {
        kid: ec.generate_private_key(ec.SECP256R1()) for kid in ("actual", "rotada")
    }
    claves_publicas = {
        kid: {**jwt.algorithms.ECAlgorithm.to_jwk(clave.public_key(), as_dict=True),
              "kid": kid, "alg": "ES256"}
        for kid, clave in claves.items()
    }
    remoto = {"keys": [claves_publicas["actual"]]}
    red = Mock(side_effect=lambda: remoto.copy())
    monkeypatch.setattr(cliente, "fetch_data", red)
    auth_remota = Mock(side_effect=AssertionError("No debe consultar GoTrue"))
    monkeypatch.setattr(jwt_supabase, "get_supabase", auth_remota)

    def token(kid="actual", **claims):
        datos = {
            "sub": AUTH_ID, "session_id": SESSION_ID, "role": "authenticated",
            "iss": f"{URL}/auth/v1", "aud": "authenticated", "exp": 4_000_000_000,
            **claims,
        }
        return jwt.encode(datos, claves[kid], algorithm="ES256", headers={"kid": kid})

    yield token, remoto, claves_publicas, red
    jwt_supabase.cliente_jwks.cache_clear()


def test_firma_local_y_rotacion(identidad):
    token, remoto, publicas, red = identidad
    assert jwt_supabase.verificar_identidad(token()) == (AUTH_ID, SESSION_ID)
    remoto["keys"] = [publicas["rotada"]]
    assert jwt_supabase.verificar_identidad(token("rotada")) == (AUTH_ID, SESSION_ID)
    assert red.call_count >= 2
    with pytest.raises(jwt.PyJWKClientError):
        jwt_supabase.verificar_identidad(token())


@pytest.mark.parametrize("claims", [
    {"iss": "https://otro.test/auth/v1"},
    {"aud": "otra"},
    {"exp": 1},
    {"role": "service_role"},
    {"session_id": "no-es-uuid"},
])
def test_rechaza_claims_invalidos(identidad, claims):
    token, *_ = identidad
    with pytest.raises(jwt.InvalidTokenError):
        jwt_supabase.verificar_identidad(token(**claims))


def test_rechaza_firma_invalida(identidad):
    token, *_ = identidad
    cabecera, cuerpo, firma = token().split(".")
    cambio = ("A" if firma[0] != "A" else "B") + firma[1:]
    with pytest.raises(jwt.InvalidSignatureError):
        jwt_supabase.verificar_identidad(".".join((cabecera, cuerpo, cambio)))


def test_legacy_exige_verificacion_remota(identidad, monkeypatch):
    auth = Mock()
    auth.auth.get_user.return_value.user.id = AUTH_ID
    monkeypatch.setattr(jwt_supabase, "get_supabase", lambda: auth)
    token = jwt.encode(
        {"sub": AUTH_ID, "session_id": SESSION_ID, "iss": f"{URL}/auth/v1",
         "aud": "authenticated", "exp": 4_000_000_000, "role": "authenticated"},
        "clave-de-prueba-" * 4, algorithm="HS256",
    )
    assert jwt_supabase.verificar_identidad(token) == (AUTH_ID, SESSION_ID)
    auth.auth.get_user.assert_called_once_with(token)
    auth.auth.get_user.return_value.user.id = str(uuid4())
    with pytest.raises(jwt.InvalidTokenError):
        jwt_supabase.verificar_identidad(token)


def test_reserva_web_usa_actor_verificado_y_rechaza_sesion_revocada(identidad, monkeypatch):
    token, *_ = identidad
    contexto = Mock(return_value={"id_usuario": 19, "rol": "CLIENTE", "id_cliente": 32})
    monkeypatch.setattr(UsuarioRepository, "obtener_contexto_sesion", contexto)
    reservar = Mock(return_value={"exito": True, "id_cita": 8, "estado_pago": "PENDIENTE"})
    monkeypatch.setattr(CitaRepository, "reservar_web", reservar)
    app = create_app()
    headers = {"Authorization": f"Bearer {token()}", "X-MiDoc-Perfil": "CLIENTE"}
    datos = {"solicitud": str(uuid4()), "idSede": 1, "idEspecialidad": 31, "idDoctor": 4,
             "fechaInicio": "2040-08-01T11:00:00-05:00", "precio": 38, "idUsuario": 999}

    with app.test_client() as cliente:
        ruta = "/api/cliente/citas/web"
        respuesta = cliente.post(ruta, headers=headers, json=datos)
        assert respuesta.status_code == 201
        assert respuesta.json["estado_pago"] == "PENDIENTE"
        assert reservar.call_args.args[0]["p_actor"] == 19
        assert contexto.call_args.args == (AUTH_ID, SESSION_ID)
        assert cliente.post(ruta, headers=headers, json={**datos, "precio": 1}).status_code == 400
        assert cliente.post(ruta, headers={**headers, "X-MiDoc-Perfil": "ADMINISTRADOR"},
                            json=datos).status_code == 403
        assert cliente.post("/api/recepcion/consultas/8/confirmar-pago",
                            headers=headers, json={}).status_code == 403
        contexto.return_value = None
        assert cliente.post(ruta, headers=headers, json=datos).status_code == 401
    reservar.assert_called_once()


def test_no_ofrece_perfil_cliente_sin_vinculo(identidad, monkeypatch):
    token, *_ = identidad
    monkeypatch.setattr(UsuarioRepository, "obtener_contexto_sesion", lambda *_: {
        "id_usuario": 19, "rol": "DOCTOR", "id_cliente": None, "id_doctor": 2,
    })
    assert SecurityService.obtener_usuario(token())["perfiles"] == ["DOCTOR"]