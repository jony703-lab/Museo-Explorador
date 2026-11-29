import streamlit as st
import pandas as pd

from modules.wikidata import obtener_museos


st.set_page_config(
    page_title="Museo Detective Ecuador",
    layout="wide"
)


st.title("MUSEO DETECTIVE ECUADOR")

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


@st.cache_data(ttl=3600, show_spinner=False)
def cargar_datos():
    datos = obtener_museos()
    return pd.DataFrame(datos)


try:

    with st.spinner("Investigando registros de museos..."):
        df = cargar_datos()

    if df.empty:
        st.warning("No se encontraron registros para mostrar.")
        st.stop()

    # Preparar la estructura de los datos

    columnas_predeterminadas = {
        "nombre_es": "",
        "nombre": "",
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
        "origen_dato": ""
    }

    for columna, valor in columnas_predeterminadas.items():
        if columna not in df.columns:
            df[columna] = valor

    df["nombre_es"] = (
        df["nombre_es"]
        .fillna("")
        .astype(str)
        .str.strip()
    )

    df["nombre_es"] = df["nombre_es"].where(
        df["nombre_es"] != "",
        df["nombre"].fillna("").astype(str)
    )

    columnas_texto = [
        "nombre_es",
        "nombre_en",
        "qid",
        "provincia",
        "canton",
        "tipo_museo",
        "website",
        "web",
        "estado_verificacion",
        "origen_dato"
    ]

    for columna in columnas_texto:
        df[columna] = (
            df[columna]
            .fillna("")
            .astype(str)
            .str.strip()
        )

    df["website"] = df["website"].where(
        df["website"] != "",
        df["web"]
    )

    for columna in ["latitud", "longitud"]:
        df[columna] = pd.to_numeric(
            df[columna],
            errors="coerce"
        )

    # Panel de investigación

    st.header("Panel de investigación")

    total = len(df)

    wikidata = (
        df["origen_dato"] == "Wikidata"
    ).sum()

    referencias = (
        df["origen_dato"] == "Ruta turistica de Riobamba"
    ).sum()

    con_coordenadas = (
        df["latitud"].notna()
        & df["longitud"].notna()
    ).sum()

    con_pagina_web = (
        df["website"].str.strip() != ""
    ).sum()

    col1, col2, col3, col4, col5 = st.columns(5)

    col1.metric("Total de registros", total)
    col2.metric("Wikidata", int(wikidata))
    col3.metric("Referencias externas", int(referencias))
    col4.metric("Con coordenadas", int(con_coordenadas))
    col5.metric("Con página web", int(con_pagina_web))

    st.caption(
        "Los registros de referencia son candidatos de investigación. "
        "No representan necesariamente elementos verificados de Wikidata."
    )

    st.divider()

    # Buscador y filtros

    st.header("Explorador de museos")

    col_busqueda, col_origen = st.columns(2)

    with col_busqueda:
        busqueda = st.text_input(
            "Buscar por nombre, ubicación o categoría",
            placeholder="Ejemplo: Museo Paleontológico"
        )

    with col_origen:
        opciones_origen = ["Todos"] + sorted(
            df["origen_dato"]
            .replace("", "Sin procedencia")
            .unique()
            .tolist()
        )

        origen = st.selectbox(
            "Filtrar por procedencia",
            opciones_origen
        )

    col_categoria, col_coordenadas = st.columns(2)

    with col_categoria:
        categorias = sorted(
            categoria
            for categoria in df["tipo_museo"].unique()
            if categoria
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

    # Aplicar filtros

    df_filtrado = df.copy()

    if busqueda:

        columnas_busqueda = [
            "nombre_es",
            "nombre_en",
            "provincia",
            "canton",
            "tipo_museo"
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

        origen_real = (
            "" if origen == "Sin procedencia" else origen
        )

        df_filtrado = df_filtrado[
            df_filtrado["origen_dato"] == origen_real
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
        f"Resultados encontrados: {len(df_filtrado)}"
    )

    # Tabla de museos

    st.subheader("Base de datos")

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

    st.dataframe(
        df_filtrado[columnas_mostrar],
        use_container_width=True,
        hide_index=True
    )

    # Mapa de museos

    st.divider()

    st.header("Mapa de museos")

    df_mapa = df_filtrado.dropna(
        subset=["latitud", "longitud"]
    ).copy()

    if not df_mapa.empty:

        st.map(
            df_mapa,
            latitude="latitud",
            longitude="longitud"
        )

        st.caption(
            "El mapa muestra únicamente los registros "
            "que tienen coordenadas disponibles."
        )

    else:

        st.info(
            "Todavía no existen coordenadas disponibles "
            "para los museos seleccionados. "
            "Estos registros permanecen visibles en la tabla."
        )

    # Información pendiente de investigar

    st.divider()

    st.header("Información pendiente de investigar")

    sin_coordenadas = df_filtrado[
        df_filtrado["latitud"].isna()
        | df_filtrado["longitud"].isna()
    ]

    sin_web = df_filtrado[
        df_filtrado["website"].str.strip() == ""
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
            "Sin página web registrada",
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

    st.caption(
        "La ausencia de una página web en estos datos no demuestra "
        "que el museo carezca de sitio web. Es información pendiente "
        "de verificar."
    )

    # Exportar información

    st.divider()

    st.header("Exportar información")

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


st.divider()

st.caption(
    "MUSEO DETECTIVE ECUADOR | "
    "Prototipo de investigación de datos abiertos. "
    "Fuentes: Wikidata y directorio turístico de Riobamba."
)

