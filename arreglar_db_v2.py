#!/usr/bin/env python3
"""
Arreglar base de datos manejando duplicados
"""

import sqlite3
import pandas as pd

def arreglar_base_datos_v2():
    """Arregla la base de datos manejando DUIs duplicados"""
    
    print("🔧 Arreglando base de datos (v2)...")
    
    conn = sqlite3.connect('asistencias.db')
    cursor = conn.cursor()
    
    # Ver DUIs duplicados
    print("🔍 Buscando DUIs duplicados...")
    cursor.execute('''
        SELECT dui, COUNT(*) as cantidad 
        FROM empleados 
        WHERE dui IS NOT NULL 
        GROUP BY dui 
        HAVING COUNT(*) > 1
    ''')
    duplicados = cursor.fetchall()
    
    if duplicados:
        print(f"⚠️ Encontrados {len(duplicados)} DUIs duplicados:")
        for dui, cantidad in duplicados:
            print(f"  DUI {dui}: {cantidad} veces")
    
    # Eliminar tabla nueva si existe
    cursor.execute('DROP TABLE IF EXISTS empleados_nueva')
    
    # Crear nueva tabla
    cursor.execute('''
        CREATE TABLE empleados_nueva (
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
    
    # Copiar datos sin duplicados (tomar el primero de cada DUI)
    print("📋 Copiando datos sin duplicados...")
    cursor.execute('''
        INSERT INTO empleados_nueva (nombre, ruta, posicion, contratista, dui, activo)
        SELECT nombre, ruta, posicion, contratista, 
               CAST(dui AS TEXT) as dui_texto,
               1 as activo
        FROM empleados 
        WHERE dui IS NOT NULL
        GROUP BY dui  -- Esto toma solo el primer registro de cada DUI
    ''')
    
    filas_copiadas = cursor.rowcount
    print(f"✅ {filas_copiadas} empleados copiados")
    
    # Eliminar tabla vieja y renombrar
    cursor.execute('DROP TABLE empleados')
    cursor.execute('ALTER TABLE empleados_nueva RENAME TO empleados')
    
    conn.commit()
    conn.close()
    
    print("✅ Base de datos arreglada!")
    
    # Verificar resultado
    conn = sqlite3.connect('asistencias.db')
    df = pd.read_sql_query("SELECT * FROM empleados LIMIT 5", conn)
    total = pd.read_sql_query("SELECT COUNT(*) as total FROM empleados", conn)['total'][0]
    conn.close()
    
    print(f"\nTotal empleados: {total}")
    print("Primeros 5 empleados:")
    for _, emp in df.iterrows():
        print(f"  {emp['nombre'][:30]:<30} DUI: '{emp['dui']}'")

if __name__ == "__main__":
    arreglar_base_datos_v2()
