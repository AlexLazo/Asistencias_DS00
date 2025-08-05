#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Demo del sistema de asistencias - registrar algunas entradas de prueba
"""

from database import DatabaseManager
from datetime import datetime, time
import random

def demo_sistema():
    """Registra algunas entradas de prueba para demostrar el sistema"""
    
    db = DatabaseManager()
    empleados = db.obtener_empleados()
    
    print("=== DEMO DEL SISTEMA DE ASISTENCIAS ===")
    print(f"Empleados disponibles: {len(empleados)}")
    
    # Seleccionar algunos empleados para demo
    empleados_demo = empleados.head(5)
    
    print(f"\nRegistrando entradas de prueba...")
    
    for i, (_, emp) in enumerate(empleados_demo.iterrows()):
        # Generar hora aleatoria entre 7:00 y 9:00
        hora_base = random.randint(7*60, 9*60)  # minutos desde medianoche
        horas = hora_base // 60
        minutos = hora_base % 60
        hora_entrada = time(horas, minutos)
        
        # Registrar entrada
        exito, mensaje = db.registrar_entrada(emp['id'], hora_entrada.strftime('%H:%M:%S'))
        
        estado = "A tiempo" if hora_entrada <= time(8, 15) else "Tardanza"
        estado_emoji = "✓" if hora_entrada <= time(8, 15) else "⏰"
        
        print(f"  {i+1}. {emp['nombre'][:25]:<25} DUI: {emp['dui']} - {hora_entrada.strftime('%H:%M')} {estado_emoji} {estado}")
        
        if not exito and "ya existe" not in mensaje:
            print(f"      Error: {mensaje}")
    
    print(f"\nDemo completado!")
    print(f"\nPara ver los resultados:")
    print(f"  • Ejecuta: streamlit run app.py")
    print(f"  • Ve al Dashboard Principal")
    print(f"  • O usa: python sistema_simple.py (opción 3)")

if __name__ == "__main__":
    demo_sistema()
