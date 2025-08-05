import pandas as pd
from database import DatabaseManager
import os

def cargar_headcount():
    """Carga los empleados desde el archivo HEADCOUNT.xlsx"""
    
    print("🔧 Cargando empleados desde HEADCOUNT.xlsx...")
    
    # Verificar que existe el archivo
    if not os.path.exists('HEADCOUNT.xlsx'):
        print("❌ No se encontró el archivo HEADCOUNT.xlsx")
        print("   Asegúrate de que el archivo esté en la carpeta del proyecto")
        return
    
    # Inicializar base de datos
    db = DatabaseManager()
    
    try:
        # Cargar empleados desde HEADCOUNT
        exito, mensaje = db.cargar_empleados_desde_excel('HEADCOUNT.xlsx')
        
        if exito:
            print(f"✅ {mensaje}")
            
            # Mostrar estadísticas
            df_empleados = db.obtener_empleados()
            print(f"\n📊 Estadísticas:")
            print(f"   • Total empleados cargados: {len(df_empleados)}")
            
            # Estadísticas por ruta
            rutas = df_empleados['ruta'].value_counts()
            print(f"   • Empleados por ruta:")
            for ruta, count in rutas.items():
                print(f"     - {ruta}: {count}")
            
            # Estadísticas por contratista
            contratistas = df_empleados['contratista'].value_counts()
            print(f"   • Empleados por contratista:")
            for contratista, count in contratistas.items():
                print(f"     - {contratista}: {count}")
            
            print(f"\n🚀 Para ejecutar la aplicación, usa el comando:")
            print(f"streamlit run app.py")
            
        else:
            print(f"❌ {mensaje}")
    
    except Exception as e:
        print(f"❌ Error cargando empleados: {e}")

if __name__ == "__main__":
    cargar_headcount()
