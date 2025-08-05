# 🌅 Sistema de Control de Asistencias Matinales

Sistema simplificado de control de **entrada matinal** desarrollado en Python con Streamlit, específicamente diseñado para el personal de DS usando los datos del archivo **HEADCOUNT.xlsx**.

## ✨ Características Principales

- **🕐 Registro de Entrada Matinal**: Solo check-in con timestamps automáticos
- **📱 Múltiples Métodos de Registro**: Código QR, búsqueda por nombre, o entrada manual
- **📊 Dashboard en Tiempo Real**: Métricas y gráficos de asistencias matinales
- **📈 Análisis Detallado**: Reportes por rutas y contratistas
- **📂 Integración HEADCOUNT**: Carga automática desde el archivo HEADCOUNT.xlsx
- **⏰ Control de Puntualidad**: Diferenciación automática entre "A tiempo" y "Tardanza"

## 🚀 Instalación y Configuración

### Prerrequisitos
- Python 3.8 o superior
- Archivo HEADCOUNT.xlsx en la carpeta del proyecto

### Pasos de Instalación

1. **Instalar dependencias**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Cargar datos iniciales**:
   ```bash
   python setup_headcount.py
   ```

3. **Ejecutar la aplicación**:
   ```bash
   streamlit run app_matinal.py
   ```

4. **Abrir en el navegador**:
   La aplicación se abrirá automáticamente en `http://localhost:8501`

## 📁 Estructura del Proyecto

```
Asistencias_ds00/
├── app_matinal.py          # Aplicación principal (USAR ESTE)
├── database.py             # Gestor de base de datos SQLite
├── setup_headcount.py      # Script para cargar datos del HEADCOUNT
├── requirements.txt        # Dependencias del proyecto
├── HEADCOUNT.xlsx         # Archivo de datos del personal (REQUERIDO)
├── asistencias.db         # Base de datos (se crea automáticamente)
└── README_MATINAL.md      # Este archivo
```

## 📊 Datos del HEADCOUNT.xlsx

El sistema utiliza las siguientes columnas del archivo HEADCOUNT:

| Columna | Uso |
|---------|-----|
| **NOMBRE COMPLETO EMPLEADO** | Nombre del empleado |
| **RUTA** | Ruta o área de trabajo |
| **PUESTO** | Posición/cargo |
| **CONTRATISTA** | Empresa contratista |
| **CODIGO QR** | Para identificación rápida |
| **ESTATUS** | Solo empleados "ACTIVO" se cargan |

## 🎯 Funcionalidades del Sistema

### 🏠 Dashboard Principal
- **Métricas del día**: Total personal, entradas registradas, a tiempo, tardanzas
- **Gráficos interactivos**: Asistencias por ruta y distribución por contratista
- **Tabla en tiempo real**: Registros del día actual con colores por estado

### ✅ Registro de Entrada Matinal
- **📱 Por Código QR**: Escaneo rápido del código del empleado
- **👤 Por Nombre**: Búsqueda parcial y selección del empleado
- **📝 Manual**: Selección desde lista completa con hora personalizable
- **⏰ Control automático**: Determina "A tiempo" vs "Tardanza" (límite: 8:15 AM)

### 📊 Reportes y Análisis
- **📈 Resumen General**: Tendencias y estadísticas de puntualidad
- **🛣️ Por Ruta**: Análisis comparativo de puntualidad entre rutas
- **🏢 Por Contratista**: Eficiencia y desempeño por empresa
- **📋 Detallado**: Reportes filtrados y exportables en CSV

### 👥 Gestión de Personal
- **Lista completa**: Visualización de todo el personal activo
- **Estadísticas**: Resumen por rutas, contratistas y posiciones
- **Carga automática**: Desde archivo HEADCOUNT.xlsx

## 🔧 Uso del Sistema

### 1. Configuración Inicial
1. Asegúrate de tener el archivo **HEADCOUNT.xlsx** en la carpeta
2. Ejecuta `python setup_headcount.py`
3. Confirma la carga de empleados
4. Opcionalmente genera datos de ejemplo

### 2. Registro Diario de Entradas
1. Ve a "✅ Registro de Entrada"
2. Selecciona el método preferido:
   - **QR**: Escanea o ingresa el código
   - **Nombre**: Busca por nombre parcial
   - **Manual**: Selecciona de la lista completa
3. Confirma el registro

### 3. Consulta de Reportes
1. Ve a "📊 Reportes y Análisis"
2. Selecciona rango de fechas
3. Explora los diferentes análisis
4. Descarga reportes en CSV

### 4. Gestión de Personal
1. Ve a "👥 Gestión de Personal"
2. Revisa la lista actual
3. Recarga desde HEADCOUNT si hay cambios

## ⏰ Lógica de Puntualidad

- **A Tiempo**: Entrada antes o a las **8:15 AM**
- **Tardanza**: Entrada después de las **8:15 AM**
- **Ausente**: Sin registro de entrada

## 📈 Tipos de Análisis Disponibles

### Por Ruta
- Comparativo de puntualidad entre rutas
- Porcentajes de empleados a tiempo vs tardanzas
- Identificación de rutas con más problemas de puntualidad

### Por Contratista
- Eficiencia por empresa contratista
- Análisis de correlación empleados vs puntualidad
- Ranking de desempeño

### Tendencias Temporales
- Evolución de asistencias por día
- Patrones de puntualidad
- Detección de problemas recurrentes

## 🚨 Solución de Problemas

### No encuentra HEADCOUNT.xlsx
- Verifica que el archivo esté en la misma carpeta que `app_matinal.py`
- Asegúrate de que se llame exactamente "HEADCOUNT.xlsx"

### Error al cargar empleados
- Verifica que el archivo tenga las columnas requeridas
- Asegúrate de que haya empleados con ESTATUS = "ACTIVO"

### Base de datos no responde
- Cierra y reinicia la aplicación
- Ejecuta nuevamente `python setup_headcount.py`

### Problemas de visualización
- Actualiza el navegador (F5)
- Limpia caché del navegador
- Reinicia la aplicación

## 🔐 Configuración de Seguridad

- Datos almacenados localmente en SQLite
- Sin transmisión a servidores externos
- Respaldos automáticos disponibles en la aplicación
- Control de acceso por equipo físico

## 📱 Uso con Códigos QR

1. Cada empleado tiene un **CODIGO QR** único en el HEADCOUNT
2. En el registro, ve a la pestaña "🔍 Por Código QR"
3. Escanea con cualquier app de QR o ingresa manualmente
4. El sistema encuentra automáticamente al empleado
5. Confirma el registro con un clic

## 📊 Exportación de Datos

- **CSV de reportes**: Desde la sección "📋 Detallado"
- **Respaldo completo**: Desde "⚙️ Configuración"
- **Filtros personalizados**: Por fecha, ruta, contratista

## 🤝 Soporte

Para problemas o sugerencias:
1. Revisa este README
2. Verifica que HEADCOUNT.xlsx esté actualizado
3. Reinicia la aplicación
4. Contacta al administrador del sistema

---

**🌅 Sistema optimizado para control de entrada matinal - Desarrollado con Python y Streamlit**
