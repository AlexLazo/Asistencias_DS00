#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Arreglar formato de DUI - mantener ceros iniciales
"""

import sqlite3
import pandas as pd

def arreglar_formato_dui():
    """Arregla el formato de DUI para mantener ceros iniciales"""
    
    print("Arreglando formato de DUI...")
    
    conn = sqlite3.connect('asistencias.db')
    cursor = conn.cursor()
    
    # Ver algunos DUIs actuales
    cursor.execute("SELECT id, nombre, dui FROM empleados LIMIT 5")
    ejemplos = cursor.fetchall()
    
    print("DUIs actuales (primeros 5):")
    for emp_id, nombre, dui in ejemplos:
        print(f"  {nombre[:30]:<30} DUI: '{dui}' (longitud: {len(str(dui))})")
    
    # Actualizar todos los DUIs para que tengan formato correcto (9 dígitos con ceros)
    print("\nActualizando formato de DUI...")
    
    cursor.execute("SELECT id, dui FROM empleados")
    empleados = cursor.fetchall()
    
    actualizados = 0
    for emp_id, dui_actual in empleados:
        # Convertir a string y agregar ceros al inicio si es necesario
        dui_numero = str(dui_actual).strip()
        
        # Solo actualizar si tiene menos de 9 dígitos
        if len(dui_numero) < 9:
            dui_formateado = dui_numero.zfill(9)  # Rellena con ceros a la izquierda
            
            cursor.execute(
                "UPDATE empleados SET dui = ? WHERE id = ?",
                (dui_formateado, emp_id)
            )
            actualizados += 1
            print(f"  {dui_numero} -> {dui_formateado}")
    
    conn.commit()
    
    print(f"\nActualizados {actualizados} DUIs")
    
    # Verificar resultado
    cursor.execute("SELECT id, nombre, dui FROM empleados LIMIT 5")
    ejemplos_nuevos = cursor.fetchall()
    
    print("\nDUIs después del arreglo:")
    for emp_id, nombre, dui in ejemplos_nuevos:
        print(f"  {nombre[:30]:<30} DUI: '{dui}' (longitud: {len(str(dui))})")
    
    conn.close()
    print("\nFormato de DUI corregido!")

if __name__ == "__main__":
    arreglar_formato_dui()
