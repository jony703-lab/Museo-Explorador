
import streamlit as st
import pandas as pd

from modules.wikidata import obtener_museos


# =====================================================
# CONFIGURACION DE LA PAGINA
# =====================================================

st.set_page_config(
    page_title="Museo Explorador Ecuador",
    page_icon="🏛️",
    layout="wide"
)

st.title("🏛️ MUSEO EXPLORADOR ECUADOR")

st.subheader(
    "Descubrimos, investigamos y conectamos "
    "el patrimonio cultural mediante inteligencia artificial."
)

st.write(
    "Plataforma de exploracion de museos del Ecuador, "
    "con especial atencion a los museos de Riobamba."
)

st.divider()


# =====================================================
# PESTAÑAS
# =====================================================

explorador, detective, asistente = st.tabs([
    "🗺️ Explorador",
    "🔎 Detective de datos",
    "🤖 Museo AI"
])


# =====================================================
# PESTAÑA 1: EXPLORADOR
# =====================================================

with explorador:

    st.header("🗺️ Explora los museos")

    st.write(
        "Consulta los registros iniciales de Riobamba "
        "y los museos encontrados en Wikidata."
    )

    if st.button("🔍 Investigar museos", type="primary"):

        with st.spinner("Consultando y organizando los datos..."):

            try:

                resultados = obtener_museos()

                st.session_state["museos"] = resultados

                st.success("Investigacion completada.")

            except Exception as error:

                st.error(f"Error: {error}")

    if "museos" not in st.session_state:

        st.info(
            "Presiona 'Investigar museos' para cargar "
            "la base de datos."
        )

    else:

        museos = st.session_state["museos"]

        df = pd.DataFrame(museos)

        total = len(df)

        coordenadas_validas = df[
            df["latitud"].notna() &
            df["longitud"].notna()
        ]

        st.metric("Museos registrados", total)

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Con coordenadas",
            len(coordenadas_validas)
        )

        col2.metric(
            "Sin coordenadas",
            total - len(coordenadas_validas)
        )

        col3.metric(
            "Registros de Riobamba",
            len(df[df["canton"] == "Riobamba"])
        )

        st.divider()

        st.subheader("📋 Fichas de los museos")

        columnas = [
            "id_museo",
            "pais",
            "provincia",
            "canton",
            "parroquia",
            "nombre_es",
            "nombre_en",
            "descripcion_es",
            "descripcion_en",
            "direccion",
            "latitud",
            "longitud",
            "tipo_museo",
            "estado_verificacion",
            "fuente_url",
            "origen_dato"
        ]

        columnas_disponibles = [
            c for c in columnas if c in df.columns
        ]

        st.dataframe(
            df[columnas_disponibles],
            use_container_width=True,
            hide_index=True
        )

        # DESCARGA CSV

        csv = df.to_csv(
            index=False,
            encoding="utf-8-sig"
        )

        st.download_button(
            "⬇️ Descargar base de datos CSV",
            data=csv,
            file_name="museos_ecuador.csv",
            mime="text/csv"
        )

        # MAPA

        st.divider()

        st.subheader("📍 Ubicacion de los museos")

        if not coordenadas_validas.empty:

            mapa = coordenadas_validas[
                ["latitud", "longitud"]
            ].copy()

            mapa.columns = ["lat", "lon"]

            st.map(mapa)

        else:

            st.warning(
                "Todavia no existen coordenadas verificadas "
                "para mostrar los museos en el mapa."
            )


# =====================================================
# PESTAÑA 2: DETECTIVE DE DATOS
# =====================================================

with detective:

    st.header("🔎 Detective de datos")

    st.write(
        "Identificamos informacion faltante en las fichas "
        "de los museos."
    )

    if "museos" not in st.session_state:

        st.info(
            "Primero debes investigar los museos "
            "en la pestaña Explorador."
        )

    else:

        df = pd.DataFrame(st.session_state["museos"])

        campos_revisar = [
            "nombre_es",
            "descripcion_es",
            "direccion",
            "latitud",
            "longitud",
            "tipo_museo"
        ]

        for campo in campos_revisar:

            if campo not in df.columns:
                df[campo] = None

        faltantes = df[
            campos_revisar
        ].isna().sum()

        st.subheader("Datos incompletos")

        st.bar_chart(faltantes)

        st.subheader("Museos que necesitan completar informacion")

        incompletos = df[
            df[campos_revisar].isna().any(axis=1)
        ]

        st.dataframe(
            incompletos[
                ["id_museo", "nombre_es"] + campos_revisar
            ],
            use_container_width=True,
            hide_index=True
        )

        st.metric(
            "Museos con informacion pendiente",
            len(incompletos)
        )


# =====================================================
# PESTAÑA 3: ASISTENTE VIRTUAL
# =====================================================

with asistente:

    st.header("🤖 Museo AI")

    st.write(
        "Asistente informativo para explorar "
        "los museos registrados."
    )

    if "historial" not in st.session_state:
        st.session_state["historial"] = []

    for mensaje in st.session_state["historial"]:

        with st.chat_message(mensaje["rol"]):
            st.write(mensaje["texto"])

    pregunta = st.chat_input(
        "Escribe el nombre de un museo o una categoria..."
    )

    if pregunta:

        st.session_state["historial"].append({
            "rol": "user",
            "texto": pregunta
        })

        respuesta = (
            "Esta es una version inicial del asistente. "
            "En la siguiente etapa conectaremos una red neuronal "
            "para recomendar museos segun los intereses "
            "del visitante."
        )

        with st.chat_message("user"):
            st.write(pregunta)

        with st.chat_message("assistant"):
            st.write(respuesta)

        st.session_state["historial"].append({
            "rol": "assistant",
            "texto": respuesta
        })

