import pandas as pd
import streamlit as st

from modules.wikidata import obtener_museos
from modules.comparador import comparar_museos
from modules.detector import (
    detectar_problemas,
    detectar_estado_funcionamiento,
    detectar_informacion_faltante,
)
from modules.inteligencia import generar_analisis


st.set_page_config(
    page_title="Museo Detective Ecuador",
    page_icon="",
    layout="wide",
)


# DISEÑO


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



# FUNCIONES AUXILIARES


def texto(valor):
    """Convierte valores a texto sin producir NaN."""

    if valor is None:
        return ""

    try:
        if pd.isna(valor):
            return ""
    except (TypeError, ValueError):
        pass

    return str(valor).strip()


def convertir_dataframe(datos):
    """Normaliza los resultados recibidos de los módulos."""

    if datos is None:
        return pd.DataFrame()

    if isinstance(datos, pd.DataFrame):
        return datos.copy()

    if isinstance(datos, list):
        return pd.DataFrame(datos)

    return pd.DataFrame()


def obtener_nombre(fila):
    """Obtiene el nombre disponible de un museo."""

    for columna in (
        "nombre_es",
        "nombre",
        "museo_referencia",
        "nombre_en",
    ):
        valor = texto(fila.get(columna, ""))

        if valor:
            return valor

    return "Museo sin nombre"


def preparar_datos(datos):
    """Completa columnas necesarias para la interfaz."""

    datos = convertir_dataframe(datos)

    columnas = {
        "id": "",
        "nombre": "",
        "nombre_es": "",
        "nombre_en": "",
        "nombres_alternativos": "",
        "qid": "",
        "url_wikidata": "",
        "provincia": "",
        "canton": "",
        "ciudad": "",
        "parroquia": "",
        "tipo_museo": "",
        "categoria": "",
        "institucion": "",
        "direccion": "",
        "latitud": None,
        "longitud": None,
        "coordenadas": "",
        "website": "",
        "web": "",
        "estado_verificacion": "",
        "estado_funcionamiento": "",
        "estado_reportado": "",
        "observaciones": "",
        "origen_dato": "",
        "fuente_url": "",
        "fuente": "",
    }

    for columna, valor in columnas.items():
        if columna not in datos.columns:
            datos[columna] = valor

    columnas_texto = [
        columna
        for columna in columnas
        if columna not in ("latitud", "longitud")
    ]

    for columna in columnas_texto:
        datos[columna] = datos[columna].apply(texto)

    datos["nombre_es"] = datos["nombre_es"].where(
        datos["nombre_es"] != "",
        datos["nombre"],
    )

    datos["nombre"] = datos["nombre"].where(
        datos["nombre"] != "",
        datos["nombre_es"],
    )

    datos["tipo_museo"] = datos["tipo_museo"].where(
        datos["tipo_museo"] != "",
        datos["categoria"],
    )

    datos["website"] = datos["website"].where(
        datos["website"] != "",
        datos["web"],
    )

    datos["fuente_url"] = datos["fuente_url"].where(
        datos["fuente_url"] != "",
        datos["fuente"],
    )

    datos["url_wikidata"] = datos.apply(
        lambda fila: (
            fila["url_wikidata"]
            if fila["url_wikidata"]
            else (
                f"https://www.wikidata.org/wiki/{fila['qid']}"
                if fila["qid"].startswith("Q")
                else ""
            )
        ),
        axis=1,
    )

    datos["latitud"] = pd.to_numeric(
        datos["latitud"],
        errors="coerce",
    )

    datos["longitud"] = pd.to_numeric(
        datos["longitud"],
        errors="coerce",
    )

    return datos


def separar_fuentes(datos):
    """Separa referencias locales y registros de Wikidata."""

    origen = datos["origen_dato"].str.lower()

    es_wikidata = origen.str.contains(
        "wikidata",
        na=False,
    )

    referencias = datos[~es_wikidata].copy()
    wikidata = datos[es_wikidata].copy()

    return referencias, wikidata


def preparar_mapa(datos):
    """Filtra coordenadas válidas y evita duplicados."""

    mapa = datos.copy()

    mapa["latitud"] = pd.to_numeric(
        mapa["latitud"],
        errors="coerce",
    )

    mapa["longitud"] = pd.to_numeric(
        mapa["longitud"],
        errors="coerce",
    )

    mapa = mapa.dropna(
        subset=["latitud", "longitud"],
    ).copy()

    mapa = mapa[
        mapa["latitud"].between(-90, 90)
        & mapa["longitud"].between(-180, 180)
    ].copy()

    mapa["identificador_mapa"] = mapa.apply(
        lambda fila: (
            texto(fila["qid"]).upper()
            if texto(fila["qid"])
            else texto(fila["nombre_es"]).casefold()
        ),
        axis=1,
    )

    mapa = mapa.drop_duplicates(
        subset=["identificador_mapa"],
        keep="first",
    )

    return mapa


def mostrar_tabla_qid(datos):
    """Presenta los identificadores de Wikidata."""

    if datos.empty:
        st.info("No hay registros disponibles.")
        return

    tabla = datos.copy()

    tabla["estado_identificacion"] = tabla["qid"].apply(
        lambda qid: (
            "Identificado"
            if texto(qid).startswith("Q")
            else "Pendiente de identificar"
        )
    )

    columnas = [
        "nombre_es",
        "qid",
        "estado_identificacion",
        "url_wikidata",
    ]

    st.dataframe(
        tabla[columnas],
        column_config={
            "nombre_es": st.column_config.TextColumn(
                "Museo",
            ),
            "qid": st.column_config.TextColumn(
                "QID de Wikidata",
            ),
            "estado_identificacion": st.column_config.TextColumn(
                "Estado de identificación",
            ),
            "url_wikidata": st.column_config.LinkColumn(
                "Abrir ficha",
                display_text="Consultar en Wikidata",
            ),
        },
        use_container_width=True,
        hide_index=True,
    )


def descargar_csv(datos, nombre):
    """Genera un botón de descarga para un DataFrame."""

    st.download_button(
        "Descargar resultados",
        datos.to_csv(index=False).encode("utf-8-sig"),
        nombre,
        "text/csv",
    )



# CARGA DE INFORMACIÓN


@st.cache_data(ttl=3600, show_spinner=False)
def cargar_datos():
    return preparar_datos(obtener_museos())


try:
    with st.spinner("Consultando las fuentes de información..."):
        df = cargar_datos()

    if df.empty:
        st.warning("No se encontraron registros.")
        st.stop()

except Exception as error:
    st.error("No fue posible cargar la información.")
    st.exception(error)
    st.stop()



# CONEXIÓN DE LOS MÓDULOS


referencias, wikidata = separar_fuentes(df)

# Comparación de referencias con Wikidata.
comparacion = convertir_dataframe(
    comparar_museos(referencias, wikidata)
)

# Detección de problemas en la comparación.
problemas = convertir_dataframe(
    detectar_problemas(comparacion)
)

# Detección de información faltante.
informacion_faltante = convertir_dataframe(
    detectar_informacion_faltante(referencias)
)

# Revisión del estado de funcionamiento.
estados = convertir_dataframe(
    detectar_estado_funcionamiento(referencias)
)

# Análisis y recomendaciones.
analisis = generar_analisis(problemas)

# Datos para el mapa.
mapa_completo = preparar_mapa(df)

# Separación por identificación.
referencias_con_qid = referencias[
    referencias["qid"].str.match(r"^Q\d+$", na=False)
].copy()

referencias_sin_qid = referencias[
    ~referencias["qid"].str.match(r"^Q\d+$", na=False)
].copy()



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
        "Estado de identificación en Wikidata",
        "Comparación de fuentes",
        "Información faltante",
        "Mapa de museos",
        "Fuentes y metodología",
    ],
)

st.sidebar.divider()

st.sidebar.write("MUSEO DETECTIVE ECUADOR")

st.sidebar.caption(
    "Prototipo de investigación de datos abiertos"
)

if st.sidebar.button("Actualizar información"):
    st.cache_data.clear()
    st.rerun()



# PANEL PRINCIPAL


if seccion == "Panel principal":

    st.title("Panel de investigación")

    total = len(df)
    total_referencias = len(referencias)
    total_wikidata = len(wikidata)
    total_qid = len(referencias_con_qid)
    total_pendientes = len(referencias_sin_qid)

    col1, col2, col3 = st.columns(3)

    col1.metric("Registros analizados", total)
    col2.metric("Referencias locales", total_referencias)
    col3.metric("Registros de Wikidata", total_wikidata)

    col4, col5, col6 = st.columns(3)

    col4.metric("Museos con QID", total_qid)
    col5.metric("Pendientes de QID", total_pendientes)
    col6.metric("Con coordenadas", len(mapa_completo))

    st.divider()

    st.subheader("Avance de identificación en Wikidata")

    if total_referencias:

        avance = total_qid / total_referencias

        st.progress(avance)

        st.write(
            f"{total_qid} de {total_referencias} referencias "
            f"tienen un QID registrado ({avance * 100:.1f} %)."
        )

    else:
        st.info("No hay referencias locales disponibles.")

    st.subheader("Estado general de la investigación")

    if total_wikidata == 0:
        st.warning(
            "La consulta no ha devuelto registros de Wikidata. "
            "Esto no demuestra que los museos estén ausentes."
        )
    else:
        st.success(
            f"Se obtuvieron {total_wikidata} registros de Wikidata "
            "para realizar la comparación."
        )

    col_a, col_b = st.columns(2)

    with col_a:
        st.subheader("Procedencia de los registros")

        grafico_fuentes = pd.DataFrame({
            "Fuente": [
                "Referencias locales",
                "Wikidata",
            ],
            "Registros": [
                total_referencias,
                total_wikidata,
            ],
        }).set_index("Fuente")

        st.bar_chart(grafico_fuentes)

    with col_b:
        st.subheader("Categorías de los museos")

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

    st.subheader("Identificadores de los museos")

    mostrar_tabla_qid(referencias)

    descargar_csv(df, "investigacion_museos.csv")



# DETECTIVE DE MUSEOS


elif seccion == "Detective de museos":

    st.title("Detective de museos")

    st.write(
        "Busca y explora los candidatos y registros encontrados "
        "en las fuentes disponibles."
    )

    busqueda = st.text_input(
        "Buscar museo",
        placeholder="Escribe el nombre de un museo...",
    )

    origenes = sorted(
        df["origen_dato"]
        .replace("", "Sin procedencia")
        .unique()
        .tolist()
    )

    origen = st.selectbox(
        "Procedencia",
        ["Todas"] + origenes,
    )

    categorias = sorted(
        referencias["tipo_museo"]
        .replace("", "Sin categoría")
        .unique()
        .tolist()
    )

    categoria = st.selectbox(
        "Categoría",
        ["Todas"] + categorias,
    )

    resultado = df.copy()

    if busqueda:
        mascara = resultado.apply(
            lambda fila: busqueda.casefold() in " ".join(
                str(valor).casefold()
                for valor in fila.values
            ),
            axis=1,
        )

        resultado = resultado[mascara]

    if origen != "Todas":
        origen_real = (
            "" if origen == "Sin procedencia" else origen
        )

        resultado = resultado[
            resultado["origen_dato"] == origen_real
        ]

    if categoria != "Todas":
        categoria_real = (
            "" if categoria == "Sin categoría" else categoria
        )

        resultado = resultado[
            resultado["tipo_museo"] == categoria_real
        ]

    st.metric("Resultados encontrados", len(resultado))

    mostrar_tabla_qid(resultado)

    descargar_csv(resultado, "resultados_museos.csv")



# ESTADO DE IDENTIFICACIÓN EN WIKIDATA


elif seccion == "Estado de identificación en Wikidata":

    st.title("Estado de identificación en Wikidata")

    st.write(
        "Seguimiento de los candidatos y sus identificadores "
        "en Wikidata."
    )

    col1, col2 = st.columns(2)

    col1.metric(
        "Con QID identificado",
        len(referencias_con_qid),
    )

    col2.metric(
        "Pendientes de identificar",
        len(referencias_sin_qid),
    )

    st.divider()

    st.subheader("Museos con QID identificado")

    mostrar_tabla_qid(referencias_con_qid)

    st.divider()

    st.subheader("Museos pendientes de identificación")

    mostrar_tabla_qid(referencias_sin_qid)

    st.caption(
        "Pendiente de identificación significa que todavía no "
        "se ha asociado un QID con suficiente seguridad. "
        "No demuestra que el museo esté ausente de Wikidata."
    )



# COMPARACIÓN DE FUENTES


elif seccion == "Comparación de fuentes":

    st.title("Comparación de fuentes")

    st.write(
        "Comparación de referencias locales con registros "
        "obtenidos de Wikidata."
    )

    st.info(
        "La similitud de nombres es únicamente una pista de "
        "investigación. No confirma que dos registros representen "
        "el mismo museo. Los candidatos deben verificarse."
    )

    col1, col2 = st.columns(2)

    col1.metric("Referencias locales", len(referencias))
    col2.metric("Registros de Wikidata", len(wikidata))

    if comparacion.empty:
        st.warning("No existen datos suficientes para comparar.")

    else:
        st.dataframe(
            comparacion,
            use_container_width=True,
            hide_index=True,
        )

        if "estado" in comparacion.columns:
            st.subheader("Distribución de resultados")
            st.bar_chart(comparacion["estado"].value_counts())

        descargar_csv(comparacion, "comparacion_museos.csv")



# INFORMACIÓN FALTANTE


elif seccion == "Información faltante":

    st.title("Detector de información faltante")

    st.write(
        "Identificación de propiedades que necesitan "
        "investigación adicional."
    )

    if informacion_faltante.empty:

        st.success(
            "El detector no ha devuelto hallazgos de información "
            "faltante en los registros analizados."
        )

    else:

        col1, col2 = st.columns(2)

        col1.metric(
            "Registros con hallazgos",
            len(informacion_faltante),
        )

        if "cantidad_faltantes" in informacion_faltante.columns:
            total_faltantes = pd.to_numeric(
                informacion_faltante["cantidad_faltantes"],
                errors="coerce",
            ).fillna(0).sum()
        else:
            total_faltantes = 0

        col2.metric(
            "Propiedades faltantes",
            int(total_faltantes),
        )

        st.subheader("Hallazgos detectados")

        st.dataframe(
            informacion_faltante,
            use_container_width=True,
            hide_index=True,
        )

        descargar_csv(
            informacion_faltante,
            "informacion_faltante.csv",
        )

    st.divider()

    st.subheader("Estado de funcionamiento")

    if estados.empty:
        st.info(
            "No hay resultados disponibles sobre el estado "
            "de funcionamiento."
        )
    else:
        st.dataframe(
            estados,
            use_container_width=True,
            hide_index=True,
        )

    st.divider()

    st.subheader("Problemas detectados en la comparación")

    if problemas.empty:
        st.info("No se han devuelto problemas para analizar.")
    else:
        st.dataframe(
            problemas,
            use_container_width=True,
            hide_index=True,
        )

    st.divider()

    st.subheader("Análisis y recomendaciones")

    st.write(analisis.get("resumen", ""))

    prioridades = analisis.get("prioridades", {})

    col1, col2, col3 = st.columns(3)

    col1.metric("Prioridad alta", prioridades.get("Alta", 0))
    col2.metric("Prioridad media", prioridades.get("Media", 0))
    col3.metric("Prioridad baja", prioridades.get("Baja", 0))

    recomendaciones = convertir_dataframe(
        analisis.get("recomendaciones", [])
    )

    if recomendaciones.empty:
        st.info("No hay recomendaciones disponibles.")
    else:
        st.dataframe(
            recomendaciones,
            use_container_width=True,
            hide_index=True,
        )

        descargar_csv(
            recomendaciones,
            "recomendaciones_museos.csv",
        )

    st.caption(
        "Las prioridades son orientativas. Los hallazgos no "
        "constituyen confirmaciones definitivas y requieren "
        "revisión humana."
    )



# MAPA DE MUSEOS


elif seccion == "Mapa de museos":

    st.title("Mapa de museos")

    st.write(
        "Visualización geográfica de los registros que tienen "
        "coordenadas disponibles."
    )

    col1, col2 = st.columns(2)

    col1.metric(
        "Museos con coordenadas",
        len(mapa_completo),
    )

    col2.metric(
        "Registros sin coordenadas",
        len(df) - len(mapa_completo),
    )

    if mapa_completo.empty:

        st.warning(
            "No existen coordenadas disponibles en los registros "
            "actuales. La información geográfica está pendiente "
            "de investigación."
        )

    else:

        st.map(
            mapa_completo,
            latitude="latitud",
            longitude="longitud",
        )

        st.subheader("Museos ubicados en el mapa")

        columnas_mapa = [
            "nombre_es",
            "qid",
            "latitud",
            "longitud",
            "origen_dato",
        ]

        st.dataframe(
            mapa_completo[columnas_mapa],
            column_config={
                "nombre_es": st.column_config.TextColumn(
                    "Nombre del museo",
                ),
                "qid": st.column_config.TextColumn(
                    "Identificador Wikidata",
                ),
                "latitud": st.column_config.NumberColumn(
                    "Latitud",
                    format="%.6f",
                ),
                "longitud": st.column_config.NumberColumn(
                    "Longitud",
                    format="%.6f",
                ),
            },
            use_container_width=True,
            hide_index=True,
        )


# FUENTES Y METODOLOGÍA


elif seccion == "Fuentes y metodología":

    st.title("Fuentes y metodología")

    st.subheader("Fuentes de información")

    st.markdown("""
    **Wikidata**

    Base de conocimiento abierta que permite consultar información
    estructurada sobre museos y otras instituciones.

    https://www.wikidata.org/

    **Directorio turístico de Riobamba**

    Fuente externa utilizada para construir una lista inicial
    de candidatos que deben investigarse.

    https://riobamba.com.ec/es-ec/chimborazo/riobamba/rutas-paseos/lugares-turisticos-riobamba-a1ldysrfx
    """)

    st.divider()

    st.subheader("Metodología de investigación")

    st.markdown("""
    1. Recopilación de candidatos desde fuentes externas.
    2. Consulta de registros existentes en Wikidata.
    3. Incorporación de identificadores previamente investigados.
    4. Normalización y comparación de nombres.
    5. Identificación de candidatos que requieren revisión.
    6. Detección de propiedades sin información registrada.
    7. Generación de recomendaciones para investigar los hallazgos.
    8. Revisión de fuentes antes de proponer cambios.
    """)

    st.divider()

    st.subheader("Criterios de verificación")

    st.markdown("""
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



# PIE DE PÁGINA


st.divider()

st.caption(
    "MUSEO DETECTIVE ECUADOR | Prototipo de investigación "
    "de datos abiertos."
)
