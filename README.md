# Sistema de Control de Asistencias · v5

Registro de entrada matinal por DUI, PIN, modo kiosco o lista, con reportes por
ruta, contratista y supervisor. Hecho con Streamlit + SQLAlchemy y funciona con
**PostgreSQL** (producción) o **SQLite** (desarrollo).

## Qué cambió respecto a la v4

| Área | Antes | Ahora |
|---|---|---|
| Acceso | `?sv=1` en la URL daba acceso sin contraseña | Sesión en el servidor con token aleatorio, expiración (12 h), revocación al cerrar sesión o cambiar contraseña y atada al navegador |
| Contraseñas | SHA-256 sin sal; `supervisor/sv2024` fijo en el código | bcrypt, política mínima, bloqueo tras 5 intentos fallidos, cambio obligatorio de la contraseña inicial |
| Roles | Cualquier usuario podía todo | **Administrador** (usuarios, HC, horarios, calendario, auditoría) y **Supervisor** (registro y reportes) |
| Recarga del HC | `DELETE` de todos los empleados → asistencias huérfanas | Actualización por DUI con vista previa; los ausentes se desactivan, nunca se borran |
| Base de datos | Archivo SQLite dentro del repositorio (se reemplazaba en cada despliegue) | PostgreSQL en Railway, migraciones con Alembic |
| Hora límite | La del supervisor que registraba | Regla por **ruta** → **supervisor del HC** → usuario → valor por defecto |
| Ausencias | Cualquier empleado sin registro, incluso domingos | Calendario laboral configurable + feriados + **justificaciones** (incapacidad, vacaciones, permiso) |
| Fechas | Mezcla de UTC y UTC-6 | Una sola fuente: `America/El_Salvador` |
| Trazabilidad | Ninguna | Bitácora de auditoría (logins, horas manuales, anulaciones, importaciones, cambios) |
| Rendimiento | Cientos de widgets por fila; tablas completas en cada clic | Tabla editable con selección múltiple, agregaciones en SQL, caché con invalidación |
| Calidad | Sin pruebas | 41 pruebas (SQLite y PostgreSQL) + CI en GitHub Actions |

## Arquitectura

```
app.py                     Punto de entrada: autenticación y navegación
asistencias/
  config.py                Variables de entorno
  timeutil.py              Única fuente de fecha/hora (zona El Salvador)
  models.py                Tablas (SQLAlchemy 2)
  db.py                    Engine, transacciones, migraciones
  security.py              bcrypt, tokens
  services/                Lógica de negocio (sin Streamlit, probada con pytest)
    auth.py                Usuarios, login, sesiones
    empleados.py           Empleados e importación del HC
    asistencia.py          Registro, lotes, justificaciones, anulaciones
    reportes.py            Estadísticas y exportación a Excel
    ajustes.py             Horarios, calendario, parámetros
    auditoria.py           Bitácora
  ui/                      Interfaz Streamlit (tema, componentes, gráficas, páginas)
  migrations/              Migraciones Alembic
  legado.py                Importador de la base de la v4
  cli.py                   Comandos de administración
tests/                     Pruebas automatizadas
```

## Uso local

```bash
python -m venv .venv
```

```bash
source .venv/bin/activate
```

```bash
pip install -r requirements-dev.txt
```

```bash
streamlit run app.py
```

Sin `DATABASE_URL` se usa SQLite en `data/asistencias_v5.db` (o en el volumen de Railway si el servicio tiene uno). Al primer arranque se
crea el usuario **admin**. Su contraseña temporal sale en la consola, salvo que
definas `ADMIN_PASSWORD`. Se pide cambiarla al ingresar.

### Comandos de administración

```bash
python -m asistencias.cli migrar
```

```bash
python -m asistencias.cli importar-hc "HC - 2026.xlsx" --simular
```

```bash
python -m asistencias.cli importar-legado ruta/a/asistencias_v4.db
```

```bash
python -m asistencias.cli crear-admin usuario "Nombre Completo"
```

### Pruebas

```bash
pytest
```

Para correrlas también contra PostgreSQL:

```bash
TEST_PG_URL=postgresql://usuario:clave@localhost:5432/postgres pytest --deselect tests/test_app.py
```

## Despliegue en Railway

1. En el proyecto de Railway agrega una base **PostgreSQL** (New → Database → PostgreSQL).
2. En el servicio de la app define las variables:
   - `DATABASE_URL` = `${{Postgres.DATABASE_URL}}` (referencia a la base)
   - `ADMIN_USER` y `ADMIN_PASSWORD`: administrador inicial. Solo se usan si la base está vacía.
   - Opcionales: `APP_TZ` (por defecto `America/El_Salvador`), `SESSION_HOURS` (por defecto `12`).
3. Despliega. El `Procfile` aplica las migraciones antes de arrancar.

Sin PostgreSQL la app también arranca: usa SQLite y, si el servicio tiene un
volumen, guarda la base ahí. **Sin volumen ni PostgreSQL los datos se reinician
en cada despliegue**, igual que en la v4. Si no definiste `ADMIN_PASSWORD`, la
contraseña temporal del usuario `admin` aparece en los *Deploy Logs* de Railway.

Si la v4 guardaba su base en un volumen (variable `DATABASE_PATH`), la v5 la
detecta e importa sola en el primer arranque.

### Migrar los datos de la v4 (sin consola)

> ⚠️ **Antes de desplegar**: la v4 guarda los datos dentro del contenedor. Si el
> servicio no tiene un volumen, **cualquier despliegue nuevo borra lo registrado
> desde el último despliegue**. Saca el respaldo primero.

1. En la app **vieja**: Configuración → Base de datos → **Generar respaldo Excel**
   → **Descargar**. El archivo contiene todos los empleados y asistencias.
2. Despliega la v5 (pasos de arriba) e ingresa con `ADMIN_USER` / `ADMIN_PASSWORD`.
3. En la app **nueva**: Configuración → Sistema → **Importar datos de la versión
   anterior** → sube el Excel → **Importar**.

La importación empareja todo por DUI y es idempotente: si se repite, no duplica
nada. También acepta el archivo `asistencias.db` y existe por línea de comandos:

```bash
DATABASE_URL="postgresql://…railway…" python -m asistencias.cli importar-legado respaldo.xlsx
```

Al importar un `.db`, el primer usuario de la v4 pasa a ser administrador. Si su
contraseña era `sv2024`, el sistema obliga a cambiarla. El respaldo Excel no
incluye usuarios: hay que crearlos en Configuración → Usuarios.

### Configuración inicial recomendada (como administrador)

1. **Configuración → Horarios:** crea las reglas por supervisor del HC (por ejemplo:
   José García 06:30; Bryan Galdámez y Elmer Figueroa 07:00; Juan Ramírez 07:30).
2. **Configuración → Calendario:** confirma los días laborables y agrega los feriados.
3. **Configuración → Usuarios:** crea un usuario por supervisor; no compartan cuentas.

## Seguridad: pendiente del lado de ustedes

El archivo `HC - 2026.xlsx` (nombres y DUIs) y la base `asistencias.db` se
retiraron del repositorio. **Pero siguen en el historial de git.** Si el
repositorio es o fue público, o lo comparten, conviene purgarlos del historial con
[`git filter-repo`](https://github.com/newren/git-filter-repo) y forzar el push.
Esto reescribe la historia, así que hay que coordinarlo con quien tenga copias.

## Limitaciones conocidas

- Las ausencias se calculan para los empleados **activos hoy**. Un empleado
  desactivado a mitad de un periodo no aparece en los reportes de ese periodo,
  aunque su historial se conserva.
- El token de sesión viaja en la URL para sobrevivir a recargas. No compartas
  enlaces con `?s=…`: el token solo funciona en el navegador que lo creó y
  expira, pero cerrar sesión lo invalida de inmediato.
