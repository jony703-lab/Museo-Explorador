
import logging
import re
import unicodedata
from copy import deepcopy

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
        "parroquia": None,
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
        "parroquia": None,
        "nombre": "Museo del Tren del Hielo",
        "nombre_en": "Ice Train Museum",
        "nombres_alternativos": [
            "Museo del Tren"
        ],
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
        "parroquia": None,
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
        "parroquia": None,
        "nombre": "Museo de Arte Religioso de la Concepción",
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
        "latitud": -1.6699540641772266,
        "longitud": -78.64853967457869,
        "fuente_coordenadas": (
            "Ubicación aportada por el usuario desde Google Maps"
        ),
        "estado": "Funcionamiento no confirmado",
        "fuente_url": FUENTE_CONCEPCION,
        "observaciones": (
            "Ficha identificada en Wikidata: Q136269032. "
            "Nombre principal: Museo de Arte Religioso de la "
            "Concepción. También conocido como Museo de las "
            "Madres Conceptas. La atención actual debe verificarse."
        )
    },
    {
        "id": "M005",
        "qid": "Q142331166",
        "canton": "Riobamba",
        "parroquia": None,
        "nombre": (
            "Museo de Ciencias Naturales y Arqueología "
            "del Colegio Pedro Vicente Maldonado"
        ),
        "nombre_en": "Pedro Vicente Maldonado School Museum",
        "nombres_alternativos": [
            "Museo del Colegio Pedro Vicente Maldonado",
            "Museo de Ciencias Naturales y Arqueología "
            "Pedro Vicente Maldonado"
        ],
        "tipo": "Ciencias naturales y arqueología",
        "direccion": (
            "Primera Constituyente 24-50, "
            "entre Larrea y España"
        ),
        "institucion": "Colegio Pedro Vicente Maldonado",
        "latitud": -1.6715246590837836,
        "longitud": -78.65019698920642,
        "fuente_coordenadas": (
            "Coordenadas compartidas por el usuario "
            "y datos de la ficha geográfica"
        ),
        "estado": "Funcionamiento no confirmado",
        "fuente_url": FUENTE_PEDRO_VICENTE,
        "evidencia_estado": (
            "No se ha confirmado públicamente un cierre "
            "definitivo. La información sobre el local de "
            "ventas artesanales corresponde al Museo del "
            "Tren del Hielo, no a este museo."
        ),
        "observaciones": (
            "Entidad de Wikidata: Q142331166. El museo "
            "pertenece al Colegio Pedro Vicente Maldonado. "
            "La existencia de la entidad y sus coordenadas "
            "no demuestran que esté abierto al público."
        )
    },
    {
        "id": "M006",
        "qid": "Q142330358",
        "canton": "Riobamba",
        "parroquia": None,
        "nombre": "Casa Museo de la Ciudad",
        "nombre_en": "City House Museum",
        "nombres_alternativos": [],
        "tipo": "Arte e historia",
        "direccion": (
            "Primera Constituyente y Eugenio Espejo"
        ),
        "institucion": "GAD Municipal de Riobamba",
        "estado": "Funcionamiento no confirmado",
        "fuente_url": FUENTE_RIOBAMBA,
        "observaciones": (
            "Verificar horarios y atención al público."
        )
    },
    {
        "id": "M007",
        "qid": "Q142329942",
        "canton": "Riobamba",
        "parroquia": None,
        "nombre": "Museo de Piedra de Riobamba",
        "nombre_en": "Stone Museum",
        "nombres_alternativos": [],
        "tipo": "Patrimonio histórico",
        "direccion": (
            "Junto a la Catedral, calles Orozco y 5 de Junio"
        ),
        "institucion": "Administración actual por confirmar",
        "estado": "Funcionamiento no confirmado",
        "estado_reportado": "Cerrado permanentemente",
        "fuente_url": FUENTE_RIOBAMBA,
        "observaciones": (
            "Una fuente turística lo reporta como cerrado "
            "permanentemente. La vigencia de esa información "
            "está pendiente de comprobación. No se confirma "
            "el cierre definitivo."
        )
    },
    {
        "id": "M008",
        "qid": "Q142329841",
        "canton": "Riobamba",
        "parroquia": None,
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
        "fuente_url": FUENTE_RIOBAMBA,
        "observaciones": (
            "La información turística indica atención "
            "mediante llamada previa. Confirmar disponibilidad."
        )
    },
    {
        "id": "M009",
        "qid": "Q142329474",
        "canton": "Riobamba",
        "parroquia": "Punín",
        "nombre": "Museo Paleontológico de Punín",
        "nombre_en": "Punin Paleontological Museum",
        "nombres_alternativos": [],
        "tipo": "Paleontología y arqueología",
        "direccion": "Centro de la parroquia Punín",
        "institucion": "Administración actual por confirmar",
        "estado": "Funcionamiento no confirmado",
        "fuente_url": FUENTE_RIOBAMBA,
        "observaciones": (
            "Ubicado en la parroquia Punín, cantón Riobamba, "
            "provincia de Chimborazo. Verificar horarios "
            "y atención al público."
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

    alternativos = museo.get("nombres_alternativos", [])

    if isinstance(alternativos, str):
        alternativos = [alternativos]

    if isinstance(alternativos, (list, tuple, set)):
        nombres.extend(alternativos)

    return {
        normalizar(nombre)
        for nombre in nombres
        if normalizar(nombre)
    }


def coordenadas_validas(latitud, longitud):
    """Comprueba que ambas coordenadas sean válidas."""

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


def crear_museos_referencia():
    """Construye los registros locales del inventario."""

    museos = []

    for datos in DATOS_MUSEOS:

        qid = datos.get("qid")
        latitud = datos.get("latitud")
        longitud = datos.get("longitud")

        if not coordenadas_validas(latitud, longitud):
            latitud = None
            longitud = None

        coordenadas = None

        if latitud is not None and longitud is not None:
            coordenadas = f"Point({longitud} {latitud})"

        museo = {
            "id_museo": datos["id"],
            "qid": qid,
            "pais": "Ecuador",
            "provincia": "Chimborazo",
            "canton": datos["canton"],
            "parroquia": datos.get("parroquia"),
            "nombre": datos["nombre"],
            "nombre_es": datos["nombre"],
            "nombre_en": datos.get("nombre_en"),
            "nombres_alternativos": list(
                datos.get("nombres_alternativos", [])
            ),
            "descripcion_es": None,
            "descripcion_en": None,
            "direccion": datos.get("direccion"),
            "latitud": latitud,
            "longitud": longitud,
            "coordenadas": coordenadas,
            "fuente_coordenadas": datos.get(
                "fuente_coordenadas"
            ),
            "tipo_museo": datos.get("tipo"),
            "institucion_relacionada": datos.get(
                "institucion"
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
                "Identificado en Wikidata"
                if qid
                else "Pendiente de identificación en Wikidata"
            ),
            "estado_identificacion": (
                "Con QID"
                if qid
                else "Sin QID confirmado"
            ),
            "estado_funcionamiento": datos.get(
                "estado",
                "Funcionamiento no confirmado"
            ),
            "estado_reportado": datos.get(
                "estado_reportado"
            ),
            "evidencia_estado": datos.get(
                "evidencia_estado"
            ),
            "observaciones": datos.get(
                "observaciones",
                ""
            ),
            "ultima_verificacion": None,
            "origen_dato": "Referencia local"
        }

        museos.append(museo)

    return museos


MUSEOS_RIOBAMBA = crear_museos_referencia()


def construir_consulta_museos():
    """
    Construye una consulta que busca:

    1. Museos clasificados como museos en Ecuador.
    2. Todos los QID conocidos del inventario local.

    Los QID conocidos se consultan aunque no tengan
    todas las propiedades esperadas.
    """

    qids = sorted({
        str(museo.get("qid")).strip()
        for museo in DATOS_MUSEOS
        if re.fullmatch(
            r"Q\d+",
            str(museo.get("qid") or "").strip()
        )
    })

    consulta_general = """
        ?item wdt:P17 wd:Q736;
              wdt:P31/wdt:P279* wd:Q33506.
    """

    if qids:

        valores_qid = " ".join(
            f"wd:{qid}"
            for qid in qids
        )

        consulta_busqueda = f"""
            {{
                {consulta_general}
            }}
            UNION
            {{
                VALUES ?item {{ {valores_qid} }}
            }}
        """

    else:
        consulta_busqueda = consulta_general

    consulta = f"""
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

    return consulta


CONSULTA_MUSEOS = construir_consulta_museos()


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

    coincidencia = re.search(patron, str(valor))

    if not coincidencia:
        return None, None

    try:
        longitud = float(coincidencia.group(1))
        latitud = float(coincidencia.group(2))
    except (ValueError, TypeError):
        return None, None

    if not coordenadas_validas(latitud, longitud):
        return None, None

    return latitud, longitud


def consultar_wikidata():
    """
    Consulta museos de Ecuador y los QID conocidos
    del inventario local.

    Agrupa los resultados por QID para evitar duplicados.
    No representa un inventario completo de museos.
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

        museos_wikidata = {}

        for resultado in resultados:

            item_url = (
                resultado.get("item", {})
                .get("value", "")
            )

            nombre = (
                resultado.get("itemLabel", {})
                .get("value", "")
            )

            if not item_url:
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

            if qid not in museos_wikidata:

                museo = {
                    "id_museo": qid,
                    "qid": qid,
                    "pais": "Ecuador",
                    "provincia": None,
                    "canton": None,
                    "parroquia": None,
                    "nombre": nombre or qid,
                    "nombre_es": nombre or qid,
                    "nombre_en": None,
                    "nombres_alternativos": [],
                    "descripcion_es": None,
                    "descripcion_en": None,
                    "direccion": None,
                    "latitud": None,
                    "longitud": None,
                    "coordenadas": None,
                    "fuente_coordenadas": "Wikidata",
                    "tipo_museo": "Museo",
                    "institucion_relacionada": None,
                    "website": None,
                    "web": None,
                    "fuente_url": item_url,
                    "fuente_estado_url": None,
                    "url_wikidata": item_url,
                    "estado_verificacion": (
                        "Registro encontrado en Wikidata"
                    ),
                    "estado_identificacion": "Con QID",
                    "estado_funcionamiento": (
                        "Funcionamiento no confirmado"
                    ),
                    "estado_reportado": None,
                    "evidencia_estado": None,
                    "observaciones": (
                        "El registro de Wikidata no confirma "
                        "el funcionamiento actual del museo."
                    ),
                    "ultima_verificacion": None,
                    "origen_dato": "Wikidata"
                }

                museos_wikidata[qid] = museo

            museo = museos_wikidata[qid]

            # Completar el nombre cuando esté disponible.
            if nombre and (
                not museo.get("nombre")
                or museo["nombre"] == qid
            ):
                museo["nombre"] = nombre
                museo["nombre_es"] = nombre

            # Recuperar coordenadas sin perder las anteriores.
            if (
                latitud is not None
                and longitud is not None
                and museo.get("latitud") is None
            ):
                museo["latitud"] = latitud
                museo["longitud"] = longitud
                museo["coordenadas"] = coordenadas

            # Recuperar la página web si existe.
            if website and not museo.get("website"):
                museo["website"] = website
                museo["web"] = website

        resultado_final = list(
            museos_wikidata.values()
        )

        logger.info(
            "Registros recuperados de Wikidata: %s",
            len(resultado_final)
        )

        return resultado_final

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
    Combina el inventario local con Wikidata.

    Recupera coordenadas y páginas web de los registros
    que comparten un QID.

    No asigna QID automáticamente por coincidencia de nombres.
    """

    referencias = deepcopy(MUSEOS_RIOBAMBA)

    wikidata = consultar_wikidata()

    registros_por_qid = {
        str(museo.get("qid")).strip(): museo
        for museo in wikidata
        if museo.get("qid")
    }

    qids_referencia = set()

    for referencia in referencias:

        qid = str(
            referencia.get("qid") or ""
        ).strip()

        if not qid:
            continue

        qids_referencia.add(qid)

        registro_wd = registros_por_qid.get(qid)

        if not registro_wd:
            continue

        # Completar coordenadas solamente si faltan localmente.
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
            referencia["coordenadas"] = (
                registro_wd.get("coordenadas")
            )
            referencia["fuente_coordenadas"] = "Wikidata"

        # Completar la representación de coordenadas.
        if (
            not referencia.get("coordenadas")
            and coordenadas_validas(
                referencia.get("latitud"),
                referencia.get("longitud")
            )
        ):
            referencia["coordenadas"] = (
                f"Point({referencia['longitud']} "
                f"{referencia['latitud']})"
            )

        # Recuperar página web.
        if not referencia.get("website"):
            referencia["website"] = (
                registro_wd.get("website")
            )

        if not referencia.get("web"):
            referencia["web"] = (
                registro_wd.get("web")
            )

    # Evitar duplicados por QID.
    wikidata_filtrado = [
        museo
        for museo in wikidata
        if str(museo.get("qid") or "").strip()
        not in qids_referencia
    ]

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

    Los datos faltantes no se interpretan como cierres.
    """

    if datos is None:
        datos = obtener_datos_investigacion()

    referencias = datos.get("referencias", [])
    wikidata = datos.get("wikidata", [])

    todos = referencias + wikidata

    con_coordenadas = sum(
        1
        for museo in todos
        if coordenadas_validas(
            museo.get("latitud"),
            museo.get("longitud")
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
