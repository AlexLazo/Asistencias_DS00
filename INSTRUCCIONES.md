# 🌅 Sistema de Control de Entrada Matinal

## ✅ ¡SISTEMA LISTO PARA USAR!

El sistema ha sido configurado correctamente y está funcionando con **65 empleados** cargados desde HEADCOUNT.xlsx.

### 🚀 Formas de ejecutar el sistema:

#### 1. 📱 Versión Web (Recomendada)
```bash
streamlit run app.py
```
- Interfaz moderna y fácil de usar
- Búsqueda por DUI integrada
- Dashboard con gráficos
- Reportes avanzados

#### 2. 💻 Versión Consola (Básica)
```bash
python sistema_simple.py
```
- Funciona sin dependencias web
- Ideal para pruebas rápidas
- Menú interactivo

#### 3. 🧪 Probar Funcionalidad
```bash
python probar_sistema.py
```
- Verifica que todo funcione
- Prueba búsqueda por DUI
- Valida conexión a BD

### 🔧 Si necesitas instalar dependencias:
```bash
python instalar.py
```

### 📊 Características del Sistema:

✅ **Búsqueda por DUI**: Encuentra empleados rápidamente  
✅ **Registro automático**: Hora actual con un clic  
✅ **Estados automáticos**: A tiempo (≤8:15 AM) o Tardanza (>8:15 AM)  
✅ **Dashboard**: Métricas y gráficos en tiempo real  
✅ **Reportes**: Por ruta, contratista y período  
✅ **Exportación**: Descarga reportes en CSV  

### 👥 Datos Cargados:
- **65 empleados activos** desde HEADCOUNT.xlsx
- **24 rutas** diferentes (DS0001, DS0002, etc.)
- **3 contratistas** principales

### 🕐 Configuración:
- **Hora límite**: 8:15 AM
- **Solo entrada**: No se registra salida
- **Base de datos**: SQLite local (asistencias.db)

### 📱 Uso diario típico:

1. **Abrir sistema**: `streamlit run app.py`
2. **Ir a "🌅 Registro de Entrada"**
3. **Ingresar DUI** en la pestaña "🔍 Búsqueda por DUI"
4. **Confirmar** con "✅ Registrar Entrada"
5. **Ver estado**: A tiempo ✅ o Tardanza ⏰

### 📊 Ver reportes:
1. **Ir a "📊 Reportes y Análisis"**
2. **Seleccionar período** de fechas
3. **Explorar tabs**: General, Por Ruta, Por Contratista
4. **Descargar** reportes si es necesario

### 🔍 Búsqueda rápida de empleados:
- Usa el DUI sin guiones (ej: 12345678)
- El sistema encuentra automáticamente al empleado
- Muestra: nombre, ruta, puesto, contratista

### ⚙️ Archivos importantes:
- `asistencias.db` - Base de datos principal
- `HEADCOUNT.xlsx` - Datos de empleados
- `app.py` - Aplicación web
- `database.py` - Gestión de datos

### 🆘 Solución de problemas:

**Error "streamlit no encontrado":**
```bash
pip install streamlit
```

**DUI no encontrado:**
- Verifica que esté en HEADCOUNT.xlsx como ACTIVO
- Usa solo números (sin guiones)

**Base de datos corrupta:**
```bash
python cargar_headcount.py
```

---

**¡El sistema está listo! Comienza con: `streamlit run app.py`** 🚀
