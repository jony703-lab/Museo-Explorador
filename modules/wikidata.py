from pathlib import Path

code = r'''import logging
import re
import unicodedata

import requests


ENDPOINT = "https://query.wikidata.org/sparql"

FUENTE_RIOBAMBA = (
    "https://riobamba.com.ec/es-ec/chimborazo/"
    "riobamba/rutas-paseos/"
    "lugares-turisticos-riobamba-a1ldysrfx"
)

FUENTE_MUSEO_TREN = (
    "https://riobamba.com.ec/es-ec/chimborazo/"
    "riobamba/rutas-culturales/ruta-museos-riobamba-ab90celah"
)

FUENTE_PAQUITA = (
    "https://riobamba.com.ec/es-ec/chimborazo/"
    "riobamba/museos/museo-arqueologico-etnografico-ab96stccw"
)

FUENTE_PEDRO_VICENTE = (
    "https://riotourismriobamba.wixsite.com/website/"
    "museo-de-ciencias-naturales"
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


ESTADOS_FUNCIONAMIENTO = [
    "Abierto o en funcionamiento",
    "Cerrado temporalmente",
    "Cerrado permanentemente",
    "Funcionamiento no confirmado",
    "Estado histórico desconocido"
]


# Los QID que aparecen como None todavía no han sido identificados
# de manera suficientemente segura en Wikidata.
DATOS_MUSEOS = [
    {
        "id": "M001",
        "qid": "Q142328752",
        "canton": "Riobamba",
        "nombre": "Museo y Centro Cultural de Riobamba",
        "nombre_en": "Riobamba Museum and Cultural Center",
        "tipo": "Historia y arqueología",
        "direccion": "Calle Veloz, entre Juan Montalvo y Carabobo",
        "institucion": "GAD Provincial de Chimborazo",
        "estado": "Funcionamiento no confirmado",
        "observaciones": (
            "Verificar funcionamiento y horarios actuales."
        )
    },
    {
        "id": "M002",
        "qid": None,
        "canton": "Riobamba",
        "nombre": "Museo del Tren del Hielo",
        "nombre_en": "Ice Train Museum",
        "tipo": "Historia ferroviaria",
        "direccion": (
            "Estación del Tren de Riobamba, "
            "calle Carabobo y avenida Daniel León Borja"
        ),
        "institucion": "Sistema ferroviario",
        "estado": "Cerrado permanentemente",
        "fuente_url": FUENTE_MUSEO_TREN,
        "evidencia_estado": (
            "Información aportada por el usuario: el espacio ya no "
            "funciona como museo y actualmente se utiliza para "
            "ventas artesanales. Según el testimonio, el cambio "
            "está relacionado con el cese de operaciones del tren "
            "y el fallecimiento del último hielero. Se refiere al "
            "funcionamiento como museo, no necesariamente al "
            "cierre del inmueble."
        ),
        "observaciones": (
            "El estado se basa en información de campo aportada "
            "por el usuario. Conviene verificar y documentar "
            "públicamente el uso actual del espacio."
        )
    },
    {
        "id": "M003",
        "qid": None,
        "canton": "Riobamba",
        "nombre": "Museo Arqueológico y Etnográfico Paquita de Jaramillo",
        "nombre_en": (
            "Paquita de Jaramillo Archaeological and "
            "Ethnographic Museum"
        ),
        "tipo": "Arqueología, antropología y etnografía",
        "direccion": "Calle 10 de Agosto y Rocafuerte",
        "institucion": (
            "Casa de la Cultura Ecuatoriana, "
            "Núcleo de Chimborazo"
        ),
        "estado": "Abierto o en funcionamiento",
        "fuente_url": FUENTE_PAQUITA,
        "evidencia_estado": (
            "El usuario informa que el museo sigue activo y funciona "
            "en la sede de la Casa de la Cultura Ecuatoriana, "
            "Núcleo de Chimborazo."
        ),
        "observaciones": (
            "La ubicación e institución relacionada se han "
            "identificado; falta confirmar el QID propio del museo "
            "y verificar horarios actuales."
        )
    },
    {
        "id": "M004",
        "qid": "Q136269032",
        "canton": "Riobamba",
        "nombre": "Museo de Arte Religioso de la Concepción",
        "nombre_en": "Museum of Religious Art of the Conception",
        "tipo": "Arte religioso",
        "direccion": "Argentinos entre España y Juan Larrea",
        "institucion": "Convento de la Concepción",
        "latitud": -1.6700935,
        "longitud": -78.6486319,
        "estado": "Funcionamiento no confirmado",
        "fuente_url": (
            "https://riobamba.com.ec/es-ec/chimborazo/"
            "riobamba/museos/museo-madres-conceptas-riobamba-ab9d65fea"
        ),
        "observaciones": (
            "Ficha identificada en Wikidata: Q136269032. "
            "La ficha contiene coordenadas, país Ecuador y "
            "ubicación administrativa Riobamba. Las declaraciones "
            "compartidas no muestran referencias. La atención "
            "al público actual debe verificarse."
        )
    },
    {
        "id": "M005",
        "qid": None,
        "canton": "Riobamba",
        "nombre": (
            "Museo de Ciencias Naturales y Arqueología del "
            "Colegio Pedro Vicente Maldonado"
        ),
        "nombre_en": "Pedro Vicente Maldonado School Museum",
        "tipo": "Ciencias naturales y arqueología",
        "direccion": (
            "Primera Constituyente 24-50, "
            "entre Larrea y España"
        ),
        "institucion": "Colegio Pedro Vicente Maldonado",
        "latitud": -1.6715246590837836,
        "longitud": -78.65019698920642,
        "estado": "Funcionamiento no confirmado",
        "fuente_url": FUENTE_PEDRO_VICENTE,
        "evidencia_estado": (
            "No se ha confirmado públicamente un cierre definitivo. "
            "El usuario aclara que la información sobre el local "
            "de ventas artesanales correspondía al Museo del Tren "
            "del Hielo, no a este museo."
        ),
        "observaciones": (
            "El usuario reporta que el museo cuenta con buena "
            "infraestructura. Existen referencias públicas que "
            "lo siguen identificando como museo, pero eso no "
            "confirma por sí solo que actualmente esté abierto."
        )
    },
    {
        "id": "M006",
        "qid": "Q142330358",
        "canton": "Riobamba",
        "nombre": "Casa Museo de la Ciudad",
        "nombre_en": "City House Museum",
        "tipo": "Arte e historia",
        "direccion": "Primera Constituyente y Eugenio Espejo",
        "institucion": "GAD Municipal de Riobamba",
        "estado": "Funcionamiento no confirmado",
        "observaciones": (
            "Verificar horarios y atención al público."
        )
    },
    {
        "id": "M007",
        "qid": "Q142329942",
        "canton": "Riobamba",
        "nombre": "Museo de Piedra de Riobamba",
        "nombre_en": "Stone Museum",
        "tipo": "Patrimonio histórico",
        "direccion": "Junto a la Catedral, calles Orozco y 5 de Junio",
        "institucion": "Administración actual por confirmar",
        "estado": "Funcionamiento no confirmado",
        "observaciones": (
            "Una fuente turística lo reporta como cerrado "
            "permanentemente. La vigencia de esa información "
            "está pendiente de comprobación."
        )
    },
    {
        "id": "M008",
        "qid": "Q142329841",
        "canton": "Riobamba",
        "nombre": (
            "Museo Militar de la Caballería Blindada "
            "N.º 11 Galápagos"
        ),
        "nombre_en": (
            "Galapagos 11th Armored Cavalry Military Museum"
        ),
        "tipo": "Historia militar",
        "direccion": "Avenida de los Héroes de Tapi 3656",
        "institucion": (
            "Grupo de Caballería Blindada N.º 11 Galápagos"
        ),
        "estado": "Funcionamiento no confirmado",
        "observaciones": (
            "La información turística indica atención mediante "
            "llamada previa. Confirmar disponibilidad actual."
        )
    },
    {
        "id": "M009",
        "qid": "Q142329474",
        "canton": "Punín",
        "nombre": "Museo Paleontológico de Punín",
        "nombre_en": "Punin Paleontological Museum",
        "tipo": "Paleontología y arqueología",
        "direccion": "Centro de la parroquia Punín",
        "institucion": "Administración actual por confirmar",
        "estado": "Funcionamiento no confirmado",
        "observaciones": (
            "Verificar horarios y atención al público."
        )
    }
]


def crear_museos_referencia():
    museos = []

    for datos in DATOS_MUSEOS:
        qid = datos.get("qid")
        latitud = datos.get("latitud")
        longitud = datos.get("longitud")

        coordenadas = None

        if latitud is not None and longitud is not None:
            coordenadas = f"Point({longitud} {latitud})"

        museo = {
            "id_museo": datos["id"],
            "qid": qid,
            "pais": "Ecuador",
            "provincia": "Chimborazo",
            "canton": datos["canton"],
            "parroquia": (
                "Punín" if datos["canton"] == "Punín" else None
            ),
            "nombre": datos["nombre"],
            "nombre_es": datos["nombre"],
            "nombre_en": datos["nombre_en"],
            "descripcion_es": None,
            "descripcion_en": None,
            "direccion": datos["direccion"],
            "latitud": latitud,
            "longitud": longitud,
            "coordenadas": coordenadas,
            "tipo_museo": datos["tipo"],
            "institucion_relacionada": datos["institucion"],
            "website": None,
            "web": None,
            "fuente_url": datos.get("fuente_url", FUENTE_RIOBAMBA),
            "fuente_estado_url": datos.get("fuente_estado_url"),
            "url_wikidata": (
                f"https://www.wikidata.org/wiki/{qid}"
                if qid else None
            ),
            "estado_verificacion": (
                "Coincidencia identificada en Wikidata"
                if qid else "Pendiente de verificación"
            ),
            "estado_funcionamiento": datos["estado"],
            "evidencia_estado": datos.get("evidencia_estado"),
            "observaciones": datos["observaciones"],
            "ultima_verificacion": None,
            "origen_dato": "Referencia externa"
        }

        museos.append(museo)

    return museos


MUSEOS_RIOBAMBA = crear_museos_referencia()


def normalizar(texto):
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


CONSULTA_MUSEOS = """
SELECT DISTINCT ?item ?itemLabel ?coord ?website
WHERE {
    ?item wdt:P17 wd:Q736;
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
    if not valor:
        return None, None

    patron = (
        r"Point\(\s*(-?\d+(?:\.\d+)?)"
        r"\s+(-?\d+(?:\.\d+)?)\s*\)"
    )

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
        qids_vistos = set()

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

            if qid in qids_vistos:
                continue

            qids_vistos.add(qid)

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
                "institucion_relacionada": None,
                "website": website,
                "web": website,
                "fuente_url": item_url,
                "fuente_estado_url": None,
                "url_wikidata": item_url,
                "estado_verificacion": "Registro encontrado en Wikidata",
                "estado_funcionamiento": "Funcionamiento no confirmado",
                "evidencia_estado": None,
                "observaciones": (
                    "El registro de Wikidata no confirma "
                    "el funcionamiento actual del museo."
                ),
                "ultima_verificacion": None,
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
            "La consulta a Wikidata superó el tiempo de espera."
        )

    except requests.exceptions.HTTPError as error:
        logger.error("Error HTTP de Wikidata: %s", error)

    except requests.exceptions.RequestException as error:
        logger.error("Error de conexión con Wikidata: %s", error)

    except (ValueError, KeyError, TypeError) as error:
        logger.error("Error procesando la respuesta: %s", error)

    return []


def obtener_datos_investigacion():
    referencias = [
        dict(museo)
        for museo in MUSEOS_RIOBAMBA
    ]

    wikidata = consultar_wikidata()

    # Evita repetir en la lista los QID que ya están en las
    # referencias manuales de Riobamba.
    qids_referencia = {
        museo["qid"]
        for museo in referencias
        if museo.get("qid")
    }

    wikidata_filtrado = [
        museo
        for museo in wikidata
        if museo.get("qid") not in qids_referencia
    ]

    return {
        "referencias": referencias,
        "wikidata": wikidata_filtrado
    }


def obtener_museos():
    datos = obtener_datos_investigacion()

    return (
        datos["referencias"]
        + datos["wikidata"]
    )


def obtener_estadisticas():
    datos = obtener_datos_investigacion()

    referencias = datos["referencias"]
    wikidata = datos["wikidata"]

    todos = referencias + wikidata

    con_coordenadas = sum(
        1 for museo in todos
        if (
            museo.get("latitud") is not None
            and museo.get("longitud") is not None
        )
    )

    con_pagina_web = sum(
        1 for museo in todos
        if museo.get("website") or museo.get("web")
    )

    estados = {}

    for museo in referencias:
        estado = museo.get(
            "estado_funcionamiento",
            "Funcionamiento no confirmado"
        )

        estados[estado] = estados.get(estado, 0) + 1

    identificados = sum(
        1 for museo in referencias
        if museo.get("qid")
    )

    return {
        "total": len(todos),
        "referencias_riobamba": len(referencias),
        "registros_wikidata": len(wikidata),
        "museos_con_qid": identificados,
        "museos_pendientes_qid": len(referencias) - identificados,
        "con_coordenadas": con_coordenadas,
        "sin_coordenadas": len(todos) - con_coordenadas,
        "con_pagina_web": con_pagina_web,
        "sin_pagina_web": len(todos) - con_pagina_web,
        "estados_funcionamiento": estados
    }
'''

path = Path("/mnt/data/wikidata.py")
path.write_text(code, encoding="utf-8")
print(f"Archivo creado: {path}")
print(f"Líneas: {len(code.splitlines())}")
