import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, date, timedelta
from database import DatabaseManager
import numpy as np
import os

# Configuración de la página
st.set_page_config(
    page_title="Sistema de Asistencias",
    page_icon="👥",
    layout="wide",
    initial_sidebar_state="expanded"
)

# CSS personalizado para mejorar la apariencia
st.markdown("""
<style>
    /* Mejorar botones del sidebar */
    .stButton > button {
        width: 100%;
        margin-bottom: 8px;
        border-radius: 12px;
        border: 2px solid #e9ecef;
        background: linear-gradient(135deg, #f8f9fa 0%, #e9ecef 100%);
        color: #495057;
        font-weight: 600;
        font-size: 14px;
        padding: 12px 16px;
        transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
        box-shadow: 0 2px 4px rgba(0,0,0,0.08);
        position: relative;
        overflow: hidden;
    }
    
    .stButton > button:hover {
        background: linear-gradient(135deg, #007bff 0%, #0056b3 100%);
        color: white;
        border-color: #0056b3;
        transform: translateY(-3px);
        box-shadow: 0 6px 20px rgba(0,123,255,0.4);
    }
    
    .stButton > button:active {
        transform: translateY(-1px);
        box-shadow: 0 3px 10px rgba(0,123,255,0.3);
    }
    
    /* Efecto de onda al hacer click */
    .stButton > button::before {
        content: '';
        position: absolute;
        top: 50%;
        left: 50%;
        width: 0;
        height: 0;
        border-radius: 50%;
        background: rgba(255,255,255,0.3);
        transition: width 0.6s, height 0.6s, top 0.6s, left 0.6s;
        transform: translate(-50%, -50%);
        z-index: 0;
    }
    
    .stButton > button:active::before {
        width: 300px;
        height: 300px;
    }
    
    /* Separador visual */
    .nav-separator {
        margin: 20px 0;
        border-top: 2px solid #dee2e6;
        position: relative;
    }
    
    .nav-separator::before {
        content: '⚡';
        position: absolute;
        top: -12px;
        left: 50%;
        transform: translateX(-50%);
        background: #f8f9fa;
        padding: 0 10px;
        color: #6c757d;
        font-size: 18px;
    }
    
    /* Título del sidebar mejorado */
    .sidebar-title {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
        font-weight: 800;
        font-size: 18px;
        text-align: center;
        margin-bottom: 20px;
        text-shadow: 2px 2px 4px rgba(0,0,0,0.1);
    }
    
    /* Mejorar métricas */
    .metric-container {
        background: linear-gradient(135deg, #f8f9fa 0%, #e9ecef 100%);
        padding: 20px;
        border-radius: 15px;
        border-left: 5px solid #007bff;
        box-shadow: 0 4px 6px rgba(0,0,0,0.1);
        transition: transform 0.3s ease;
    }
    
    .metric-container:hover {
        transform: translateY(-2px);
        box-shadow: 0 6px 12px rgba(0,0,0,0.15);
    }
    
    /* Mejorar tablas */
    .stDataFrame {
        border-radius: 15px;
        overflow: hidden;
        box-shadow: 0 4px 6px rgba(0,0,0,0.1);
        border: 1px solid #e9ecef;
    }
    
    /* Animación de carga */
    @keyframes pulse {
        0% { opacity: 1; }
        50% { opacity: 0.7; }
        100% { opacity: 1; }
    }
    
    .loading {
        animation: pulse 2s infinite;
    }
    
    /* Mejorar tabs */
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
    }
    
    .stTabs [data-baseweb="tab"] {
        border-radius: 8px 8px 0 0;
        background: linear-gradient(135deg, #f8f9fa 0%, #e9ecef 100%);
        border: 1px solid #dee2e6;
        font-weight: 600;
    }
    
    .stTabs [aria-selected="true"] {
        background: linear-gradient(135deg, #007bff 0%, #0056b3 100%);
        color: white !important;
        border-color: #0056b3;
    }
</style>
""", unsafe_allow_html=True)

# Inicializar base de datos
if 'db_manager' not in st.session_state:
    st.session_state.db_manager = DatabaseManager()

def main():
    st.title("� Sistema de Control de Entrada Matinal")
    st.markdown("---")
    
    # Sidebar para navegación mejorado
    with st.sidebar:
        # Título mejorado del sidebar
        st.markdown('<div class="sidebar-title">📋 Navegación</div>', unsafe_allow_html=True)
        
        # Sección principal
        st.markdown("### 🏠 **Panel Principal**")
        if st.button("🏠 Dashboard Principal", use_container_width=True, key="nav_dashboard"):
            st.session_state.pagina_actual = "🏠 Dashboard Principal"
        
        # Separador visual
        st.markdown('<div class="nav-separator"></div>', unsafe_allow_html=True)
        
        # Sección de operaciones
        st.markdown("### ⚡ **Operaciones Diarias**")
        if st.button("🌅 Registro de Entrada", use_container_width=True, key="nav_registro"):
            st.session_state.pagina_actual = "🌅 Registro de Entrada"
        
        if st.button("📊 Reportes y Análisis", use_container_width=True, key="nav_reportes"):
            st.session_state.pagina_actual = "📊 Reportes y Análisis"
        
        # Separador visual
        st.markdown('<div class="nav-separator"></div>', unsafe_allow_html=True)
        
        # Sección de administración
        st.markdown("### ⚙️ **Administración**")
        if st.button("👥 Gestión de Empleados", use_container_width=True, key="nav_empleados"):
            st.session_state.pagina_actual = "👥 Gestión de Empleados"
        
        if st.button("🔧 Configuración", use_container_width=True, key="nav_config"):
            st.session_state.pagina_actual = "⚙️ Configuración"
        
        # Separador visual final
        st.markdown('<div class="nav-separator"></div>', unsafe_allow_html=True)
        
        # Información adicional en el sidebar
        st.markdown("### 📈 **Estado del Sistema**")
        
        # Obtener métricas rápidas
        try:
            total_empleados = len(st.session_state.db_manager.obtener_empleados())
            fecha_hoy = date.today()
            df_hoy = st.session_state.db_manager.obtener_asistencias_detalle(fecha_hoy, fecha_hoy)
            registros_hoy = len(df_hoy)
            
            col1, col2 = st.columns(2)
            with col1:
                st.metric("👥 Empleados", total_empleados, delta=None, delta_color="normal")
            with col2:
                st.metric("📝 Hoy", registros_hoy, delta=None, delta_color="normal")
        except:
            st.info("Conectando...")
        
        # Espacio al final
        st.markdown("<br><br>", unsafe_allow_html=True)
        st.markdown("---")
        st.markdown("💡 **Tip:** Usa Ctrl+R para actualizar")
    
    # Inicializar página por defecto
    if 'pagina_actual' not in st.session_state:
        st.session_state.pagina_actual = "🏠 Dashboard Principal"
    
    seleccion = st.session_state.pagina_actual
    
    if seleccion == "🏠 Dashboard Principal":
        mostrar_dashboard()
    elif seleccion == "🌅 Registro de Entrada":
        mostrar_registro_asistencias()
    elif seleccion == "📊 Reportes y Análisis":
        mostrar_reportes()
    elif seleccion == "👥 Gestión de Empleados":
        mostrar_gestion_empleados()
    elif seleccion == "⚙️ Configuración":
        mostrar_configuracion()

def mostrar_dashboard():
    st.header("📊 Dashboard Principal - Asistencias Matinales")
    
    # Métricas del día
    col1, col2, col3, col4 = st.columns(4)
    
    # Obtener datos del día actual
    fecha_hoy = date.today()
    df_hoy = st.session_state.db_manager.obtener_asistencias_detalle(fecha_hoy, fecha_hoy)
    
    with col1:
        total_empleados = len(st.session_state.db_manager.obtener_empleados())
        st.metric("👥 Total Empleados", total_empleados)
    
    with col2:
        presentes_hoy = len(df_hoy[df_hoy['hora_entrada'].notna()])
        st.metric("✅ Registrados Hoy", presentes_hoy)
    
    with col3:
        ausentes_hoy = total_empleados - presentes_hoy
        st.metric("❌ Sin Registro", ausentes_hoy)
    
    with col4:
        tardanzas_hoy = len(df_hoy[df_hoy['estado'] == 'tardanza'])
        st.metric("⏰ Tardanzas", tardanzas_hoy)
    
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
                title="Distribución de Entradas por Ruta",
                barmode='stack',
                color_discrete_map={'a_tiempo': '#28a745', 'tardanzas': '#ffc107'}
            )
            fig_rutas.update_layout(height=400)
            st.plotly_chart(fig_rutas, use_container_width=True)
        else:
            st.info("No hay datos de asistencias disponibles")
    
    with col2:
        st.subheader("🏢 Empleados por Contratista")
        df_contratistas = st.session_state.db_manager.obtener_estadisticas_por_contratista()
        if not df_contratistas.empty:
            fig_contratistas = px.pie(
                df_contratistas,
                values='total_empleados',
                names='contratista',
                title="Distribución de Empleados por Contratista"
            )
            fig_contratistas.update_layout(height=400)
            st.plotly_chart(fig_contratistas, use_container_width=True)
        else:
            st.info("No hay datos de contratistas disponibles")
    
    # Tabla de asistencias del día
    st.subheader("📋 Registro del Día")
    if not df_hoy.empty and df_hoy['fecha'].notna().any():
        # Filtrar solo los que tienen registro
        df_con_registro = df_hoy[df_hoy['hora_entrada'].notna()].copy()
        if not df_con_registro.empty:
            df_display = df_con_registro[['nombre', 'ruta', 'posicion', 'dui', 'hora_entrada', 'estado']].copy()
            df_display.columns = ['Nombre', 'Ruta', 'Posición', 'DUI', 'Hora Entrada', 'Estado']
            
            # Formatear el estado con emojis
            df_display['Estado'] = df_display['Estado'].map({
                'presente': '✅ A tiempo',
                'tardanza': '⏰ Tardanza'
            })
            
            st.dataframe(df_display, use_container_width=True)
        else:
            st.info("No hay registros de entrada para el día de hoy")
    else:
        st.info("No hay registros de asistencias para el día de hoy")

def mostrar_registro_asistencias():
    st.header("🌅 Registro de Entrada Matinal")
    
    # Obtener lista de empleados
    df_empleados = st.session_state.db_manager.obtener_empleados()
    
    if df_empleados.empty:
        st.warning("No hay empleados registrados. Ve a 'Gestión de Empleados' para cargar la base de datos.")
        return
    
    # Tabs para diferentes métodos de registro
    tab1, tab2, tab3 = st.tabs(["🔍 Búsqueda por DUI", "📋 Selección Manual", "✅ Registro Masivo"])
    
    with tab1:
        st.subheader("🆔 Registro Rápido por DUI")
        
        col1, col2 = st.columns([2, 1])
        
        with col1:
            dui_input = st.text_input(
                "Ingresa el DUI del empleado:",
                placeholder="061859412 (puedes usar con o sin ceros iniciales)",
                help="Formato: 9 dígitos. Ej: 061859412 o simplemente 61859412",
                key="dui_busqueda"
            )
        
        with col2:
            st.write("") # Espacio
            st.write("") # Espacio 
            buscar_btn = st.button("🔍 Buscar", type="secondary")
        
        if dui_input and (buscar_btn or st.session_state.get('ultimo_dui') != dui_input):
            st.session_state.ultimo_dui = dui_input
            empleado = st.session_state.db_manager.buscar_empleado_por_dui(dui_input.strip())
            
            if empleado:
                st.success(f"✅ Empleado encontrado: **{empleado['nombre']}**")
                
                col1, col2, col3 = st.columns(3)
                with col1:
                    st.info(f"**Ruta:** {empleado['ruta']}")
                with col2:
                    st.info(f"**Puesto:** {empleado['posicion']}")
                with col3:
                    st.info(f"**Contratista:** {empleado['contratista']}")
                
                # Opciones de hora
                usar_hora_actual = st.checkbox("Usar hora actual", value=True, key="hora_actual_dui")
                
                if not usar_hora_actual:
                    hora_entrada = st.time_input("Hora de entrada:", key="hora_manual_dui")
                else:
                    hora_entrada = None
                
                if st.button("✅ Registrar Entrada", type="primary", key="registrar_dui"):
                    exito, mensaje = st.session_state.db_manager.registrar_entrada(empleado['id'], hora_entrada)
                    
                    if exito:
                        st.success(mensaje)
                        # Limpiar el input
                        st.session_state.ultimo_dui = ""
                        st.rerun()
                    else:
                        st.error(mensaje)
            else:
                st.error("❌ No se encontró empleado con ese DUI")
    
    with tab2:
        st.subheader("� Selección Manual de Empleado")
        
        # Crear opciones para el selectbox
        empleados_opciones = {}
        for _, emp in df_empleados.iterrows():
            nombre_completo = f"{emp['nombre']} - {emp['ruta']} ({emp['dui']})"
            empleados_opciones[nombre_completo] = emp['id']
        
        empleado_seleccionado = st.selectbox(
            "Selecciona empleado:", 
            list(empleados_opciones.keys()),
            key="empleado_manual"
        )
        
        usar_hora_actual_manual = st.checkbox("Usar hora actual", value=True, key="hora_actual_manual")
        
        if not usar_hora_actual_manual:
            hora_entrada_manual = st.time_input("Hora de entrada:", key="hora_entrada_manual")
        else:
            hora_entrada_manual = None
        
        if st.button("✅ Registrar Entrada", type="primary", key="registrar_manual"):
            empleado_id = empleados_opciones[empleado_seleccionado]
            exito, mensaje = st.session_state.db_manager.registrar_entrada(empleado_id, hora_entrada_manual)
            
            if exito:
                st.success(mensaje)
                st.rerun()
            else:
                st.error(mensaje)
    
    st.markdown("---")
    
    # Mostrar registros con filtros de fecha
    st.subheader("📋 Consultar Registros por Fecha")
    
    # Filtros de fecha
    col1, col2, col3 = st.columns([2, 2, 1])
    
    with col1:
        fecha_consulta = st.date_input(
            "Seleccionar fecha:",
            value=date.today(),
            key="fecha_consulta_registro"
        )
    
    with col2:
        # Opción para ver rango de fechas
        usar_rango = st.checkbox("Ver rango de fechas", key="usar_rango_registro")
        if usar_rango:
            fecha_fin_consulta = st.date_input(
                "Fecha fin:",
                value=date.today(),
                key="fecha_fin_consulta_registro"
            )
        else:
            fecha_fin_consulta = fecha_consulta
    
    with col3:
        st.write("")
        st.write("")
        if st.button("🔍 Consultar", key="btn_consultar_registros"):
            st.rerun()
    
    # Obtener registros según las fechas seleccionadas
    df_consulta = st.session_state.db_manager.obtener_asistencias_detalle(fecha_consulta, fecha_fin_consulta)
    
    if not df_consulta.empty:
        # Filtro adicional por ruta
        col1, col2 = st.columns([3, 1])
        with col1:
            rutas_disponibles = ['Todas las rutas'] + list(df_consulta['ruta'].unique())
            filtro_ruta_consulta = st.selectbox(
                "Filtrar por ruta:",
                rutas_disponibles,
                key="filtro_ruta_consulta"
            )
        
        with col2:
            # Mostrar total de registros
            st.metric("Total registros", len(df_consulta))
        
        # Aplicar filtro de ruta
        if filtro_ruta_consulta != 'Todas las rutas':
            df_consulta = df_consulta[df_consulta['ruta'] == filtro_ruta_consulta]
        
        if not df_consulta.empty:
            # Preparar datos para mostrar
            df_display = df_consulta[['fecha', 'nombre', 'ruta', 'posicion', 'dui', 'hora_entrada', 'estado']].copy()
            df_display.columns = ['Fecha', 'Nombre', 'Ruta', 'Posición', 'DUI', 'Hora Entrada', 'Estado']
            
            # Formatear la fecha para mejor visualización
            df_display['Fecha'] = pd.to_datetime(df_display['Fecha']).dt.strftime('%d/%m/%Y')
            
            # Formatear el estado con emojis
            estado_map = {
                'presente': '✅ A tiempo',
                'tardanza': '⏰ Tardanza',
                'ausente': '❌ Ausente'
            }
            df_display['Estado'] = df_display['Estado'].map(estado_map)
            
            # Mostrar tabla con mejor formato
            st.dataframe(
                df_display,
                use_container_width=True,
                hide_index=True,
                column_config={
                    'Fecha': st.column_config.TextColumn('Fecha', width='small'),
                    'Nombre': st.column_config.TextColumn('Nombre', width='large'),
                    'Ruta': st.column_config.TextColumn('Ruta', width='small'),
                    'Posición': st.column_config.TextColumn('Posición', width='medium'),
                    'DUI': st.column_config.TextColumn('DUI', width='small'),
                    'Hora Entrada': st.column_config.TextColumn('Hora Entrada', width='small'),
                    'Estado': st.column_config.TextColumn('Estado', width='small')
                }
            )
            
            # Resumen estadístico
            st.markdown("### 📊 Resumen")
            col1, col2, col3, col4 = st.columns(4)
            
            total_registros = len(df_display)
            presentes = len(df_display[df_display['Estado'].str.contains('A tiempo', na=False)])
            tardanzas = len(df_display[df_display['Estado'].str.contains('Tardanza', na=False)])
            ausentes = len(df_display[df_display['Estado'].str.contains('Ausente', na=False)])
            
            with col1:
                st.metric("📝 Total", total_registros)
            with col2:
                st.metric("✅ A tiempo", presentes)
            with col3:
                st.metric("⏰ Tardanzas", tardanzas)
            with col4:
                st.metric("❌ Ausentes", ausentes)
            
        else:
            st.info(f"No hay registros para la ruta '{filtro_ruta_consulta}' en las fechas seleccionadas")
    else:
        if fecha_consulta == date.today():
            st.info("No hay registros para el día de hoy")
        else:
            st.info(f"No hay registros para las fechas seleccionadas")
    
    with tab3:
        st.subheader("✅ Registro Masivo con Tabla Completa")
        
        # Obtener registros del día actual para verificar quién ya está registrado
        fecha_hoy = date.today()
        df_registros_hoy = st.session_state.db_manager.obtener_asistencias_detalle(fecha_hoy, fecha_hoy)
        
        # Crear diccionario de empleados ya registrados
        empleados_registrados = set()
        if not df_registros_hoy.empty:
            empleados_registrados = set(df_registros_hoy['empleado_id'].tolist())
        
        # Filtro por ruta
        col1, col2, col3 = st.columns([2, 1, 1])
        
        with col1:
            filtro_ruta = st.selectbox(
                "Filtrar por ruta:",
                ["Todas las rutas"] + list(df_empleados['ruta'].unique()),
                key="filtro_ruta_masivo"
            )
        
        with col2:
            st.write("")
            st.write("")
            if st.button("✅ Marcar Todos", key="marcar_todos_masivo"):
                st.session_state.marcar_todos_flag = True
        
        with col3:
            st.write("")
            st.write("")
            if st.button("🔄 Actualizar", key="actualizar_masivo"):
                st.rerun()
        
        # Filtrar empleados por ruta
        if filtro_ruta != "Todas las rutas":
            df_empleados_filtrado = df_empleados[df_empleados['ruta'] == filtro_ruta]
        else:
            df_empleados_filtrado = df_empleados
        
        st.markdown("---")
        
        # Formulario para registro masivo
        with st.form("registro_masivo_form"):
            st.subheader(f"📊 Lista de Empleados ({len(df_empleados_filtrado)} total)")
            
            # Headers de la tabla
            col_check, col_nombre, col_ruta, col_puesto, col_dui, col_estado = st.columns([0.8, 4, 2, 3, 2, 1.5])
            
            with col_check:
                st.write("**✓**")
            with col_nombre:
                st.write("**Nombre**")
            with col_ruta:
                st.write("**Ruta**")
            with col_puesto:
                st.write("**Puesto**")
            with col_dui:
                st.write("**DUI**")
            with col_estado:
                st.write("**Estado**")
            
            st.markdown("---")
            
            # Lista para empleados seleccionados
            empleados_a_registrar = []
            
            # Crear filas para cada empleado
            for i, (_, emp) in enumerate(df_empleados_filtrado.iterrows()):
                col_check, col_nombre, col_ruta, col_puesto, col_dui, col_estado = st.columns([0.8, 4, 2, 3, 2, 1.5])
                
                with col_check:
                    # Solo mostrar checkbox si no está registrado
                    if emp['id'] not in empleados_registrados:
                        default_value = st.session_state.get('marcar_todos_flag', False)
                        seleccionado = st.checkbox("", key=f"emp_masivo_{emp['id']}", value=default_value)
                        if seleccionado:
                            empleados_a_registrar.append(emp['id'])
                    else:
                        st.write("✅")
                
                with col_nombre:
                    nombre_corto = emp['nombre'][:35] + "..." if len(emp['nombre']) > 35 else emp['nombre']
                    st.write(nombre_corto)
                
                with col_ruta:
                    st.write(emp['ruta'])
                
                with col_puesto:
                    puesto_corto = emp['posicion'][:25] + "..." if len(emp['posicion']) > 25 else emp['posicion']
                    st.write(puesto_corto)
                
                with col_dui:
                    st.write(emp['dui'])
                
                with col_estado:
                    if emp['id'] in empleados_registrados:
                        st.success("Registrado")
                    else:
                        st.info("Pendiente")
            
            # Limpiar flag de marcar todos
            if 'marcar_todos_flag' in st.session_state:
                del st.session_state.marcar_todos_flag
            
            st.markdown("---")
            
            # Botón de registro masivo
            if st.form_submit_button("🎯 Registrar Empleados Seleccionados", type="primary"):
                if empleados_a_registrar:
                    registros_exitosos = 0
                    registros_fallidos = 0
                    
                    for empleado_id in empleados_a_registrar:
                        exito, mensaje = st.session_state.db_manager.registrar_entrada(empleado_id, None)
                        if exito:
                            registros_exitosos += 1
                        else:
                            registros_fallidos += 1
                    
                    if registros_exitosos > 0:
                        st.success(f"✅ {registros_exitosos} empleados registrados exitosamente")
                    if registros_fallidos > 0:
                        st.error(f"❌ {registros_fallidos} registros fallaron")
                    
                    st.rerun()
                else:
                    st.warning("⚠️ No has seleccionado ningún empleado para registrar")

def mostrar_reportes():
    st.header("📊 Reportes y Análisis")
    
    # Filtros de fecha
    col1, col2 = st.columns(2)
    with col1:
        fecha_inicio = st.date_input("Fecha inicio:", value=date.today() - timedelta(days=30))
    with col2:
        fecha_fin = st.date_input("Fecha fin:", value=date.today())
    
    # Obtener datos
    df_asistencias = st.session_state.db_manager.obtener_asistencias_detalle(fecha_inicio, fecha_fin)
    df_rutas = st.session_state.db_manager.obtener_estadisticas_por_ruta()
    df_contratistas = st.session_state.db_manager.obtener_estadisticas_por_contratista()
    
    # Tabs para diferentes tipos de análisis
    tab1, tab2, tab3, tab4 = st.tabs(["📈 General", "🛣️ Por Ruta", "🏢 Por Contratista", "📋 Detallado"])
    
    with tab1:
        if not df_asistencias.empty:
            col1, col2 = st.columns(2)
            
            with col1:
                # Gráfico de tendencia de asistencias
                df_asistencias['fecha'] = pd.to_datetime(df_asistencias['fecha'])
                asistencias_por_dia = df_asistencias.groupby('fecha').size().reset_index(name='total_registros')
                
                fig_tendencia = px.line(
                    asistencias_por_dia,
                    x='fecha',
                    y='total_registros',
                    title="Tendencia de Registros por Día"
                )
                st.plotly_chart(fig_tendencia, use_container_width=True)
            
            with col2:
                # Distribución por estado
                estado_counts = df_asistencias['estado'].value_counts()
                fig_estados = px.pie(
                    values=estado_counts.values,
                    names=estado_counts.index,
                    title="Distribución por Estado de Asistencia"
                )
                st.plotly_chart(fig_estados, use_container_width=True)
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
                title="Comparativo de Asistencias por Ruta",
                barmode='group',
                color_discrete_map={'a_tiempo': '#28a745', 'tardanzas': '#ffc107'}
            )
            st.plotly_chart(fig_rutas_comp, use_container_width=True)
            
            # Calcular porcentajes de asistencia
            df_rutas['porcentaje_asistencia'] = (df_rutas['a_tiempo'] / df_rutas['total_registros'] * 100).round(2)
            
            fig_porcentajes = px.bar(
                df_rutas,
                x='ruta',
                y='porcentaje_asistencia',
                title="Porcentaje de Asistencia por Ruta",
                color='porcentaje_asistencia',
                color_continuous_scale='RdYlGn'
            )
            st.plotly_chart(fig_porcentajes, use_container_width=True)
        else:
            st.info("No hay datos de rutas disponibles")
            st.info("No hay datos de rutas disponibles")
    
    with tab3:
        if not df_contratistas.empty:
            st.subheader("🏢 Análisis por Contratista")
            
            # Tabla de estadísticas
            st.dataframe(df_contratistas, use_container_width=True)
            
            # Gráfico comparativo mejorado - Empleados vs Registros
            col1, col2 = st.columns(2)
            
            with col1:
                fig_empleados_registros = px.bar(
                    df_contratistas,
                    x='contratista',
                    y=['total_empleados', 'total_registros'],
                    title="Empleados vs Total de Registros por Contratista",
                    barmode='group',
                    color_discrete_map={'total_empleados': '#17a2b8', 'total_registros': '#28a745'}
                )
                fig_empleados_registros.update_layout(height=400)
                st.plotly_chart(fig_empleados_registros, use_container_width=True)
            
            with col2:
                # Gráfico de asistencias (a tiempo vs tardanzas)
                fig_asistencias = px.bar(
                    df_contratistas,
                    x='contratista',
                    y=['a_tiempo', 'tardanzas'],
                    title="A Tiempo vs Tardanzas por Contratista",
                    barmode='stack',
                    color_discrete_map={'a_tiempo': '#28a745', 'tardanzas': '#ffc107'}
                )
                fig_asistencias.update_layout(height=400)
                st.plotly_chart(fig_asistencias, use_container_width=True)
            
            # Análisis de eficiencia mejorado
            st.markdown("### 📈 Análisis de Eficiencia")
            
            # Calcular métricas de eficiencia
            df_contratistas['promedio_registros_por_empleado'] = (df_contratistas['total_registros'] / df_contratistas['total_empleados']).round(2)
            df_contratistas['porcentaje_asistencia'] = (df_contratistas['a_tiempo'] / df_contratistas['total_registros'] * 100).round(2)
            df_contratistas['porcentaje_tardanzas'] = (df_contratistas['tardanzas'] / df_contratistas['total_registros'] * 100).round(2)
            
            col1, col2 = st.columns(2)
            
            with col1:
                # Gráfico de scatter - Eficiencia
                fig_eficiencia = px.scatter(
                    df_contratistas,
                    x='total_empleados',
                    y='promedio_registros_por_empleado',
                    size='total_registros',
                    color='porcentaje_asistencia',
                    hover_name='contratista',
                    title="Eficiencia: Empleados vs Promedio de Registros",
                    color_continuous_scale='RdYlGn',
                    labels={
                        'total_empleados': 'Total de Empleados',
                        'promedio_registros_por_empleado': 'Promedio Registros por Empleado',
                        'porcentaje_asistencia': 'Porcentaje A Tiempo (%)'
                    }
                )
                fig_eficiencia.update_layout(height=400)
                st.plotly_chart(fig_eficiencia, use_container_width=True)
            
            with col2:
                # Gráfico de porcentajes
                fig_porcentajes = px.bar(
                    df_contratistas,
                    x='contratista',
                    y='porcentaje_asistencia',
                    title="Porcentaje de Asistencia A Tiempo por Contratista",
                    color='porcentaje_asistencia',
                    color_continuous_scale='RdYlGn',
                    text='porcentaje_asistencia'
                )
                fig_porcentajes.update_traces(texttemplate='%{text:.1f}%', textposition='outside')
                fig_porcentajes.update_layout(height=400, showlegend=False)
                st.plotly_chart(fig_porcentajes, use_container_width=True)
            
            # Tabla resumen de métricas
            st.markdown("### 📊 Resumen de Métricas por Contratista")
            df_metricas = df_contratistas[['contratista', 'total_empleados', 'total_registros', 
                                        'promedio_registros_por_empleado', 'porcentaje_asistencia', 
                                        'porcentaje_tardanzas']].copy()
            df_metricas.columns = ['Contratista', 'Total Empleados', 'Total Registros', 
                                 'Promedio Reg/Empleado', 'Asistencia A Tiempo (%)', 'Tardanzas (%)']
            st.dataframe(df_metricas, use_container_width=True, hide_index=True)
            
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
                estados_disponibles = ['Todos'] + list(df_asistencias['estado'].dropna().unique())
                estado_filtro = st.selectbox("Filtrar por estado:", estados_disponibles)
            
            # Aplicar filtros
            df_filtrado = df_asistencias.copy()
            
            if ruta_filtro != 'Todas':
                df_filtrado = df_filtrado[df_filtrado['ruta'] == ruta_filtro]
            
            if contratista_filtro != 'Todos':
                df_filtrado = df_filtrado[df_filtrado['contratista'] == contratista_filtro]
            
            if estado_filtro != 'Todos':
                df_filtrado = df_filtrado[df_filtrado['estado'] == estado_filtro]
            
            # Mostrar tabla filtrada
            if not df_filtrado.empty:
                st.dataframe(df_filtrado, use_container_width=True)
                
                # Opción para descargar
                csv = df_filtrado.to_csv(index=False)
                st.download_button(
                    label="📥 Descargar CSV",
                    data=csv,
                    file_name=f"reporte_asistencias_{fecha_inicio}_{fecha_fin}.csv",
                    mime="text/csv"
                )
            else:
                st.info("No hay datos que coincidan con los filtros seleccionados")
        else:
            st.info("No hay datos disponibles para generar el reporte")

def mostrar_gestion_empleados():
    st.header("👥 Gestión de Empleados")
    
    tab1, tab2 = st.tabs(["📋 Lista de Empleados", "📂 Cargar desde Excel"])
    
    with tab1:
        df_empleados = st.session_state.db_manager.obtener_empleados()
        
        if not df_empleados.empty:
            st.subheader("Lista de Empleados Activos")
            st.dataframe(df_empleados, use_container_width=True)
            
            st.subheader("📊 Resumen por Categorías")
            
            col1, col2 = st.columns(2)
            
            with col1:
                # Empleados por ruta
                empleados_ruta = df_empleados.groupby('ruta').size().reset_index(name='cantidad')
                fig_ruta = px.bar(empleados_ruta, x='ruta', y='cantidad', title="Empleados por Ruta")
                st.plotly_chart(fig_ruta, use_container_width=True)
            
            with col2:
                # Empleados por contratista
                empleados_contratista = df_empleados.groupby('contratista').size().reset_index(name='cantidad')
                fig_contratista = px.pie(empleados_contratista, values='cantidad', names='contratista', title="Empleados por Contratista")
                st.plotly_chart(fig_contratista, use_container_width=True)
        else:
            st.info("No hay empleados registrados en la base de datos")
    
    with tab2:
        st.subheader("📂 Cargar Empleados desde Excel")
        st.info("""
        **Formato requerido del archivo Excel:**
        - Columna 'nombre': Nombre completo del empleado
        - Columna 'ruta': Ruta asignada
        - Columna 'posicion': Posición o cargo
        - Columna 'contratista': Empresa contratista
        """)
        
        archivo_excel = st.file_uploader(
            "Selecciona el archivo Excel con los datos de empleados:",
            type=['xlsx', 'xls'],
            help="El archivo debe contener las columnas: nombre, ruta, posicion, contratista"
        )
        
        if archivo_excel is not None:
            try:
                # Leer y mostrar preview del archivo
                df_preview = pd.read_excel(archivo_excel)
                st.subheader("👀 Vista previa del archivo:")
                st.dataframe(df_preview.head(), use_container_width=True)
                
                # Verificar columnas requeridas
                columnas_requeridas = ['nombre', 'ruta', 'posicion', 'contratista']
                columnas_faltantes = [col for col in columnas_requeridas if col not in df_preview.columns]
                
                if columnas_faltantes:
                    st.error(f"❌ Faltan las siguientes columnas: {', '.join(columnas_faltantes)}")
                else:
                    st.success("✅ El archivo tiene el formato correcto")
                    
                    if st.button("📥 Cargar Empleados", type="primary"):
                        # Guardar archivo temporalmente
                        with open("temp_empleados.xlsx", "wb") as f:
                            f.write(archivo_excel.getbuffer())
                        
                        # Cargar a la base de datos
                        exito, mensaje = st.session_state.db_manager.cargar_empleados_desde_excel("temp_empleados.xlsx")
                        
                        # Limpiar archivo temporal
                        if os.path.exists("temp_empleados.xlsx"):
                            os.remove("temp_empleados.xlsx")
                        
                        if exito:
                            st.success(mensaje)
                            st.rerun()
                        else:
                            st.error(mensaje)
                            
            except Exception as e:
                st.error(f"Error al leer el archivo: {str(e)}")

def mostrar_configuracion():
    st.header("⚙️ Configuración del Sistema")
    
    tab1, tab2 = st.tabs(["🔧 Configuración General", "💾 Respaldo de Datos"])
    
    with tab1:
        st.subheader("Configuración de Horarios")
        
        # Inicializar valores por defecto en session_state si no existen
        if 'config_hora_inicio' not in st.session_state:
            st.session_state.config_hora_inicio = datetime.strptime("08:00", "%H:%M").time()
        if 'config_hora_fin' not in st.session_state:
            st.session_state.config_hora_fin = datetime.strptime("17:00", "%H:%M").time()
        if 'config_tolerancia_entrada' not in st.session_state:
            st.session_state.config_tolerancia_entrada = 15
        if 'config_tolerancia_salida' not in st.session_state:
            st.session_state.config_tolerancia_salida = 15
        
        col1, col2 = st.columns(2)
        
        with col1:
            hora_inicio_jornada = st.time_input(
                "Hora de inicio de jornada:", 
                value=st.session_state.config_hora_inicio,
                key="input_hora_inicio"
            )
            tolerancia_entrada = st.number_input(
                "Tolerancia entrada (minutos):", 
                min_value=0, 
                max_value=60, 
                value=st.session_state.config_tolerancia_entrada,
                key="input_tolerancia_entrada"
            )
        
        with col2:
            hora_fin_jornada = st.time_input(
                "Hora de fin de jornada:", 
                value=st.session_state.config_hora_fin,
                key="input_hora_fin"
            )
            tolerancia_salida = st.number_input(
                "Tolerancia salida (minutos):", 
                min_value=0, 
                max_value=60, 
                value=st.session_state.config_tolerancia_salida,
                key="input_tolerancia_salida"
            )
        
        if st.button("💾 Guardar Configuración", type="primary"):
            # Guardar en session_state
            st.session_state.config_hora_inicio = hora_inicio_jornada
            st.session_state.config_hora_fin = hora_fin_jornada
            st.session_state.config_tolerancia_entrada = tolerancia_entrada
            st.session_state.config_tolerancia_salida = tolerancia_salida
            
            # Aquí puedes agregar la lógica para guardar en base de datos o archivo
            # Por ahora solo mostramos confirmación
            st.success("✅ Configuración guardada exitosamente")
            st.info(f"📅 Horario: {hora_inicio_jornada.strftime('%H:%M')} - {hora_fin_jornada.strftime('%H:%M')}")
            st.info(f"⏰ Tolerancias: Entrada {tolerancia_entrada} min, Salida {tolerancia_salida} min")
            st.rerun()
        
        # Mostrar configuración actual
        st.markdown("---")
        st.subheader("📋 Configuración Actual")
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("🌅 Hora Inicio", st.session_state.config_hora_inicio.strftime('%H:%M'))
        with col2:
            st.metric("🌆 Hora Fin", st.session_state.config_hora_fin.strftime('%H:%M'))
        with col3:
            st.metric("⏰ Tolerancia Entrada", f"{st.session_state.config_tolerancia_entrada} min")
        with col4:
            st.metric("⏱️ Tolerancia Salida", f"{st.session_state.config_tolerancia_salida} min")
    
    with tab2:
        st.subheader("💾 Respaldo y Restauración")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("📤 Crear Respaldo")
            if st.button("📥 Descargar Base de Datos", type="primary"):
                # Aquí puedes implementar la funcionalidad de respaldo
                st.info("Funcionalidad de respaldo en desarrollo")
        
        with col2:
            st.subheader("📥 Restaurar Respaldo")
            archivo_respaldo = st.file_uploader("Selecciona archivo de respaldo:", type=['db'])
            if archivo_respaldo and st.button("🔄 Restaurar"):
                st.info("Funcionalidad de restauración en desarrollo")
        
        st.markdown("---")
        st.subheader("🗃️ Información de la Base de Datos")
        
        # Mostrar estadísticas de la BD
        df_empleados = st.session_state.db_manager.obtener_empleados()
        total_empleados = len(df_empleados)
        
        # Obtener total de registros
        fecha_hoy = date.today()
        df_registros = st.session_state.db_manager.obtener_asistencias_detalle(fecha_hoy - timedelta(days=30), fecha_hoy)
        total_registros = len(df_registros)
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric("👥 Total Empleados", total_empleados)
        
        with col2:
            st.metric("📊 Registros (30 días)", total_registros)
        
        with col3:
            st.metric("🗓️ Último Respaldo", "No disponible")

if __name__ == "__main__":
    main()
