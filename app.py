import re
import unicodedata
from difflib import SequenceMatcher

import pandas as pd
import streamlit as st

from modules.wikidata import obtener_museos


st.set_page_config(
    page_title="Museo Detective Ecuador",
    layout="wide"
)


# CONFIGURACIÓN GENERAL

st.markdown("""
<style>
    .block-container {
        padding-top: 2rem;
        padding-bottom: 3rem;
    }

    [data-testid="stMetric"] {
        background: #f3f5f8;
        padding: 18px;
        border-radius: 10px;
        border: 1px solid #e1e5eb;
    }

    .encabezado {
        padding: 25px;
        background: #172b4d;
        color: white;
        border-radius: 12px;
        margin-bottom: 25px;
    }

    .encabezado h1 {
        color: white;
        margin-bottom: 5px;
    }

    .encabezado p {
        color: #dce5f2;
        font-size: 16px;
    }

    .estado {
        background: #eaf0f8;
        padding: 12px;
        border-radius: 8px;
        color: #172b4d;
    }
</style>
""", unsafe_allow_html=True)


# FUNCIONES DE APOYO

def normalizar(texto):
    texto = str(texto or "").lower().strip()

    texto = unicodedata.normalize(
        "NFD",
        texto
    )

    texto = "".join(
        caracter
        for caracter in texto
        if unicodedata.category(caracter) != "Mn"
    )

    texto = re.sub(r"[^a-z0-9 ]", " ", texto)
    texto = re.sub(r"\s+", " ", texto)

    return texto.strip()


def obtener_nombre(fila):
    return (
        fila.get("nombre_es")
        or fila.get("nombre")
        or fila.get("nombre_en")
        or "Museo sin nombre"
    )


def calcular_similitud(nombre_a, nombre_b):
    a = normalizar(nombre_a)
    b = normalizar(nombre_b)

    if not a or not b:
        return 0

    return SequenceMatcher(None, a, b).ratio()


@st.cache_data(ttl=3600, show_spinner=False)
def cargar_datos():
    return pd.DataFrame(obtener_museos())


def preparar_datos(df):

    columnas = {
        "nombre": "",
        "nombre_es": "",
        "nombre_en": "",
        "qid": "",
        "provincia": "",
        "canton": "",
        "tipo_museo": "",
        "latitud": None,
        "longitud": None,
        "website": "",
        "web": "",
        "estado_verificacion": "",
        "origen_dato": "",
        "fuente_url": ""
    }

    for columna, valor in columnas.items():
        if columna not in df.columns:
            df[columna] = valor

    columnas_texto = [
        "nombre",
        "nombre_es",
        "nombre_en",
        "qid",
        "provincia",
        "canton",
        "tipo_museo",
        "website",
        "web",
        "estado_verificacion",
        "origen_dato",
        "fuente_url"
    ]

    for columna in columnas_texto:
        df[columna] = (
            df[columna]
            .fillna("")
            .astype(str)
            .str.strip()
        )

    df["nombre_es"] = df["nombre_es"].where(
        df["nombre_es"] != "",
        df["nombre"]
    )

    df["website"] = df["website"].where(
        df["website"] != "",
        df["web"]
    )

    df["latitud"] = pd.to_numeric(
        df["latitud"],
        errors="coerce"
    )

    df["longitud"] = pd.to_numeric(
        df["longitud"],
        errors="coerce"
    )

    return df


def separar_fuentes(df):

    origen = df["origen_dato"].str.lower()

    wikidata = df[
        origen.str.contains("wikidata", na=False)
    ].copy()

    referencias = df[
        ~origen.str.contains("wikidata", na=False)
    ].copy()

    return referencias, wikidata


def comparar_registros(referencias, wikidata):

    resultados = []

    for _, referencia in referencias.iterrows():

        mejor = None
        mejor_puntuacion = 0

        for _, registro in wikidata.iterrows():

            puntuacion = calcular_similitud(
                obtener_nombre(referencia),
                obtener_nombre(registro)
            )

            if puntuacion > mejor_puntuacion:
                mejor_puntuacion = puntuacion
                mejor = registro

        if mejor is None:

            resultados.append({
                "Museo de referencia": obtener_nombre(referencia),
                "Museo en Wikidata": "Sin coincidencia encontrada",
                "QID": "",
                "Similitud": 0,
                "Resultado": "Pendiente de verificar",
                "Fuente": referencia.get("fuente_url", "")
            })

        else:

            if mejor_puntuacion >= 0.86:
                estado = "Coincidencia probable"
            elif mejor_puntuacion >= 0.65:
                estado = "Coincidencia dudosa"
            else:
                estado = "Sin coincidencia clara"

            resultados.append({
                "Museo de referencia": obtener_nombre(referencia),
                "Museo en Wikidata": obtener_nombre(mejor),
                "QID": mejor.get("qid", ""),
                "Similitud": round(mejor_puntuacion * 100, 1),
                "Resultado": estado,
                "Fuente": referencia.get("fuente_url", "")
            })

    return pd.DataFrame(resultados)


# CARGA DE DATOS

try:
    with st.spinner("Consultando las fuentes de información..."):
        df = cargar_datos()

    if df.empty:
        st.warning("No se encontraron registros.")
        st.stop()

    df = preparar_datos(df)

except Exception as error:
    st.error("No fue posible cargar la información.")
    st.exception(error)
    st.stop()


referencias, wikidata = separar_fuentes(df)

comparacion = comparar_registros(
    referencias,
    wikidata
)


# ENCABEZADO

st.markdown("""
<div class="encabezado">
    <h1>MUSEO DETECTIVE ECUADOR</h1>
    <p>Descubrimos lo que los datos todavía no cuentan</p>
    <p>
        Sistema experimental de investigación,
        comparación y detección de información faltante
        en registros de museos.
    </p>
</div>
""", unsafe_allow_html=True)


# NAVEGACIÓN

seccion = st.sidebar.radio(
    "NAVEGACIÓN",
    [
        "Panel principal",
        "Detective de museos",
        "Comparación de fuentes",
        "Información faltante",
        "Mapa de museos",
        "Fuentes y metodología"
    ]
)

st.sidebar.divider()

st.sidebar.write("MUSEO DETECTIVE ECUADOR")
st.sidebar.caption("Prototipo de investigación de datos abiertos")


# PANEL PRINCIPAL

if seccion == "Panel principal":

    st.title("Panel de investigación")

    total = len(df)
    total_referencias = len(referencias)
    total_wikidata = len(wikidata)

    con_coordenadas = (
        wikidata["latitud"].notna()
        & wikidata["longitud"].notna()
    ).sum()

    con_web = (
        wikidata["website"].str.strip() != ""
    ).sum()

    coincidencias = 0
    pendientes = 0

    if not comparacion.empty:
        coincidencias = (
            comparacion["Resultado"] == "Coincidencia probable"
        ).sum()

        pendientes = (
            comparacion["Resultado"] == "Pendiente de verificar"
        ).sum()

    col1, col2, col3 = st.columns(3)

    col1.metric("Registros analizados", total)
    col2.metric("Candidatos externos", total_referencias)
    col3.metric("Registros de Wikidata", total_wikidata)

    col4, col5, col6 = st.columns(3)

    col4.metric("Coincidencias probables", int(coincidencias))
    col5.metric("Pendientes de verificar", int(pendientes))
    col6.metric("Con coordenadas en Wikidata", int(con_coordenadas))

    st.divider()

    st.subheader("Estado general de la investigación")

    if total_wikidata == 0:
        st.warning(
            "La consulta actual no ha devuelto registros de Wikidata. "
            "No podemos concluir que los museos no existan en Wikidata. "
            "Es necesario revisar la consulta y ampliar la búsqueda."
        )
    else:
        st.success(
            f"Se han obtenido {total_wikidata} registros de Wikidata "
            "para contrastarlos con las referencias externas."
        )

    col_a, col_b = st.columns(2)

    with col_a:
        st.subheader("Procedencia de los registros")

        grafico_fuentes = pd.DataFrame({
            "Fuente": ["Referencias externas", "Wikidata"],
            "Registros": [total_referencias, total_wikidata]
        }).set_index("Fuente")

        st.bar_chart(grafico_fuentes)

    with col_b:
        st.subheader("Categorías de los candidatos")

        categorias = (
            referencias["tipo_museo"]
            .replace("", "Sin categoría")
            .value_counts()
        )

        if not categorias.empty:
            st.bar_chart(categorias)
        else:
            st.info("No hay categorías disponibles.")

    st.divider()

    st.subheader("Últimos registros investigados")

    st.dataframe(
        df[
            [
                "nombre_es",
                "tipo_museo",
                "origen_dato",
                "qid"
            ]
        ].head(10),
        use_container_width=True,
        hide_index=True
    )


# DETECTIVE DE MUSEOS

elif seccion == "Detective de museos":

    st.title("Detective de museos")

    st.write(
        "Busca y explora los candidatos y registros encontrados "
        "en las fuentes disponibles."
    )

    busqueda = st.text_input(
        "Buscar museo",
        placeholder="Escribe el nombre de un museo..."
    )

    origen = st.selectbox(
        "Procedencia",
        ["Todas"] + sorted(
            df["origen_dato"].replace("", "Sin procedencia").unique().tolist()
        )
    )

    categoria = st.selectbox(
        "Categoría",
        ["Todas"] + sorted(
            referencias["tipo_museo"]
            .replace("", "Sin categoría")
            .unique()
            .tolist()
        )
    )

    resultado = df.copy()

    if busqueda:
        mascara = resultado.apply(
            lambda fila: busqueda.lower() in " ".join(
                str(valor).lower()
                for valor in fila.values
            ),
            axis=1
        )
        resultado = resultado[mascara]

    if origen != "Todas":
        origen_real = "" if origen == "Sin procedencia" else origen
        resultado = resultado[
            resultado["origen_dato"] == origen_real
        ]

    if categoria != "Todas":
        resultado = resultado[
            resultado["tipo_museo"].replace(
                "", "Sin categoría"
            ) == categoria
        ]

    st.metric("Resultados encontrados", len(resultado))

    st.dataframe(
        resultado[
            [
                "nombre_es",
                "qid",
                "provincia",
                "canton",
                "tipo_museo",
                "website",
                "origen_dato"
            ]
        ],
        use_container_width=True,
        hide_index=True
    )

    st.download_button(
        "Descargar resultados",
        resultado.to_csv(index=False).encode("utf-8-sig"),
        "investigacion_museos.csv",
        "text/csv"
    )


# COMPARACIÓN DE FUENTES

elif seccion == "Comparación de fuentes":

    st.title("Comparación de fuentes")

    st.write(
        "El sistema compara los nombres de los candidatos externos "
        "con los nombres encontrados en Wikidata."
    )

    st.info(
        "La similitud de nombres es una aproximación automática. "
        "No confirma por sí sola que dos registros representen "
        "el mismo museo."
    )

    col1, col2 = st.columns(2)

    col1.metric("Referencias externas", len(referencias))
    col2.metric("Registros Wikidata", len(wikidata))

    if comparacion.empty:

        st.warning("No existen datos suficientes para comparar.")

    else:

        st.dataframe(
            comparacion,
            use_container_width=True,
            hide_index=True
        )

        st.subheader("Distribución de resultados")

        resumen = (
            comparacion["Resultado"]
            .value_counts()
        )

        st.bar_chart(resumen)

        st.download_button(
            "Descargar comparación",
            comparacion.to_csv(index=False).encode("utf-8-sig"),
            "comparacion_museos.csv",
            "text/csv"
        )


# INFORMACIÓN FALTANTE

elif seccion == "Información faltante":

    st.title("Detector de información faltante")

    st.write(
        "Esta sección identifica aspectos que necesitan "
        "investigación adicional."
    )

    if wikidata.empty:

        st.warning(
            "No hay registros de Wikidata disponibles para evaluar "
            "sus propiedades. Primero debemos mejorar la consulta."
        )

    else:

        sin_coordenadas = wikidata[
            wikidata["latitud"].isna()
            | wikidata["longitud"].isna()
        ]

        sin_web = wikidata[
            wikidata["website"].str.strip() == ""
        ]

        col1, col2 = st.columns(2)

        col1.metric(
            "Registros sin coordenadas",
            len(sin_coordenadas)
        )

        col2.metric(
            "Registros sin página web registrada",
            len(sin_web)
        )

        st.subheader("Registros sin coordenadas")

        st.dataframe(
            sin_coordenadas[
                ["nombre_es", "qid", "website"]
            ],
            use_container_width=True,
            hide_index=True
        )

        st.subheader("Registros sin página web registrada")

        st.dataframe(
            sin_web[
                ["nombre_es", "qid", "latitud", "longitud"]
            ],
            use_container_width=True,
            hide_index=True
        )

    st.divider()

    st.subheader("Candidatos que necesitan verificación")

    if comparacion.empty:

        st.info("No hay resultados de comparación disponibles.")

    else:

        sin_coincidencia = comparacion[
            comparacion["Resultado"] == "Pendiente de verificar"
        ]

        dudosos = comparacion[
            comparacion["Resultado"] == "Sin coincidencia clara"
        ]

        st.write(
            f"Hay {len(sin_coincidencia)} candidatos sin coincidencia "
            "en los resultados actuales."
        )

        st.dataframe(
            sin_coincidencia,
            use_container_width=True,
            hide_index=True
        )

        if not dudosos.empty:
            st.subheader("Coincidencias que necesitan revisión")
            st.dataframe(
                dudosos,
                use_container_width=True,
                hide_index=True
            )

    st.caption(
        "Un candidato sin coincidencia no es necesariamente un museo "
        "ausente de Wikidata. Puede existir con otro nombre, otra "
        "clasificación o fuera del alcance de la consulta."
    )


# MAPA DE MUSEOS

elif seccion == "Mapa de museos":

    st.title("Mapa de museos")

    st.write(
        "Visualización geográfica de los registros que tienen "
        "coordenadas disponibles."
    )

    mapa = df.dropna(
        subset=["latitud", "longitud"]
    ).copy()

    if mapa.empty:

        st.warning(
            "No existen coordenadas disponibles en los registros "
            "actuales. La información geográfica está pendiente "
            "de investigación."
        )

    else:

        st.map(
            mapa,
            latitude="latitud",
            longitude="longitud"
        )

        st.dataframe(
            mapa[
                [
                    "nombre_es",
                    "latitud",
                    "longitud",
                    "origen_dato"
                ]
            ],
            use_container_width=True,
            hide_index=True
        )


# FUENTES Y METODOLOGÍA

elif seccion == "Fuentes y metodología":

    st.title("Fuentes y metodología")

    st.subheader("Fuentes de información")

    st.markdown("""
    **Wikidata**

    Base de conocimiento abierta que permite consultar información
    estructurada sobre museos y otras instituciones.

    Sitio web: https://www.wikidata.org/

    **Directorio turístico de Riobamba**

    Fuente externa utilizada para construir una lista inicial
    de candidatos que deben investigarse.

    Sitio web:
    https://riobamba.com.ec/es-ec/chimborazo/riobamba/rutas-paseos/lugares-turisticos-riobamba-a1ldysrfx
    """)

    st.divider()

    st.subheader("Metodología de investigación")

    st.markdown("""
    1. Recopilación de candidatos desde fuentes externas.
    2. Consulta de registros existentes en Wikidata.
    3. Normalización y comparación de nombres.
    4. Identificación de coincidencias probables y dudosas.
    5. Detección de propiedades sin información registrada.
    6. Revisión de fuentes antes de proponer cambios.
    """)

    st.divider()

    st.subheader("Criterios de verificación")

    st.write("""
    - Una coincidencia de nombre no constituye una verificación definitiva.
    - Un registro sin coordenadas puede tener otros datos correctos.
    - Un candidato sin coincidencia debe investigarse manualmente.
    - Ninguna propuesta debe publicarse sin evidencia documental.
    """)

    st.info(
        "Museo Detective Ecuador es un prototipo de apoyo a la "
        "investigación. No realiza modificaciones automáticas en Wikidata."
    )


# PIE DE PÁGINA

st.divider()

st.caption(
    "MUSEO DETECTIVE ECUADOR | Prototipo de investigación "
    "de datos abiertos."
)

