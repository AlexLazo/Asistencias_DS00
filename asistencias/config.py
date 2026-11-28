"""
Configuración leída de variables de entorno.

Variables soportadas:
  DATABASE_URL          URL de SQLAlchemy. Railway entrega `postgresql://...`;
                        se adapta automáticamente al driver psycopg 3.
                        Por defecto: SQLite en el volumen de Railway
                        (RAILWAY_VOLUME_MOUNT_PATH) o en ./data/asistencias_v5.db
  APP_TZ                Zona horaria IANA (por defecto America/El_Salvador)
  SESSION_HOURS         Duración de la sesión en horas (por defecto 12)
  ADMIN_USER            Usuario administrador inicial (solo si no hay usuarios)
  ADMIN_PASSWORD        Contraseña del administrador inicial
  ADMIN_NAME            Nombre visible del administrador inicial
  HORA_LIMITE_DEFAULT   Hora límite por defecto HH:MM (por defecto 08:00)
  DATABASE_PATH         (v4) Ruta de la base SQLite de la versión anterior. Si
                        existe y la base nueva está vacía, se importa sola.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


def normalizar_database_url(url: str) -> str:
    """Adapta URLs de Postgres (Railway/Heroku) al driver psycopg 3."""
    url = url.strip()
    if url.startswith("postgres://"):
        url = "postgresql://" + url[len("postgres://"):]
    if url.startswith("postgresql://"):
        url = "postgresql+psycopg://" + url[len("postgresql://"):]
    return url


@dataclass(frozen=True)
class Settings:
    database_url: str
    app_tz: str = "America/El_Salvador"
    session_hours: int = 12
    admin_user: str | None = None
    admin_password: str | None = None
    admin_name: str = "Administrador"
    hora_limite_default: str = "08:00"

    @property
    def es_sqlite(self) -> bool:
        return self.database_url.startswith("sqlite")


def _default_sqlite_url() -> str:
    """
    Sin DATABASE_URL se usa SQLite. Si el servicio de Railway tiene un volumen
    montado, la base se guarda ahí para que sobreviva a los despliegues.
    El nombre es distinto al de la v4 para no chocar con su archivo.
    """
    volumen = os.getenv("RAILWAY_VOLUME_MOUNT_PATH")
    data_dir = Path(volumen) if volumen else BASE_DIR / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    return f"sqlite:///{data_dir / 'asistencias_v5.db'}"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    url = os.getenv("DATABASE_URL") or _default_sqlite_url()
    return Settings(
        database_url=normalizar_database_url(url),
        app_tz=os.getenv("APP_TZ", "America/El_Salvador"),
        session_hours=int(os.getenv("SESSION_HOURS", "12")),
        admin_user=os.getenv("ADMIN_USER") or None,
        admin_password=os.getenv("ADMIN_PASSWORD") or None,
        admin_name=os.getenv("ADMIN_NAME", "Administrador"),
        hora_limite_default=os.getenv("HORA_LIMITE_DEFAULT", "08:00"),
    )
