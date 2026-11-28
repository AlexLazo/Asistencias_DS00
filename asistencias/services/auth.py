"""Usuarios, autenticación y sesiones."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import timedelta

import pandas as pd
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from .. import security
from ..config import get_settings
from ..models import ADMIN, ROLES, Sesion, Usuario
from ..timeutil import como_utc, utc_ahora, validar_hora_hhmm
from . import auditoria

log = logging.getLogger(__name__)

MAX_INTENTOS = 5
BLOQUEO_MINUTOS = 15


@dataclass(frozen=True)
class UsuarioActual:
    """Datos del usuario en sesión (desacoplado del ORM)."""

    id: int
    usuario: str
    nombre: str
    rol: str
    hora_limite: str
    debe_cambiar_password: bool

    @property
    def es_admin(self) -> bool:
        return self.rol == ADMIN

    @classmethod
    def de(cls, u: Usuario) -> "UsuarioActual":
        return cls(u.id, u.usuario, u.nombre, u.rol, u.hora_limite, u.debe_cambiar_password)


# ── Autenticación ─────────────────────────────────────────────────────────────

def autenticar(s: Session, usuario: str, password: str) -> tuple[UsuarioActual | None, str]:
    """
    Valida credenciales. Devuelve (usuario, "") o (None, mensaje_de_error).
    No lanza excepciones para que el contador de intentos fallidos se guarde.
    """
    u = s.scalar(select(Usuario).where(func.lower(Usuario.usuario) == usuario.strip().lower()))
    ahora = utc_ahora()
    mensaje_generico = "Usuario o contraseña incorrectos."

    if u is None or not u.activo:
        return None, mensaje_generico

    bloqueo = como_utc(u.bloqueado_hasta)
    if bloqueo and bloqueo > ahora:
        minutos = int((bloqueo - ahora).total_seconds() // 60) + 1
        return None, f"Cuenta bloqueada temporalmente. Intenta en {minutos} min."

    if not security.verify_password(password, u.password_hash):
        u.intentos_fallidos += 1
        if u.intentos_fallidos >= MAX_INTENTOS:
            u.bloqueado_hasta = ahora + timedelta(minutes=BLOQUEO_MINUTOS)
            u.intentos_fallidos = 0
            auditoria.registrar(s, u.id, "cuenta_bloqueada", "usuario", u.id)
            return None, f"Demasiados intentos. Cuenta bloqueada {BLOQUEO_MINUTOS} min."
        return None, mensaje_generico

    if security.needs_rehash(u.password_hash):
        u.password_hash = security.hash_password(password)
    u.intentos_fallidos = 0
    u.bloqueado_hasta = None
    u.ultimo_login = ahora
    auditoria.registrar(s, u.id, "login", "usuario", u.id)
    return UsuarioActual.de(u), ""


def crear_sesion(s: Session, usuario_id: int, user_agent: str | None = None) -> str:
    token = security.nuevo_token()
    s.add(
        Sesion(
            token_hash=security.hash_token(token),
            usuario_id=usuario_id,
            huella=security.huella(user_agent),
            expira_en=utc_ahora() + timedelta(hours=get_settings().session_hours),
        )
    )
    return token


def validar_sesion(s: Session, token: str, user_agent: str | None = None) -> UsuarioActual | None:
    if not token:
        return None
    ses = s.get(Sesion, security.hash_token(token))
    if ses is None or ses.revocada or como_utc(ses.expira_en) <= utc_ahora():
        return None
    if ses.huella and user_agent is not None and ses.huella != security.huella(user_agent):
        return None
    u = s.get(Usuario, ses.usuario_id)
    if u is None or not u.activo:
        return None
    return UsuarioActual.de(u)


def revocar_sesion(s: Session, token: str) -> None:
    ses = s.get(Sesion, security.hash_token(token))
    if ses:
        ses.revocada = True


def revocar_sesiones_usuario(s: Session, usuario_id: int, excepto_token: str | None = None) -> None:
    q = update(Sesion).where(Sesion.usuario_id == usuario_id)
    if excepto_token:
        q = q.where(Sesion.token_hash != security.hash_token(excepto_token))
    s.execute(q.values(revocada=True))


def limpiar_sesiones_expiradas(s: Session) -> int:
    viejas = s.scalars(
        select(Sesion).where((Sesion.expira_en < utc_ahora()) | (Sesion.revocada.is_(True)))
    ).all()
    for v in viejas:
        s.delete(v)
    return len(viejas)


# ── Gestión de usuarios ───────────────────────────────────────────────────────

def listar_usuarios(s: Session) -> pd.DataFrame:
    rows = s.execute(
        select(
            Usuario.id, Usuario.usuario, Usuario.nombre, Usuario.rol,
            Usuario.hora_limite, Usuario.activo, Usuario.ultimo_login,
        ).order_by(Usuario.nombre)
    ).all()
    return pd.DataFrame(
        rows, columns=["id", "usuario", "nombre", "rol", "hora_limite", "activo", "ultimo_login"]
    )


def crear_usuario(
    s: Session,
    usuario: str,
    nombre: str,
    password: str,
    rol: str = "supervisor",
    hora_limite: str = "08:00",
    creado_por: int | None = None,
    debe_cambiar_password: bool = True,
) -> Usuario:
    usuario = usuario.strip()
    if not usuario or not nombre.strip():
        raise ValueError("Usuario y nombre son obligatorios.")
    if rol not in ROLES:
        raise ValueError(f"Rol inválido: {rol}")
    err = security.validar_password(password)
    if err:
        raise ValueError(err)
    existe = s.scalar(select(Usuario.id).where(func.lower(Usuario.usuario) == usuario.lower()))
    if existe:
        raise ValueError(f"El usuario '{usuario}' ya existe.")
    u = Usuario(
        usuario=usuario,
        nombre=nombre.strip(),
        password_hash=security.hash_password(password),
        rol=rol,
        hora_limite=validar_hora_hhmm(hora_limite),
        debe_cambiar_password=debe_cambiar_password,
    )
    s.add(u)
    s.flush()
    auditoria.registrar(s, creado_por, "crear_usuario", "usuario", u.id, {"usuario": usuario, "rol": rol})
    return u


def actualizar_usuario(
    s: Session,
    usuario_id: int,
    por: int | None,
    *,
    nombre: str | None = None,
    rol: str | None = None,
    hora_limite: str | None = None,
    activo: bool | None = None,
) -> Usuario:
    u = s.get(Usuario, usuario_id)
    if u is None:
        raise ValueError("Usuario no encontrado.")
    cambios: dict = {}
    if nombre is not None and nombre.strip() and nombre.strip() != u.nombre:
        cambios["nombre"] = u.nombre = nombre.strip()
    if hora_limite is not None:
        h = validar_hora_hhmm(hora_limite)
        if h != u.hora_limite:
            cambios["hora_limite"] = u.hora_limite = h
    if rol is not None and rol != u.rol:
        if rol not in ROLES:
            raise ValueError(f"Rol inválido: {rol}")
        if u.rol == ADMIN and _admins_activos(s) <= 1:
            raise ValueError("Debe quedar al menos un administrador activo.")
        cambios["rol"] = u.rol = rol
    if activo is not None and activo != u.activo:
        if not activo and u.rol == ADMIN and _admins_activos(s) <= 1:
            raise ValueError("Debe quedar al menos un administrador activo.")
        cambios["activo"] = u.activo = activo
        if not activo:
            revocar_sesiones_usuario(s, u.id)
    if cambios:
        auditoria.registrar(s, por, "editar_usuario", "usuario", u.id, cambios)
    return u


def _admins_activos(s: Session) -> int:
    return s.scalar(
        select(func.count()).select_from(Usuario).where(Usuario.rol == ADMIN, Usuario.activo.is_(True))
    ) or 0


def cambiar_password(
    s: Session, usuario_id: int, actual: str, nueva: str, token_actual: str | None = None
) -> None:
    u = s.get(Usuario, usuario_id)
    if u is None or not security.verify_password(actual, u.password_hash):
        raise ValueError("La contraseña actual es incorrecta.")
    if actual == nueva:
        raise ValueError("La nueva contraseña debe ser distinta a la actual.")
    err = security.validar_password(nueva)
    if err:
        raise ValueError(err)
    u.password_hash = security.hash_password(nueva)
    u.debe_cambiar_password = False
    revocar_sesiones_usuario(s, u.id, excepto_token=token_actual)
    auditoria.registrar(s, u.id, "cambiar_password", "usuario", u.id)


def restablecer_password(s: Session, usuario_id: int, por: int) -> str:
    """El admin genera una contraseña temporal; el usuario debe cambiarla al entrar."""
    u = s.get(Usuario, usuario_id)
    if u is None:
        raise ValueError("Usuario no encontrado.")
    temporal = security.password_temporal()
    u.password_hash = security.hash_password(temporal)
    u.debe_cambiar_password = True
    u.intentos_fallidos = 0
    u.bloqueado_hasta = None
    revocar_sesiones_usuario(s, u.id)
    auditoria.registrar(s, por, "restablecer_password", "usuario", u.id)
    return temporal


def asegurar_admin_inicial(s: Session) -> str | None:
    """
    Si no existe ningún usuario, crea el administrador inicial.
    Usa ADMIN_USER / ADMIN_PASSWORD; si no están definidos genera una
    contraseña aleatoria que se escribe en el log del servidor.
    Devuelve la contraseña generada (o None).
    """
    if s.scalar(select(func.count()).select_from(Usuario)):
        return None
    cfg = get_settings()
    usuario = cfg.admin_user or "admin"
    generada = None
    password = cfg.admin_password
    if not password or security.validar_password(password):
        generada = password = security.password_temporal() + "9a"
    crear_usuario(
        s, usuario, cfg.admin_name, password, rol=ADMIN,
        hora_limite=cfg.hora_limite_default, debe_cambiar_password=True,
    )
    if generada:
        log.warning(
            "Administrador inicial creado. Usuario: %s  Contraseña temporal: %s  "
            "(cámbiala al ingresar o define ADMIN_PASSWORD)", usuario, generada,
        )
    return generada
