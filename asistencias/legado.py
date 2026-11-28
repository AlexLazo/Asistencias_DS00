"""
Importa datos de la versión anterior (v2–v4) al esquema nuevo, desde:
  * la base SQLite (`asistencias.db`), o
  * el "respaldo Excel" que genera la v4 en Configuración → Base de datos.

Ambas importaciones son idempotentes: se pueden ejecutar varias veces sin
duplicar datos.
  * Usuarios: se conservan las contraseñas (formato SHA-256 heredado que se
    convierte a bcrypt en el primer inicio de sesión). El primer usuario pasa
    a ser administrador. La contraseña por defecto 'sv2024' obliga a cambiarla.
  * Empleados: se emparejan por DUI.
  * Asistencias: se emparejan por (empleado, fecha); se omiten las existentes.
"""

from __future__ import annotations

import hashlib
import logging
import os
import sqlite3
from dataclasses import dataclass
from datetime import date

import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import ADMIN, SUPERVISOR, Asistencia, Empleado, Usuario
from .security import LEGACY_PREFIX
from .services import auditoria
from .services.empleados import normalizar_dui, normalizar_pin
from .timeutil import parse_hora, validar_hora_hhmm

_HASH_DEFAULT = hashlib.sha256(b"sv2024").hexdigest()
log = logging.getLogger(__name__)


@dataclass
class ResultadoLegado:
    usuarios: int = 0
    empleados_nuevos: int = 0
    empleados_existentes: int = 0
    asistencias: int = 0
    asistencias_omitidas: int = 0

    def __str__(self) -> str:
        return (
            f"Usuarios importados: {self.usuarios} · Empleados nuevos: {self.empleados_nuevos} "
            f"(ya existían: {self.empleados_existentes}) · Asistencias: {self.asistencias} "
            f"(omitidas: {self.asistencias_omitidas})"
        )


def importar(s: Session, ruta_sqlite: str) -> ResultadoLegado:
    src = sqlite3.connect(f"file:{ruta_sqlite}?mode=ro", uri=True)
    src.row_factory = sqlite3.Row
    res = ResultadoLegado()
    try:
        mapa_usuarios = _usuarios(s, src, res)
        mapa_empleados = _empleados(s, src, res)
        _asistencias(s, src, res, mapa_usuarios, mapa_empleados)
    finally:
        src.close()
    auditoria.registrar(s, None, "importar_legado", "sistema", None, str(res))
    return res


def es_base_v4(ruta: str) -> bool:
    try:
        src = sqlite3.connect(f"file:{ruta}?mode=ro", uri=True)
        try:
            tablas = {r[0] for r in src.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        finally:
            src.close()
    except sqlite3.Error:
        return False
    return {"supervisores", "empleados", "asistencias"} <= tablas


def importar_automatico(s: Session) -> ResultadoLegado | None:
    """
    Rescate al arrancar: si la v4 guardaba su base en DATABASE_PATH (p. ej. un
    volumen de Railway) y la base nueva no tiene empleados, la importa.
    """
    ruta = os.getenv("DATABASE_PATH")
    if not ruta or not os.path.isfile(ruta) or not es_base_v4(ruta):
        return None
    if s.scalar(select(Empleado.id).limit(1)) is not None:
        return None
    res = importar(s, ruta)
    log.warning("Datos de la versión anterior importados desde %s: %s", ruta, res)
    return res


def _cols(src, tabla) -> set[str]:
    return {r[1] for r in src.execute(f"PRAGMA table_info({tabla})")}


def _usuarios(s: Session, src, res: ResultadoLegado) -> dict[int, int]:
    mapa: dict[int, int] = {}
    hay_admin = s.scalar(select(Usuario.id).where(Usuario.rol == ADMIN)) is not None
    for i, r in enumerate(src.execute("SELECT * FROM supervisores ORDER BY id")):
        existente = s.scalar(select(Usuario).where(Usuario.usuario == r["usuario"]))
        if existente:
            mapa[r["id"]] = existente.id
            continue
        try:
            hora = validar_hora_hhmm(r["hora_limite"])
        except ValueError:
            hora = "08:00"
        u = Usuario(
            usuario=r["usuario"],
            nombre=r["nombre"],
            password_hash=LEGACY_PREFIX + r["contrasena"],
            rol=ADMIN if (i == 0 and not hay_admin) else SUPERVISOR,
            hora_limite=hora,
            activo=bool(r["activo"]),
            debe_cambiar_password=r["contrasena"] == _HASH_DEFAULT,
        )
        s.add(u)
        s.flush()
        mapa[r["id"]] = u.id
        res.usuarios += 1
    return mapa


def _empleados(s: Session, src, res: ResultadoLegado) -> dict[int, int]:
    mapa: dict[int, int] = {}
    tiene_sup = "supervisor" in _cols(src, "empleados")
    existentes = {e.dui: e for e in s.scalars(select(Empleado)).all()}
    for r in src.execute("SELECT * FROM empleados"):
        dui = normalizar_dui(r["dui"])
        if not dui:
            continue
        e = existentes.get(dui)
        if e:
            res.empleados_existentes += 1
        else:
            e = Empleado(
                dui=dui,
                nombre=(r["nombre"] or "Sin nombre").strip(),
                ruta=(r["ruta"] or "").strip(),
                tipo_ruta=(r["tipo_ruta"] or "").strip(),
                posicion=(r["posicion"] or "").strip(),
                contratista=(r["contratista"] or "").strip(),
                supervisor_hc=((r["supervisor"] if tiene_sup else "") or "").strip(),
                pin=normalizar_pin(r["pin"]),
                activo=bool(r["activo"]),
            )
            s.add(e)
            s.flush()
            existentes[dui] = e
            res.empleados_nuevos += 1
        mapa[r["id"]] = e.id
    return mapa


def _asistencias(s, src, res, mapa_usuarios, mapa_empleados) -> None:
    ya = set(s.execute(select(Asistencia.empleado_id, Asistencia.fecha)).all())
    limites = {r["id"]: r["hora_limite"] for r in src.execute("SELECT id, hora_limite FROM supervisores")}
    for r in src.execute("SELECT * FROM asistencias ORDER BY fecha, id"):
        emp_id = mapa_empleados.get(r["empleado_id"])
        if emp_id is None:
            res.asistencias_omitidas += 1  # registro huérfano en la base vieja
            continue
        fecha = date.fromisoformat(r["fecha"])
        if (emp_id, fecha) in ya:
            res.asistencias_omitidas += 1
            continue
        estado = r["estado"] if r["estado"] in ("presente", "tardanza") else "presente"
        s.add(Asistencia(
            empleado_id=emp_id,
            fecha=fecha,
            hora_entrada=parse_hora(r["hora_entrada"]),
            estado=estado,
            observaciones=r["observaciones"],
            hora_limite_aplicada=limites.get(r["supervisor_id"]),
            origen="legado",
            registrado_por=mapa_usuarios.get(r["supervisor_id"]),
        ))
        ya.add((emp_id, fecha))
        res.asistencias += 1


# ── Respaldo Excel de la v4 ───────────────────────────────────────────────────

def _txt(v) -> str:
    return "" if v is None or pd.isna(v) else str(v).strip()


def es_respaldo_v4(hojas: dict) -> bool:
    asis = hojas.get("Asistencias")
    return asis is not None and {"dui", "fecha", "hora_entrada", "estado"} <= set(asis.columns)


def importar_respaldo_excel(s: Session, fuente) -> ResultadoLegado:
    """
    Importa el respaldo Excel de la v4 (hojas `Empleados` y `Asistencias`).
    Empleados y asistencias se emparejan por DUI; los usuarios no vienen en
    el respaldo, así que los registros quedan sin "registrado por".
    """
    hojas = pd.read_excel(fuente, sheet_name=None, dtype=str)
    if not es_respaldo_v4(hojas):
        raise ValueError("El archivo no parece un respaldo de la versión anterior "
                         "(falta la hoja 'Asistencias' con dui, fecha, hora_entrada y estado).")
    res = ResultadoLegado()
    existentes = {e.dui: e for e in s.scalars(select(Empleado)).all()}

    def asegurar_empleado(r: dict, activo: bool = True) -> Empleado | None:
        dui = normalizar_dui(r.get("dui"))
        if not dui:
            return None
        e = existentes.get(dui)
        if e is not None:
            return e
        e = Empleado(
            dui=dui,
            nombre=_txt(r.get("nombre")) or "Sin nombre",
            ruta=_txt(r.get("ruta")),
            tipo_ruta=_txt(r.get("tipo_ruta")),
            posicion=_txt(r.get("posicion")),
            contratista=_txt(r.get("contratista")),
            supervisor_hc=_txt(r.get("supervisor")),
            pin=normalizar_pin(r.get("pin")),
            activo=activo,
        )
        s.add(e)
        s.flush()
        existentes[dui] = e
        res.empleados_nuevos += 1
        return e

    emp_hoja = hojas.get("Empleados")
    if emp_hoja is not None and "dui" in emp_hoja.columns:
        for r in emp_hoja.to_dict("records"):
            antes = res.empleados_nuevos
            activo = _txt(r.get("activo")) not in ("0", "0.0", "False", "false")
            if asegurar_empleado(r, activo) is not None and res.empleados_nuevos == antes:
                res.empleados_existentes += 1

    ya = set(s.execute(select(Asistencia.empleado_id, Asistencia.fecha)).all())
    for r in hojas["Asistencias"].to_dict("records"):
        if not _txt(r.get("hora_entrada")):
            continue  # filas sin registro
        e = asegurar_empleado(r)
        try:
            fecha = date.fromisoformat(_txt(r.get("fecha"))[:10])
            hora = parse_hora(_txt(r.get("hora_entrada")))
        except ValueError:
            e = None
        if e is None:
            res.asistencias_omitidas += 1
            continue
        if (e.id, fecha) in ya:
            res.asistencias_omitidas += 1
            continue
        estado = _txt(r.get("estado"))
        s.add(Asistencia(
            empleado_id=e.id, fecha=fecha, hora_entrada=hora,
            estado=estado if estado in ("presente", "tardanza") else "presente",
            origen="legado",
        ))
        ya.add((e.id, fecha))
        res.asistencias += 1
    auditoria.registrar(s, None, "importar_respaldo_v4", "sistema", None, str(res))
    return res
