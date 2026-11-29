
import logging
import re
import unicodedata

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

FUENTE_CONCEPCION = (
    "https://riobamba.com.ec/es-ec/chimborazo/"
    "riobamba/museos/museo-madres-conceptas-riobamba-ab9d65fea"
)

ESTADOS_FUNCIONAMIENTO = [
    "Abierto o en funcionamiento",
    "Ya no funciona como museo",
    "Cerrado temporalmente",
    "Cerrado permanentemente",
    "Funcionamiento no confirmado",
    "Estado histórico desconocido"
]

DATOS_MUSEOS = [
    {
        "id": "M001",
        "qid": "Q142328752",
        "canton": "Riobamba",
        "nombre": "Museo y Centro Cultural de Riobamba",
        "nombre_en": "Riobamba Museum and Cultural Center",
        "nombres_alternativos": [],
        "tipo": "Historia y arqueología",
        "direccion": (
            "Calle Veloz, entre Juan Montalvo y Carabobo"
        ),
        "institucion": "GAD Provincial de Chimborazo",
        "estado": "Funcionamiento no confirmado",
        "fuente_url": FUENTE_RIOBAMBA,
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
        "nombres_alternativos": [],
        "tipo": "Historia ferroviaria",
        "direccion": (
            "Estación del Tren de Riobamba, "
            "calle Carabobo y avenida Daniel León Borja"
        ),
        "institucion": "Sistema ferroviario",
        "estado": "Ya no funciona como museo",
        "fuente_url": FUENTE_MUSEO_TREN,
        "evidencia_estado": (
            "Información aportada por el usuario: el espacio "
            "ya no funciona como museo y actualmente se utiliza "
            "para ventas artesanales. Según el testimonio, el "
            "cambio está relacionado con el cese de operaciones "
            "del tren y el fallecimiento del último hielero. "
            "Esto no demuestra que el inmueble haya cerrado."
        ),
        "observaciones": (
            "Estado basado en información de campo aportada "
            "por el usuario. Se necesita una fuente pública "
            "actualizada para documentar el cambio de uso."
        )
    },
    {
        "id": "M003",
        "qid": None,
        "canton": "Riobamba",
        "nombre": (
            "Museo Arqueológico y Etnográfico "
            "Paquita de Jaramillo"
        ),
        "nombre_en": (
            "Paquita de Jaramillo Archaeological "
            "and Ethnographic Museum"
        ),
        "nombres_alternativos": [
            "Museo Antropológico y Etnográfico "
            "Paquita de Jaramillo"
        ],
        "tipo": "Arqueología, antropología y etnografía",
        "direccion": "Calle 10 de Agosto y Rocafuerte",
        "institucion": (
            "Casa de la Cultura Ecuatoriana, "
            "Núcleo de Chimborazo"
        ),
        "estado": "Abierto o en funcionamiento",
        "fuente_url": FUENTE_PAQUITA,
        "evidencia_estado": (
            "El usuario informa que el museo sigue activo "
            "en la sede de la Casa de la Cultura Ecuatoriana, "
            "Núcleo de Chimborazo."
        ),
        "observaciones": (
            "Falta confirmar el QID propio del museo y "
            "verificar los horarios actuales."
        )
    },
    {
        "id": "M004",
        "qid": "Q136269032",
        "canton": "Riobamba",
        "nombre": (
            "Museo de Arte Religioso de la Concepción"
        ),
        "nombre_en": (
            "Museum of Religious Art of the Conception"
        ),
        "nombres_alternativos": [
            "Museo de las Madres Conceptas",
            "Museo de la Concepción"
        ],
        "tipo": "Arte religioso",
        "direccion": (
            "Argentinos entre España y Juan Larrea"
        ),
        "institucion": "Convento de la Concepción",
        "latitud": -1.6700935,
        "longitud": -78.6486319,
        "estado": "Funcionamiento no confirmado",
        "fuente_url": FUENTE_CONCEPCION,
        "observaciones": (
            "Ficha identificada en Wikidata: Q136269032. "
            "Se han identificado coordenadas, país y "
            "ubicación administrativa. Las declaraciones "
            "compartidas no mostraban referencias. "
            "La atención actual debe verificarse."
        )
    },
    {
        "id": "M005",
        "qid": None,
        "canton": "Riobamba",
        "nombre": (
            "Museo de Ciencias Naturales y Arqueología "
            "del Colegio Pedro Vicente Maldonado"
        ),
        "nombre_en": "Pedro Vicente Maldonado School Museum",
        "nombres_alternativos": [
            "Museo del Colegio Pedro Vicente Maldonado"
        ],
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
            "No se ha confirmado públicamente un cierre "
            "definitivo. La información sobre el local de "
            "ventas artesanales corresponde al Museo del "
            "Tren del Hielo, no a este museo."
        ),
        "observaciones": (
            "El usuario reporta que el museo cuenta con "
            "buena infraestructura. Las referencias públicas "
            "no confirman por sí solas que esté abierto."
        )
    },
    {
        "id": "M006",
        "qid": "Q142330358",
        "canton": "Riobamba",
        "nombre": "Casa Museo de la Ciudad",
        "nombre_en": "City House Museum",
        "nombres_alternativos": [],
        "tipo": "Arte e historia",
        "direccion": (
            "Primera Constituyente y Eugenio Espejo"
        ),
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
        "nombres_alternativos": [],
        "tipo": "Patrimonio histórico",
        "direccion": (
            "Junto a la Catedral, calles Orozco y 5 de Junio"
        ),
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
        "nombres_alternativos": [],
        "tipo": "Historia militar",
        "direccion": "Avenida de los Héroes de Tapi 3656",
        "institucion": (
            "Grupo de Caballería Blindada N.º 11 Galápagos"
        ),
        "estado": "Funcionamiento no confirmado",
        "observaciones": (
            "La información turística indica atención "
            "mediante llamada previa. Confirmar disponibilidad."
        )
    },
    {
        "id": "M009",
        "qid": "Q142329474",
        "canton": "Punín",
        "nombre": "Museo Paleontológico de Punín",
        "nombre_en": "Punin Paleontological Museum",
        "nombres_alternativos": [],
        "tipo": "Paleontología y arqueología",
        "direccion": "Centro de la parroquia Punín",
        "institucion": "Administración actual por confirmar",
        "estado": "Funcionamiento no confirmado",
        "observaciones": (
            "Verificar horarios y atención al público."
        )
    }
]


def normalizar(texto):
    """
    Convierte un texto a minúsculas, sin tildes
    y sin signos especiales.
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


def obtener_nombres_comparables(museo):
    """
    Devuelve el nombre principal y los nombres alternativos
    normalizados de un museo.
    """

    nombres = [museo.get("nombre", "")]
    nombres.extend(museo.get("nombres_alternativos", []))

    return {
        normalizar(nombre)
        for nombre in nombres
        if normalizar(nombre)
    }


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
                "Punín"
                if datos["canton"] == "Punín"
                else None
            ),
            "nombre": datos["nombre"],
            "nombre_es": datos["nombre"],
            "nombre_en": datos.get("nombre_en"),
            "nombres_alternativos": (
                datos.get("nombres_alternativos", [])
            ),
            "descripcion_es": None,
            "descripcion_en": None,
            "direccion": datos.get("direccion"),
            "latitud": latitud,
            "longitud": longitud,
            "coordenadas": coordenadas,
            "tipo_museo": datos.get("tipo"),
            "institucion_relacionada": (
                datos.get("institucion")
            ),
            "website": None,
            "web": None,
            "fuente_url": datos.get(
                "fuente_url",
                FUENTE_RIOBAMBA
            ),
            "fuente_estado_url": datos.get(
                "fuente_estado_url"
            ),
            "url_wikidata": (
                f"https://www.wikidata.org/wiki/{qid}"
                if qid
                else None
            ),
            "estado_verificacion": (
                "Coincidencia identificada en Wikidata"
                if qid
                else "Pendiente de verificación"
            ),
            "estado_funcionamiento": datos.get(
                "estado",
                "Funcionamiento no confirmado"
            ),
            "evidencia_estado": datos.get(
                "evidencia_estado"
            ),
            "observaciones": datos.get(
                "observaciones",
                ""
            ),
            "ultima_verificacion": None,
            "origen_dato": "Referencia externa"
        }

        museos.append(museo)

    return museos


MUSEOS_RIOBAMBA = crear_museos_referencia()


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
    """
    Recibe una coordenada de Wikidata con formato:
    Point(longitud latitud).

    Devuelve una tupla (latitud, longitud).
    """

    if not valor:
        return None, None

    patron = (
        r"Point\(\s*"
        r"(-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?)"
        r"\s+"
        r"(-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?)"
        r"\s*\)"
    )

    coincidencia = re.search(patron, valor)

    if not coincidencia:
        return None, None

    try:
        longitud = float(coincidencia.group(1))
        latitud = float(coincidencia.group(2))
    except (ValueError, TypeError):
        return None, None

    if not -180 <= longitud <= 180:
        return None, None

    if not -90 <= latitud <= 90:
        return None, None

    return latitud, longitud


def consultar_wikidata():
    """
    Consulta museos de Ecuador registrados en Wikidata.

    Esta consulta solo encuentra elementos clasificados
    como museos. No representa un inventario completo.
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
                "nombres_alternativos": [],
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
                "estado_verificacion": (
                    "Registro encontrado en Wikidata"
                ),
                "estado_funcionamiento": (
                    "Funcionamiento no confirmado"
                ),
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
        logger.error(
            "Error HTTP de Wikidata: %s",
            error
        )

    except requests.exceptions.RequestException as error:
        logger.error(
            "Error de conexión con Wikidata: %s",
            error
        )

    except (ValueError, KeyError, TypeError) as error:
        logger.error(
            "Error procesando la respuesta de Wikidata: %s",
            error
        )

    return []


def obtener_datos_investigacion():
    """
    Combina el inventario de referencia con Wikidata.

    Evita duplicados por QID y por coincidencia exacta
    de nombre normalizado o alias conocido.
    """

    referencias = [
        dict(museo)
        for museo in MUSEOS_RIOBAMBA
    ]

    wikidata = consultar_wikidata()

    qids_referencia = {
        museo.get("qid")
        for museo in referencias
        if museo.get("qid")
    }

    nombres_referencia = {}

    for museo in referencias:
        for nombre in obtener_nombres_comparables(museo):
            nombres_referencia.setdefault(
                nombre,
                museo
            )

    wikidata_filtrado = []

    for museo_wd in wikidata:
        qid = museo_wd.get("qid")

        if qid in qids_referencia:
            continue

        nombre_wd = normalizar(
            museo_wd.get("nombre")
        )

        referencia = nombres_referencia.get(nombre_wd)

        if referencia is not None:
            if not referencia.get("qid"):
                referencia["qid"] = qid
                referencia["url_wikidata"] = (
                    museo_wd.get("url_wikidata")
                )
                referencia["estado_verificacion"] = (
                    "Coincidencia por nombre pendiente "
                    "de revisión humana"
                )

            qids_referencia.add(qid)
            continue

        wikidata_filtrado.append(museo_wd)

    return {
        "referencias": referencias,
        "wikidata": wikidata_filtrado
    }


def obtener_museos(datos=None):
    """
    Devuelve el inventario local y los registros adicionales
    encontrados en Wikidata.

    Puede recibir datos ya consultados para evitar
    repetir la solicitud.
    """

    if datos is None:
        datos = obtener_datos_investigacion()

    referencias = datos.get("referencias", [])
    wikidata = datos.get("wikidata", [])

    return referencias + wikidata


def obtener_estadisticas(datos=None):
    """
    Calcula estadísticas del inventario.
    Puede reutilizar una consulta previa.
    """

    if datos is None:
        datos = obtener_datos_investigacion()

    referencias = datos.get("referencias", [])
    wikidata = datos.get("wikidata", [])

    todos = referencias + wikidata

    con_coordenadas = sum(
        1
        for museo in todos
        if (
            museo.get("latitud") is not None
            and museo.get("longitud") is not None
        )
    )

    con_pagina_web = sum(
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

    identificados = sum(
        1
        for museo in referencias
        if museo.get("qid")
    )

    return {
        "total": len(todos),
        "referencias_riobamba": len(referencias),
        "registros_wikidata": len(wikidata),
        "museos_con_qid": identificados,
        "museos_pendientes_qid": (
            len(referencias) - identificados
        ),
        "con_coordenadas": con_coordenadas,
        "sin_coordenadas": len(todos) - con_coordenadas,
        "con_pagina_web": con_pagina_web,
        "sin_pagina_web": len(todos) - con_pagina_web,
        "estados_funcionamiento": estados
    }
