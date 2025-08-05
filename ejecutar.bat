@echo off
echo.
echo ==========================================
echo   SISTEMA DE ASISTENCIAS MATINALES DS00
echo ==========================================
echo.

echo Verificando instalacion de Python...
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python no esta instalado o no esta en el PATH
    echo Por favor instala Python desde https://python.org
    pause
    exit /b 1
)

echo Python encontrado!
echo.

echo Instalando dependencias...
pip install -r requirements.txt
if errorlevel 1 (
    echo ERROR: No se pudieron instalar las dependencias
    pause
    exit /b 1
)

echo.
echo Dependencias instaladas exitosamente!
echo.

echo Verificando archivo HEADCOUNT.xlsx...
if exist "HEADCOUNT.xlsx" (
    echo ✅ HEADCOUNT.xlsx encontrado
    echo.
    echo ¿Deseas cargar/actualizar los datos del HEADCOUNT? (S/N)
    set /p respuesta=
    if /i "%respuesta%"=="S" (
        echo Cargando datos del HEADCOUNT...
        python setup_headcount.py
        echo.
    )
) else (
    echo ❌ ADVERTENCIA: No se encontro HEADCOUNT.xlsx
    echo El sistema funcionara pero sin datos de empleados
    echo.
)

echo Iniciando aplicacion de asistencias matinales...
echo.
echo La aplicacion se abrira en tu navegador en http://localhost:8501
echo Para detener la aplicacion, presiona Ctrl+C en esta ventana
echo.
pause
streamlit run app_matinal.py
