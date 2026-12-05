"""Autenticación de prueba y resolución del rol (Informe 3, Tabla 16; especificación p. 12).

Dos modos:
- Acceso autenticado de prueba: POST /api/auth/login con una cuenta ficticia (contraseña con hash
  bcrypt en la tabla usuario) devuelve un token firmado con vencimiento. Con el token, el servidor
  toma el rol de la sesión y IGNORA cualquier rol declarado por el cliente (cabecera X-Rol).
- Demostración abierta (SIGHA_MODO_DEMO=1, por defecto): sin token, el rol se toma del selector
  (cabecera X-Rol). Demuestra roles, no identidad. Con SIGHA_MODO_DEMO=0 se exige iniciar sesión.
"""
import os
import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional

import bcrypt
import jwt
from fastapi import Header, HTTPException, status

ALGORITMO = "HS256"
DURACION_HORAS = 8
# Clave de firma: se toma de SIGHA_JWT_SECRET. Si no existe se genera una aleatoria al iniciar
# (válida mientras el proceso viva). Nunca se guarda en el repositorio.
_CLAVE = os.environ.get("SIGHA_JWT_SECRET") or secrets.token_urlsafe(48)

ROLES_VALIDOS = {
    "director_escuela", "unidad_prestadora", "coordinador_s2", "autoridad_s3",
    "politica_s5", "auditor_s3_star", "usuario_consulta",
}


def modo_demo() -> bool:
    return os.environ.get("SIGHA_MODO_DEMO", "1") != "0"


def verificar_contrasena(contrasena: str, hash_guardado: str) -> bool:
    try:
        return bcrypt.checkpw(contrasena.encode("utf-8"), hash_guardado.encode("utf-8"))
    except ValueError:
        return False


def emitir_token(username: str, rol: str, alias: str) -> str:
    exp = datetime.now(timezone.utc) + timedelta(hours=DURACION_HORAS)
    return jwt.encode({"sub": username, "rol": rol, "alias": alias, "exp": exp}, _CLAVE, algorithm=ALGORITMO)


def leer_token(token: str) -> dict:
    try:
        return jwt.decode(token, _CLAVE, algorithms=[ALGORITMO])
    except jwt.ExpiredSignatureError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "La sesión expiró: vuelva a iniciar sesión.")
    except jwt.InvalidTokenError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Token de sesión inválido.")


def sesion_actual(authorization: Optional[str] = Header(default=None)) -> Optional[dict]:
    if authorization and authorization.lower().startswith("bearer "):
        return leer_token(authorization.split(" ", 1)[1].strip())
    return None


def rol_actual(authorization: Optional[str] = Header(default=None),
               x_rol: Optional[str] = Header(default=None, alias="X-Rol")) -> Optional[str]:
    """Rol efectivo de la petición. Con sesión autenticada manda el token; X-Rol se ignora."""
    sesion = sesion_actual(authorization)
    if sesion:
        return sesion["rol"]
    if modo_demo():
        return x_rol if x_rol in ROLES_VALIDOS else None
    return None
