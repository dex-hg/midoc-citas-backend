from functools import lru_cache
from uuid import UUID

import jwt

from app.config.supabase import SUPABASE_URL, get_supabase

ALGORITMOS_JWKS = ("ES256", "RS256")
CLAIMS = ["iss", "aud", "exp", "sub", "session_id", "role"]


@lru_cache(maxsize=4)
def cliente_jwks(emisor):
    return jwt.PyJWKClient(
        f"{emisor}/.well-known/jwks.json",
        lifespan=300,
        timeout=5,
    )


def verificar_identidad(token, usuario_verificado=None):
    if len(token) > 8192:
        raise jwt.InvalidTokenError("Token demasiado largo")

    emisor = f"{SUPABASE_URL.rstrip('/')}/auth/v1"
    cabecera = jwt.get_unverified_header(token)
    algoritmo = cabecera.get("alg")
    opciones = {"require": CLAIMS}

    if algoritmo in ALGORITMOS_JWKS:
        kid = cabecera.get("kid")
        if not isinstance(kid, str) or not kid:
            raise jwt.InvalidTokenError("Clave ausente")
        clave = cliente_jwks(emisor).get_signing_key_from_jwt(token)
        if clave.algorithm_name != algoritmo:
            raise jwt.InvalidTokenError("Algoritmo incompatible")
        datos = jwt.decode(
            token, clave.key, algorithms=[algoritmo],
            issuer=emisor, audience="authenticated", options=opciones,
        )
    elif algoritmo == "HS256":
        # GoTrue verifica la firma con la clave simétrica del proyecto.
        # Los claims se usan únicamente después de esa verificación.
        usuario = usuario_verificado
        if usuario is None:
            usuario = get_supabase().auth.get_user(token).user
        datos = jwt.decode(
            token,
            options={
                **opciones, "verify_signature": False,
                "verify_exp": True, "verify_nbf": True,
                "verify_iss": True, "verify_aud": True,
            },
            issuer=emisor, audience="authenticated",
        )
        if not usuario or str(usuario.id) != datos["sub"]:
            raise jwt.InvalidTokenError("Identidad incompatible")
    else:
        raise jwt.InvalidAlgorithmError("Algoritmo no permitido")

    if datos["role"] != "authenticated":
        raise jwt.InvalidTokenError("Rol de autenticación inválido")
    try:
        return str(UUID(datos["sub"])), str(UUID(datos["session_id"]))
    except (TypeError, ValueError, AttributeError) as error:
        raise jwt.InvalidTokenError("Identidad inválida") from error
