import logging
import re
import unicodedata

import requests


ENDPOINT = "https://query.wikidata.org/sparql"

FUENTE_RIOBAMBA = (
    "https://riobamba.com.ec/es-ec/chimborazo/"
    "riobamba/rutas-paseos/"
    "lugares-turisticos-riobamba-a1ldysrfx"
)

HEADERS = {
    "Accept": "application/sparql-results+json",
    "User-Agent": (
        "MuseoDetectiveEcuador/1.0 "
        "(prototipo educativo)"
    )
}

TIMEOUT = 60

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# MUSEOS DE REFERENCIA DE RIOBAMBA

DATOS_MUSEOS = [
    (
        "M001",
        "Riobamba",
        "Museo y Centro Cultural de Riobamba",
        "Riobamba Museum and Cultural Center",
        "Historia y arqueologia",
        "Calle Veloz, entre Juan Montalvo y Carabobo"
    ),
    (
        "M002",
        "Riobamba",
        "Museo del Tren",
        "Railway Museum",
        "Historia ferroviaria",
        None
    ),
    (
        "M003",
        "Riobamba",
        "Museo Antropologico y Etnografico Paquita de Jaramillo",
        "Paquita de Jaramillo Anthropological and Ethnographic Museum",
        "Antropologia y etnografia",
        "10 de Agosto 28-17 y Rocafuerte"
    ),
    (
        "M004",
        "Riobamba",
        "Museo Religioso de las Madres Conceptas",
        "Museum of Religious Art of the Conceptas",
        "Arte religioso",
        "Argentinos entre Espana y Juan Larrea"
    ),
    (
        "M005",
        "Riobamba",
        "Museo del Colegio Nacional Maldonado",
        "Maldonado National School Museum",
        "Historia y patrimonio",
        None
    ),
    (
        "M006",
        "Riobamba",
        "Casa Museo de la Ciudad",
        "City House Museum",
        "Arte e historia",
        "Primera Constituyente y Eugenio Espejo"
    ),
    (
        "M007",
        "Riobamba",
        "Museo de Piedra",
        "Stone Museum",
        "Patrimonio historico",
        None
    ),
    (
        "M008",
        "Riobamba",
        "Museo Militar de la Caballeria Blindada N. 11 Galapagos",
        "Galapagos 11th Armored Cavalry Military Museum",
        "Historia militar",
        "Avenida de los Heroes de Tapi 3656"
    ),
    (
        "M009",
        "Punin",
        "Museo Paleontologico de Punin",
        "Punin Paleontological Museum",
        "Paleontologia y arqueologia",
        "Centro de la parroquia Punin"
    )
]


def crear_museos_referencia():
    """
    Convierte los datos del directorio turístico
    en registros con una estructura uniforme.
    """

    museos = []

    for datos in DATOS_MUSEOS:

        (
            identificador,
            canton,
            nombre_es,
            nombre_en,
            tipo,
            direccion
        ) = datos

        museos.append({
            "id_museo": identificador,
            "qid": None,
            "pais": "Ecuador",
            "provincia": "Chimborazo",
            "canton": canton,
            "parroquia": "Punin" if canton == "Punin" else None,
            "nombre": nombre_es,
            "nombre_es": nombre_es,
            "nombre_en": nombre_en,
            "descripcion_es": None,
            "descripcion_en": None,
            "direccion": direccion,
            "latitud": None,
            "longitud": None,
            "coordenadas": None,
            "tipo_museo": tipo,
            "website": None,
            "web": None,
            "fuente_url": FUENTE_RIOBAMBA,
            "url_wikidata": None,
            "estado_verificacion": "Pendiente de verificacion",
            "origen_dato": "Ruta turistica de Riobamba"
        })

    return museos


MUSEOS_RIOBAMBA = crear_museos_referencia()


# NORMALIZACION DE NOMBRES

def normalizar(texto):
    """
    Elimina tildes, signos y diferencias entre mayusculas
    y minusculas para facilitar la comparacion.
    """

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


# CONSULTA SPARQL

CONSULTA_MUSEOS = """
SELECT DISTINCT ?item ?itemLabel ?coord ?website
WHERE {
    ?item wdt:P17 wd:Q7366;
          wdt:P31/wdt:P279* wd:Q33506.

    OPTIONAL {
        ?item wdt:P625 ?coord.
    }

    OPTIONAL {
        ?item wdt:P856 ?website.
    }

    SERVICE wikibase:label {
        bd:serviceParam wikibase:language "es,en".
    }
}
LIMIT 1000
"""


def extraer_coordenadas(valor):
    """
    Convierte una coordenada de Wikidata
    Point(longitud latitud) en dos valores numericos.
    """

    if not valor:
        return None, None

    patron = r"Point\(\s*(-?\d+(?:\.\d+)?)\s+(-?\d+(?:\.\d+)?)\s*\)"

    coincidencia = re.search(patron, valor)

    if not coincidencia:
        return None, None

    longitud = float(coincidencia.group(1))
    latitud = float(coincidencia.group(2))

    if not (-180 <= longitud <= 180):
        return None, None

    if not (-90 <= latitud <= 90):
        return None, None

    return latitud, longitud


def consultar_wikidata():
    """
    Consulta museos de Ecuador registrados en Wikidata.

    Recupera:
    - Nombre
    - QID
    - Coordenadas
    - Pagina web
    - URL del registro
    """

    try:

        respuesta = requests.get(
            ENDPOINT,
            params={
                "query": CONSULTA_MUSEOS,
                "format": "json"
            },
            headers=HEADERS,
            timeout=TIMEOUT
        )

        respuesta.raise_for_status()

        datos = respuesta.json()

        resultados = (
            datos.get("results", {})
            .get("bindings", [])
        )

        museos_wikidata = []

        for resultado in resultados:

            item_url = (
                resultado.get("item", {})
                .get("value", "")
            )

            nombre = (
                resultado.get("itemLabel", {})
                .get("value", "")
            )

            if not item_url or not nombre:
                continue

            qid = item_url.rstrip("/").split("/")[-1]

            if not re.fullmatch(r"Q\d+", qid):
                continue

            coordenadas = (
                resultado.get("coord", {})
                .get("value")
            )

            latitud, longitud = extraer_coordenadas(
                coordenadas
            )

            website = (
                resultado.get("website", {})
                .get("value")
            )

            museo = {
                "id_museo": qid,
                "qid": qid,
                "pais": "Ecuador",
                "provincia": None,
                "canton": None,
                "parroquia": None,
                "nombre": nombre,
                "nombre_es": nombre,
                "nombre_en": None,
                "descripcion_es": None,
                "descripcion_en": None,
                "direccion": None,
                "latitud": latitud,
                "longitud": longitud,
                "coordenadas": coordenadas,
                "tipo_museo": "Museo",
                "website": website,
                "web": website,
                "fuente_url": item_url,
                "url_wikidata": item_url,
                "estado_verificacion": (
                    "Registro encontrado en Wikidata"
                ),
                "origen_dato": "Wikidata"
            }

            museos_wikidata.append(museo)

        logger.info(
            "Registros recuperados de Wikidata: %s",
            len(museos_wikidata)
        )

        return museos_wikidata

    except requests.exceptions.Timeout:

        logger.error(
            "La consulta a Wikidata supero el tiempo de espera."
        )

    except requests.exceptions.HTTPError as error:

        logger.error(
            "Wikidata respondio con un error HTTP: %s",
            error
        )

    except requests.exceptions.RequestException as error:

        logger.error(
            "Error de conexion con Wikidata: %s",
            error
        )

    except (ValueError, KeyError, TypeError) as error:

        logger.error(
            "Error procesando la respuesta de Wikidata: %s",
            error
        )

    return []


# COMBINAR REGISTROS

def obtener_museos():
    """
    Combina las referencias externas con Wikidata.

    Elimina duplicados exactos por QID y por nombre.
    Conserva las referencias externas aunque falle Wikidata.
    """

    museos_referencia = [
        dict(museo)
        for museo in MUSEOS_RIOBAMBA
    ]

    museos_wikidata = consultar_wikidata()

    museos_finales = []
    qids_vistos = set()
    nombres_vistos = set()

    for museo in museos_referencia + museos_wikidata:

        nombre = normalizar(
            museo.get("nombre_es") or museo.get("nombre")
        )

        qid = museo.get("qid")

        if qid and qid in qids_vistos:
            continue

        if nombre and nombre in nombres_vistos:
            continue

        if qid:
            qids_vistos.add(qid)

        if nombre:
            nombres_vistos.add(nombre)

        museos_finales.append(museo)

    logger.info(
        "Total de registros disponibles: %s",
        len(museos_finales)
    )

    return museos_finales


# ESTADISTICAS

def obtener_estadisticas():
    """
    Genera estadisticas para el panel principal.
    """

    museos = obtener_museos()

    referencias = [
        museo for museo in museos
        if museo.get("origen_dato") == "Ruta turistica de Riobamba"
    ]

    wikidata = [
        museo for museo in museos
        if museo.get("origen_dato") == "Wikidata"
    ]

    con_coordenadas = sum(
        1 for museo in wikidata
        if (
            museo.get("latitud") is not None
            and museo.get("longitud") is not None
        )
    )

    con_pagina_web = sum(
        1 for museo in wikidata
        if museo.get("website")
    )

    return {
        "total": len(museos),
        "referencias_riobamba": len(referencias),
        "registros_wikidata": len(wikidata),
        "con_coordenadas": con_coordenadas,
        "sin_coordenadas": len(wikidata) - con_coordenadas,
        "con_pagina_web": con_pagina_web,
        "sin_pagina_web": len(wikidata) - con_pagina_web
    }
