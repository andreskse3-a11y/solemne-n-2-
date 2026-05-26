import streamlit as st
import pandas as pd
import requests
import json
import matplotlib.pyplot as plt

# --- 1. CONFIGURACIÓN DE LA APLICACIÓN ---
st.set_page_config(page_title="Dashboard SEN - Chile", layout="wide")
st.title("⚡ Matriz Energética: Sistema Eléctrico Nacional (SEN)")
st.markdown("Análisis interactivo de la infraestructura de generación eléctrica en Chile, basado en datos de la Comisión Nacional de Energía.")

# --- 2. EXTRACCIÓN DE DATOS (API REST) ---
@st.cache_data
def obtener_datos_energia():
    """
    Consume la API pública de datos.gob.cl usando la librería requests.
    Se utiliza el endpoint de búsqueda (datastore_search).
    """
    # URL base de la API de datos.gob.cl
    url_base = "https://datos.gob.cl/api/3/action/datastore_search"
    
    # IMPORTANTE: Reemplaza este ID por el ID vigente del dataset de Capacidad Instalada de la CNE
    # Ejemplo de parámetro: resource_id=xxxx-xxxx-xxxx
    parametros = {
        "resource_id": "TU_RESOURCE_ID_AQUI", # <-- INGRESA EL ID AQUÍ
        "limit": 1000 # Límite de registros para asegurar capturar toda la matriz
    }
    
    try:
        # Petición GET
        response = requests.get(url_base, params=parametros)
        response.raise_for_status() # Verifica errores HTTP (ej: 404, 500)
        
        # Procesamiento JSON
        datos_json = response.json()
        
        # Transformación a Pandas DataFrame
        registros = datos_json['result']['records']
        df = pd.DataFrame(registros)
        return df
        
    except Exception as e:
        st.error(f"Error de conexión con la API: {e}")
        # Retornamos un DataFrame vacío para no romper la app si falla la red
        return pd.DataFrame()

# Cargar los datos
df = obtener_datos_energia()

# --- 3. ANÁLISIS, INTERACTIVIDAD Y VISUALIZACIÓN ---
if not df.empty:
    # Normalización básica de columnas (adaptar según el JSON real)
    # Asumimos que existen columnas como 'tecnologia', 'region', 'potencia_neta_mw'
    columnas_disponibles = [col.lower() for col in df.columns]
    df.columns = columnas_disponibles

    # Panel lateral de interactividad
    st.sidebar.header("⚙️ Panel de Control")
    st.sidebar.write("Filtra los componentes de la red:")
    
    # Filtro dinámico por Tecnología de Generación
    if 'tecnologia' in df.columns:
        opciones_tec = ["Todas"] + list(df['tecnologia'].unique())
        tec_seleccionada = st.sidebar.selectbox("Tipo de Tecnología:", opciones_tec)
        
        if tec_seleccionada != "Todas":
            df = df[df['tecnologia'] == tec_seleccionada]
            
    # Filtro por Región
    if 'region' in df.columns:
        opciones_reg = ["Todas"] + list(df['region'].unique())
        reg_seleccionada = st.sidebar.selectbox("Macro Zona / Región:", opciones_reg)
        
        if reg_seleccionada != "Todas":
            df = df[df['region'] == reg_seleccionada]

    # Presentación de KPIs (Métricas clave)
    st.subheader("Resumen de Infraestructura")
    if 'potencia_neta_mw' in df.columns:
        # Convertir a numérico por si viene como texto desde el JSON
        df['potencia_neta_mw'] = pd.to_numeric(df['potencia_neta_mw'], errors='coerce')
        capacidad_total = df['potencia_neta_mw'].sum()
        total_centrales = len(df)
        
        col1, col2 = st.columns(2)
        col1.metric("Total Centrales Operativas", total_centrales)
        col2.metric("Capacidad Neta Instalada (MW)", f"{capacidad_total:,.2f}")

    # Layout de dos columnas para Tabla y Gráfico
    col_tabla, col_grafico = st.columns(2)
    
    with col_tabla:
        st.write("**Datos Crudos (DataFrame)**")
        st.dataframe(df.head(15), use_container_width=True)
        
    with col_grafico:
        st.write("**Distribución por Tecnología**")
        if 'tecnologia' in df.columns and 'potencia_neta_mw' in df.columns:
            # Agrupar datos para el gráfico
            datos_grafico = df.groupby('tecnologia')['potencia_neta_mw'].sum().sort_values(ascending=False)
            
            # Crear gráfico con Matplotlib
            fig, ax = plt.subplots(figsize=(8, 5))
            datos_grafico.plot(kind='bar', color='#4CAF50', ax=ax)
            ax.set_title("Potencia por Tecnología (MW)")
            ax.set_ylabel("MW")
            ax.set_xlabel("Tecnología")
            plt.xticks(rotation=45, ha='right')
            plt.tight_layout()
            
            # Mostrar en Streamlit
            st.pyplot(fig)
        else:
            st.info("No se encontraron las columnas necesarias para el gráfico.")
            
else:
    st.warning("Esperando conexión con la API de datos.gob.cl...")