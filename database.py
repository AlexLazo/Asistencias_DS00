"""
database.py  –  Capa de datos · Sistema de Asistencias v2
"""

import sqlite3
import hashlib
import pandas as pd
from datetime import datetime, date, timedelta, timezone

_TZ = timezone(timedelta(hours=-6))
def _now():  return datetime.now(_TZ)
def _today(): return _now().date()
from io import BytesIO
from typing import Optional


# ── helpers internos ──────────────────────────────────────────────────────────

def _hash(pw: str) -> str:
    return hashlib.sha256(pw.encode("utf-8")).hexdigest()


def _open(path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn


# ── manager ───────────────────────────────────────────────────────────────────

class DB:
    def __init__(self, path: str = "asistencias.db"):
        self.path = path
        self._setup()

    # ── Setup ─────────────────────────────────────────────────────────────────

    def _setup(self):
        with _open(self.path) as c:
            c.executescript("""
                PRAGMA journal_mode=WAL;

                CREATE TABLE IF NOT EXISTS supervisores (
                    id           INTEGER PRIMARY KEY AUTOINCREMENT,
                    usuario      TEXT    UNIQUE NOT NULL,
                    contrasena   TEXT    NOT NULL,
                    nombre       TEXT    NOT NULL,
                    hora_limite  TEXT    NOT NULL DEFAULT '08:00',
                    activo       INTEGER NOT NULL DEFAULT 1,
                    creado_en    TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );

                CREATE TABLE IF NOT EXISTS empleados (
                    id           INTEGER PRIMARY KEY AUTOINCREMENT,
                    nombre       TEXT    NOT NULL,
                    ruta         TEXT    NOT NULL DEFAULT '',
                    tipo_ruta    TEXT    NOT NULL DEFAULT '',
                    posicion     TEXT    NOT NULL DEFAULT '',
                    contratista  TEXT    NOT NULL DEFAULT '',
                    supervisor   TEXT    NOT NULL DEFAULT '',
                    dui          TEXT    UNIQUE NOT NULL,
                    pin          TEXT    DEFAULT NULL,
                    activo       INTEGER NOT NULL DEFAULT 1,
                    cargado_en   TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );

                CREATE TABLE IF NOT EXISTS asistencias (
                    id              INTEGER PRIMARY KEY AUTOINCREMENT,
                    empleado_id     INTEGER NOT NULL,
                    supervisor_id   INTEGER,
                    fecha           TEXT    NOT NULL,
                    hora_entrada    TEXT    NOT NULL,
                    estado          TEXT    NOT NULL DEFAULT 'presente',
                    observaciones   TEXT,
                    registrado_en   TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(empleado_id, fecha),
                    FOREIGN KEY (empleado_id)   REFERENCES empleados(id),
                    FOREIGN KEY (supervisor_id) REFERENCES supervisores(id)
                );

                CREATE INDEX IF NOT EXISTS idx_asist_fecha     ON asistencias(fecha);
                CREATE INDEX IF NOT EXISTS idx_asist_empleado  ON asistencias(empleado_id);
                CREATE INDEX IF NOT EXISTS idx_emp_dui         ON empleados(dui);
                CREATE INDEX IF NOT EXISTS idx_emp_ruta        ON empleados(ruta);
            """)
            # Agregar columna supervisor si no existe (migracion en caliente)
            cols = [r[1] for r in c.execute("PRAGMA table_info(empleados)").fetchall()]
            if "supervisor" not in cols:
                c.execute("ALTER TABLE empleados ADD COLUMN supervisor TEXT NOT NULL DEFAULT ''")
            c.executescript("""
            """)

            # Supervisor por defecto si la tabla está vacía
            if c.execute("SELECT COUNT(*) FROM supervisores").fetchone()[0] == 0:
                c.execute(
                    "INSERT INTO supervisores (usuario, contrasena, nombre, hora_limite)"
                    " VALUES (?,?,?,?)",
                    ("supervisor", _hash("sv2024"), "Supervisor General", "08:00"),
                )

    # ── Supervisores ──────────────────────────────────────────────────────────

    def login(self, usuario: str, contrasena: str) -> Optional[dict]:
        """Verifica credenciales. Retorna dict o None."""
        with _open(self.path) as c:
            row = c.execute(
                "SELECT id, usuario, nombre, hora_limite"
                " FROM supervisores WHERE usuario=? AND contrasena=? AND activo=1",
                (usuario.strip(), _hash(contrasena)),
            ).fetchone()
        return dict(row) if row else None

    def supervisores(self) -> pd.DataFrame:
        with _open(self.path) as c:
            return pd.read_sql_query(
                "SELECT id, usuario, nombre, hora_limite, activo FROM supervisores ORDER BY nombre", c
            )

    def agregar_supervisor(self, usuario: str, contrasena: str,
                           nombre: str, hora_limite: str = "08:00") -> tuple[bool, str]:
        try:
            with _open(self.path) as c:
                c.execute(
                    "INSERT INTO supervisores (usuario, contrasena, nombre, hora_limite)"
                    " VALUES (?,?,?,?)",
                    (usuario.strip(), _hash(contrasena), nombre.strip(), hora_limite),
                )
            return True, f"Supervisor '{usuario}' creado correctamente."
        except sqlite3.IntegrityError:
            return False, f"El usuario '{usuario}' ya existe."
        except Exception as e:
            return False, str(e)

    def actualizar_supervisor(self, sv_id: int, nombre: str = None,
                               hora_limite: str = None) -> tuple[bool, str]:
        sets, vals = [], []
        if nombre:      sets.append("nombre=?");      vals.append(nombre.strip())
        if hora_limite: sets.append("hora_limite=?"); vals.append(hora_limite)
        if not sets:
            return False, "Sin cambios."
        vals.append(sv_id)
        with _open(self.path) as c:
            c.execute(f"UPDATE supervisores SET {', '.join(sets)} WHERE id=?", vals)
        return True, "Actualizado."

    def cambiar_contrasena(self, sv_id: int,
                           pwd_actual: str, pwd_nueva: str) -> tuple[bool, str]:
        with _open(self.path) as c:
            ok = c.execute(
                "SELECT id FROM supervisores WHERE id=? AND contrasena=?",
                (sv_id, _hash(pwd_actual)),
            ).fetchone()
            if not ok:
                return False, "La contraseña actual es incorrecta."
            c.execute(
                "UPDATE supervisores SET contrasena=? WHERE id=?",
                (_hash(pwd_nueva), sv_id),
            )
        return True, "Contraseña actualizada correctamente."

    # ── Empleados ─────────────────────────────────────────────────────────────

    def empleados(self) -> pd.DataFrame:
        with _open(self.path) as c:
            return pd.read_sql_query(
                "SELECT * FROM empleados WHERE activo=1 ORDER BY nombre", c
            )

    def buscar_por_dui(self, dui: str) -> Optional[dict]:
        norm = dui.strip().zfill(9)
        with _open(self.path) as c:
            row = c.execute(
                "SELECT * FROM empleados WHERE dui=? AND activo=1", (norm,)
            ).fetchone()
        return dict(row) if row else None

    def buscar_por_pin(self, pin: str) -> Optional[dict]:
        with _open(self.path) as c:
            row = c.execute(
                "SELECT * FROM empleados WHERE pin=? AND activo=1", (pin.strip(),)
            ).fetchone()
        return dict(row) if row else None

    def cargar_excel(self, path: str) -> tuple[bool, str]:
        """
        Importa empleados desde el HEADCOUNT.
        Columnas conocidas:
          RUTA · NOMBRE COMPLETO EMPLEADO (con espacio) · CONTRATISTA
          DUI · PUESTO · ESTATUS · TIPO DE RUTA · PIN
        """
        try:
            df = pd.read_excel(path, dtype=str)
            # mapa nombre_normalizado → nombre_real
            cmap = {c.strip().lower(): c for c in df.columns}

            def col(*opts):
                for o in opts:
                    if o in cmap:
                        return cmap[o]
                return None

            C_nombre    = col("nombre completo empleado", "nombre", "name")
            C_ruta      = col("ruta", "route")
            C_tipo_ruta = col("tipo de ruta", "tipo_ruta")
            C_pos       = col("puesto", "posicion", "position", "cargo")
            C_cont      = col("contratista", "contractor", "empresa")
            C_dui       = col("dui")
            C_estatus   = col("estatus", "status", "estado")
            C_pin       = col("pin")
            C_supervisor = col("nombre - supervisor", "supervisor", "jefe", "encargado")

            faltantes = [n for n, v in [
                ("NOMBRE COMPLETO EMPLEADO", C_nombre),
                ("RUTA",                     C_ruta),
                ("CONTRATISTA",              C_cont),
                ("DUI",                      C_dui),
            ] if v is None]
            if faltantes:
                return False, f"No se encontraron las columnas: {', '.join(faltantes)}"

            # Filtrar solo ACTIVO
            if C_estatus:
                df = df[df[C_estatus].str.strip().str.upper() == "ACTIVO"].copy()

            cargados = omitidos = 0
            with _open(self.path) as c:
                c.execute("DELETE FROM empleados")
                for _, r in df.iterrows():
                    def v(col_name):
                        if col_name and pd.notna(r.get(col_name, None)):
                            return str(r[col_name]).strip()
                        return ""

                    nombre      = v(C_nombre)       or "Sin nombre"
                    ruta        = v(C_ruta)
                    tipo_ruta   = v(C_tipo_ruta)
                    posicion    = v(C_pos)           if C_pos        else ""
                    contratista = v(C_cont)
                    supervisor  = v(C_supervisor)    if C_supervisor else ""
                    pin         = v(C_pin)           if C_pin        else None
                    dui_raw     = v(C_dui)

                    if not dui_raw:
                        omitidos += 1
                        continue

                    # Normalizar DUI a 9 dígitos numéricos
                    try:
                        dui = str(int(float(dui_raw.replace("-", "").replace(" ", "")))).zfill(9)
                    except Exception:
                        dui = dui_raw.replace("-", "").replace(" ", "").zfill(9)

                    if len(dui) != 9 or not dui.isdigit():
                        omitidos += 1
                        continue

                    try:
                        c.execute(
                            "INSERT INTO empleados"
                            " (nombre, ruta, tipo_ruta, posicion, contratista, supervisor, dui, pin)"
                            " VALUES (?,?,?,?,?,?,?,?)",
                            (nombre, ruta, tipo_ruta, posicion, contratista, supervisor, dui,
                             pin if pin else None),
                        )
                        cargados += 1
                    except sqlite3.IntegrityError:
                        omitidos += 1

            return True, f"✅ {cargados} empleados importados. {omitidos} omitidos."
        except Exception as e:
            return False, f"Error al leer el archivo: {e}"

    # ── Asistencias ───────────────────────────────────────────────────────────

    def registrar_entrada(self, empleado_id: int, hora_limite: str,
                          supervisor_id: int = None,
                          hora_entrada=None) -> tuple[bool, str]:
        """
        Registra entrada. hora_limite = 'HH:MM' del supervisor.
        hora_entrada = None (usa hora actual), objeto time, o string 'HH:MM' / 'HH:MM:SS'.
        """
        ahora = _now()

        if hora_entrada is None:
            hora_str = ahora.strftime("%H:%M:%S")
            hora_obj = ahora.time()
        elif hasattr(hora_entrada, "strftime"):
            hora_str = hora_entrada.strftime("%H:%M:%S")
            hora_obj = hora_entrada
        else:
            raw = str(hora_entrada).strip()
            # soporta HH:MM y HH:MM:SS
            fmt = "%H:%M:%S" if raw.count(":") == 2 else "%H:%M"
            hora_str = datetime.strptime(raw, fmt).strftime("%H:%M:%S")
            hora_obj = datetime.strptime(hora_str, "%H:%M:%S").time()

        limite = datetime.strptime(hora_limite.strip(), "%H:%M").time()
        estado = "presente" if hora_obj <= limite else "tardanza"
        hoy    = str(_today())

        with _open(self.path) as c:
            if c.execute(
                "SELECT id FROM asistencias WHERE empleado_id=? AND fecha=?",
                (empleado_id, hoy),
            ).fetchone():
                return False, "⚠️ Ya fue registrado hoy."

            c.execute(
                "INSERT INTO asistencias"
                " (empleado_id, supervisor_id, fecha, hora_entrada, estado)"
                " VALUES (?,?,?,?,?)",
                (empleado_id, supervisor_id, hoy, hora_str, estado),
            )

        icono = "✅" if estado == "presente" else "⏰"
        return True, f"{icono} Registrado — {hora_str[:5]} — {estado.upper()}"

    # ── Consultas ─────────────────────────────────────────────────────────────

    def asistencias(self, fecha_ini: date = None,
                    fecha_fin: date = None) -> pd.DataFrame:
        """
        LEFT JOIN con filtros de fecha en el ON (no en WHERE).
        Así todos los empleados aparecen, registrados o no.
        """
        with _open(self.path) as c:
            if fecha_ini and fecha_fin:
                sql = """
                    SELECT
                        e.id          AS empleado_id,
                        e.nombre,
                        e.ruta,
                        e.tipo_ruta,
                        e.posicion,
                        e.contratista,
                        e.dui,
                        a.fecha,
                        a.hora_entrada,
                        a.estado,
                        a.supervisor_id
                    FROM empleados e
                    LEFT JOIN asistencias a
                        ON  e.id  = a.empleado_id
                        AND a.fecha >= ?
                        AND a.fecha <= ?
                    WHERE e.activo = 1
                    ORDER BY e.ruta, e.nombre
                """
                df = pd.read_sql_query(sql, c, params=[str(fecha_ini), str(fecha_fin)])
            else:
                sql = """
                    SELECT
                        e.id          AS empleado_id,
                        e.nombre,
                        e.ruta,
                        e.tipo_ruta,
                        e.posicion,
                        e.contratista,
                        e.dui,
                        a.fecha,
                        a.hora_entrada,
                        a.estado,
                        a.supervisor_id
                    FROM empleados e
                    LEFT JOIN asistencias a ON e.id = a.empleado_id
                    WHERE e.activo = 1
                    ORDER BY e.ruta, e.nombre
                """
                df = pd.read_sql_query(sql, c)
        return df

    def stats_ruta(self, fecha_ini: date = None, fecha_fin: date = None) -> pd.DataFrame:
        if fecha_ini and fecha_fin:
            join = "ON e.id = a.empleado_id AND a.fecha >= ? AND a.fecha <= ?"
            params: list = [str(fecha_ini), str(fecha_fin)]
        else:
            join = "ON e.id = a.empleado_id"
            params = []
        with _open(self.path) as c:
            return pd.read_sql_query(f"""
                SELECT
                    e.ruta                                                        AS Ruta,
                    COUNT(DISTINCT e.id)                                          AS Empleados,
                    COUNT(a.id)                                                   AS Registros,
                    COALESCE(SUM(CASE WHEN a.estado='presente' THEN 1 END), 0)   AS A_tiempo,
                    COALESCE(SUM(CASE WHEN a.estado='tardanza' THEN 1 END), 0)   AS Tardanzas
                FROM empleados e
                LEFT JOIN asistencias a {join}
                WHERE e.activo = 1
                GROUP BY e.ruta
                ORDER BY e.ruta
            """, c, params=params or None)

    def stats_contratista(self, fecha_ini: date = None, fecha_fin: date = None) -> pd.DataFrame:
        if fecha_ini and fecha_fin:
            join = "ON e.id = a.empleado_id AND a.fecha >= ? AND a.fecha <= ?"
            params: list = [str(fecha_ini), str(fecha_fin)]
        else:
            join = "ON e.id = a.empleado_id"
            params = []
        with _open(self.path) as c:
            return pd.read_sql_query(f"""
                SELECT
                    e.contratista                                                 AS Contratista,
                    COUNT(DISTINCT e.id)                                          AS Empleados,
                    COUNT(a.id)                                                   AS Registros,
                    COALESCE(SUM(CASE WHEN a.estado='presente' THEN 1 END), 0)   AS A_tiempo,
                    COALESCE(SUM(CASE WHEN a.estado='tardanza' THEN 1 END), 0)   AS Tardanzas
                FROM empleados e
                LEFT JOIN asistencias a {join}
                WHERE e.activo = 1
                GROUP BY e.contratista
                ORDER BY e.contratista
            """, c, params=params or None)


    def stats_supervisor_hc(self, fecha_ini: date = None, fecha_fin: date = None) -> pd.DataFrame:
        """Stats agrupados por el campo supervisor del HC (no por usuario del sistema)."""
        if fecha_ini and fecha_fin:
            join = "ON e.id = a.empleado_id AND a.fecha >= ? AND a.fecha <= ?"
            params: list = [str(fecha_ini), str(fecha_fin)]
        else:
            join = "ON e.id = a.empleado_id"
            params = []
        with _open(self.path) as c:
            return pd.read_sql_query(f"""
                SELECT
                    COALESCE(NULLIF(e.supervisor,''), 'Sin asignar')          AS Supervisor,
                    COUNT(DISTINCT e.id)                                        AS Empleados,
                    COUNT(a.id)                                                 AS Registros,
                    COALESCE(SUM(CASE WHEN a.estado='presente' THEN 1 END), 0) AS A_tiempo,
                    COALESCE(SUM(CASE WHEN a.estado='tardanza' THEN 1 END), 0) AS Tardanzas
                FROM empleados e
                LEFT JOIN asistencias a {join}
                WHERE e.activo = 1
                GROUP BY e.supervisor
                ORDER BY Registros DESC
            """, c, params=params or None)

    def distribucion_horaria(self, fecha_ini: date = None, fecha_fin: date = None) -> pd.DataFrame:
        """Cantidad de registros por hora del dia."""
        cond = "WHERE a.hora_entrada IS NOT NULL"
        params: list = []
        if fecha_ini and fecha_fin:
            cond += " AND a.fecha >= ? AND a.fecha <= ?"
            params = [str(fecha_ini), str(fecha_fin)]
        with _open(self.path) as c:
            return pd.read_sql_query(f"""
                SELECT
                    CAST(SUBSTR(a.hora_entrada, 1, 2) AS INTEGER) AS Hora,
                    COUNT(*) AS Total,
                    SUM(CASE WHEN a.estado='presente' THEN 1 ELSE 0 END) AS A_tiempo,
                    SUM(CASE WHEN a.estado='tardanza' THEN 1 ELSE 0 END) AS Tardanzas
                FROM asistencias a
                {cond}
                GROUP BY Hora
                ORDER BY Hora
            """, c, params=params or None)

    # ── Consultas adicionales ─────────────────────────────────────────────────

    def tendencia_semana(self) -> pd.DataFrame:
        with _open(self.path) as c:
            return pd.read_sql_query("""
                SELECT
                    a.fecha,
                    COUNT(*) AS total,
                    SUM(CASE WHEN a.estado='presente' THEN 1 ELSE 0 END) AS presentes,
                    SUM(CASE WHEN a.estado='tardanza' THEN 1 ELSE 0 END) AS tardanzas
                FROM asistencias a
                WHERE a.fecha >= date('now', '-6 days')
                GROUP BY a.fecha
                ORDER BY a.fecha
            """, c)

    def top_tardanzas(self, top: int = 8) -> pd.DataFrame:
        with _open(self.path) as c:
            return pd.read_sql_query("""
                SELECT
                    e.nombre      AS Nombre,
                    e.ruta        AS Ruta,
                    e.contratista AS Contratista,
                    COUNT(*)      AS Tardanzas,
                    MAX(a.fecha)  AS Ultima_vez
                FROM asistencias a
                JOIN empleados e ON a.empleado_id = e.id
                WHERE a.estado = 'tardanza'
                GROUP BY a.empleado_id
                ORDER BY Tardanzas DESC
                LIMIT ?
            """, c, params=[top])

    def buscar_empleados(self, query: str) -> pd.DataFrame:
        q = f"%{query.strip()}%"
        with _open(self.path) as c:
            return pd.read_sql_query(
                "SELECT * FROM empleados"
                " WHERE activo=1 AND (nombre LIKE ? OR dui LIKE ? OR ruta LIKE ? OR contratista LIKE ?)"
                " ORDER BY nombre",
                c, params=[q, q, q, q],
            )

    def editar_empleado(self, emp_id: int, **campos) -> tuple[bool, str]:
        permitidos = {"nombre", "ruta", "tipo_ruta", "posicion", "contratista", "supervisor", "dui", "pin"}
        sets, vals = [], []
        for k, v in campos.items():
            if k in permitidos:
                sets.append(f"{k}=?")
                vals.append(v)
        if not sets:
            return False, "Sin cambios."
        vals.append(emp_id)
        try:
            with _open(self.path) as c:
                c.execute(f"UPDATE empleados SET {', '.join(sets)} WHERE id=?", vals)
            return True, "Empleado actualizado correctamente."
        except sqlite3.IntegrityError:
            return False, "El DUI ya existe en otro empleado."
        except Exception as e:
            return False, str(e)

    def desactivar_empleado(self, emp_id: int) -> tuple[bool, str]:
        with _open(self.path) as c:
            c.execute("UPDATE empleados SET activo=0 WHERE id=?", (emp_id,))
        return True, "Empleado desactivado."

    def reactivar_empleado(self, emp_id: int) -> tuple[bool, str]:
        with _open(self.path) as c:
            c.execute("UPDATE empleados SET activo=1 WHERE id=?", (emp_id,))
        return True, "Empleado reactivado."

    def empleados_inactivos(self) -> pd.DataFrame:
        with _open(self.path) as c:
            return pd.read_sql_query(
                "SELECT * FROM empleados WHERE activo=0 ORDER BY nombre", c
            )

    def eliminar_registro(self, asistencia_id: int) -> tuple[bool, str]:
        with _open(self.path) as c:
            c.execute("DELETE FROM asistencias WHERE id=?", (asistencia_id,))
        return True, "Registro eliminado."

    # -- Exportar Excel -------------------------------------------------------

    def exportar_excel(self, fecha_ini: date = None, fecha_fin: date = None,
                       filtros: dict = None) -> BytesIO:
        df = self.asistencias(fecha_ini, fecha_fin)
        registrados = df[df["hora_entrada"].notna()].copy()

        if filtros:
            for campo, valor, excluidos in [
                ("ruta",        filtros.get("ruta"),        {"Todas", "Todas las rutas"}),
                ("contratista", filtros.get("contratista"), {"Todos"}),
                ("estado",      filtros.get("estado"),      {"Todos"}),
            ]:
                if valor and valor not in excluidos:
                    registrados = registrados[registrados[campo] == valor]

        buf = BytesIO()
        with pd.ExcelWriter(buf, engine="openpyxl") as w:
            registrados.to_excel(w, sheet_name="Asistencias", index=False)
            self.stats_ruta().to_excel(w, sheet_name="Por_Ruta", index=False)
            self.stats_contratista().to_excel(w, sheet_name="Por_Contratista", index=False)
            self.empleados().to_excel(w, sheet_name="Empleados", index=False)
        buf.seek(0)
        return buf