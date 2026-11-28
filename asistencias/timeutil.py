"""
Única fuente de fecha/hora del sistema.

Nunca usar date.today(), datetime.now() ni date('now') de SQL directamente:
el servidor corre en UTC y El Salvador está en UTC-6.
"""

from __future__ import annotations

from datetime import date, datetime, time, timezone
from zoneinfo import ZoneInfo

from .config import get_settings


def tz() -> ZoneInfo:
    return ZoneInfo(get_settings().app_tz)


def ahora() -> datetime:
    """Fecha y hora local (con zona horaria)."""
    return datetime.now(tz())


def hoy() -> date:
    """Fecha local de hoy."""
    return ahora().date()


def utc_ahora() -> datetime:
    return datetime.now(timezone.utc)


def como_utc(dt: datetime | None) -> datetime | None:
    """SQLite devuelve datetimes sin zona; se asume que están en UTC."""
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def parse_hora(valor) -> time:
    """
    Convierte 'HH:MM', 'HH:MM:SS', time o datetime en time (sin microsegundos).
    Lanza ValueError si el formato no es válido.
    """
    if isinstance(valor, datetime):
        return valor.time().replace(microsecond=0)
    if isinstance(valor, time):
        return valor.replace(microsecond=0, tzinfo=None)
    raw = str(valor).strip()
    for fmt in ("%H:%M:%S", "%H:%M"):
        try:
            return datetime.strptime(raw, fmt).time()
        except ValueError:
            continue
    raise ValueError(f"Hora inválida: '{valor}'. Usa HH:MM (ej: 07:30)")


def validar_hora_hhmm(valor: str) -> str:
    """Valida y normaliza una hora límite a 'HH:MM'."""
    return parse_hora(valor).strftime("%H:%M")
