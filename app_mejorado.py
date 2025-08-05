import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import datetime, date, timedelta
from database import DatabaseManager

# Configuración de la página
st.set_page_config(
    page_title="Sistema de Asistencias DS00",
    page_icon="👥",
    layout="wide",
    initial_sidebar_state="expanded"
)

# CSS personalizado para mejorar la apariencia
st.markdown("""
<style>
    /* Sidebar personalizado */
    .css-1d391kg {
        background-color: #2c3e50;
    }
    
    /* Botones del sidebar */
    .stButton > button {
        width: 100%;
        margin-bottom: 10px;
        border-radius: 8px;
        border: none;
        background-color: #34495e;
        color: white;
        font-weight: 500;
        padding: 12px;
        transition: all 0.3s ease;
    }
    
    .stButton > button:hover {
        background-color: #3498db;
        transform: translateY(-2px);
        box-shadow: 0 4px 8px rgba(0,0,0,0.2);
    }
    
    /* Mejorar métricas */
    .metric-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 20px;
        border-radius: 12px;
        color: white;
        text-align: center;
        margin-bottom: 20px;
    }
    
    /* Checkbox styling */
    .stCheckbox {
        display: flex;
        align-items: center;
        justify-content: center;
    }
    
    /* Formulario styling */
    .stForm {
        border: 2px solid #e1e5e9;
        border-radius: 12px;
        padding: 20px;
        background-color: #f8f9fa;
    }
</style>
""", unsafe_allow_html=True)

# Inicializar base de datos
if 'db_manager' not in st.session_state:
    st.session_state.db_manager = DatabaseManager()

def main():
    st.title("🌅 Sistema de Control de Entrada Matinal DS00")
    st.markdown("---")
    
    # Sidebar para navegación con botones
    st.sidebar.title("📋 Navegación")
    
    # Inicializar página por defecto
    if 'pagina_actual' not in st.session_state:
        st.session_state.pagina_actual = "dashboard"
    
    # Crear botones de navegación
    if st.sidebar.button("🏠 Dashboard Principal"):
        st.session_state.pagina_actual = "dashboard"
    if st.sidebar.button("📋 Registro Masivo"):
        st.session_state.pagina_actual = "registro"
    if st.sidebar.button("🔍 Búsqueda Individual"):
        st.session_state.pagina_actual = "busqueda"
    if st.sidebar.button("📊 Reportes"):
        st.session_state.pagina_actual = "reportes"
    if st.sidebar.button("👥 Empleados"):
        st.session_state.pagina_actual = "empleados"
    
    # Mostrar página seleccionada
    if st.session_state.pagina_actual == "dashboard":
        mostrar_dashboard()
    elif st.session_state.pagina_actual == "registro":
        mostrar_registro_masivo()
    elif st.session_state.pagina_actual == "busqueda":
        mostrar_busqueda_individual()
    elif st.session_state.pagina_actual == "reportes":
        mostrar_reportes()
    elif st.session_state.pagina_actual == "empleados":
        mostrar_gestion_empleados()

def mostrar_dashboard():
    st.header("📊 Dashboard Principal")
    
    # Obtener datos del día actual
    fecha_hoy = date.today()
    df_empleados = st.session_state.db_manager.obtener_empleados()
    df_registros_hoy = st.session_state.db_manager.obtener_asistencias_detalle(fecha_hoy, fecha_hoy)
    
    # Métricas del día
    col1, col2, col3, col4 = st.columns(4)
    
    total_empleados = len(df_empleados)
    registrados_hoy = len(df_registros_hoy) if not df_registros_hoy.empty else 0
    pendientes = total_empleados - registrados_hoy
    tardanzas = len(df_registros_hoy[df_registros_hoy['estado'] == 'tardanza']) if not df_registros_hoy.empty else 0
    
    with col1:
        st.metric("👥 Total Empleados", total_empleados)
    with col2:
        st.metric("✅ Registrados Hoy", registrados_hoy)
    with col3:
        st.metric("⏳ Pendientes", pendientes)
    with col4:
        st.metric("⏰ Tardanzas", tardanzas)
    
    st.markdown("---")
    
    # Mostrar últimos registros
    if not df_registros_hoy.empty:
        st.subheader("📋 Últimos Registros del Día")
        df_display = df_registros_hoy[['nombre', 'ruta', 'dui', 'hora_entrada', 'estado']].copy()
        df_display.columns = ['Nombre', 'Ruta', 'DUI', 'Hora Entrada', 'Estado']
        
        # Formatear el estado con emojis
        df_display['Estado'] = df_display['Estado'].map({
            'presente': '✅ A tiempo',
            'tardanza': '⏰ Tardanza'
        })
        
        st.dataframe(df_display, use_container_width=True)
    else:
        st.info("No hay registros para el día de hoy")

def mostrar_registro_masivo():
    st.header("📋 Registro Masivo de Entrada")
    
    # Obtener datos
    df_empleados = st.session_state.db_manager.obtener_empleados()
    if df_empleados.empty:
        st.warning("No hay empleados registrados.")
        return
    
    fecha_hoy = date.today()
    df_registros_hoy = st.session_state.db_manager.obtener_asistencias_detalle(fecha_hoy, fecha_hoy)
    
    # Crear diccionario de empleados ya registrados
    empleados_registrados = set()
    if not df_registros_hoy.empty:
        empleados_registrados = set(df_registros_hoy['empleado_id'].tolist())
    
    # Controles superiores
    col1, col2, col3 = st.columns([2, 1, 1])
    
    with col1:
        filtro_ruta = st.selectbox(
            "🛣️ Filtrar por ruta:",
            ["Todas las rutas"] + list(df_empleados['ruta'].unique())
        )
    
    with col2:
        if st.button("✅ Marcar Todos", key="marcar_todos_btn"):
            st.session_state.marcar_todos = True
    
    with col3:
        if st.button("🔄 Actualizar", key="actualizar_btn"):
            st.rerun()
    
    # Filtrar empleados
    if filtro_ruta != "Todas las rutas":
        df_empleados_filtrado = df_empleados[df_empleados['ruta'] == filtro_ruta]
    else:
        df_empleados_filtrado = df_empleados
    
    # Separar empleados registrados y pendientes
    df_pendientes = df_empleados_filtrado[~df_empleados_filtrado['id'].isin(empleados_registrados)]
    df_ya_registrados = df_empleados_filtrado[df_empleados_filtrado['id'].isin(empleados_registrados)]
    
    st.markdown("---")
    
    # Formulario para registros masivos
    with st.form("registro_masivo_form"):
        st.subheader(f"📊 Empleados Pendientes de Registro ({len(df_pendientes)})")
        
        if df_pendientes.empty:
            st.success("🎉 ¡Todos los empleados de esta ruta ya están registrados!")
        else:
            # Crear tabla con checkboxes
            empleados_a_registrar = []
            
            # Headers de la tabla
            col_check, col_nombre, col_ruta, col_puesto, col_dui = st.columns([0.8, 4, 2, 3, 2])
            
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
            
            st.markdown("---")
            
            # Filas de empleados
            for i, (_, emp) in enumerate(df_pendientes.iterrows()):
                col_check, col_nombre, col_ruta, col_puesto, col_dui = st.columns([0.8, 4, 2, 3, 2])
                
                with col_check:
                    default_value = st.session_state.get('marcar_todos', False)
                    seleccionado = st.checkbox("", key=f"emp_{emp['id']}", value=default_value)
                    if seleccionado:
                        empleados_a_registrar.append(emp['id'])
                
                with col_nombre:
                    st.write(emp['nombre'][:35] + "..." if len(emp['nombre']) > 35 else emp['nombre'])
                
                with col_ruta:
                    st.write(emp['ruta'])
                
                with col_puesto:
                    st.write(emp['posicion'][:25] + "..." if len(emp['posicion']) > 25 else emp['posicion'])
                
                with col_dui:
                    st.write(emp['dui'])
            
            # Limpiar estado de marcar todos
            if 'marcar_todos' in st.session_state:
                del st.session_state.marcar_todos
            
            st.markdown("---")
            
            # Botón de registro
            submitted = st.form_submit_button("🎯 Registrar Empleados Seleccionados", type="primary")
            
            if submitted:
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
    
    # Mostrar empleados ya registrados
    if not df_ya_registrados.empty:
        st.subheader(f"✅ Empleados Ya Registrados ({len(df_ya_registrados)})")
        
        # Obtener detalles de registro
        registros_detalle = []
        for _, emp in df_ya_registrados.iterrows():
            registro = df_registros_hoy[df_registros_hoy['empleado_id'] == emp['id']].iloc[0]
            registros_detalle.append({
                'Nombre': emp['nombre'],
                'Ruta': emp['ruta'],
                'DUI': emp['dui'],
                'Hora Entrada': registro['hora_entrada'],
                'Estado': '✅ A tiempo' if registro['estado'] == 'presente' else '⏰ Tardanza'
            })
        
        df_registrados = pd.DataFrame(registros_detalle)
        st.dataframe(df_registrados, use_container_width=True)

def mostrar_busqueda_individual():
    st.header("🔍 Búsqueda Individual por DUI")
    
    # Obtener datos
    df_empleados = st.session_state.db_manager.obtener_empleados()
    if df_empleados.empty:
        st.warning("No hay empleados registrados.")
        return
    
    fecha_hoy = date.today()
    df_registros_hoy = st.session_state.db_manager.obtener_asistencias_detalle(fecha_hoy, fecha_hoy)
    
    # Crear diccionario de empleados ya registrados
    empleados_registrados = {}
    if not df_registros_hoy.empty:
        for _, reg in df_registros_hoy.iterrows():
            empleados_registrados[reg['empleado_id']] = {
                'hora_entrada': reg['hora_entrada'],
                'estado': reg['estado']
            }
    
    # Búsqueda por DUI
    col1, col2 = st.columns([3, 1])
    
    with col1:
        dui_input = st.text_input(
            "🆔 Ingresa el DUI del empleado:",
            placeholder="061859412 (puedes usar con o sin ceros iniciales)",
            help="Formato: 9 dígitos. Ej: 061859412 o simplemente 61859412"
        )
    
    with col2:
        st.write("")  # Espacio
        st.write("")  # Espacio
        buscar_btn = st.button("🔍 Buscar", type="secondary")
    
    if dui_input and (buscar_btn or st.session_state.get('ultimo_dui') != dui_input):
        st.session_state.ultimo_dui = dui_input
        empleado = st.session_state.db_manager.buscar_empleado_por_dui(dui_input.strip())
        
        if empleado:
            st.success(f"✅ Empleado encontrado: **{empleado['nombre']}**")
            
            # Mostrar información del empleado
            col1, col2, col3 = st.columns(3)
            with col1:
                st.info(f"**🛣️ Ruta:** {empleado['ruta']}")
            with col2:
                st.info(f"**👤 Puesto:** {empleado['posicion']}")
            with col3:
                st.info(f"**🏢 Contratista:** {empleado['contratista']}")
            
            # Verificar si ya está registrado
            if empleado['id'] in empleados_registrados:
                reg = empleados_registrados[empleado['id']]
                estado_color = "success" if reg['estado'] == 'presente' else "warning"
                estado_emoji = "✅" if reg['estado'] == 'presente' else "⏰"
                st.markdown(f":{estado_color}[{estado_emoji} Este empleado ya está registrado hoy: {reg['estado'].upper()} a las {reg['hora_entrada']}]")
            else:
                st.markdown("---")
                
                # Opciones de registro
                usar_hora_actual = st.checkbox("⏰ Usar hora actual", value=True)
                
                if not usar_hora_actual:
                    hora_entrada = st.time_input("🕐 Hora de entrada:")
                else:
                    hora_entrada = None
                
                if st.button("✅ Registrar Entrada", type="primary"):
                    exito, mensaje = st.session_state.db_manager.registrar_entrada(empleado['id'], hora_entrada)
                    
                    if exito:
                        st.success(mensaje)
                        st.session_state.ultimo_dui = ""
                        st.rerun()
                    else:
                        st.error(mensaje)
        else:
            st.error("❌ No se encontró empleado con ese DUI")

def mostrar_reportes():
    st.header("📊 Reportes y Análisis")
    
    # Filtros de fecha
    col1, col2 = st.columns(2)
    with col1:
        fecha_inicio = st.date_input("📅 Fecha inicio:", value=date.today() - timedelta(days=7))
    with col2:
        fecha_fin = st.date_input("📅 Fecha fin:", value=date.today())
    
    # Obtener datos
    df_asistencias = st.session_state.db_manager.obtener_asistencias_detalle(fecha_inicio, fecha_fin)
    
    if not df_asistencias.empty:
        # Gráfico de tendencia
        df_asistencias['fecha'] = pd.to_datetime(df_asistencias['fecha'])
        asistencias_por_dia = df_asistencias.groupby('fecha').size().reset_index(name='total_registros')
        
        fig_tendencia = px.line(
            asistencias_por_dia,
            x='fecha',
            y='total_registros',
            title="📈 Tendencia de Registros por Día",
            markers=True
        )
        fig_tendencia.update_layout(
            xaxis_title="Fecha",
            yaxis_title="Número de Registros",
            height=400
        )
        st.plotly_chart(fig_tendencia, use_container_width=True)
        
        # Tabla detallada
        st.subheader("📋 Registros Detallados")
        df_display = df_asistencias[['fecha', 'nombre', 'ruta', 'hora_entrada', 'estado']].copy()
        df_display.columns = ['Fecha', 'Nombre', 'Ruta', 'Hora Entrada', 'Estado']
        
        # Formatear estado
        df_display['Estado'] = df_display['Estado'].map({
            'presente': '✅ A tiempo',
            'tardanza': '⏰ Tardanza'
        })
        
        st.dataframe(df_display, use_container_width=True)
        
        # Opción de descarga
        csv = df_display.to_csv(index=False)
        st.download_button(
            label="📥 Descargar Reporte CSV",
            data=csv,
            file_name=f"reporte_asistencias_{fecha_inicio}_{fecha_fin}.csv",
            mime="text/csv"
        )
    else:
        st.info("No hay datos disponibles para el período seleccionado")

def mostrar_gestion_empleados():
    st.header("👥 Gestión de Empleados")
    
    df_empleados = st.session_state.db_manager.obtener_empleados()
    
    if not df_empleados.empty:
        st.subheader("📋 Lista de Empleados")
        st.dataframe(df_empleados, use_container_width=True)
        
        # Estadísticas
        col1, col2 = st.columns(2)
        
        with col1:
            empleados_por_ruta = df_empleados['ruta'].value_counts()
            fig_ruta = px.bar(
                x=empleados_por_ruta.index,
                y=empleados_por_ruta.values,
                title="👥 Empleados por Ruta",
                labels={'x': 'Ruta', 'y': 'Cantidad de Empleados'}
            )
            st.plotly_chart(fig_ruta, use_container_width=True)
        
        with col2:
            empleados_por_contratista = df_empleados['contratista'].value_counts()
            fig_contratista = px.pie(
                values=empleados_por_contratista.values,
                names=empleados_por_contratista.index,
                title="🏢 Distribución por Contratista"
            )
            st.plotly_chart(fig_contratista, use_container_width=True)
    else:
        st.info("No hay empleados registrados en la base de datos")

if __name__ == "__main__":
    main()
