# Sistema de Control de Entrada Matinal

Este es un sistema simplificado de control de entrada matinal desarrollado en Python con Streamlit que permite:

## ✨ Características Principales

- **🌅 Registro de Entrada Matinal**: Solo entrada con timestamps automáticos
- **🆔 Búsqueda por DUI**: Identificación rápida usando DUI único
- **📊 Dashboard Interactivo**: Visualización en tiempo real de métricas y gráficos
- **📈 Análisis Avanzado**: Reportes por rutas y contratistas
- **📂 Integración HEADCOUNT**: Carga automática desde archivo HEADCOUNT.xlsx
- **💾 Base de Datos SQLite**: Almacenamiento persistente y confiable
- **📥 Exportación Excel**: Reportes profesionales con múltiples hojas

## 🚀 Despliegue en Railway

### ⚡ Despliegue Rápido:

1. **Fork este repositorio** en tu cuenta de GitHub
2. **Conecta Railway** a tu cuenta de GitHub
3. **Crea nuevo proyecto** en [Railway](https://railway.app)
4. **Selecciona este repositorio**
5. **¡Deploy automático!** Railway detecta la configuración

### 🔧 Configuración Incluida:

- ✅ `Procfile` - Comando de inicio
- ✅ `railway.toml` - Configuración específica
- ✅ `requirements.txt` - Dependencias optimizadas
- ✅ `.streamlit/config.toml` - Configuración Streamlit
- ✅ `runtime.txt` - Versión Python
- ✅ `.railwayignore` - Archivos excluidos

### 🌐 Variables de Entorno (Opcionales):

```bash
DATABASE_PATH=asistencias.db  # Ruta de la base de datos
PORT=8501                     # Puerto (Railway lo asigna automáticamente)
```

## 🛠️ Instalación Local

### Prerrequisitos
- Python 3.8 o superior
- pip (gestor de paquetes de Python)
- Archivo HEADCOUNT.xlsx en la carpeta del proyecto

### Pasos de Instalación

1. **Instalar dependencias**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Cargar empleados desde HEADCOUNT**:
   ```bash
   python cargar_headcount.py
   ```

3. **Ejecutar la aplicación**:
   ```bash
   streamlit run app.py
   ```

4. **Abrir en el navegador**:
   La aplicación se abrirá automáticamente en `http://localhost:8501`

## 📁 Estructura del Proyecto

```
Asistencias_ds00/
├── app.py                  # Aplicación principal de Streamlit
├── database.py             # Gestor de base de datos SQLite
├── cargar_headcount.py     # Script para cargar empleados desde HEADCOUNT
├── requirements.txt        # Dependencias del proyecto
├── HEADCOUNT.xlsx         # Archivo con datos de empleados
├── README.md              # Este archivo
└── asistencias.db         # Base de datos (se crea automáticamente)
```

## 📊 Formato del Archivo HEADCOUNT.xlsx

El sistema lee automáticamente el archivo HEADCOUNT.xlsx con las siguientes columnas:

| NOMBRE COMPLETO EMPLEADO | RUTA | PUESTO | CONTRATISTA | DUI | ESTATUS |
|---------------------------|------|--------|-------------|-----|---------|
| Juan Pérez García | DS0001 | OPERARIO | CONTRATISTA ABC | 12345678-9 | ACTIVO |

### Columnas Utilizadas:
- **NOMBRE COMPLETO EMPLEADO**: Nombre completo del empleado
- **RUTA**: Código de ruta asignada (ej: DS0001, DS0002)
- **PUESTO**: Cargo o posición del empleado
- **CONTRATISTA**: Empresa contratista responsable  
- **DUI**: Documento único de identidad (usado para búsqueda rápida)
- **ESTATUS**: Solo se cargan empleados con estatus "ACTIVO"

## 🎯 Funcionalidades del Sistema

### 🏠 Dashboard Principal
- Métricas del día (empleados totales, registrados, sin registro, tardanzas)
- Gráficos de entradas por ruta y empleados por contratista
- Tabla de registros del día actual con estados visuales

### 🌅 Registro de Entrada Matinal
- **Búsqueda por DUI**: Ingreso rápido del DUI para encontrar empleado
- **Selección Manual**: Lista desplegable con todos los empleados
- **Hora Automática/Manual**: Opción de usar hora actual o ingresar manualmente
- **Estados Automáticos**: 
  - ✅ **A tiempo**: Entrada antes de las 8:15 AM
  - ⏰ **Tardanza**: Entrada después de las 8:15 AM

### 📊 Reportes y Análisis
- **General**: Tendencias y distribución de estados
- **Por Ruta**: Análisis comparativo entre rutas
- **Por Contratista**: Desempeño por empresa contratista
- **Detallado**: Reportes filtrados y exportables en CSV

### 👥 Gestión de Empleados
- Lista completa de empleados activos con DUI
- Resúmenes por rutas y contratistas
- Recarga desde HEADCOUNT.xlsx

## 🔧 Uso del Sistema

### 1. Configuración Inicial
1. Coloca el archivo `HEADCOUNT.xlsx` en la carpeta del proyecto
2. Ejecuta `python cargar_headcount.py` para cargar empleados
3. Inicia la aplicación con `streamlit run app.py`

### 2. Registro Diario de Entrada
**Método Rápido por DUI:**
1. Ve a "🌅 Registro de Entrada" → "� Búsqueda por DUI"
2. Ingresa el DUI del empleado (ej: 12345678-9)
3. Verifica los datos del empleado
4. Confirma el registro (hora automática o manual)

**Método Manual:**
1. Ve a "🌅 Registro de Entrada" → "📋 Selección Manual"
2. Selecciona el empleado de la lista
3. Confirma el registro

### 3. Consulta de Reportes
1. Ve a "📊 Reportes y Análisis"
2. Selecciona el rango de fechas
3. Explora los diferentes tabs de análisis
4. Descarga reportes en CSV si es necesario

## 📈 Análisis Disponibles

### Por Ruta
- Comparativo de entradas a tiempo vs tardanzas por ruta
- Identificación de rutas con más problemas de puntualidad
- Porcentajes de cumplimiento por ruta

### Por Contratista
- Desempeño por empresa contratista
- Distribución de empleados por contratista
- Análisis de eficiencia en puntualidad

### Tendencias Temporales
- Evolución de entradas por día
- Patrones de tardanzas
- Identificación de días problemáticos

## 🕐 Configuración de Horarios

- **Hora límite para entrada a tiempo**: 8:15 AM
- **Estados**:
  - **Presente**: Entrada ≤ 8:15 AM
  - **Tardanza**: Entrada > 8:15 AM

## 🚨 Solución de Problemas

### Error al cargar HEADCOUNT
- Verifica que el archivo se llame exactamente `HEADCOUNT.xlsx`
- Asegúrate de que tenga las columnas requeridas
- Verifica que haya empleados con ESTATUS = "ACTIVO"

### DUI no encontrado
- Verifica que el DUI esté en el formato correcto (12345678-9)
- Asegúrate de que el empleado esté en el HEADCOUNT como ACTIVO
- Recarga los empleados si agregaste nuevos al HEADCOUNT

### Base de datos no se crea
- Verifica permisos de escritura en el directorio
- Reinstala las dependencias con `pip install -r requirements.txt`

## 🔐 Seguridad y Privacidad

- Los datos se almacenan localmente en SQLite
- No hay transmisión de datos a servidores externos
- El DUI se usa solo para identificación, no se almacena información sensible adicional
- Realiza respaldos regulares de la base de datos

## 📄 Notas Importantes

- Solo registra **entrada matinal**, no salida
- Los estados se calculan automáticamente basados en la hora
- El sistema está optimizado para el flujo de trabajo matinal
- Se pueden hacer múltiples registros por día si es necesario (sobrescribe el anterior)

---

**Desarrollado con ❤️ usando Python y Streamlit**
