#!/usr/bin/env python3
"""
Arreglar la base de datos - mover DUI a la columna correcta
"""

import sqlite3
import pandas as pd

def arreglar_base_datos():
    """Arregla la estructura de la base de datos"""
    
    print("🔧 Arreglando base de datos...")
    
    conn = sqlite3.connect('asistencias.db')
    cursor = conn.cursor()
    
    # Ver la estructura actual
    cursor.execute("PRAGMA table_info(empleados)")
    estructura = cursor.fetchall()
    print("Estructura actual:")
    for col in estructura:
        print(f"  {col}")
    
    # Crear nueva tabla con estructura correcta
    print("\n📝 Creando nueva tabla...")
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS empleados_nueva (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre TEXT NOT NULL,
            ruta TEXT NOT NULL,
            posicion TEXT NOT NULL,
            contratista TEXT NOT NULL,
            dui TEXT UNIQUE NOT NULL,
            activo BOOLEAN DEFAULT 1,
            fecha_registro TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Copiar datos corrigiendo las columnas
    print("📋 Copiando datos...")
    cursor.execute('''
        INSERT INTO empleados_nueva (nombre, ruta, posicion, contratista, dui, activo)
        SELECT nombre, ruta, posicion, contratista, 
               CAST(activo AS TEXT) as dui,  -- El DUI está en la columna activo
               1 as activo                   -- Todos activos
        FROM empleados
    ''')
    
    # Eliminar tabla vieja y renombrar
    print("🔄 Reemplazando tabla...")
    cursor.execute('DROP TABLE empleados')
    cursor.execute('ALTER TABLE empleados_nueva RENAME TO empleados')
    
    conn.commit()
    conn.close()
    
    print("✅ Base de datos arreglada!")
    
    # Verificar resultado
    conn = sqlite3.connect('asistencias.db')
    df = pd.read_sql_query("SELECT * FROM empleados LIMIT 5", conn)
    conn.close()
    
    print("\nPrimeros 5 empleados después del arreglo:")
    for _, emp in df.iterrows():
        print(f"  {emp['nombre'][:30]:<30} DUI: '{emp['dui']}'")

if __name__ == "__main__":
    arreglar_base_datos()
