#!/usr/bin/env python3
"""
Instalador automático del sistema de asistencias
"""

import subprocess
import sys
import os

def instalar_dependencias():
    """Instala las dependencias necesarias"""
    
    dependencias = [
        'pandas',
        'streamlit', 
        'plotly',
        'openpyxl'
    ]
    
    print("📦 Instalando dependencias...")
    
    for dep in dependencias:
        print(f"   Instalando {dep}...")
        try:
            subprocess.check_call([sys.executable, '-m', 'pip', 'install', dep])
            print(f"   ✅ {dep} instalado")
        except subprocess.CalledProcessError:
            print(f"   ❌ Error instalando {dep}")
            return False
    
    return True

def verificar_archivos():
    """Verifica que los archivos necesarios existan"""
    
    archivos_requeridos = [
        'app.py',
        'database.py',
        'HEADCOUNT.xlsx'
    ]
    
    print("\n📁 Verificando archivos...")
    
    faltantes = []
    for archivo in archivos_requeridos:
        if os.path.exists(archivo):
            print(f"   ✅ {archivo}")
        else:
            print(f"   ❌ {archivo}")
            faltantes.append(archivo)
    
    return faltantes

def configurar_base_datos():
    """Configura la base de datos inicial"""
    
    print("\n🗄️ Configurando base de datos...")
    
    try:
        # Ejecutar script de carga
        resultado = subprocess.run([sys.executable, 'cargar_headcount.py'], 
                                 capture_output=True, text=True)
        
        if resultado.returncode == 0:
            print("   ✅ Base de datos configurada")
            print("   " + resultado.stdout.replace('\n', '\n   '))
            return True
        else:
            print("   ❌ Error configurando base de datos")
            print("   " + resultado.stderr.replace('\n', '\n   '))
            return False
            
    except Exception as e:
        print(f"   ❌ Error: {e}")
        return False

def main():
    print("🚀 INSTALADOR DEL SISTEMA DE ASISTENCIAS MATINALES")
    print("="*55)
    
    # Verificar Python
    print(f"\n🐍 Python {sys.version}")
    
    # Verificar archivos
    archivos_faltantes = verificar_archivos()
    
    if archivos_faltantes:
        print(f"\n❌ Faltan archivos: {', '.join(archivos_faltantes)}")
        if 'HEADCOUNT.xlsx' in archivos_faltantes:
            print("   Por favor, coloca el archivo HEADCOUNT.xlsx en esta carpeta")
        return False
    
    # Instalar dependencias
    if not instalar_dependencias():
        print("\n❌ No se pudieron instalar todas las dependencias")
        return False
    
    # Configurar base de datos
    if not configurar_base_datos():
        print("\n❌ No se pudo configurar la base de datos")
        return False
    
    print("\n" + "="*55)
    print("✅ INSTALACIÓN COMPLETADA")
    print("="*55)
    print("\n🎯 Para usar el sistema:")
    print("   • Versión web: streamlit run app.py")
    print("   • Versión consola: python sistema_simple.py")
    print("   • Probar sistema: python probar_sistema.py")
    
    print("\n📋 Funcionalidades:")
    print("   • Búsqueda rápida por DUI")
    print("   • Registro de entrada matinal")
    print("   • Dashboard con estadísticas")
    print("   • Reportes por ruta y contratista")
    
    print(f"\n👥 Empleados cargados: Revisa el resultado arriba")
    print("🕐 Hora límite para entrada: 8:15 AM")
    
    return True

if __name__ == "__main__":
    exito = main()
    if not exito:
        input("\nPresiona Enter para salir...")
        sys.exit(1)
    else:
        input("\nPresiona Enter para salir...")
