
import logging
import re
import unicodedata
from pathlib import Path
from copy import deepcopy

import pandas as pd
import requests


ENDPOINT = "https://query.wikidata.org/sparql"
TIMEOUT = 45

HEADERS = {
    "Accept": "application/sparql-results+json",
    "User-Agent": (
        "MuseoDetectiveEcuador/1.0 "
        "(prototipo de investigación cultural)"
    )
}

logger = logging.getLogger(__name__)

RUTA_CSV = (
    Path(__file__).resolve().parent.parent
    / "data"
    / "museos_referencia.csv"
)

ESTADOS_FUNCIONAMIENTO = [
    "Abierto o en funcionamiento",
    "Ya no funciona como museo",
    "Cerrado temporalmente",
    "Cerrado permanentemente",
    "Funcionamiento no confirmado",
    "Estado histórico desconocido"
]


def normalizar(texto):
    """Normaliza texto para comparaciones."""

    if texto is None:
        return ""

    texto = str(texto).lower().strip()
    texto = unicodedata.normalize("NFD", texto)

    texto = "".join(
        caracter
        for caracter in texto
        if unicodedata.category(caracter) != "Mn"
    )

    texto = re.sub(r"[^a-z0-9 ]", " ", texto)
    texto = re.sub(r"\s+", " ", texto)

    return texto.strip()


def valor_texto(valor):
    """Convierte valores vacíos o nulos en None."""

    if valor is None:
        return None

    valor = str(valor).strip()

    if not valor or valor.lower() in {
        "nan", "none", "null", "na"
    }:
        return None

    return valor


def valor_numero(valor):
    """Convierte un valor a número cuando es válido."""

    if valor is None or str(valor).strip() == "":
        return None

    try:
        numero = float(valor)

        if pd.isna(numero):
            return None

        return numero

    except (ValueError, TypeError):
        return None


def coordenadas_validas(latitud, longitud):
    """Comprueba que las coordenadas sean válidas."""

    if latitud is None or longitud is None:
        return False

    try:
        latitud = float(latitud)
        longitud = float(longitud)
    except (ValueError, TypeError):
        return False

    return (
        -90 <= latitud <= 90
        and -180 <= longitud <= 180
    )


def obtener_nombres_comparables(museo):
    """Devuelve nombres principales y alternativos."""

    nombres = [
        museo.get("nombre"),
        museo.get("nombre_es"),
        museo.get("nombre_en")
    ]

    alternativos = museo.get("nombres_alternativos", [])

    if isinstance(alternativos, str):
        alternativos = [
            nombre.strip()
            for nombre in alternativos.split("|")
            if nombre.strip()
        ]

    if isinstance(alternativos, (list, tuple, set)):
        nombres.extend(alternativos)

    return {
        normalizar(nombre)
        for nombre in nombres
        if normalizar(nombre)
    }


def cargar_museos_csv():
    """
    Carga el inventario principal desde el CSV.

    No depende de Wikidata para recuperar los registros locales.
    """

    if not RUTA_CSV.exists():
        raise FileNotFoundError(
            f"No se encontró el inventario: {RUTA_CSV}"
        )

    df = pd.read_csv(
        RUTA_CSV,
        encoding="utf-8-sig",
        dtype=str,
        keep_default_na=False
    )

    df.columns = [
        str(columna).strip().lower()
        for columna in df.columns
    ]

    # Compatibilidad con nombres de columnas anteriores.
    alias = {
        "url": "url_fuente",
        "fuente_url": "url_fuente",
        "estado": "estado_verificacion",
        "tipo": "categoria",
        "tipo_museo": "categoria",
        "institucion_relacionada": "institucion"
    }

    for original, nuevo in alias.items():
        if original in df.columns and nuevo not in df.columns:
            df.rename(columns={original: nuevo}, inplace=True)

    columnas_minimas = {
        "nombre",
        "ciudad",
        "provincia",
        "categoria"
    }

    faltantes = columnas_minimas - set(df.columns)

    if faltantes:
        raise ValueError(
            "Faltan columnas obligatorias en el CSV: "
            + ", ".join(sorted(faltantes))
        )

    # Crear columnas opcionales si no existen.
    opcionales = [
        "id",
        "nombre_en",
        "nombres_alternativos",
        "parroquia",
        "fuente",
        "url_fuente",
        "estado_verificacion",
        "estado_funcionamiento",
        "estado_reportado",
        "evidencia_estado",
        "qid",
        "direccion",
        "latitud",
        "longitud",
        "institucion",
        "descripcion",
        "website",
        "observaciones",
        "fuente_coordenadas"
    ]

    for columna in opcionales:
        if columna not in df.columns:
            df[columna] = ""

    museos = []

    for indice, fila in df.iterrows():

        nombre = valor_texto(fila.get("nombre"))

        if not nombre:
            logger.warning(
                "Se omitió una fila sin nombre: %s",
                indice + 2
            )
            continue

        qid = valor_texto(fila.get("qid"))

        if qid and not re.fullmatch(r"Q\d+", qid):
            logger.warning(
                "QID inválido en el museo %s: %s",
                nombre,
                qid
            )
            qid = None

        latitud = valor_numero(fila.get("latitud"))
        longitud = valor_numero(fila.get("longitud"))

        if not coordenadas_validas(latitud, longitud):
            latitud = None
            longitud = None

        coordenadas = None

        if latitud is not None and longitud is not None:
            coordenadas = (
                f"Point({longitud} {latitud})"
            )

        nombres_alternativos = valor_texto(
            fila.get("nombres_alternativos")
        )

        if nombres_alternativos:
            nombres_alternativos = [
                nombre.strip()
                for nombre in re.split(
                    r"[|;]",
                    nombres_alternativos
                )
                if nombre.strip()
            ]
        else:
            nombres_alternativos = []

        estado_funcionamiento = valor_texto(
            fila.get("estado_funcionamiento")
        ) or "Funcionamiento no confirmado"

        museo = {
            "id_museo": valor_texto(fila.get("id")) or f"LOCAL-{indice + 1}",
            "qid": qid,
            "pais": "Ecuador",
            "provincia": valor_texto(fila.get("provincia")),
            "canton": valor_texto(fila.get("canton")) or valor_texto(fila.get("ciudad")),
            "ciudad": valor_texto(fila.get("ciudad")),
            "parroquia": valor_texto(fila.get("parroquia")),
            "nombre": nombre,
            "nombre_es": nombre,
            "nombre_en": valor_texto(fila.get("nombre_en")),
            "nombres_alternativos": nombres_alternativos,
            "descripcion_es": valor_texto(fila.get("descripcion")),
            "descripcion_en": None,
            "direccion": valor_texto(fila.get("direccion")),
            "latitud": latitud,
            "longitud": longitud,
            "coordenadas": coordenadas,
            "fuente_coordenadas": valor_texto(
                fila.get("fuente_coordenadas")
            ),
            "tipo_museo": valor_texto(fila.get("categoria")),
            "institucion": valor_texto(fila.get("institucion")),
            "institucion_relacionada": valor_texto(
                fila.get("institucion")
            ),
            "website": valor_texto(fila.get("website")),
            "web": valor_texto(fila.get("website")),
            "fuente": valor_texto(fila.get("fuente")),
            "fuente_url": valor_texto(fila.get("url_fuente")),
            "fuente_estado_url": None,
            "url_wikidata": (
                f"https://www.wikidata.org/wiki/{qid}"
                if qid else None
            ),
            "estado_verificacion": (
                valor_texto(fila.get("estado_verificacion"))
                or (
                    "Identificado en Wikidata"
                    if qid
                    else "Pendiente de verificación"
                )
            ),
            "estado_identificacion": (
                "Con QID" if qid else "Sin QID confirmado"
            ),
            "estado_funcionamiento": estado_funcionamiento,
            "estado_reportado": valor_texto(
                fila.get("estado_reportado")
            ),
            "evidencia_estado": valor_texto(
                fila.get("evidencia_estado")
            ),
            "observaciones": valor_texto(
                fila.get("observaciones")
            ) or "",
            "ultima_verificacion": None,
            "origen_dato": "Referencia local"
        }

        museos.append(museo)

    return museos


def construir_consulta_museos(qids=None):
    """Construye la consulta SPARQL para Ecuador y QID conocidos."""

    qids = qids or []

    qids_validos = sorted({
        str(qid).strip()
        for qid in qids
        if re.fullmatch(r"Q\d+", str(qid).strip())
    })

    consulta_general = """
        ?item wdt:P17 wd:Q736;
              wdt:P31/wdt:P279* wd:Q33506.
    """

    if qids_validos:

        valores = " ".join(
            f"wd:{qid}"
            for qid in qids_validos
        )

        consulta_busqueda = f"""
            {{
                {consulta_general}
            }}
            UNION
            {{
                VALUES ?item {{ {valores} }}
            }}
        """

    else:
        consulta_busqueda = consulta_general

    return f"""
    SELECT DISTINCT ?item ?itemLabel ?coord ?website
    WHERE {{
        {consulta_busqueda}

        OPTIONAL {{
            ?item wdt:P625 ?coord.
        }}

        OPTIONAL {{
            ?item wdt:P856 ?website.
        }}

        SERVICE wikibase:label {{
            bd:serviceParam wikibase:language "es,en".
        }}
    }}
    LIMIT 1000
    """


def extraer_coordenadas(valor):
    """Extrae latitud y longitud de Point(longitud latitud)."""

    if not valor:
        return None, None

    patron = (
        r"Point\(\s*"
        r"(-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?)"
        r"\s+"
        r"(-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?)"
        r"\s*\)"
    )

    coincidencia = re.search(patron, str(valor))

    if not coincidencia:
        return None, None

    longitud = float(coincidencia.group(1))
    latitud = float(coincidencia.group(2))

    if not coordenadas_validas(latitud, longitud):
        return None, None

    return latitud, longitud


def consultar_wikidata(qids=None):
    """Consulta Wikidata y devuelve registros externos."""

    consulta = construir_consulta_museos(qids)

    try:
        respuesta = requests.get(
            ENDPOINT,
            params={
                "query": consulta,
                "format": "json"
            },
            headers=HEADERS,
            timeout=TIMEOUT
        )

        respuesta.raise_for_status()

        resultados = (
            respuesta.json()
            .get("results", {})
            .get("bindings", [])
        )

        museos_wikidata = {}

        for resultado in resultados:

            item_url = resultado.get(
                "item", {}
            ).get("value", "")

            if not item_url:
                continue

            qid = item_url.rstrip("/").split("/")[-1]

            if not re.fullmatch(r"Q\d+", qid):
                continue

            nombre = resultado.get(
                "itemLabel", {}
            ).get("value", "")

            coordenada_original = resultado.get(
                "coord", {}
            ).get("value")

            latitud, longitud = extraer_coordenadas(
                coordenada_original
            )

            website = resultado.get(
                "website", {}
            ).get("value")

            if qid not in museos_wikidata:

                museos_wikidata[qid] = {
                    "id_museo": qid,
                    "qid": qid,
                    "pais": "Ecuador",
                    "provincia": None,
                    "canton": None,
                    "ciudad": None,
                    "parroquia": None,
                    "nombre": nombre or qid,
                    "nombre_es": nombre or qid,
                    "nombre_en": None,
                    "nombres_alternativos": [],
                    "descripcion_es": None,
                    "descripcion_en": None,
                    "direccion": None,
                    "latitud": latitud,
                    "longitud": longitud,
                    "coordenadas": coordenada_original,
                    "fuente_coordenadas": "Wikidata",
                    "tipo_museo": "Museo",
                    "institucion": None,
                    "institucion_relacionada": None,
                    "website": website,
                    "web": website,
                    "fuente": "Wikidata",
                    "fuente_url": item_url,
                    "fuente_estado_url": None,
                    "url_wikidata": item_url,
                    "estado_verificacion": "Registro encontrado en Wikidata",
                    "estado_identificacion": "Con QID",
                    "estado_funcionamiento": "Funcionamiento no confirmado",
                    "estado_reportado": None,
                    "evidencia_estado": None,
                    "observaciones": (
                        "Registro externo de Wikidata. "
                        "No confirma el funcionamiento actual."
                    ),
                    "ultima_verificacion": None,
                    "origen_dato": "Wikidata"
                }

            else:
                museo = museos_wikidata[qid]

                if latitud is not None and museo["latitud"] is None:
                    museo["latitud"] = latitud
                    museo["longitud"] = longitud
                    museo["coordenadas"] = coordenada_original

                if website and not museo["website"]:
                    museo["website"] = website
                    museo["web"] = website

        return list(museos_wikidata.values())

    except requests.exceptions.RequestException as error:
        logger.error("No se pudo consultar Wikidata: %s", error)

    except (ValueError, KeyError, TypeError) as error:
        logger.error("Error procesando Wikidata: %s", error)

    return []


def obtener_datos_investigacion():
    """
    Carga el CSV y consulta Wikidata.

    Los registros locales nunca dependen de que Wikidata responda.
    """

    referencias = cargar_museos_csv()

    qids = [
        museo["qid"]
        for museo in referencias
        if museo.get("qid")
    ]

    wikidata = consultar_wikidata(qids)

    registros_por_qid = {
        museo["qid"]: museo
        for museo in wikidata
        if museo.get("qid")
    }

    qids_locales = set(qids)

    for referencia in referencias:

        qid = referencia.get("qid")

        if not qid:
            continue

        registro_wd = registros_por_qid.get(qid)

        if not registro_wd:
            continue

        if (
            referencia.get("latitud") is None
            and referencia.get("longitud") is None
            and coordenadas_validas(
                registro_wd.get("latitud"),
                registro_wd.get("longitud")
            )
        ):
            referencia["latitud"] = registro_wd["latitud"]
            referencia["longitud"] = registro_wd["longitud"]
            referencia["coordenadas"] = registro_wd["coordenadas"]
            referencia["fuente_coordenadas"] = "Wikidata"

        if not referencia.get("website"):
            referencia["website"] = registro_wd.get("website")
            referencia["web"] = registro_wd.get("website")

        if not referencia.get("url_wikidata"):
            referencia["url_wikidata"] = registro_wd.get("url_wikidata")

    # Los museos ya presentes en el CSV no se vuelven a agregar.
    wikidata_adicional = [
        museo
        for museo in wikidata
        if museo["qid"] not in qids_locales
    ]

    return {
        "referencias": referencias,
        "wikidata": wikidata_adicional
    }


def obtener_museos(datos=None):
    """Devuelve el inventario local y los registros externos adicionales."""

    if datos is None:
        datos = obtener_datos_investigacion()

    referencias = datos.get("referencias", [])
    wikidata = datos.get("wikidata", [])

    return deepcopy(referencias + wikidata)


def obtener_estadisticas(datos=None):
    """Calcula estadísticas del inventario."""

    if datos is None:
        datos = obtener_datos_investigacion()

    referencias = datos.get("referencias", [])
    wikidata = datos.get("wikidata", [])

    todos = referencias + wikidata

    identificados = sum(
        1 for museo in referencias if museo.get("qid")
    )

    con_coordenadas = sum(
        1
        for museo in todos
        if coordenadas_validas(
            museo.get("latitud"),
            museo.get("longitud")
        )
    )

    con_website = sum(
        1
        for museo in todos
        if museo.get("website") or museo.get("web")
    )

    estados = {}

    for museo in referencias:
        estado = museo.get(
            "estado_funcionamiento",
            "Funcionamiento no confirmado"
        )
        estados[estado] = estados.get(estado, 0) + 1

    return {
        "total": len(todos),
        "referencias_riobamba": len(referencias),
        "registros_wikidata": len(wikidata),
        "museos_con_qid": identificados,
        "museos_pendientes_qid": len(referencias) - identificados,
        "con_coordenadas": con_coordenadas,
        "sin_coordenadas": len(todos) - con_coordenadas,
        "con_pagina_web": con_website,
        "sin_pagina_web": len(todos) - con_website,
        "estados_funcionamiento": estados
    }
