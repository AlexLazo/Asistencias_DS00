import sqlite3
import pandas as pd
from datetime import datetime, date
import os
from io import BytesIO

class DatabaseManager:
    def __init__(self, db_path="asistencias.db"):
        self.db_path = db_path
        self.init_database()
    
    def init_database(self):
        """Inicializa la base de datos con las tablas necesarias"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Tabla de empleados
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS empleados (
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
        
        # Tabla de asistencias - SOLO ENTRADA MATINAL
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS asistencias (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                empleado_id INTEGER,
                fecha DATE NOT NULL,
                hora_entrada TIME NOT NULL,
                estado TEXT DEFAULT 'presente', -- presente, tardanza, ausente
                observaciones TEXT,
                FOREIGN KEY (empleado_id) REFERENCES empleados (id),
                UNIQUE(empleado_id, fecha)
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def cargar_empleados_desde_excel(self, archivo_excel):
        """Carga empleados desde el archivo HEADCOUNT.xlsx"""
        try:
            df = pd.read_excel(archivo_excel)
            
            # Filtrar solo empleados activos
            df_activos = df[df['ESTATUS'] == 'ACTIVO'].copy()
            
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Limpiar tabla antes de cargar
            cursor.execute('DELETE FROM empleados')
            
            empleados_cargados = 0
            for _, row in df_activos.iterrows():
                # Usar las columnas del HEADCOUNT
                nombre = row['NOMBRE COMPLETO EMPLEADO '].strip() if pd.notna(row['NOMBRE COMPLETO EMPLEADO ']) else 'Sin nombre'
                ruta = row['RUTA'] if pd.notna(row['RUTA']) else 'Sin ruta'
                posicion = row['PUESTO'] if pd.notna(row['PUESTO']) else 'Sin puesto'
                contratista = row['CONTRATISTA'] if pd.notna(row['CONTRATISTA']) else 'Sin contratista'
                
                # Formatear DUI correctamente (9 dígitos con ceros iniciales)
                dui_raw = row['DUI'] if pd.notna(row['DUI']) else None
                if dui_raw:
                    # Convertir a string y asegurar 9 dígitos
                    dui = str(int(dui_raw)).zfill(9)
                else:
                    dui = None
                
                # Solo insertar si tiene DUI válido
                if dui and len(dui) == 9:
                    try:
                        cursor.execute('''
                            INSERT INTO empleados (nombre, ruta, posicion, contratista, dui)
                            VALUES (?, ?, ?, ?, ?)
                        ''', (nombre, ruta, posicion, contratista, dui))
                        empleados_cargados += 1
                    except sqlite3.IntegrityError:
                        # Saltar DUI duplicados
                        continue
            
            conn.commit()
            conn.close()
            return True, f"Se cargaron {empleados_cargados} empleados activos exitosamente"
        
        except Exception as e:
            return False, f"Error al cargar empleados: {str(e)}"
    
    def obtener_empleados(self):
        """Obtiene todos los empleados activos"""
        conn = sqlite3.connect(self.db_path)
        df = pd.read_sql_query('''
            SELECT * FROM empleados WHERE activo = 1
            ORDER BY nombre
        ''', conn)
        conn.close()
        return df
    
    def buscar_empleado_por_dui(self, dui):
        """Busca un empleado por su DUI (acepta formato con o sin ceros iniciales)"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Normalizar DUI a 9 dígitos
        dui_normalizado = str(dui).strip().zfill(9)
        
        cursor.execute('''
            SELECT * FROM empleados WHERE dui = ? AND activo = 1
        ''', (dui_normalizado,))
        empleado = cursor.fetchone()
        conn.close()
        
        if empleado:
            # Convertir a diccionario
            columnas = ['id', 'nombre', 'ruta', 'posicion', 'contratista', 'dui', 'activo', 'fecha_registro']
            return dict(zip(columnas, empleado))
        return None
    
    def registrar_entrada(self, empleado_id, hora_entrada=None):
        """Registra la entrada matinal de un empleado"""
        if not hora_entrada:
            hora_entrada = datetime.now().strftime("%H:%M:%S")
        
        fecha_actual = date.today()
        
        # Convertir hora_entrada a string si es un objeto time
        if isinstance(hora_entrada, str):
            hora_entrada_str = hora_entrada
            hora_entrada_obj = datetime.strptime(hora_entrada, "%H:%M:%S").time()
        elif hasattr(hora_entrada, 'strftime'):  # Es un objeto time
            hora_entrada_str = hora_entrada.strftime("%H:%M:%S")
            hora_entrada_obj = hora_entrada
        else:
            hora_entrada_str = str(hora_entrada)
            hora_entrada_obj = datetime.strptime(hora_entrada_str, "%H:%M:%S").time()
        
        # Determinar estado basado en la hora (8:15 AM es el límite)
        hora_limite = datetime.strptime("08:15", "%H:%M").time()
        estado = 'presente' if hora_entrada_obj <= hora_limite else 'tardanza'
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Verificar si ya existe un registro para hoy
        cursor.execute('''
            SELECT id FROM asistencias 
            WHERE empleado_id = ? AND fecha = ?
        ''', (empleado_id, fecha_actual))
        
        if cursor.fetchone():
            conn.close()
            return False, "Ya existe un registro de entrada para hoy"
        
        # Registrar entrada (guardar hora como string)
        cursor.execute('''
            INSERT INTO asistencias (empleado_id, fecha, hora_entrada, estado)
            VALUES (?, ?, ?, ?)
        ''', (empleado_id, fecha_actual, hora_entrada_str, estado))
        
        conn.commit()
        conn.close()
        return True, f"Entrada registrada exitosamente - Estado: {estado.upper()}"
    
    def buscar_empleado_por_qr(self, codigo_qr):
        """Busca un empleado por su código QR"""
        conn = sqlite3.connect(self.db_path)
        df = pd.read_sql_query('''
            SELECT * FROM empleados 
            WHERE codigo_qr = ? AND activo = 1
        ''', conn, params=[codigo_qr])
        conn.close()
        return df
    
    def buscar_empleado_por_nombre(self, nombre_parcial):
        """Busca empleados por nombre parcial"""
        conn = sqlite3.connect(self.db_path)
        df = pd.read_sql_query('''
            SELECT * FROM empleados 
            WHERE nombre LIKE ? AND activo = 1
            ORDER BY nombre
        ''', conn, params=[f'%{nombre_parcial}%'])
        conn.close()
        return df
    
    def obtener_estadisticas_por_ruta(self):
        """Obtiene estadísticas de asistencias matinales por ruta"""
        conn = sqlite3.connect(self.db_path)
        
        query = '''
            SELECT 
                e.ruta,
                COUNT(DISTINCT e.id) as total_empleados,
                COUNT(a.id) as total_registros,
                SUM(CASE WHEN a.estado = 'presente' THEN 1 ELSE 0 END) as a_tiempo,
                SUM(CASE WHEN a.estado = 'tardanza' THEN 1 ELSE 0 END) as tardanzas
            FROM empleados e
            LEFT JOIN asistencias a ON e.id = a.empleado_id
            WHERE e.activo = 1
            GROUP BY e.ruta
            ORDER BY e.ruta
        '''
        
        df = pd.read_sql_query(query, conn)
        conn.close()
        return df
    
    def obtener_estadisticas_por_contratista(self):
        """Obtiene estadísticas de asistencias matinales por contratista"""
        conn = sqlite3.connect(self.db_path)
        
        query = '''
            SELECT 
                e.contratista,
                COUNT(DISTINCT e.id) as total_empleados,
                COUNT(a.id) as total_registros,
                SUM(CASE WHEN a.estado = 'presente' THEN 1 ELSE 0 END) as a_tiempo,
                SUM(CASE WHEN a.estado = 'tardanza' THEN 1 ELSE 0 END) as tardanzas
            FROM empleados e
            LEFT JOIN asistencias a ON e.id = a.empleado_id
            WHERE e.activo = 1
            GROUP BY e.contratista
            ORDER BY e.contratista
        '''
        
        df = pd.read_sql_query(query, conn)
        conn.close()
        return df
    
    def obtener_asistencias_detalle(self, fecha_inicio=None, fecha_fin=None):
        """Obtiene un reporte detallado de asistencias con DUI"""
        conn = sqlite3.connect(self.db_path)
        
        query = '''
            SELECT 
                e.id as empleado_id,
                e.nombre,
                e.ruta,
                e.posicion,
                e.contratista,
                e.dui,
                a.fecha,
                a.hora_entrada,
                a.estado,
                a.observaciones
            FROM empleados e
            LEFT JOIN asistencias a ON e.id = a.empleado_id
            WHERE e.activo = 1
        '''
        
        params = []
        if fecha_inicio:
            query += ' AND a.fecha >= ?'
            params.append(fecha_inicio)
        if fecha_fin:
            query += ' AND a.fecha <= ?'
            params.append(fecha_fin)
            
        query += ' ORDER BY a.fecha DESC, e.nombre'
        
        df = pd.read_sql_query(query, conn, params=params)
        conn.close()
        return df
    
    def generar_reporte_excel(self, fecha_inicio=None, fecha_fin=None):
        """Genera un reporte completo en formato Excel"""
        # Obtener todos los datos
        df_asistencias = self.obtener_asistencias_detalle(fecha_inicio, fecha_fin)
        df_estadisticas_ruta = self.obtener_estadisticas_por_ruta()
        df_estadisticas_contratista = self.obtener_estadisticas_por_contratista()
        df_empleados = self.obtener_empleados()
        
        # Crear buffer en memoria
        buffer = BytesIO()
        
        # Crear archivo Excel con múltiples hojas
        with pd.ExcelWriter(buffer, engine='openpyxl') as writer:
            # Hoja 1: Asistencias detalladas
            if not df_asistencias.empty:
                df_asistencias.to_excel(writer, sheet_name='Asistencias_Detalle', index=False)
            
            # Hoja 2: Estadísticas por ruta
            if not df_estadisticas_ruta.empty:
                df_estadisticas_ruta.to_excel(writer, sheet_name='Estadisticas_Ruta', index=False)
            
            # Hoja 3: Estadísticas por contratista
            if not df_estadisticas_contratista.empty:
                df_estadisticas_contratista.to_excel(writer, sheet_name='Estadisticas_Contratista', index=False)
            
            # Hoja 4: Lista de empleados
            if not df_empleados.empty:
                df_empleados.to_excel(writer, sheet_name='Lista_Empleados', index=False)
        
        buffer.seek(0)
        return buffer
    
    def generar_reporte_asistencias_excel(self, fecha_inicio=None, fecha_fin=None, filtros=None):
        """Genera reporte específico de asistencias en Excel con filtros aplicados"""
        df = self.obtener_asistencias_detalle(fecha_inicio, fecha_fin)
        
        # Aplicar filtros si se proporcionan
        if filtros and not df.empty:
            if 'ruta' in filtros and filtros['ruta'] != 'Todas':
                df = df[df['ruta'] == filtros['ruta']]
            if 'contratista' in filtros and filtros['contratista'] != 'Todos':
                df = df[df['contratista'] == filtros['contratista']]
            if 'estado' in filtros and filtros['estado'] != 'Todos':
                df = df[df['estado'] == filtros['estado']]
        
        # Crear buffer en memoria
        buffer = BytesIO()
        
        # Generar Excel
        with pd.ExcelWriter(buffer, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name='Reporte_Asistencias', index=False)
            
            # Opcional: agregar una hoja de resumen
            if not df.empty:
                resumen = {
                    'Total Registros': [len(df)],
                    'Presentes': [len(df[df['estado'] == 'presente'])],
                    'Tardanzas': [len(df[df['estado'] == 'tardanza'])],
                    'Ausentes': [len(df[df['estado'] == 'ausente'])],
                    'Fecha Inicio': [fecha_inicio if fecha_inicio else 'N/A'],
                    'Fecha Fin': [fecha_fin if fecha_fin else 'N/A']
                }
                df_resumen = pd.DataFrame(resumen)
                df_resumen.to_excel(writer, sheet_name='Resumen', index=False)
        
        buffer.seek(0)
        return buffer
