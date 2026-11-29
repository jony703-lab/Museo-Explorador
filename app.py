import pandas as pd
import streamlit as st

from modules.wikidata import obtener_museos


st.set_page_config(
    page_title="Museo Detective Ecuador",
    layout="wide"
)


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
</style>
""", unsafe_allow_html=True)


def texto(valor):

    if valor is None:
        return ""

    try:
        if pd.isna(valor):
            return ""
    except (TypeError, ValueError):
        pass

    return str(valor).strip()


def obtener_nombre(fila):

    for columna in ["nombre_es", "nombre", "nombre_en"]:

        valor = texto(fila.get(columna, ""))

        if valor:
            return valor

    return "Museo sin nombre"


@st.cache_data(ttl=3600, show_spinner=False)
def cargar_datos():

    return pd.DataFrame(obtener_museos())


def preparar_datos(df):

    df = df.copy()

    columnas = {
        "nombre": "",
        "nombre_es": "",
        "nombre_en": "",
        "qid": "",
        "url_wikidata": "",
        "provincia": "",
        "canton": "",
        "parroquia": "",
        "tipo_museo": "",
        "latitud": None,
        "longitud": None,
        "coordenadas": "",
        "website": "",
        "web": "",
        "estado_verificacion": "",
        "estado_funcionamiento": "",
        "observaciones": "",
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
        "url_wikidata",
        "provincia",
        "canton",
        "parroquia",
        "tipo_museo",
        "coordenadas",
        "website",
        "web",
        "estado_verificacion",
        "estado_funcionamiento",
        "observaciones",
        "origen_dato",
        "fuente_url"
    ]

    for columna in columnas_texto:

        df[columna] = df[columna].apply(texto)

    df["nombre_es"] = df["nombre_es"].where(
        df["nombre_es"] != "",
        df["nombre"]
    )

    df["website"] = df["website"].where(
        df["website"] != "",
        df["web"]
    )

    df["url_wikidata"] = df.apply(
        lambda fila: (
            fila["url_wikidata"]
            if fila["url_wikidata"]
            else (
                f"https://www.wikidata.org/wiki/{fila['qid']}"
                if fila["qid"]
                else ""
            )
        ),
        axis=1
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

    qids_conocidos = {
        texto(qid)
        for qid in referencias["qid"].tolist()
        if texto(qid).startswith("Q")
    }

    for _, referencia in referencias.iterrows():

        nombre_referencia = obtener_nombre(referencia)
        qid_referencia = texto(referencia.get("qid", ""))
        fuente = texto(referencia.get("fuente_url", ""))

        if qid_referencia:

            coincidencia = wikidata[
                wikidata["qid"] == qid_referencia
            ]

            if not coincidencia.empty:

                nombre_wikidata = obtener_nombre(
                    coincidencia.iloc[0]
                )

            else:

                nombre_wikidata = (
                    "Ficha identificada previamente"
                )

            resultados.append({
                "Museo de referencia": nombre_referencia,
                "Museo en Wikidata": nombre_wikidata,
                "QID": qid_referencia,
                "Enlace Wikidata": (
                    f"https://www.wikidata.org/wiki/{qid_referencia}"
                ),
                "Similitud": 100.0,
                "Resultado": (
                    "QID identificado; pendiente de contrastar"
                ),
                "Fuente": fuente
            })

            continue

        mejor = None
        mejor_puntuacion = 0

        for _, registro in wikidata.iterrows():

            qid_candidato = texto(
                registro.get("qid", "")
            )

            if (
                qid_candidato
                and qid_candidato in qids_conocidos
            ):
                continue

            nombre_candidato = obtener_nombre(registro)

            if not nombre_candidato:
                continue

            nombre_a = nombre_referencia.casefold()
            nombre_b = nombre_candidato.casefold()

            if nombre_a == nombre_b:

                puntuacion = 1.0

            else:

                from difflib import SequenceMatcher

                puntuacion = SequenceMatcher(
                    None,
                    nombre_a,
                    nombre_b
                ).ratio()

            if puntuacion > mejor_puntuacion:

                mejor_puntuacion = puntuacion
                mejor = registro

        if mejor is None:

            nombre_wikidata = "Sin candidato disponible"
            resultado = "Sin coincidencia encontrada"

        else:

            nombre_wikidata = obtener_nombre(mejor)
            resultado = "Candidato no verificado"

        resultados.append({
            "Museo de referencia": nombre_referencia,
            "Museo en Wikidata": nombre_wikidata,
            "QID": "",
            "Enlace Wikidata": "",
            "Similitud": round(
                mejor_puntuacion * 100,
                1
            ),
            "Resultado": resultado,
            "Fuente": fuente
        })

    return pd.DataFrame(resultados)


def mostrar_tabla_qid(datos):

    columnas = [
        "nombre_es",
        "qid",
        "estado_verificacion",
        "url_wikidata"
    ]

    tabla = datos.copy()

    tabla["estado_verificacion"] = tabla.apply(
        lambda fila: (
            "Identificado"
            if texto(fila["qid"])
            else "Pendiente de identificar"
        ),
        axis=1
    )

    st.dataframe(
        tabla[columnas],
        column_config={
            "nombre_es": st.column_config.TextColumn(
                "Museo"
            ),
            "qid": st.column_config.TextColumn(
                "QID de Wikidata"
            ),
            "estado_verificacion": st.column_config.TextColumn(
                "Estado de identificación"
            ),
            "url_wikidata": st.column_config.LinkColumn(
                "Abrir ficha",
                display_text="Consultar en Wikidata"
            )
        },
        use_container_width=True,
        hide_index=True
    )


def preparar_mapa(df):

    mapa = df.copy()

    mapa["latitud"] = pd.to_numeric(
        mapa["latitud"],
        errors="coerce"
    )

    mapa["longitud"] = pd.to_numeric(
        mapa["longitud"],
        errors="coerce"
    )

    mapa = mapa.dropna(
        subset=["latitud", "longitud"]
    ).copy()

    mapa = mapa[
        mapa["latitud"].between(-90, 90)
        & mapa["longitud"].between(-180, 180)
    ].copy()

    # Evitar duplicados por QID.
    # Si no hay QID, utilizar el nombre normalizado.
    mapa["identificador_mapa"] = mapa.apply(
        lambda fila: (
            texto(fila["qid"]).upper()
            if texto(fila["qid"])
            else texto(fila["nombre_es"]).casefold()
        ),
        axis=1
    )

    mapa = mapa.drop_duplicates(
        subset=["identificador_mapa"],
        keep="first"
    )

    return mapa


try:

    with st.spinner(
        "Consultando las fuentes de información..."
    ):

        df = cargar_datos()

    if df.empty:

        st.warning(
            "No se encontraron registros."
        )

        st.stop()

    df = preparar_datos(df)

except Exception as error:

    st.error(
        "No fue posible cargar la información."
    )

    st.exception(error)

    st.stop()


referencias, wikidata = separar_fuentes(df)

comparacion = comparar_registros(
    referencias,
    wikidata
)

referencias_con_qid = referencias[
    referencias["qid"].str.match(
        r"^Q\d+$",
        na=False
    )
].copy()

referencias_sin_qid = referencias[
    ~referencias["qid"].str.match(
        r"^Q\d+$",
        na=False
    )
].copy()

mapa_completo = preparar_mapa(df)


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


seccion = st.sidebar.radio(
    "NAVEGACIÓN",
    [
        "Panel principal",
        "Detective de museos",
        "Estado de identificación en Wikidata",
        "Comparación de fuentes",
        "Información faltante",
        "Mapa de museos",
        "Fuentes y metodología"
    ]
)

st.sidebar.divider()

st.sidebar.write(
    "MUSEO DETECTIVE ECUADOR"
)

st.sidebar.caption(
    "Prototipo de investigación de datos abiertos"
)

if st.sidebar.button("Actualizar información"):

    st.cache_data.clear()

    st.rerun()


if seccion == "Panel principal":

    st.title("Panel de investigación")

    total = len(df)
    total_referencias = len(referencias)
    total_wikidata = len(wikidata)
    total_qid = len(referencias_con_qid)
    total_pendientes_qid = len(referencias_sin_qid)

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Registros analizados",
        total
    )

    col2.metric(
        "Candidatos externos",
        total_referencias
    )

    col3.metric(
        "Registros de Wikidata",
        total_wikidata
    )

    col4, col5, col6 = st.columns(3)

    col4.metric(
        "Museos con QID",
        total_qid
    )

    col5.metric(
        "Pendientes de QID",
        total_pendientes_qid
    )

    col6.metric(
        "Museos con coordenadas",
        len(mapa_completo)
    )

    st.divider()

    st.subheader(
        "Avance de identificación en Wikidata"
    )

    if total_referencias:

        avance = total_qid / total_referencias

        st.progress(avance)

        st.write(
            f"{total_qid} de {total_referencias} candidatos "
            f"tienen un QID asociado ({avance * 100:.1f} %)."
        )

    st.subheader(
        "Estado general de la investigación"
    )

    if total_wikidata == 0:

        st.warning(
            "La consulta no ha devuelto registros de Wikidata. "
            "Esto no demuestra que los museos estén ausentes."
        )

    else:

        st.success(
            f"Se han obtenido {total_wikidata} registros de Wikidata "
            "para contrastarlos con las referencias externas."
        )

    col_a, col_b = st.columns(2)

    with col_a:

        st.subheader(
            "Procedencia de los registros"
        )

        grafico_fuentes = pd.DataFrame({
            "Fuente": [
                "Referencias externas",
                "Wikidata"
            ],
            "Registros": [
                total_referencias,
                total_wikidata
            ]
        }).set_index("Fuente")

        st.bar_chart(grafico_fuentes)

    with col_b:

        st.subheader(
            "Categorías de los candidatos"
        )

        categorias = (
            referencias["tipo_museo"]
            .replace("", "Sin categoría")
            .value_counts()
        )

        if not categorias.empty:

            st.bar_chart(categorias)

        else:

            st.info(
                "No hay categorías disponibles."
            )

    st.divider()

    st.subheader(
        "Identificadores de los museos"
    )

    mostrar_tabla_qid(referencias)

    st.download_button(
        "Descargar base de investigación",
        df.to_csv(
            index=False
        ).encode("utf-8-sig"),
        "investigacion_museos.csv",
        "text/csv"
    )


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

    origenes = sorted(
        df["origen_dato"].replace(
            "",
            "Sin procedencia"
        ).unique().tolist()
    )

    origen = st.selectbox(
        "Procedencia",
        ["Todas"] + origenes
    )

    categorias_disponibles = sorted(
        referencias["tipo_museo"].replace(
            "",
            "Sin categoría"
        ).unique().tolist()
    )

    categoria = st.selectbox(
        "Categoría",
        ["Todas"] + categorias_disponibles
    )

    resultado = df.copy()

    if busqueda:

        mascara = resultado.apply(
            lambda fila: busqueda.casefold() in " ".join(
                str(valor).casefold()
                for valor in fila.values
            ),
            axis=1
        )

        resultado = resultado[mascara]

    if origen != "Todas":

        origen_real = (
            ""
            if origen == "Sin procedencia"
            else origen
        )

        resultado = resultado[
            resultado["origen_dato"] == origen_real
        ]

    if categoria != "Todas":

        categoria_real = (
            ""
            if categoria == "Sin categoría"
            else categoria
        )

        resultado = resultado[
            resultado["tipo_museo"] == categoria_real
        ]

    st.metric(
        "Resultados encontrados",
        len(resultado)
    )

    mostrar_tabla_qid(resultado)

    st.download_button(
        "Descargar resultados",
        resultado.to_csv(
            index=False
        ).encode("utf-8-sig"),
        "investigacion_museos.csv",
        "text/csv"
    )


elif seccion == "Estado de identificación en Wikidata":

    st.title(
        "Estado de identificación en Wikidata"
    )

    st.write(
        "Seguimiento de los candidatos turísticos y sus "
        "identificadores en Wikidata."
    )

    col1, col2 = st.columns(2)

    col1.metric(
        "Con QID identificado",
        len(referencias_con_qid)
    )

    col2.metric(
        "Pendientes de identificar",
        len(referencias_sin_qid)
    )

    st.divider()

    st.subheader(
        "Museos con QID identificado"
    )

    if referencias_con_qid.empty:

        st.info(
            "Todavía no hay QID identificados."
        )

    else:

        mostrar_tabla_qid(
            referencias_con_qid
        )

    st.divider()

    st.subheader(
        "Museos pendientes de identificación"
    )

    if referencias_sin_qid.empty:

        st.success(
            "Todos los candidatos tienen un QID asociado."
        )

    else:

        mostrar_tabla_qid(
            referencias_sin_qid
        )

    st.caption(
        "Pendiente de identificación significa que todavía no "
        "se ha asociado un QID con suficiente seguridad. "
        "No demuestra que el museo esté ausente de Wikidata."
    )


elif seccion == "Comparación de fuentes":

    st.title(
        "Comparación de fuentes"
    )

    st.write(
        "Comparación de referencias externas con registros "
        "obtenidos de Wikidata."
    )

    st.info(
        "La similitud de nombres es únicamente una pista de "
        "investigación. No confirma que dos registros representen "
        "el mismo museo. Los candidatos no verificados no reciben "
        "un QID asociado."
    )

    col1, col2 = st.columns(2)

    col1.metric(
        "Referencias externas",
        len(referencias)
    )

    col2.metric(
        "Registros Wikidata",
        len(wikidata)
    )

    if comparacion.empty:

        st.warning(
            "No existen datos suficientes para comparar."
        )

    else:

        st.dataframe(
            comparacion,
            column_config={
                "Enlace Wikidata": st.column_config.LinkColumn(
                    "Abrir ficha",
                    display_text="Consultar en Wikidata"
                )
            },
            use_container_width=True,
            hide_index=True
        )

        st.subheader(
            "Distribución de resultados"
        )

        st.bar_chart(
            comparacion["Resultado"].value_counts()
        )

        st.download_button(
            "Descargar comparación",
            comparacion.to_csv(
                index=False
            ).encode("utf-8-sig"),
            "comparacion_museos.csv",
            "text/csv"
        )


elif seccion == "Información faltante":

    st.title(
        "Detector de información faltante"
    )

    st.write(
        "Esta sección identifica propiedades que necesitan "
        "investigación adicional."
    )

    if wikidata.empty:

        st.warning(
            "No hay registros de Wikidata disponibles para evaluar."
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

        st.subheader(
            "Registros sin coordenadas"
        )

        st.dataframe(
            sin_coordenadas[
                [
                    "nombre_es",
                    "qid",
                    "url_wikidata",
                    "website"
                ]
            ],
            column_config={
                "url_wikidata": st.column_config.LinkColumn(
                    "Ficha",
                    display_text="Consultar"
                )
            },
            use_container_width=True,
            hide_index=True
        )

        st.subheader(
            "Registros sin página web registrada"
        )

        st.dataframe(
            sin_web[
                [
                    "nombre_es",
                    "qid",
                    "url_wikidata",
                    "latitud",
                    "longitud"
                ]
            ],
            column_config={
                "url_wikidata": st.column_config.LinkColumn(
                    "Ficha",
                    display_text="Consultar"
                )
            },
            use_container_width=True,
            hide_index=True
        )

    st.divider()

    st.subheader(
        "Candidatos que necesitan verificación"
    )

    if comparacion.empty:

        st.info(
            "No hay resultados de comparación disponibles."
        )

    else:

        pendientes = comparacion[
            comparacion["Resultado"].isin([
                "Candidato no verificado",
                "Sin coincidencia encontrada"
            ])
        ]

        st.write(
            f"{len(pendientes)} candidatos requieren investigación."
        )

        st.dataframe(
            pendientes,
            use_container_width=True,
            hide_index=True
        )

    st.caption(
        "Un candidato sin coincidencia no es necesariamente "
        "un museo ausente de Wikidata."
    )


elif seccion == "Mapa de museos":

    st.title(
        "Mapa de museos"
    )

    st.write(
        "Visualización geográfica de los registros que tienen "
        "coordenadas disponibles."
    )

    mapa = mapa_completo.copy()

    col1, col2 = st.columns(2)

    col1.metric(
        "Museos con coordenadas",
        len(mapa)
    )

    col2.metric(
        "Museos sin coordenadas",
        len(df) - len(mapa)
    )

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
            longitude="longitud",
            size=15
        )

        st.subheader(
            "Museos ubicados en el mapa"
        )

        st.dataframe(
            mapa[
                [
                    "nombre_es",
                    "qid",
                    "latitud",
                    "longitud",
                    "origen_dato"
                ]
            ],
            column_config={
                "nombre_es": st.column_config.TextColumn(
                    "Nombre del museo"
                ),
                "qid": st.column_config.TextColumn(
                    "Identificador Wikidata"
                ),
                "latitud": st.column_config.NumberColumn(
                    "Latitud",
                    format="%.6f"
                ),
                "longitud": st.column_config.NumberColumn(
                    "Longitud",
                    format="%.6f"
                )
            },
            use_container_width=True,
            hide_index=True
        )

    st.caption(
        "El mapa muestra únicamente ubicaciones con coordenadas "
        "registradas. Los museos sin coordenadas no se consideran "
        "inexistentes."
    )


elif seccion == "Fuentes y metodología":

    st.title(
        "Fuentes y metodología"
    )

    st.subheader(
        "Fuentes de información"
    )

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

    st.subheader(
        "Metodología de investigación"
    )

    st.markdown("""
    1. Recopilación de candidatos desde fuentes externas.
    2. Consulta de registros existentes en Wikidata.
    3. Incorporación de identificadores previamente investigados.
    4. Normalización y comparación de nombres.
    5. Identificación de candidatos que requieren revisión.
    6. Detección de propiedades sin información registrada.
    7. Revisión de fuentes antes de proponer cambios.
    """)

    st.divider()

    st.subheader(
        "Criterios de verificación"
    )

    st.write("""
    - Una coincidencia de nombre no constituye una verificación definitiva.
    - Un QID identificado previamente debe conservarse.
    - Un registro sin coordenadas puede tener otros datos correctos.
    - Un candidato sin coincidencia debe investigarse manualmente.
    - Ninguna propuesta debe publicarse sin evidencia documental.
    - El cierre de un museo no significa necesariamente el cierre de su inmueble.
    """)

    st.info(
        "Museo Detective Ecuador es un prototipo de apoyo a la "
        "investigación. No realiza modificaciones automáticas en Wikidata."
    )


st.divider()

st.caption(
    "MUSEO DETECTIVE ECUADOR | Prototipo de investigación "
    "de datos abiertos."
)
