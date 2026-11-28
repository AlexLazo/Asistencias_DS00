"""
Capa de servicios: toda la lógica de negocio vive aquí, sin dependencias de
Streamlit. Cada función recibe una `Session` de SQLAlchemy; la transacción la
controla quien llama (ver `asistencias.db.session_scope`).
"""
