"""Contraseñas y sesiones, solo con la librería estándar de Python."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import secrets
import time

ITERACIONES = 240_000
DURACION_SESION = 12 * 60 * 60

# Sin BIBLIOVES_SECRETO las sesiones se cierran al reiniciar el servidor.
_SECRETO = (os.getenv("BIBLIOVES_SECRETO") or secrets.token_hex(32)).encode()


def hash_clave(clave: str) -> str:
    if len(clave) < 6:
        raise ValueError("La contraseña debe tener al menos 6 caracteres")
    sal = secrets.token_hex(16)
    h = hashlib.pbkdf2_hmac("sha256", clave.encode(), sal.encode(), ITERACIONES).hex()
    return f"pbkdf2_sha256${ITERACIONES}${sal}${h}"


def verificar_clave(clave: str, guardado: str) -> bool:
    try:
        _, iteraciones, sal, h = guardado.split("$")
    except ValueError:
        return False
    calculado = hashlib.pbkdf2_hmac("sha256", clave.encode(), sal.encode(), int(iteraciones)).hex()
    return hmac.compare_digest(calculado, h)


def _b64(datos: bytes) -> str:
    return base64.urlsafe_b64encode(datos).rstrip(b"=").decode()


def _firma(cuerpo: str) -> str:
    return _b64(hmac.new(_SECRETO, cuerpo.encode(), hashlib.sha256).digest())


def crear_token(usuario: str, rol: str, ahora: float | None = None) -> str:
    vence = int((ahora or time.time()) + DURACION_SESION)
    cuerpo = _b64(json.dumps({"u": usuario, "r": rol, "v": vence}).encode())
    return f"{cuerpo}.{_firma(cuerpo)}"


def leer_token(token: str, ahora: float | None = None) -> dict | None:
    """Devuelve {"u", "r", "v"} si el token es auténtico y no venció; si no, None."""
    try:
        cuerpo, firma = token.split(".")
    except ValueError:
        return None
    if not hmac.compare_digest(firma, _firma(cuerpo)):
        return None
    datos = json.loads(base64.urlsafe_b64decode(cuerpo + "=" * (-len(cuerpo) % 4)))
    if datos["v"] < (ahora or time.time()):
        return None
    return datos
