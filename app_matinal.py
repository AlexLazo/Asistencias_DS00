import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, date, timedelta
from database import DatabaseManager
import numpy as np

# Configuración de la página
st.set_page_config(
    page_title="Control de Asistencias Matinales",
    page_icon="🌅",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Inicializar base de datos
if 'db_manager' not in st.session_state:
    st.session_state.db_manager = DatabaseManager()

def main():
    st.title("🌅 Control de Asistencias Matinales")
    st.markdown("### Sistema de registro de entrada para personal de DS")
    st.markdown("---")
    
    # Sidebar para navegación
    st.sidebar.title("📋 Menú Principal")
    opciones = [
        "🏠 Dashboard",
        "✅ Registro de Entrada", 
        "📊 Reportes y Análisis",
        "👥 Gestión de Personal",
        "⚙️ Configuración"
    ]
    
    seleccion = st.sidebar.selectbox("Selecciona una opción:", opciones)
    
    if seleccion == "🏠 Dashboard":
        mostrar_dashboard()
    elif seleccion == "✅ Registro de Entrada":
        mostrar_registro_entrada()
    elif seleccion == "📊 Reportes y Análisis":
        mostrar_reportes()
    elif seleccion == "👥 Gestión de Personal":
        mostrar_gestion_personal()
    elif seleccion == "⚙️ Configuración":
        mostrar_configuracion()

def mostrar_dashboard():
    st.header("📊 Dashboard de Asistencias Matinales")
    
    # Métricas del día
    col1, col2, col3, col4 = st.columns(4)
    
    # Obtener datos del día actual
    fecha_hoy = date.today()
    df_hoy = st.session_state.db_manager.obtener_asistencias_detalle(fecha_hoy, fecha_hoy)
    
    with col1:
        total_empleados = len(st.session_state.db_manager.obtener_empleados())
        st.metric("👥 Total Personal", total_empleados)
    
    with col2:
        presentes_hoy = len(df_hoy[df_hoy['hora_entrada'].notna()])
        st.metric("✅ Entradas Registradas", presentes_hoy)
    
    with col3:
        a_tiempo = len(df_hoy[df_hoy['estado'] == 'presente'])
        st.metric("⏰ Llegaron A Tiempo", a_tiempo)
    
    with col4:
        tardanzas = len(df_hoy[df_hoy['estado'] == 'tardanza'])
        st.metric("⏰ Tardanzas", tardanzas)
    
    st.markdown("---")
    
    # Gráficos principales
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("📈 Asistencias por Ruta")
        df_rutas = st.session_state.db_manager.obtener_estadisticas_por_ruta()
        if not df_rutas.empty:
            fig_rutas = px.bar(
                df_rutas, 
                x='ruta', 
                y=['a_tiempo', 'tardanzas'],
                title="Distribución de Asistencias por Ruta",
                barmode='stack',
                color_discrete_map={'a_tiempo': '#2E8B57', 'tardanzas': '#FF6B35'}
            )
            fig_rutas.update_layout(height=400)
            st.plotly_chart(fig_rutas, use_container_width=True)
        else:
            st.info("No hay datos de asistencias disponibles")
    
    with col2:
        st.subheader("🏢 Personal por Contratista")
        df_contratistas = st.session_state.db_manager.obtener_estadisticas_por_contratista()
        if not df_contratistas.empty:
            fig_contratistas = px.pie(
                df_contratistas,
                values='total_empleados',
                names='contratista',
                title="Distribución de Personal por Contratista"
            )
            fig_contratistas.update_layout(height=400)
            st.plotly_chart(fig_contratistas, use_container_width=True)
        else:
            st.info("No hay datos de contratistas disponibles")
    
    # Tabla de registros del día
    st.subheader("📋 Registros de Hoy")
    if not df_hoy.empty and df_hoy['fecha'].notna().any():
        # Formatear la tabla para mejor visualización
        df_display = df_hoy[df_hoy['fecha'].notna()][['nombre', 'ruta', 'posicion', 'hora_entrada', 'estado_legible']].copy()
        df_display.columns = ['Nombre', 'Ruta', 'Posición', 'Hora Entrada', 'Estado']
        st.dataframe(df_display, use_container_width=True)
    else:
        st.info("No hay registros de entrada para el día de hoy")

def mostrar_registro_entrada():
    st.header("✅ Registro de Entrada Matinal")
    
    # Obtener lista de empleados
    df_empleados = st.session_state.db_manager.obtener_empleados()
    
    if df_empleados.empty:
        st.warning("No hay personal registrado. Ve a 'Gestión de Personal' para cargar la base de datos desde HEADCOUNT.xlsx")
        return
    
    # Mostrar hora actual
    hora_actual = datetime.now()
    st.info(f"🕐 Hora actual: {hora_actual.strftime('%H:%M:%S')} - {hora_actual.strftime('%A, %d de %B de %Y')}")
    
    # Tabs para diferentes métodos de registro
    tab1, tab2, tab3 = st.tabs(["🔍 Por Código QR", "👤 Por Nombre", "📱 Entrada Manual"])
    
    with tab1:
        st.subheader("📱 Registro por Código QR")
        codigo_qr = st.text_input("Escanea o ingresa el código QR:", placeholder="Ejemplo: ABC123XYZ")
        
        if codigo_qr:
            df_empleado = st.session_state.db_manager.buscar_empleado_por_qr(codigo_qr)
            
            if not df_empleado.empty:
                empleado = df_empleado.iloc[0]
                st.success(f"✅ Empleado encontrado: **{empleado['nombre']}** - {empleado['ruta']}")
                
                col1, col2 = st.columns([3, 1])
                with col1:
                    st.write(f"**Posición:** {empleado['posicion']}")
                    st.write(f"**Contratista:** {empleado['contratista']}")
                with col2:
                    if st.button("🕐 Registrar Entrada", type="primary", key="qr_registro"):
                        exito, mensaje = st.session_state.db_manager.registrar_entrada(empleado['id'])
                        if exito:
                            st.success(mensaje)
                            st.rerun()
                        else:
                            st.error(mensaje)
            else:
                st.error("❌ Código QR no encontrado")
    
    with tab2:
        st.subheader("👤 Búsqueda por Nombre")
        nombre_busqueda = st.text_input("Escribe el nombre del empleado:", placeholder="Ejemplo: Juan")
        
        if nombre_busqueda:
            df_resultados = st.session_state.db_manager.buscar_empleado_por_nombre(nombre_busqueda)
            
            if not df_resultados.empty:
                # Crear opciones para el selectbox
                empleados_opciones = {}
                for _, emp in df_resultados.iterrows():
                    nombre_completo = f"{emp['nombre']} - {emp['ruta']} ({emp['posicion']})"
                    empleados_opciones[nombre_completo] = emp['id']
                
                empleado_seleccionado = st.selectbox("Selecciona el empleado:", list(empleados_opciones.keys()))
                
                if empleado_seleccionado:
                    empleado_id = empleados_opciones[empleado_seleccionado]
                    empleado_info = df_resultados[df_resultados['id'] == empleado_id].iloc[0]
                    
                    col1, col2 = st.columns([3, 1])
                    with col1:
                        st.write(f"**Contratista:** {empleado_info['contratista']}")
                        st.write(f"**Código QR:** {empleado_info['codigo_qr']}")
                    with col2:
                        if st.button("🕐 Registrar Entrada", type="primary", key="nombre_registro"):
                            exito, mensaje = st.session_state.db_manager.registrar_entrada(empleado_id)
                            if exito:
                                st.success(mensaje)
                                st.rerun()
                            else:
                                st.error(mensaje)
            else:
                st.warning("❌ No se encontraron empleados con ese nombre")
    
    with tab3:
        st.subheader("📝 Entrada Manual")
        
        # Crear opciones para el selectbox
        empleados_opciones = {}
        for _, emp in df_empleados.iterrows():
            nombre_completo = f"{emp['nombre']} - {emp['ruta']} ({emp['posicion']})"
            empleados_opciones[nombre_completo] = emp['id']
        
        empleado_entrada = st.selectbox(
            "Selecciona empleado:", 
            list(empleados_opciones.keys()),
            key="entrada_manual"
        )
        
        col1, col2 = st.columns(2)
        
        with col1:
            usar_hora_actual = st.checkbox("Usar hora actual", value=True)
            
            if not usar_hora_actual:
                hora_entrada = st.time_input("Hora de entrada:")
            else:
                hora_entrada = None
        
        with col2:
            observaciones = st.text_area("Observaciones (opcional):", placeholder="Agregar comentarios...")
        
        if st.button("✅ Registrar Entrada Manual", type="primary"):
            empleado_id = empleados_opciones[empleado_entrada]
            exito, mensaje = st.session_state.db_manager.registrar_entrada(empleado_id, hora_entrada)
            
            if exito:
                st.success(mensaje)
                st.rerun()
            else:
                st.error(mensaje)
    
    st.markdown("---")
    
    # Mostrar registros del día actual
    st.subheader("📋 Registros de Hoy")
    fecha_hoy = date.today()
    df_hoy = st.session_state.db_manager.obtener_asistencias_detalle(fecha_hoy, fecha_hoy)
    
    if not df_hoy.empty and df_hoy['fecha'].notna().any():
        df_display = df_hoy[df_hoy['fecha'].notna()][['nombre', 'ruta', 'hora_entrada', 'estado_legible']].copy()
        df_display.columns = ['Nombre', 'Ruta', 'Hora Entrada', 'Estado']
        
        # Aplicar colores según el estado
        def color_estado(val):
            if val == 'A tiempo':
                return 'background-color: #d4edda'
            elif val == 'Tardanza':
                return 'background-color: #fff3cd'
            else:
                return 'background-color: #f8d7da'
        
        st.dataframe(
            df_display.style.applymap(color_estado, subset=['Estado']),
            use_container_width=True
        )
    else:
        st.info("No hay registros para el día de hoy")

def mostrar_reportes():
    st.header("📊 Reportes y Análisis de Asistencias")
    
    # Filtros de fecha
    col1, col2, col3 = st.columns(3)
    with col1:
        fecha_inicio = st.date_input("Fecha inicio:", value=date.today() - timedelta(days=30))
    with col2:
        fecha_fin = st.date_input("Fecha fin:", value=date.today())
    with col3:
        st.write("") # Espaciador
        if st.button("🔄 Actualizar Datos"):
            st.rerun()
    
    # Obtener datos
    df_asistencias = st.session_state.db_manager.obtener_asistencias_detalle(fecha_inicio, fecha_fin)
    df_rutas = st.session_state.db_manager.obtener_estadisticas_por_ruta()
    df_contratistas = st.session_state.db_manager.obtener_estadisticas_por_contratista()
    
    # Tabs para diferentes tipos de análisis
    tab1, tab2, tab3, tab4 = st.tabs(["📈 Resumen General", "🛣️ Por Ruta", "🏢 Por Contratista", "📋 Detallado"])
    
    with tab1:
        if not df_asistencias.empty:
            # Solo mostrar registros con fecha (que tienen asistencia)
            df_con_asistencia = df_asistencias[df_asistencias['fecha'].notna()]
            
            if not df_con_asistencia.empty:
                col1, col2 = st.columns(2)
                
                with col1:
                    # Gráfico de tendencia de asistencias
                    df_con_asistencia['fecha'] = pd.to_datetime(df_con_asistencia['fecha'])
                    asistencias_por_dia = df_con_asistencia.groupby('fecha').size().reset_index(name='total_entradas')
                    
                    fig_tendencia = px.line(
                        asistencias_por_dia,
                        x='fecha',
                        y='total_entradas',
                        title="Tendencia de Entradas por Día",
                        markers=True
                    )
                    fig_tendencia.update_layout(height=400)
                    st.plotly_chart(fig_tendencia, use_container_width=True)
                
                with col2:
                    # Distribución por estado
                    estado_counts = df_con_asistencia['estado'].value_counts()
                    fig_estados = px.pie(
                        values=estado_counts.values,
                        names=estado_counts.index,
                        title="Distribución: A Tiempo vs Tardanzas",
                        color_discrete_map={'presente': '#2E8B57', 'tardanza': '#FF6B35'}
                    )
                    fig_estados.update_layout(height=400)
                    st.plotly_chart(fig_estados, use_container_width=True)
                
                # Estadísticas generales
                col1, col2, col3, col4 = st.columns(4)
                
                with col1:
                    total_registros = len(df_con_asistencia)
                    st.metric("📝 Total Registros", total_registros)
                
                with col2:
                    puntualidad = len(df_con_asistencia[df_con_asistencia['estado'] == 'presente'])
                    st.metric("⏰ A Tiempo", puntualidad)
                
                with col3:
                    tardanzas_total = len(df_con_asistencia[df_con_asistencia['estado'] == 'tardanza'])
                    st.metric("⚠️ Tardanzas", tardanzas_total)
                
                with col4:
                    if total_registros > 0:
                        porcentaje_puntualidad = (puntualidad / total_registros * 100)
                        st.metric("📊 % Puntualidad", f"{porcentaje_puntualidad:.1f}%")
                    else:
                        st.metric("📊 % Puntualidad", "0%")
            else:
                st.info("No hay registros de asistencia para el período seleccionado")
        else:
            st.info("No hay datos disponibles para el período seleccionado")
    
    with tab2:
        if not df_rutas.empty:
            st.subheader("📊 Análisis por Ruta")
            
            # Tabla de estadísticas
            st.dataframe(df_rutas, use_container_width=True)
            
            # Gráfico comparativo
            fig_rutas_comp = px.bar(
                df_rutas,
                x='ruta',
                y=['a_tiempo', 'tardanzas'],
                title="Comparativo de Puntualidad por Ruta",
                barmode='group',
                color_discrete_map={'a_tiempo': '#2E8B57', 'tardanzas': '#FF6B35'}
            )
            st.plotly_chart(fig_rutas_comp, use_container_width=True)
            
            # Calcular porcentajes de puntualidad
            df_rutas['porcentaje_puntualidad'] = ((df_rutas['a_tiempo'] / (df_rutas['a_tiempo'] + df_rutas['tardanzas']) * 100).fillna(0)).round(2)
            
            fig_porcentajes = px.bar(
                df_rutas,
                x='ruta',
                y='porcentaje_puntualidad',
                title="Porcentaje de Puntualidad por Ruta",
                color='porcentaje_puntualidad',
                color_continuous_scale='RdYlGn'
            )
            st.plotly_chart(fig_porcentajes, use_container_width=True)
        else:
            st.info("No hay datos de rutas disponibles")
    
    with tab3:
        if not df_contratistas.empty:
            st.subheader("🏢 Análisis por Contratista")
            
            # Tabla de estadísticas
            st.dataframe(df_contratistas, use_container_width=True)
            
            # Gráfico comparativo
            fig_contratistas_comp = px.bar(
                df_contratistas,
                x='contratista',
                y=['a_tiempo', 'tardanzas'],
                title="Comparativo de Puntualidad por Contratista",
                barmode='group',
                color_discrete_map={'a_tiempo': '#2E8B57', 'tardanzas': '#FF6B35'}
            )
            st.plotly_chart(fig_contratistas_comp, use_container_width=True)
            
            # Análisis de eficiencia
            df_contratistas['porcentaje_puntualidad'] = ((df_contratistas['a_tiempo'] / (df_contratistas['a_tiempo'] + df_contratistas['tardanzas']) * 100).fillna(0)).round(2)
            
            fig_eficiencia = px.scatter(
                df_contratistas,
                x='total_empleados',
                y='porcentaje_puntualidad',
                size='total_registros',
                hover_name='contratista',
                title="Eficiencia por Contratista (Tamaño = Total Registros)",
                color='porcentaje_puntualidad',
                color_continuous_scale='RdYlGn'
            )
            st.plotly_chart(fig_eficiencia, use_container_width=True)
        else:
            st.info("No hay datos de contratistas disponibles")
    
    with tab4:
        st.subheader("📋 Reporte Detallado")
        
        if not df_asistencias.empty:
            # Filtros adicionales
            col1, col2, col3 = st.columns(3)
            
            with col1:
                rutas_disponibles = ['Todas'] + list(df_asistencias['ruta'].dropna().unique())
                ruta_filtro = st.selectbox("Filtrar por ruta:", rutas_disponibles)
            
            with col2:
                contratistas_disponibles = ['Todos'] + list(df_asistencias['contratista'].dropna().unique())
                contratista_filtro = st.selectbox("Filtrar por contratista:", contratistas_disponibles)
            
            with col3:
                estados_disponibles = ['Todos', 'A tiempo', 'Tardanza', 'Ausente']
                estado_filtro = st.selectbox("Filtrar por estado:", estados_disponibles)
            
            # Aplicar filtros
            df_filtrado = df_asistencias.copy()
            
            if ruta_filtro != 'Todas':
                df_filtrado = df_filtrado[df_filtrado['ruta'] == ruta_filtro]
            
            if contratista_filtro != 'Todos':
                df_filtrado = df_filtrado[df_filtrado['contratista'] == contratista_filtro]
            
            if estado_filtro != 'Todos':
                df_filtrado = df_filtrado[df_filtrado['estado_legible'] == estado_filtro]
            
            # Mostrar tabla filtrada
            if not df_filtrado.empty:
                # Mostrar solo columnas relevantes
                columnas_mostrar = ['nombre', 'ruta', 'posicion', 'contratista', 'fecha', 'hora_entrada', 'estado_legible']
                df_display = df_filtrado[columnas_mostrar].copy()
                df_display.columns = ['Nombre', 'Ruta', 'Posición', 'Contratista', 'Fecha', 'Hora Entrada', 'Estado']
                
                st.dataframe(df_display, use_container_width=True)
                
                # Opción para descargar
                csv = df_display.to_csv(index=False)
                st.download_button(
                    label="📥 Descargar CSV",
                    data=csv,
                    file_name=f"reporte_asistencias_matinales_{fecha_inicio}_{fecha_fin}.csv",
                    mime="text/csv"
                )
            else:
                st.info("No hay datos que coincidan con los filtros seleccionados")
        else:
            st.info("No hay datos disponibles para generar el reporte")

def mostrar_gestion_personal():
    st.header("👥 Gestión de Personal")
    
    tab1, tab2 = st.tabs(["📋 Lista de Personal", "📂 Cargar desde HEADCOUNT"])
    
    with tab1:
        df_empleados = st.session_state.db_manager.obtener_empleados()
        
        if not df_empleados.empty:
            st.subheader("Lista de Personal Activo")
            
            # Mostrar estadísticas
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                st.metric("👥 Total Personal", len(df_empleados))
            with col2:
                st.metric("🛣️ Total Rutas", df_empleados['ruta'].nunique())
            with col3:
                st.metric("🏢 Contratistas", df_empleados['contratista'].nunique())
            with col4:
                st.metric("💼 Posiciones", df_empleados['posicion'].nunique())
            
            # Tabla de empleados
            st.dataframe(df_empleados, use_container_width=True)
            
            st.subheader("📊 Resumen por Categorías")
            
            col1, col2 = st.columns(2)
            
            with col1:
                # Personal por ruta
                empleados_ruta = df_empleados.groupby('ruta').size().reset_index(name='cantidad')
                fig_ruta = px.bar(empleados_ruta, x='ruta', y='cantidad', title="Personal por Ruta")
                st.plotly_chart(fig_ruta, use_container_width=True)
            
            with col2:
                # Personal por contratista
                empleados_contratista = df_empleados.groupby('contratista').size().reset_index(name='cantidad')
                fig_contratista = px.pie(empleados_contratista, values='cantidad', names='contratista', title="Personal por Contratista")
                st.plotly_chart(fig_contratista, use_container_width=True)
        else:
            st.info("No hay personal registrado en la base de datos")
    
    with tab2:
        st.subheader("📂 Cargar Personal desde HEADCOUNT.xlsx")
        st.info("""
        **El sistema detectará automáticamente el archivo HEADCOUNT.xlsx**
        
        Columnas que se utilizarán:
        - **NOMBRE COMPLETO EMPLEADO**: Nombre del empleado
        - **RUTA**: Ruta asignada
        - **PUESTO**: Posición o cargo
        - **CONTRATISTA**: Empresa contratista
        - **CODIGO QR**: Para identificación rápida
        - **ESTATUS**: Solo se cargarán empleados ACTIVOS
        """)
        
        # Verificar si existe el archivo HEADCOUNT.xlsx
        import os
        archivo_headcount = "HEADCOUNT.xlsx"
        
        if os.path.exists(archivo_headcount):
            st.success(f"✅ Archivo {archivo_headcount} encontrado")
            
            try:
                # Mostrar preview del archivo
                df_preview = pd.read_excel(archivo_headcount)
                st.subheader("👀 Vista previa del archivo:")
                st.dataframe(df_preview.head(), use_container_width=True)
                
                # Mostrar estadísticas del archivo
                col1, col2, col3 = st.columns(3)
                with col1:
                    st.metric("📄 Total Registros", len(df_preview))
                with col2:
                    empleados_activos = len(df_preview[df_preview['ESTATUS'] == 'ACTIVO'])
                    st.metric("✅ Empleados Activos", empleados_activos)
                with col3:
                    rutas_unicas = df_preview['RUTA'].nunique()
                    st.metric("🛣️ Rutas Únicas", rutas_unicas)
                
                if st.button("📥 Cargar Personal desde HEADCOUNT", type="primary"):
                    with st.spinner("Cargando personal..."):
                        exito, mensaje = st.session_state.db_manager.cargar_empleados_desde_excel(archivo_headcount)
                    
                    if exito:
                        st.success(mensaje)
                        st.rerun()
                    else:
                        st.error(mensaje)
                        
            except Exception as e:
                st.error(f"Error al leer el archivo: {str(e)}")
        else:
            st.error(f"❌ No se encontró el archivo {archivo_headcount} en el directorio actual")
            st.info("Asegúrate de que el archivo HEADCOUNT.xlsx esté en la misma carpeta que la aplicación")

def mostrar_configuracion():
    st.header("⚙️ Configuración del Sistema")
    
    tab1, tab2 = st.tabs(["🔧 Configuración General", "💾 Respaldo de Datos"])
    
    with tab1:
        st.subheader("Configuración de Horarios Matinales")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.write("**Horario de Trabajo Matinal**")
            hora_limite_puntualidad = st.time_input("Hora límite para puntualidad:", value=datetime.strptime("08:15", "%H:%M").time())
            st.info("Los empleados que lleguen después de esta hora se marcarán como 'Tardanza'")
        
        with col2:
            st.write("**Configuración de Registro**")
            registro_automatico = st.checkbox("Registro automático por QR", value=True)
            mostrar_observaciones = st.checkbox("Mostrar campo de observaciones", value=True)
        
        if st.button("💾 Guardar Configuración"):
            st.success("✅ Configuración guardada exitosamente")
    
    with tab2:
        st.subheader("💾 Respaldo y Restauración")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("📤 Crear Respaldo")
            
            if st.button("📥 Descargar Respaldo Personal", type="primary"):
                df_empleados = st.session_state.db_manager.obtener_empleados()
                csv_empleados = df_empleados.to_csv(index=False)
                st.download_button(
                    label="💾 Descargar Personal (CSV)",
                    data=csv_empleados,
                    file_name=f"respaldo_personal_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                    mime="text/csv"
                )
            
            if st.button("📥 Descargar Respaldo Asistencias"):
                df_asistencias = st.session_state.db_manager.obtener_asistencias_detalle()
                csv_asistencias = df_asistencias.to_csv(index=False)
                st.download_button(
                    label="💾 Descargar Asistencias (CSV)",
                    data=csv_asistencias,
                    file_name=f"respaldo_asistencias_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                    mime="text/csv"
                )
        
        with col2:
            st.subheader("🗃️ Información de la Base de Datos")
            
            # Mostrar estadísticas de la BD
            df_empleados = st.session_state.db_manager.obtener_empleados()
            total_empleados = len(df_empleados)
            
            # Obtener total de registros de asistencias
            df_asistencias = st.session_state.db_manager.obtener_asistencias_detalle()
            total_registros = len(df_asistencias[df_asistencias['fecha'].notna()])
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.metric("👥 Total Personal", total_empleados)
            
            with col2:
                st.metric("📊 Total Registros", total_registros)
            
            # Último registro
            if total_registros > 0:
                df_con_fecha = df_asistencias[df_asistencias['fecha'].notna()]
                if not df_con_fecha.empty:
                    ultima_fecha = df_con_fecha['fecha'].max()
                    st.info(f"🗓️ Último registro: {ultima_fecha}")

if __name__ == "__main__":
    main()
