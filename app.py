import streamlit as st
import pandas as pd
import re

from modules.wikidata import obtener_museos

st.set_page_config(
    page_title="Museo Detective Ecuador",
    page_icon="",
    layout="wide"
)

st.title(" MUSEO DETECTIVE  Ehiihouio CUADOR")
st.subheader("Descubrimos lo que los datos todavía no cuentan")

st.write(
    "Una plataforma inteligente para explorar, "
    "investigar y conocer los museos científicos "
    "y planetarios del Ecuador."
)

st.divider()

explorador, detective, asistente = st.tabs([
    " Explorador",
    " Detective de datos",
    " Museo AI"
])

# EXPLORADOR
with explorador:

    st.header(" Explora los museos de Ecuador")

    if st.button(" Investigar Wikidata"):

        try:
            with st.spinner("Consultando Wikidata..."):

                resultados = obtener_museos()

                st.session_state["museos"] = resultados

            st.success("¡Investigación completada!")

        except Exception as error:
            st.error(f"Error al consultar Wikidata: {error}")

    if "museos" in st.session_state:

        museos = st.session_state["museos"]

        st.metric("Museos encontrados", len(museos))

        if museos:

            df = pd.DataFrame(museos)

            st.subheader("Resultados de investigación")

            st.dataframe(
                df,
                use_container_width=True
            )

            # CONSTRUIR MAPA
            ubicaciones = []

            for museo in museos:

                coordenadas = museo.get("coordenadas")

                if coordenadas:

                    match = re.search(
                        r"Point\(([-\d.]+)\s+([-\d.]+)\)",
                        coordenadas
                    )

                    if match:

                        longitud = float(match.group(1))
                        latitud = float(match.group(2))

                        ubicaciones.append({
                            "lat": latitud,
                            "lon": longitud
                        })

            if ubicaciones:

                st.subheader(" Mapa de museos")

                mapa = pd.DataFrame(ubicaciones)

                st.map(
                    mapa,
                    latitude="lat",
                    longitude="lon"
                )

            else:
                st.info("No hay coordenadas disponibles.")

        else:
            st.warning("No se encontraron registros.")

# DETECTIVE
with detective:

    st.header(" Detective de datos")

    st.write(
        "Aquí identificaremos registros incompletos, "
        "coordenadas ausentes y posibles contradicciones."
    )

    st.info("Detector de anomalías en desarrollo.")

# ASISTENTE VIRTUAL

with asistente:
    st.header("Museo AI")
    st.write(
        "Tu asistente virtual especializado "
        "en museos y ciencia del Ecuador."
    )

    pregunta = st.chat_input(
        "¿Qué deseas conocer sobre los museos?"
    )

    if pregunta:
        st.chat_message("user").write(pregunta)

        st.chat_message("assistant").write(
            "¡Hola! Soy Museo AI. "
            "Estoy preparándome para investigar "
            "y explicarte información de los museos."
        )
