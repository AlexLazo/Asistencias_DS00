"""Hash de contraseñas (bcrypt) y tokens de sesión."""

from __future__ import annotations

import hashlib
import hmac
import secrets

import bcrypt

LEGACY_PREFIX = "sha256$"
PASSWORD_MIN = 8


def hash_password(password: str) -> str:
    # bcrypt solo usa los primeros 72 bytes; se trunca explícitamente.
    pw = password.encode("utf-8")[:72]
    return bcrypt.hashpw(pw, bcrypt.gensalt(rounds=12)).decode("ascii")


def verify_password(password: str, stored: str) -> bool:
    """Verifica bcrypt o el formato heredado SHA-256 sin sal."""
    if not stored:
        return False
    if stored.startswith(LEGACY_PREFIX):
        legacy = hashlib.sha256(password.encode("utf-8")).hexdigest()
        return hmac.compare_digest(legacy, stored[len(LEGACY_PREFIX):])
    try:
        return bcrypt.checkpw(password.encode("utf-8")[:72], stored.encode("ascii"))
    except ValueError:
        return False


def needs_rehash(stored: str) -> bool:
    return stored.startswith(LEGACY_PREFIX)


def validar_password(password: str) -> str | None:
    """Devuelve un mensaje de error o None si la contraseña es aceptable."""
    if len(password) < PASSWORD_MIN:
        return f"La contraseña debe tener al menos {PASSWORD_MIN} caracteres."
    if password.isdigit() or password.isalpha():
        return "La contraseña debe combinar letras y números."
    return None


def nuevo_token() -> str:
    return secrets.token_urlsafe(32)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def huella(user_agent: str | None) -> str:
    """Huella del navegador para atar la sesión al dispositivo que la creó."""
    return hashlib.sha256((user_agent or "").encode("utf-8")).hexdigest()


def password_temporal() -> str:
    return secrets.token_urlsafe(9)
