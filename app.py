
import streamlit as st
import pandas as pd
from modules.wikidata import obtener_museos

# CONFIGURACIÓN
st.set_page_config(
    page_title="Museo Detective Ecuador",
    page_icon="🏛️",
    layout="wide"
)

# ENCABEZADO
st.title("🏛️ MUSEO DETECTIVE ECUADOR")
st.subheader("Explora los museos del Ecuador mediante Wikidata")

st.write("""
Bienvenido a una plataforma interactiva para descubrir,
consultar y analizar información de los museos del Ecuador.
""")

st.divider()

# CARGAR INFORMACIÓN
@st.cache_data(ttl=3600)
def cargar_datos():
    return obtener_museos()

try:
    with st.spinner("Consultando información de Wikidata..."):
        datos = cargar_datos()

    if datos is None:
        st.warning("No se encontraron datos.")
        st.stop()

    df = pd.DataFrame(datos)

    if df.empty:
        st.warning("No existen museos para mostrar.")
        st.stop()

    # INDICADORES
    col1, col2 = st.columns(2)

    with col1:
        st.metric("Total de registros", len(df))

    with col2:
        st.metric("Variables disponibles", len(df.columns))

    st.divider()

    # BUSCADOR
    st.header("🔎 Buscar museos")

    busqueda = st.text_input(
        "Escribe el nombre del museo:"
    )

    df_filtrado = df.copy()

    if busqueda:
        mascara = df_filtrado.astype(str).apply(
            lambda columna: columna.str.contains(
                busqueda,
                case=False,
                na=False
            )
        ).any(axis=1)

        df_filtrado = df_filtrado[mascara]

    # TABLA
    st.header("📊 Base de datos de museos")

    st.dataframe(
        df_filtrado,
        use_container_width=True,
        hide_index=True
    )

    st.write(f"Resultados encontrados: {len(df_filtrado)}")

    # DESCARGAR DATOS
    csv = df_filtrado.to_csv(index=False).encode("utf-8-sig")

    st.download_button(
        label="📥 Descargar información CSV",
        data=csv,
        file_name="museos_ecuador.csv",
        mime="text/csv"
    )

except Exception as e:
    st.error("No se pudo cargar la información.")
    st.exception(e)

# PIE DE PÁGINA
st.divider()
st.caption("Museo Detective Ecuador | Fuente de datos: Wikidata")


