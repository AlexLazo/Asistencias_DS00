"""
Comandos de administración.

  python -m asistencias.cli migrar
  python -m asistencias.cli importar-legado ruta/a/asistencias_vieja.db
  python -m asistencias.cli importar-legado respaldo_20261128.xlsx
  python -m asistencias.cli importar-hc "HC - 2026.xlsx"
  python -m asistencias.cli crear-admin usuario "Nombre Completo"
"""

from __future__ import annotations

import argparse
import getpass
import logging
import sys

from .db import migrar, session_scope


def _cmd_migrar(_args) -> int:
    migrar()
    with session_scope() as s:
        from .legado import importar_automatico
        from .services.auth import asegurar_admin_inicial

        importar_automatico(s)
        asegurar_admin_inicial(s)
    print("Base de datos al día.")
    return 0


def _cmd_importar_legado(args) -> int:
    from . import legado

    migrar()
    with session_scope() as s:
        if args.archivo.lower().endswith((".xlsx", ".xls")):
            print(legado.importar_respaldo_excel(s, args.archivo))
        else:
            print(legado.importar(s, args.archivo))
    return 0


def _cmd_importar_hc(args) -> int:
    from .services import empleados

    migrar()
    lectura = empleados.leer_hc(args.archivo)
    if lectura.columnas_faltantes:
        print("Faltan columnas: " + ", ".join(lectura.columnas_faltantes), file=sys.stderr)
        return 1
    with session_scope() as s:
        plan = empleados.planificar_importacion(s, lectura, desactivar_ausentes=not args.no_desactivar)
        print(plan.resumen())
        for o in plan.omitidos:
            print(f"  fila {o['fila']}: {o['nombre']} — {o['motivo']}")
        if args.simular:
            s.rollback()
            print("(simulación: no se guardó nada)")
        else:
            empleados.aplicar_importacion(s, plan)
    return 0


def _cmd_crear_admin(args) -> int:
    from .services.auth import crear_usuario

    migrar()
    pw = getpass.getpass("Contraseña: ")
    if pw != getpass.getpass("Confirmar: "):
        print("Las contraseñas no coinciden.", file=sys.stderr)
        return 1
    with session_scope() as s:
        crear_usuario(s, args.usuario, args.nombre, pw, rol="admin", debe_cambiar_password=False)
    print(f"Administrador '{args.usuario}' creado.")
    return 0


def main(argv=None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    logging.getLogger("alembic").setLevel(logging.WARNING)
    p = argparse.ArgumentParser(prog="asistencias")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("migrar", help="Aplica migraciones y crea el admin inicial").set_defaults(fn=_cmd_migrar)

    pl = sub.add_parser("importar-legado",
                        help="Importa la base SQLite (.db) o el respaldo Excel (.xlsx) de la versión anterior")
    pl.add_argument("archivo")
    pl.set_defaults(fn=_cmd_importar_legado)

    ph = sub.add_parser("importar-hc", help="Importa/actualiza empleados desde el Excel del HC")
    ph.add_argument("archivo")
    ph.add_argument("--simular", action="store_true", help="Muestra los cambios sin guardarlos")
    ph.add_argument("--no-desactivar", action="store_true", help="No desactivar empleados ausentes del HC")
    ph.set_defaults(fn=_cmd_importar_hc)

    pa = sub.add_parser("crear-admin", help="Crea un usuario administrador")
    pa.add_argument("usuario")
    pa.add_argument("nombre")
    pa.set_defaults(fn=_cmd_crear_admin)

    args = p.parse_args(argv)
    try:
        return args.fn(args)
    except ValueError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
