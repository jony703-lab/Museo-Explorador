
import requests
import re
import unicodedata

ENDPOINT = "https://query.wikidata.org/sparql"

FUENTE_RIOBAMBA = (
    "https://riobamba.com.ec/es-ec/chimborazo/"
    "riobamba/rutas-paseos/"
    "lugares-turisticos-riobamba-a1ldysrfx"
)

# =====================================================
# 1. MUSEOS IDENTIFICADOS EN LA RUTA DE RIOBAMBA
# =====================================================

MUSEOS_RIOBAMBA = [

    {
        "id_museo": "M001",
        "pais": "Ecuador",
        "provincia": "Chimborazo",
        "canton": "Riobamba",
        "parroquia": None,
        "nombre_es": "Museo y Centro Cultural de Riobamba",
        "nombre_en": "Riobamba Museum and Cultural Center",
        "descripcion_es": "Espacio cultural relacionado con el patrimonio historico y arqueologico de Riobamba.",
        "descripcion_en": "Cultural space related to the historical and archaeological heritage of Riobamba.",
        "direccion": "Calle Veloz, entre Juan Montalvo y Carabobo",
        "latitud": None,
        "longitud": None,
        "tipo_museo": "Historia y arqueologia",
        "fuente_url": FUENTE_RIOBAMBA,
        "estado_verificacion": "Parcial",
        "origen_dato": "Ruta turistica de Riobamba"
    },

    {
        "id_museo": "M002",
        "pais": "Ecuador",
        "provincia": "Chimborazo",
        "canton": "Riobamba",
        "parroquia": None,
        "nombre_es": "Museo del Tren",
        "nombre_en": "Railway Museum",
        "descripcion_es": "Espacio relacionado con la historia ferroviaria de Riobamba.",
        "descripcion_en": "Space related to the railway history of Riobamba.",
        "direccion": None,
        "latitud": None,
        "longitud": None,
        "tipo_museo": "Historia ferroviaria",
        "fuente_url": FUENTE_RIOBAMBA,
        "estado_verificacion": "Pendiente",
        "origen_dato": "Ruta turistica de Riobamba"
    },

    {
        "id_museo": "M003",
        "pais": "Ecuador",
        "provincia": "Chimborazo",
        "canton": "Riobamba",
        "parroquia": None,
        "nombre_es": "Museo Antropologico y Etnografico Paquita de Jaramillo",
        "nombre_en": "Paquita de Jaramillo Anthropological and Ethnographic Museum",
        "descripcion_es": "Conserva colecciones arqueologicas y etnograficas de culturas ancestrales.",
        "descripcion_en": "Preserves archaeological and ethnographic collections from ancestral cultures.",
        "direccion": "10 de Agosto 28-17 y Rocafuerte",
        "latitud": None,
        "longitud": None,
        "tipo_museo": "Antropologia y etnografia",
        "fuente_url": FUENTE_RIOBAMBA,
        "estado_verificacion": "Parcial",
        "origen_dato": "Ruta turistica de Riobamba"
    },

    {
        "id_museo": "M004",
        "pais": "Ecuador",
        "provincia": "Chimborazo",
        "canton": "Riobamba",
        "parroquia": None,
        "nombre_es": "Museo Religioso de las Madres Conceptas",
        "nombre_en": "Museum of Religious Art of the Conceptas",
        "descripcion_es": "Conserva esculturas, pinturas y objetos relacionados con el arte religioso.",
        "descripcion_en": "Preserves sculptures, paintings and objects related to religious art.",
        "direccion": "Argentinos entre Espana y Juan Larrea",
        "latitud": None,
        "longitud": None,
        "tipo_museo": "Arte religioso",
        "fuente_url": FUENTE_RIOBAMBA,
        "estado_verificacion": "Parcial",
        "origen_dato": "Ruta turistica de Riobamba"
    },

    {
        "id_museo": "M005",
        "pais": "Ecuador",
        "provincia": "Chimborazo",
        "canton": "Riobamba",
        "parroquia": None,
        "nombre_es": "Museo del Colegio Nacional Maldonado",
        "nombre_en": "Maldonado National School Museum",
        "descripcion_es": None,
        "descripcion_en": None,
        "direccion": None,
        "latitud": None,
        "longitud": None,
        "tipo_museo": "Historia y patrimonio",
        "fuente_url": FUENTE_RIOBAMBA,
        "estado_verificacion": "Pendiente",
        "origen_dato": "Ruta turistica de Riobamba"
    },

    {
        "id_museo": "M006",
        "pais": "Ecuador",
        "provincia": "Chimborazo",
        "canton": "Riobamba",
        "parroquia": None,
        "nombre_es": "Casa Museo de la Ciudad",
        "nombre_en": "City House Museum",
        "descripcion_es": "Espacio cultural con exposiciones de pintura, fotografia, escultura y arte.",
        "descripcion_en": "Cultural space featuring painting, photography, sculpture and art exhibitions.",
        "direccion": "Primera Constituyente y Eugenio Espejo",
        "latitud": None,
        "longitud": None,
        "tipo_museo": "Arte e historia",
        "fuente_url": FUENTE_RIOBAMBA,
        "estado_verificacion": "Parcial",
        "origen_dato": "Ruta turistica de Riobamba"
    },

    {
        "id_museo": "M007",
        "pais": "Ecuador",
        "provincia": "Chimborazo",
        "canton": "Riobamba",
        "parroquia": None,
        "nombre_es": "Museo de Piedra",
        "nombre_en": "Stone Museum",
        "descripcion_es": None,
        "descripcion_en": None,
        "direccion": None,
        "latitud": None,
        "longitud": None,
        "tipo_museo": "Patrimonio historico",
        "fuente_url": FUENTE_RIOBAMBA,
        "estado_verificacion": "Pendiente",
        "origen_dato": "Ruta turistica de Riobamba"
    },

    {
        "id_museo": "M008",
        "pais": "Ecuador",
        "provincia": "Chimborazo",
        "canton": "Riobamba",
        "parroquia": None,
        "nombre_es": "Museo Militar de la Caballeria Blindada N. 11 Galapagos",
        "nombre_en": "Galapagos 11th Armored Cavalry Military Museum",
        "descripcion_es": "Espacio dedicado a conservar objetos y elementos de la historia militar.",
        "descripcion_en": "Space dedicated to preserving objects and materials related to military history.",
        "direccion": "Avenida de los Heroes de Tapi 3656",
        "latitud": None,
        "longitud": None,
        "tipo_museo": "Historia militar",
        "fuente_url": FUENTE_RIOBAMBA,
        "estado_verificacion": "Parcial",
        "origen_dato": "Ruta turistica de Riobamba"
    },

    {
        "id_museo": "M009",
        "pais": "Ecuador",
        "provincia": "Chimborazo",
        "canton": "Riobamba",
        "parroquia": "Punin",
        "nombre_es": "Museo Paleontologico de Punin",
        "nombre_en": "Punin Paleontological Museum",
        "descripcion_es": "Museo relacionado con restos fosiles y patrimonio arqueologico de Punin.",
        "descripcion_en": "Museum related to fossils and archaeological heritage of Punin.",
        "direccion": "Centro de la parroquia Punin",
        "latitud": None,
        "longitud": None,
        "tipo_museo": "Paleontologia y arqueologia",
        "fuente_url": FUENTE_RIOBAMBA,
        "estado_verificacion": "Parcial",
        "origen_dato": "Ruta turistica de Riobamba"
    }
]


# =====================================================
# 2. CONSULTAR MUSEOS EN WIKIDATA
# =====================================================

def consultar_wikidata():

    consulta = """
    SELECT DISTINCT ?item ?itemLabel ?coord ?website
    WHERE {
        ?item wdt:P17 wd:Q7366.
        ?item wdt:P31/wdt:P279* wd:Q33506.

        OPTIONAL { ?item wdt:P625 ?coord. }
        OPTIONAL { ?item wdt:P856 ?website. }

        SERVICE wikibase:label {
            bd:serviceParam wikibase:language "es,en".
        }
    }
    LIMIT 200
    """

    headers = {
        "Accept": "application/sparql-results+json",
        "User-Agent": "MuseoExplorador/1.0 (educational project)"
    }

    respuesta = requests.get(
        ENDPOINT,
        params={"query": consulta, "format": "json"},
        headers=headers,
        timeout=45
    )

    respuesta.raise_for_status()

    resultados = respuesta.json()["results"]["bindings"]

    museos_wikidata = []

    for resultado in resultados:

        nombre = resultado.get("itemLabel", {}).get("value", "")

        if not nombre:
            continue

        item_url = resultado.get("item", {}).get("value", "")

        qid = item_url.split("/")[-1] if item_url else None

        coordenadas = resultado.get("coord", {}).get("value")

        latitud = None
        longitud = None

        if coordenadas:
            patron = r"Point\(([-\d.]+)\s+([-\d.]+)\)"
            match = re.search(patron, coordenadas)

            if match:
                longitud = float(match.group(1))
                latitud = float(match.group(2))

        website = resultado.get("website", {}).get("value")

        museos_wikidata.append({
            "id_museo": qid,
            "qid": qid,
            "pais": "Ecuador",
            "provincia": None,
            "canton": None,
            "parroquia": None,
            "nombre_es": nombre,
            "nombre_en": None,
            "descripcion_es": None,
            "descripcion_en": None,
            "direccion": None,
            "latitud": latitud,
            "longitud": longitud,
            "coordenadas": coordenadas,
            "tipo_museo": "Museo",
            "fuente_url": website,
            "estado_verificacion": "Registro Wikidata",
            "origen_dato": "Wikidata"
        })

    return museos_wikidata


# =====================================================
# 3. FUNCION PRINCIPAL PARA LA APLICACION
# =====================================================

def normalizar(texto):

    texto = str(texto).lower()

    texto = unicodedata.normalize("NFD", texto)

    texto = "".join(
        caracter for caracter in texto
        if unicodedata.category(caracter) != "Mn"
    )

    return texto.strip()


def obtener_museos():

    museos_finales = list(MUSEOS_RIOBAMBA)

    try:

        resultados = consultar_wikidata()

        nombres_existentes = {
            normalizar(m["nombre_es"])
            for m in museos_finales
        }

        for museo in resultados:

            nombre = normalizar(museo["nombre_es"])

            if nombre not in nombres_existentes:

                museos_finales.append(museo)
                nombres_existentes.add(nombre)

    except requests.RequestException as error:

        print("Aviso: No se pudo consultar Wikidata:", error)

    except (ValueError, KeyError, TypeError) as error:

        print("Aviso: Error procesando Wikidata:", error)

    return museos_finales

