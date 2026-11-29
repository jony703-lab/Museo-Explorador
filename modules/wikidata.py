
import requests
import re
import unicodedata
import logging

# =====================================================
# 1. CONFIGURACION
# =====================================================

ENDPOINT = "https://query.wikidata.org/sparql"

FUENTE_RIOBAMBA = (
    "https://riobamba.com.ec/es-ec/chimborazo/"
    "riobamba/rutas-paseos/"
    "lugares-turisticos-riobamba-a1ldysrfx"
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# =====================================================
# 2. MUSEOS DE REFERENCIA DE RIOBAMBA
# =====================================================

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
    Convierte los datos de referencia en registros
    con una estructura uniforme.
    """

    museos = []

    for datos in DATOS_MUSEOS:

        identificador, canton, nombre_es, nombre_en, tipo, direccion = datos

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


# =====================================================
# 3. NORMALIZAR NOMBRES
# =====================================================

def normalizar(texto):
    """
    Elimina tildes, signos y diferencias de mayusculas.
    Facilita la comparacion de nombres.
    """

    if not texto:
        return ""

    texto = str(texto).lower().strip()

    texto = unicodedata.normalize("NFD", texto)

    texto = "".join(
        caracter for caracter in texto
        if unicodedata.category(caracter) != "Mn"
    )

    texto = re.sub(r"[^a-z0-9 ]", " ", texto)
    texto = re.sub(r"\s+", " ", texto)

    return texto.strip()


# =====================================================
# 4. CONSULTAR WIKIDATA
# =====================================================

def consultar_wikidata():
    """
    Consulta museos registrados en Ecuador.

    Busca museos y sus subclases.
    Recupera QID, nombre, coordenadas y pagina web.
    """

    consulta = """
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

    LIMIT 500
    """

    headers = {
        "Accept": "application/sparql-results+json",
        "User-Agent": "MuseoDetectiveEcuador/1.0 (prototipo educativo)"
    }

    respuesta = requests.get(
        ENDPOINT,
        params={"query": consulta},
        headers=headers,
        timeout=60
    )

    respuesta.raise_for_status()

    resultados = respuesta.json()["results"]["bindings"]

    museos_wikidata = []

    for resultado in resultados:

        nombre = resultado.get(
            "itemLabel", {}
        ).get("value", "")

        if not nombre:
            continue

        item_url = resultado.get(
            "item", {}
        ).get("value", "")

        qid = item_url.split("/")[-1] if item_url else None

        coordenadas = resultado.get(
            "coord", {}
        ).get("value")

        latitud = None
        longitud = None

        if coordenadas:

            patron = r"Point\(([-\d.]+)\s+([-\d.]+)\)"
            match = re.search(patron, coordenadas)

            if match:
                longitud = float(match.group(1))
                latitud = float(match.group(2))

        website = resultado.get(
            "website", {}
        ).get("value")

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
            "estado_verificacion": "Registro encontrado en Wikidata",
            "origen_dato": "Wikidata"
        }

        museos_wikidata.append(museo)

    return museos_wikidata


# =====================================================
# 5. COMBINAR MUSEOS DE RIOBAMBA Y WIKIDATA
# =====================================================

def obtener_museos():
    """
    Combina los museos de referencia con los registros
    encontrados en Wikidata.

    Evita duplicados por nombre exactamente normalizado.
    Las coincidencias aproximadas se revisan en comparador.py.
    """

    museos_finales = list(MUSEOS_RIOBAMBA)

    nombres_existentes = {
        normalizar(museo["nombre_es"])
        for museo in museos_finales
    }

    try:

        resultados = consultar_wikidata()

        logger.info(
            "Registros recuperados de Wikidata: %s",
            len(resultados)
        )

        for museo in resultados:

            nombre = normalizar(museo["nombre_es"])

            if not nombre:
                continue

            if nombre not in nombres_existentes:

                museos_finales.append(museo)
                nombres_existentes.add(nombre)

    except requests.RequestException as error:

        logger.error(
            "No se pudo conectar con Wikidata: %s",
            error
        )

    except (ValueError, KeyError, TypeError) as error:

        logger.error(
            "Error procesando la respuesta de Wikidata: %s",
            error
        )

    return museos_finales


# =====================================================
# 6. RESUMEN DE LOS RESULTADOS
# =====================================================

def obtener_estadisticas():
    """
    Genera estadisticas basicas para el panel de Streamlit.
    """

    museos = obtener_museos()

    referencias = [
        museo for museo in museos
        if museo["origen_dato"] == "Ruta turistica de Riobamba"
    ]

    wikidata = [
        museo for museo in museos
        if museo["origen_dato"] == "Wikidata"
    ]

    return {
        "total": len(museos),
        "referencias_riobamba": len(referencias),
        "registros_wikidata": len(wikidata),
        "con_coordenadas": sum(
            1 for museo in museos
            if museo["latitud"] is not None
        ),
        "sin_coordenadas": sum(
            1 for museo in museos
            if museo["latitud"] is None
        ),
        "con_pagina_web": sum(
            1 for museo in museos
            if museo["website"]
        ),
        "sin_pagina_web": sum(
            1 for museo in museos
            if not museo["website"]
        )
    }


