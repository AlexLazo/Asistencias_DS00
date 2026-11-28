"""Empleados e importación del HEADCOUNT (HC)."""

from __future__ import annotations

from dataclasses import dataclass, field

import pandas as pd
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from ..models import Empleado
from . import auditoria

CAMPOS_EDITABLES = ("nombre", "ruta", "tipo_ruta", "posicion", "contratista", "supervisor_hc", "dui", "pin")
CAMPOS_HC = ("nombre", "ruta", "tipo_ruta", "posicion", "contratista", "supervisor_hc", "pin")

# Alias de columnas reconocidas en el Excel (en minúsculas, sin espacios extra)
ALIAS_COLUMNAS = {
    "nombre": ("nombre completo empleado", "nombre completo", "nombre", "name"),
    "ruta": ("ruta", "route"),
    "tipo_ruta": ("tipo de ruta", "tipo_ruta", "tipo ruta"),
    "posicion": ("puesto", "posicion", "posición", "position", "cargo"),
    "contratista": ("contratista", "contractor", "empresa"),
    "dui": ("dui",),
    "estatus": ("estatus", "status", "estado"),
    "pin": ("pin",),
    "supervisor_hc": ("nombre - supervisor", "supervisor", "jefe", "encargado"),
}
OBLIGATORIAS = ("nombre", "ruta", "contratista", "dui")


# ── Normalización ─────────────────────────────────────────────────────────────

def _texto(v) -> str:
    if v is None or (isinstance(v, float) and pd.isna(v)) or pd.isna(v):
        return ""
    s = str(v).strip()
    return "" if s.lower() in ("nan", "none") else s


def _sin_decimal(s: str) -> str:
    """'61859412.0' → '61859412' (Excel convierte números a float)."""
    if s.endswith(".0") and s[:-2].isdigit():
        return s[:-2]
    return s


def normalizar_dui(raw) -> str | None:
    """Devuelve el DUI como 9 dígitos o None si no es válido."""
    s = _sin_decimal(_texto(raw)).replace("-", "").replace(" ", "")
    if not s.isdigit() or len(s) > 9:
        return None
    return s.zfill(9)


def normalizar_pin(raw) -> str | None:
    s = _sin_decimal(_texto(raw))
    return s or None


def formatear_dui(dui: str) -> str:
    return f"{dui[:8]}-{dui[8:]}" if dui and len(dui) == 9 else (dui or "")


# ── Lectura del HC ────────────────────────────────────────────────────────────

@dataclass
class LecturaHC:
    filas: pd.DataFrame                          # filas ACTIVO normalizadas
    duis_inactivos: set[str] = field(default_factory=set)
    omitidos: list[dict] = field(default_factory=list)
    columnas_faltantes: list[str] = field(default_factory=list)


def leer_hc(fuente) -> LecturaHC:
    """Lee el Excel del HC (ruta o archivo subido) y normaliza las filas."""
    df = pd.read_excel(fuente, dtype=str)
    cmap = {str(c).strip().lower(): c for c in df.columns}

    def col(campo):
        for alias in ALIAS_COLUMNAS[campo]:
            if alias in cmap:
                return cmap[alias]
        return None

    cols = {campo: col(campo) for campo in ALIAS_COLUMNAS}
    faltantes = [c.upper() for c in OBLIGATORIAS if cols[c] is None]
    if faltantes:
        return LecturaHC(pd.DataFrame(), columnas_faltantes=faltantes)

    filas, omitidos, inactivos, vistos = [], [], set(), set()
    for i, r in df.iterrows():
        fila_excel = int(i) + 2  # +1 encabezado, +1 base 1
        nombre = _texto(r[cols["nombre"]])
        dui = normalizar_dui(r[cols["dui"]])
        estatus = _texto(r[cols["estatus"]]).upper() if cols["estatus"] else "ACTIVO"

        if not nombre and not _texto(r[cols["dui"]]):
            continue  # fila vacía
        if dui is None:
            omitidos.append({"fila": fila_excel, "nombre": nombre, "motivo": "DUI vacío o inválido"})
            continue
        if estatus != "ACTIVO":
            inactivos.add(dui)
            continue
        if dui in vistos:
            omitidos.append({"fila": fila_excel, "nombre": nombre, "motivo": f"DUI {dui} duplicado en el archivo"})
            continue
        vistos.add(dui)
        filas.append({
            "dui": dui,
            "nombre": nombre or "Sin nombre",
            "ruta": _texto(r[cols["ruta"]]),
            "tipo_ruta": _texto(r[cols["tipo_ruta"]]) if cols["tipo_ruta"] else "",
            "posicion": _texto(r[cols["posicion"]]) if cols["posicion"] else "",
            "contratista": _texto(r[cols["contratista"]]),
            "supervisor_hc": _texto(r[cols["supervisor_hc"]]) if cols["supervisor_hc"] else "",
            "pin": normalizar_pin(r[cols["pin"]]) if cols["pin"] else None,
        })
    return LecturaHC(pd.DataFrame(filas), inactivos - vistos, omitidos)


# ── Plan de importación (upsert por DUI) ──────────────────────────────────────

@dataclass
class PlanImportacion:
    nuevos: list[dict] = field(default_factory=list)
    actualizados: list[tuple[int, str, dict]] = field(default_factory=list)  # (id, nombre, cambios)
    reactivados: list[tuple[int, str]] = field(default_factory=list)
    desactivados: list[tuple[int, str]] = field(default_factory=list)
    sin_cambios: int = 0
    omitidos: list[dict] = field(default_factory=list)

    def resumen(self) -> str:
        return (
            f"{len(self.nuevos)} nuevos · {len(self.actualizados)} actualizados · "
            f"{len(self.reactivados)} reactivados · {len(self.desactivados)} desactivados · "
            f"{self.sin_cambios} sin cambios · {len(self.omitidos)} omitidos"
        )


def planificar_importacion(s: Session, lectura: LecturaHC, desactivar_ausentes: bool = True) -> PlanImportacion:
    """
    Compara el HC con la base sin modificar nada.
    Los empleados existentes se identifican por DUI, así conservan su ID y su
    historial de asistencias.
    """
    plan = PlanImportacion(omitidos=list(lectura.omitidos))
    existentes = {e.dui: e for e in s.scalars(select(Empleado)).all()}
    en_hc = set()

    for fila in lectura.filas.to_dict("records") if not lectura.filas.empty else []:
        dui = fila["dui"]
        en_hc.add(dui)
        e = existentes.get(dui)
        if e is None:
            plan.nuevos.append(fila)
            continue
        cambios = {c: fila[c] for c in CAMPOS_HC if (getattr(e, c) or None) != (fila[c] or None)}
        if not e.activo:
            plan.reactivados.append((e.id, e.nombre))
        if cambios:
            plan.actualizados.append((e.id, e.nombre, cambios))
        elif e.activo:
            plan.sin_cambios += 1

    for dui, e in existentes.items():
        if not e.activo or dui in en_hc:
            continue
        if dui in lectura.duis_inactivos or desactivar_ausentes:
            plan.desactivados.append((e.id, e.nombre))
    return plan


def aplicar_importacion(s: Session, plan: PlanImportacion, por: int | None = None) -> None:
    for fila in plan.nuevos:
        s.add(Empleado(**fila))
    for emp_id, _, cambios in plan.actualizados:
        e = s.get(Empleado, emp_id)
        for c, v in cambios.items():
            setattr(e, c, v if v is not None else (None if c == "pin" else ""))
    for emp_id, _ in plan.reactivados:
        s.get(Empleado, emp_id).activo = True
    for emp_id, _ in plan.desactivados:
        s.get(Empleado, emp_id).activo = False
    auditoria.registrar(s, por, "importar_hc", "empleado", None, plan.resumen())


# ── Consultas ─────────────────────────────────────────────────────────────────

COLUMNAS = ["id", "nombre", "dui", "ruta", "tipo_ruta", "posicion", "contratista", "supervisor_hc", "pin", "activo"]


def _df(empleados) -> pd.DataFrame:
    return pd.DataFrame([{c: getattr(e, c) for c in COLUMNAS} for e in empleados], columns=COLUMNAS)


def listar(s: Session, activos: bool = True) -> pd.DataFrame:
    return _df(s.scalars(select(Empleado).where(Empleado.activo.is_(activos)).order_by(Empleado.nombre)).all())


def buscar(s: Session, texto: str, incluir_inactivos: bool = False) -> pd.DataFrame:
    t = texto.strip()
    q = f"%{t}%"
    dui_q = normalizar_dui(t)
    filtros = [Empleado.nombre.ilike(q), Empleado.ruta.ilike(q), Empleado.contratista.ilike(q),
               Empleado.supervisor_hc.ilike(q), Empleado.dui.like(f"%{t.replace('-', '')}%")]
    if dui_q:
        filtros.append(Empleado.dui == dui_q)
    stmt = select(Empleado).where(or_(*filtros))
    if not incluir_inactivos:
        stmt = stmt.where(Empleado.activo.is_(True))
    return _df(s.scalars(stmt.order_by(Empleado.nombre).limit(200)).all())


def por_dui(s: Session, dui: str) -> Empleado | None:
    norm = normalizar_dui(dui)
    if not norm:
        return None
    return s.scalar(select(Empleado).where(Empleado.dui == norm, Empleado.activo.is_(True)))


def por_pin(s: Session, pin: str) -> list[Empleado]:
    p = normalizar_pin(pin)
    if not p:
        return []
    return list(s.scalars(select(Empleado).where(Empleado.pin == p, Empleado.activo.is_(True))).all())


def editar(s: Session, emp_id: int, por: int | None, **campos) -> Empleado:
    e = s.get(Empleado, emp_id)
    if e is None:
        raise ValueError("Empleado no encontrado.")
    cambios = {}
    for k, v in campos.items():
        if k not in CAMPOS_EDITABLES:
            continue
        if k == "dui":
            v = normalizar_dui(v)
            if v is None:
                raise ValueError("DUI inválido: deben ser 9 dígitos.")
            otro = s.scalar(select(Empleado.id).where(Empleado.dui == v, Empleado.id != emp_id))
            if otro:
                raise ValueError("El DUI ya pertenece a otro empleado.")
        elif k == "pin":
            v = normalizar_pin(v)
        else:
            v = (v or "").strip()
            if k == "nombre" and not v:
                raise ValueError("El nombre es obligatorio.")
        if getattr(e, k) != v:
            cambios[k] = v
            setattr(e, k, v)
    if cambios:
        auditoria.registrar(s, por, "editar_empleado", "empleado", emp_id, cambios)
    return e


def set_activo(s: Session, emp_id: int, activo: bool, por: int | None) -> None:
    e = s.get(Empleado, emp_id)
    if e is None:
        raise ValueError("Empleado no encontrado.")
    if e.activo != activo:
        e.activo = activo
        auditoria.registrar(s, por, "reactivar_empleado" if activo else "desactivar_empleado", "empleado", emp_id)
