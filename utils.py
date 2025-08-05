import pandas as pd
import sqlite3
from datetime import datetime, time
import streamlit as st

class Utils:
    """Utilidades adicionales para el sistema de asistencias"""
    
    @staticmethod
    def calcular_horas_trabajadas(hora_entrada, hora_salida):
        """Calcula las horas trabajadas entre entrada y salida"""
        if not hora_entrada or not hora_salida:
            return None
        
        # Convertir strings a objetos time si es necesario
        if isinstance(hora_entrada, str):
            hora_entrada = datetime.strptime(hora_entrada, '%H:%M:%S').time()
        if isinstance(hora_salida, str):
            hora_salida = datetime.strptime(hora_salida, '%H:%M:%S').time()
        
        # Convertir a datetime para hacer cálculos
        fecha_base = datetime.today().date()
        dt_entrada = datetime.combine(fecha_base, hora_entrada)
        dt_salida = datetime.combine(fecha_base, hora_salida)
        
        # Si la salida es antes que la entrada, asumimos que es del día siguiente
        if dt_salida < dt_entrada:
            dt_salida += pd.Timedelta(days=1)
        
        diferencia = dt_salida - dt_entrada
        return diferencia.total_seconds() / 3600  # Retorna horas como float
    
    @staticmethod
    def determinar_estado_asistencia(hora_entrada, hora_limite=time(8, 15)):
        """Determina el estado de asistencia basado en la hora de entrada"""
        if not hora_entrada:
            return 'ausente'
        
        if isinstance(hora_entrada, str):
            hora_entrada = datetime.strptime(hora_entrada, '%H:%M:%S').time()
        
        if hora_entrada <= hora_limite:
            return 'presente'
        else:
            return 'tardanza'
    
    @staticmethod
    def generar_reporte_excel(df, nombre_archivo="reporte_asistencias.xlsx"):
        """Genera un archivo Excel con el reporte de asistencias"""
        try:
            with pd.ExcelWriter(nombre_archivo, engine='openpyxl') as writer:
                # Hoja principal con todos los datos
                df.to_excel(writer, sheet_name='Asistencias', index=False)
                
                # Hoja con resumen por empleado
                if not df.empty and 'nombre' in df.columns:
                    resumen_empleado = df.groupby('nombre').agg({
                        'fecha': 'count',
                        'estado': lambda x: (x == 'presente').sum(),
                        'hora_entrada': 'count'
                    }).rename(columns={
                        'fecha': 'total_dias',
                        'estado': 'dias_presente',
                        'hora_entrada': 'dias_registrados'
                    })
                    
                    resumen_empleado['porcentaje_asistencia'] = (
                        resumen_empleado['dias_presente'] / resumen_empleado['total_dias'] * 100
                    ).round(2)
                    
                    resumen_empleado.to_excel(writer, sheet_name='Resumen_Empleados')
                
                # Hoja con resumen por ruta
                if not df.empty and 'ruta' in df.columns:
                    resumen_ruta = df.groupby('ruta').agg({
                        'fecha': 'count',
                        'estado': lambda x: (x == 'presente').sum(),
                        'nombre': 'nunique'
                    }).rename(columns={
                        'fecha': 'total_registros',
                        'estado': 'total_presentes',
                        'nombre': 'total_empleados'
                    })
                    
                    resumen_ruta['porcentaje_asistencia'] = (
                        resumen_ruta['total_presentes'] / resumen_ruta['total_registros'] * 100
                    ).round(2)
                    
                    resumen_ruta.to_excel(writer, sheet_name='Resumen_Rutas')
            
            return True, f"Reporte guardado como {nombre_archivo}"
        
        except Exception as e:
            return False, f"Error al generar reporte: {str(e)}"
    
    @staticmethod
    def validar_archivo_excel(archivo):
        """Valida que un archivo Excel tenga el formato correcto"""
        try:
            df = pd.read_excel(archivo)
            columnas_requeridas = ['nombre', 'ruta', 'posicion', 'contratista']
            columnas_faltantes = [col for col in columnas_requeridas if col not in df.columns]
            
            if columnas_faltantes:
                return False, f"Faltan columnas: {', '.join(columnas_faltantes)}"
            
            # Verificar que no haya filas vacías en columnas críticas
            filas_vacias = df[columnas_requeridas].isnull().any(axis=1).sum()
            if filas_vacias > 0:
                return False, f"Hay {filas_vacias} filas con datos faltantes"
            
            return True, f"Archivo válido con {len(df)} empleados"
        
        except Exception as e:
            return False, f"Error al leer archivo: {str(e)}"
    
    @staticmethod
    def obtener_estadisticas_generales(db_manager):
        """Obtiene estadísticas generales del sistema"""
        try:
            conn = sqlite3.connect(db_manager.db_path)
            
            stats = {}
            
            # Total de empleados
            stats['total_empleados'] = pd.read_sql_query(
                "SELECT COUNT(*) as count FROM empleados WHERE activo = 1", conn
            )['count'].iloc[0]
            
            # Total de registros de asistencias
            stats['total_registros'] = pd.read_sql_query(
                "SELECT COUNT(*) as count FROM asistencias", conn
            )['count'].iloc[0]
            
            # Registros del último mes
            stats['registros_ultimo_mes'] = pd.read_sql_query(
                "SELECT COUNT(*) as count FROM asistencias WHERE fecha >= date('now', '-30 days')", conn
            )['count'].iloc[0]
            
            # Promedio de asistencia
            if stats['total_registros'] > 0:
                stats['promedio_asistencia'] = pd.read_sql_query(
                    "SELECT AVG(CASE WHEN estado = 'presente' THEN 1.0 ELSE 0.0 END) * 100 as promedio FROM asistencias", conn
                )['promedio'].iloc[0]
            else:
                stats['promedio_asistencia'] = 0
            
            # Día con más asistencias
            dia_max = pd.read_sql_query(
                "SELECT fecha, COUNT(*) as registros FROM asistencias GROUP BY fecha ORDER BY registros DESC LIMIT 1", conn
            )
            
            if not dia_max.empty:
                stats['dia_max_asistencias'] = {
                    'fecha': dia_max['fecha'].iloc[0],
                    'registros': dia_max['registros'].iloc[0]
                }
            else:
                stats['dia_max_asistencias'] = {'fecha': 'N/A', 'registros': 0}
            
            conn.close()
            return stats
        
        except Exception as e:
            st.error(f"Error obteniendo estadísticas: {str(e)}")
            return {}
    
    @staticmethod
    def limpiar_datos_antiguos(db_manager, dias_antiguedad=90):
        """Limpia datos de asistencias más antiguos que X días"""
        try:
            conn = sqlite3.connect(db_manager.db_path)
            cursor = conn.cursor()
            
            # Contar registros a eliminar
            cursor.execute(
                "SELECT COUNT(*) FROM asistencias WHERE fecha < date('now', '-{} days')".format(dias_antiguedad)
            )
            registros_a_eliminar = cursor.fetchone()[0]
            
            if registros_a_eliminar == 0:
                conn.close()
                return True, "No hay registros antiguos para eliminar"
            
            # Eliminar registros antiguos
            cursor.execute(
                "DELETE FROM asistencias WHERE fecha < date('now', '-{} days')".format(dias_antiguedad)
            )
            
            conn.commit()
            conn.close()
            
            return True, f"Se eliminaron {registros_a_eliminar} registros antiguos"
        
        except Exception as e:
            return False, f"Error al limpiar datos: {str(e)}"
    
    @staticmethod
    def formatear_tiempo(segundos):
        """Convierte segundos a formato HH:MM"""
        if segundos is None:
            return "N/A"
        
        horas = int(segundos // 3600)
        minutos = int((segundos % 3600) // 60)
        return f"{horas:02d}:{minutos:02d}"
    
    @staticmethod
    def exportar_backup_completo(db_manager, incluir_fecha=True):
        """Exporta un backup completo de la base de datos"""
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S") if incluir_fecha else ""
            
            # Exportar empleados
            df_empleados = db_manager.obtener_empleados()
            nombre_empleados = f"backup_empleados_{timestamp}.xlsx" if timestamp else "backup_empleados.xlsx"
            df_empleados.to_excel(nombre_empleados, index=False)
            
            # Exportar asistencias
            df_asistencias = db_manager.obtener_asistencias_detalle()
            nombre_asistencias = f"backup_asistencias_{timestamp}.xlsx" if timestamp else "backup_asistencias.xlsx"
            df_asistencias.to_excel(nombre_asistencias, index=False)
            
            return True, f"Backup creado: {nombre_empleados}, {nombre_asistencias}"
        
        except Exception as e:
            return False, f"Error creando backup: {str(e)}"
