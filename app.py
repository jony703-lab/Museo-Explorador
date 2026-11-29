import streamlit as st
import pandas as pd

from modules.wikidata import obtener_museos


# =====================================================
# 1. CONFIGURACION DE LA APLICACION
# =====================================================

st.set_page_config(
    page_title="Museo Detective Ecuador",
    layout="wide"
)


# =====================================================
# 2. ESTILO Y ENCABEZADO
# =====================================================

st.title(" MUSEO DETECTIVE ECUADOR")

st.subheader(
    "Descubrimos lo que los datos todavía no cuentan"
)

st.write(
    """
    Una plataforma experimental que investiga museos,
    compara información de diferentes fuentes y ayuda
    a descubrir datos faltantes en Wikidata.
    """
)

st.divider()


# =====================================================
# 3. CARGAR INFORMACION
# =====================================================

@st.cache_data(ttl=3600, show_spinner=False)
def cargar_datos():

    datos = obtener_museos()

    return pd.DataFrame(datos)


try:

    with st.spinner(" Investigando registros de museos..."):

        df = cargar_datos()

    if df.empty:

        st.warning(
            "No se encontraron registros para mostrar."
        )

        st.stop()


    # =================================================
    # 4. PREPARAR LOS DATOS
    # =================================================

    columnas_texto = [
        "nombre_es",
        "provincia",
        "canton",
        "tipo_museo",
        "origen_dato",
        "estado_verificacion"
    ]

    for columna in columnas_texto:

        if columna in df.columns:

            df[columna] = df[columna].fillna("No disponible")

    for columna in ["latitud", "longitud"]:

        if columna in df.columns:

            df[columna] = pd.to_numeric(
                df[columna],
                errors="coerce"
            )


    # =================================================
    # 5. PANEL DE ESTADISTICAS
    # =================================================

    st.header(" Panel de investigación")

    total = len(df)

    wikidata = (
        df["origen_dato"] == "Wikidata"
    ).sum()

    referencias = (
        df["origen_dato"] == "Ruta turistica de Riobamba"
    ).sum()

    coordenadas = df["latitud"].notna().sum()

    paginas_web = df["website"].notna().sum()

    col1, col2, col3, col4, col5 = st.columns(5)

    col1.metric(
        "Total de registros",
        total
    )

    col2.metric(
        "Wikidata",
        int(wikidata)
    )

    col3.metric(
        "Referencias externas",
        int(referencias)
    )

    col4.metric(
        "Con coordenadas",
        int(coordenadas)
    )

    col5.metric(
        "Con página web",
        int(paginas_web)
    )

    st.caption(
        "Los registros de referencia no representan "
        "necesariamente elementos verificados de Wikidata."
    )

    st.divider()


    # =================================================
    # 6. BUSCADOR Y FILTROS
    # =================================================

    st.header("🔍 Explorador de museos")

    col_busqueda, col_origen = st.columns(2)

    with col_busqueda:

        busqueda = st.text_input(
            "Buscar por nombre, ubicación o categoría",
            placeholder="Ejemplo: Museo Paleontológico"
        )

    with col_origen:

        opciones_origen = [
            "Todos",
            "Wikidata",
            "Ruta turistica de Riobamba"
        ]

        origen = st.selectbox(
            "Filtrar por procedencia",
            opciones_origen
        )

    col_categoria, col_coordenadas = st.columns(2)

    with col_categoria:

        categorias = sorted(
            df["tipo_museo"].dropna().astype(str).unique()
        )

        categoria = st.selectbox(
            "Categoría del museo",
            ["Todas"] + categorias
        )

    with col_coordenadas:

        filtro_coordenadas = st.selectbox(
            "Ubicación geográfica",
            [
                "Todos",
                "Con coordenadas",
                "Sin coordenadas"
            ]
        )


    # =================================================
    # 7. APLICAR FILTROS
    # =================================================

    df_filtrado = df.copy()

    if busqueda:

        columnas_busqueda = [
            columna for columna in [
                "nombre_es",
                "nombre_en",
                "provincia",
                "canton",
                "tipo_museo"
            ]
            if columna in df_filtrado.columns
        ]

        mascara = df_filtrado[
            columnas_busqueda
        ].astype(str).apply(
            lambda columna: columna.str.contains(
                busqueda,
                case=False,
                regex=False,
                na=False
            )
        ).any(axis=1)

        df_filtrado = df_filtrado[mascara]


    if origen != "Todos":

        df_filtrado = df_filtrado[
            df_filtrado["origen_dato"] == origen
        ]


    if categoria != "Todas":

        df_filtrado = df_filtrado[
            df_filtrado["tipo_museo"] == categoria
        ]


    if filtro_coordenadas == "Con coordenadas":

        df_filtrado = df_filtrado[
            df_filtrado["latitud"].notna()
            & df_filtrado["longitud"].notna()
        ]

    elif filtro_coordenadas == "Sin coordenadas":

        df_filtrado = df_filtrado[
            df_filtrado["latitud"].isna()
            | df_filtrado["longitud"].isna()
        ]


    st.write(
        f"**Resultados encontrados: {len(df_filtrado)}**"
    )


    # =================================================
    # 8. TABLA DE MUSEOS
    # =================================================

    st.subheader(" Base de datos")

    columnas_mostrar = [
        "nombre_es",
        "qid",
        "provincia",
        "canton",
        "tipo_museo",
        "latitud",
        "longitud",
        "website",
        "estado_verificacion",
        "origen_dato"
    ]

    columnas_disponibles = [
        columna for columna in columnas_mostrar
        if columna in df_filtrado.columns
    ]

    st.dataframe(
        df_filtrado[columnas_disponibles],
        use_container_width=True,
        hide_index=True
    )

    # 9. MAPA DE MUSEOS


    st.divider()

    st.header(" Mapa de museos")

    df_mapa = df_filtrado.dropna(
        subset=["latitud", "longitud"]
    ).copy()

    if not df_mapa.empty:

        st.map(
            df_mapa,
            latitude="latitud",
            longitude="longitud",
            size=20
        )

        st.caption(
            "El mapa muestra solamente registros con "
            "coordenadas geográficas disponibles."
        )

    else:

        st.info(
            "Todavía no existen coordenadas disponibles "
            "para los museos seleccionados. "
            "Estos registros permanecen visibles en la tabla."
        )

    # 10. DETECTAR DATOS FALTANTES

    st.divider()

    st.header("Información pendiente de investigar")

    sin_coordenadas = df_filtrado[
        df_filtrado["latitud"].isna()
        | df_filtrado["longitud"].isna()
    ]

    sin_web = df_filtrado[
        df_filtrado["website"].isna()
        | (df_filtrado["website"].astype(str).str.strip() == "")
    ]

    col_a, col_b = st.columns(2)

    with col_a:

        st.metric(
            "Sin coordenadas",
            len(sin_coordenadas)
        )

        with st.expander("Ver registros"):

            st.dataframe(
                sin_coordenadas[
                    ["nombre_es", "qid", "origen_dato"]
                ],
                use_container_width=True,
                hide_index=True
            )

    with col_b:

        st.metric(
            "Sin página web en Wikidata",
            len(sin_web)
        )

        with st.expander("Ver registros"):

            st.dataframe(
                sin_web[
                    ["nombre_es", "qid", "origen_dato"]
                ],
                use_container_width=True,
                hide_index=True
            )

    # 11. DESCARGAR INFORMACION

    st.divider()

    st.header(" Exportar información")

    csv = df_filtrado.to_csv(
        index=False
    ).encode("utf-8-sig")

    st.download_button(
        label="Descargar base de datos CSV",
        data=csv,
        file_name="museos_ecuador.csv",
        mime="text/csv"
    )


except Exception as error:

    st.error(
        "No se pudo cargar la información de los museos."
    )

    st.exception(error)



# 12. PIE DE PAGINA


st.divider()

st.caption(
    "MUSEO DETECTIVE ECUADOR | "
    "Prototipo de investigación de datos abiertos. "
    "Fuentes: Wikidata y directorio turístico de Riobamba."
)


