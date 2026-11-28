"""
Modelo de datos (SQLAlchemy 2). Compatible con SQLite y PostgreSQL.

Cambios importantes respecto a la versión anterior:
  * `empleados` se actualiza por DUI (upsert). Nunca se borran filas, así el
    historial de asistencias no queda huérfano al recargar el HC.
  * `asistencias.estado` admite 'presente', 'tardanza' y 'justificado'
    (incapacidad, vacaciones, permiso...). Las ausencias se calculan contra
    el calendario laboral.
  * Se guarda la hora límite aplicada y el origen de cada registro.
  * Usuarios con rol (admin / supervisor), contraseñas bcrypt, bloqueo por
    intentos fallidos y sesiones revocables en servidor.
  * Bitácora de auditoría para toda acción que modifica datos.
"""

from __future__ import annotations

from datetime import date, datetime, time

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    Time,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

from .timeutil import utc_ahora

# Estados de asistencia
PRESENTE = "presente"
TARDANZA = "tardanza"
JUSTIFICADO = "justificado"
ESTADOS = (PRESENTE, TARDANZA, JUSTIFICADO)

MOTIVOS_JUSTIFICACION = ("incapacidad", "vacaciones", "permiso", "otro")

# Roles
ADMIN = "admin"
SUPERVISOR = "supervisor"
ROLES = (ADMIN, SUPERVISOR)

# Dimensiones de reglas de horario
DIM_RUTA = "ruta"
DIM_SUPERVISOR_HC = "supervisor_hc"
DIMENSIONES_HORARIO = (DIM_RUTA, DIM_SUPERVISOR_HC)


class Base(DeclarativeBase):
    pass


class Usuario(Base):
    __tablename__ = "usuarios"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    usuario: Mapped[str] = mapped_column(String(60), unique=True, nullable=False)
    nombre: Mapped[str] = mapped_column(String(120), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    rol: Mapped[str] = mapped_column(String(20), nullable=False, default=SUPERVISOR)
    hora_limite: Mapped[str] = mapped_column(String(5), nullable=False, default="08:00")
    activo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    debe_cambiar_password: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    intentos_fallidos: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    bloqueado_hasta: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    ultimo_login: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_ahora)

    @property
    def es_admin(self) -> bool:
        return self.rol == ADMIN


class Sesion(Base):
    __tablename__ = "sesiones"

    # Se guarda el hash del token, nunca el token en claro.
    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    usuario_id: Mapped[int] = mapped_column(
        ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False, index=True
    )
    huella: Mapped[str] = mapped_column(String(64), nullable=False, default="")
    creada_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_ahora)
    expira_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    revocada: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    usuario: Mapped[Usuario] = relationship()


class Empleado(Base):
    __tablename__ = "empleados"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    dui: Mapped[str] = mapped_column(String(9), unique=True, nullable=False)
    nombre: Mapped[str] = mapped_column(String(160), nullable=False)
    ruta: Mapped[str] = mapped_column(String(80), nullable=False, default="")
    tipo_ruta: Mapped[str] = mapped_column(String(80), nullable=False, default="")
    posicion: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    contratista: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    supervisor_hc: Mapped[str] = mapped_column(String(160), nullable=False, default="")
    pin: Mapped[str | None] = mapped_column(String(20), index=True)
    activo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_ahora)
    actualizado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_ahora, onupdate=utc_ahora
    )

    __table_args__ = (
        Index("ix_empleados_activo_ruta", "activo", "ruta"),
        Index("ix_empleados_supervisor_hc", "supervisor_hc"),
    )


class Asistencia(Base):
    __tablename__ = "asistencias"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    empleado_id: Mapped[int] = mapped_column(
        ForeignKey("empleados.id", ondelete="RESTRICT"), nullable=False
    )
    fecha: Mapped[date] = mapped_column(Date, nullable=False)
    hora_entrada: Mapped[time | None] = mapped_column(Time)
    estado: Mapped[str] = mapped_column(String(20), nullable=False)
    motivo: Mapped[str | None] = mapped_column(String(30))
    observaciones: Mapped[str | None] = mapped_column(Text)
    hora_limite_aplicada: Mapped[str | None] = mapped_column(String(5))
    origen: Mapped[str] = mapped_column(String(20), nullable=False, default="actual")
    registrado_por: Mapped[int | None] = mapped_column(
        ForeignKey("usuarios.id", ondelete="SET NULL")
    )
    registrado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_ahora)

    empleado: Mapped[Empleado] = relationship()

    __table_args__ = (
        UniqueConstraint("empleado_id", "fecha", name="uq_asistencia_empleado_fecha"),
        Index("ix_asistencias_fecha_estado", "fecha", "estado"),
    )


class HorarioRegla(Base):
    """Hora límite específica para una ruta o un supervisor del HC."""

    __tablename__ = "horarios"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    dimension: Mapped[str] = mapped_column(String(20), nullable=False)
    valor: Mapped[str] = mapped_column(String(160), nullable=False)
    hora_limite: Mapped[str] = mapped_column(String(5), nullable=False)

    __table_args__ = (UniqueConstraint("dimension", "valor", name="uq_horario_dim_valor"),)


class Feriado(Base):
    __tablename__ = "feriados"

    fecha: Mapped[date] = mapped_column(Date, primary_key=True)
    descripcion: Mapped[str] = mapped_column(String(160), nullable=False, default="")


class Parametro(Base):
    __tablename__ = "parametros"

    clave: Mapped[str] = mapped_column(String(60), primary_key=True)
    valor: Mapped[str] = mapped_column(Text, nullable=False)


class Auditoria(Base):
    __tablename__ = "auditoria"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    fecha_hora: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_ahora, index=True
    )
    usuario_id: Mapped[int | None] = mapped_column(ForeignKey("usuarios.id", ondelete="SET NULL"))
    accion: Mapped[str] = mapped_column(String(60), nullable=False)
    entidad: Mapped[str] = mapped_column(String(40), nullable=False, default="")
    entidad_id: Mapped[str | None] = mapped_column(String(40))
    detalle: Mapped[str | None] = mapped_column(Text)
