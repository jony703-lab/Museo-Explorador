import streamlit as st

# Configuracion de la aplicacion
st.set_page_config(
    page_title="Museo Detective Ecuador",
    page_icon="🔎",
    layout="wide"
)

# Encabezado
st.title("🔎 MUSEO DETECTIVE ECUADOR")

st.subheader(
    "Descubrimos lo que los datos todavía no cuentan"
)

st.write(
    "Una plataforma inteligente para explorar, "
    "investigar y conocer los museos científicos "
    "y planetarios del Ecuador."
)

st.divider()

# Menu de navegacion
explorador, detective, asistente = st.tabs([
    "🌎 Explorador",
    "🔍 Detective de datos",
    "🤖 Museo AI"
])

# Modulo explorador
with explorador:
    st.header("Explora los museos de Ecuador")
    st.write(
        "Aquí podrás descubrir museos, planetarios "
        "y centros científicos."
    )

    st.info("Conexión con Wikidata: en desarrollo.")

# Modulo detective
with detective:
    st.header("Investigación de datos")
    st.write(
        "Nuestro sistema buscará datos faltantes, "
        "coordenadas incorrectas y contradicciones."
    )

    st.info("Motor de investigación: en desarrollo.")

# Modulo asistente
with asistente:
    st.header("🤖 Conversa con Museo AI")

    st.write(
        "Tu asistente virtual especializado "
        "en museos y ciencia del Ecuador."
    )

    pregunta = st.chat_input(
        "Pregunta algo sobre los museos..."
    )

    if pregunta:
        st.chat_message("user").write(pregunta)

        st.chat_message("assistant").write(
            "¡Hola! Soy Museo AI. "
            "Pronto podré responder tus preguntas "
            "consultando información verificada "
            "de los museos ecuatorianos."
        )
