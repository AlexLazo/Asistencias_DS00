"""Bitácora de auditoría."""

from __future__ import annotations

import json

import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import Auditoria, Usuario


def registrar(
    s: Session,
    usuario_id: int | None,
    accion: str,
    entidad: str = "",
    entidad_id=None,
    detalle: dict | str | None = None,
) -> None:
    if isinstance(detalle, dict):
        detalle = json.dumps(detalle, ensure_ascii=False, default=str)
    s.add(
        Auditoria(
            usuario_id=usuario_id,
            accion=accion,
            entidad=entidad,
            entidad_id=None if entidad_id is None else str(entidad_id),
            detalle=detalle,
        )
    )


def listar(s: Session, limite: int = 500) -> pd.DataFrame:
    q = (
        select(
            Auditoria.fecha_hora,
            Usuario.usuario,
            Auditoria.accion,
            Auditoria.entidad,
            Auditoria.entidad_id,
            Auditoria.detalle,
        )
        .outerjoin(Usuario, Usuario.id == Auditoria.usuario_id)
        .order_by(Auditoria.id.desc())
        .limit(limite)
    )
    rows = s.execute(q).all()
    return pd.DataFrame(
        rows, columns=["Fecha/Hora (UTC)", "Usuario", "Acción", "Entidad", "ID", "Detalle"]
    )
