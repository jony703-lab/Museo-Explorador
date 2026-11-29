import pandas as pd


ACCIONES_POR_PROBLEMA = {
    "qid": (
        "Buscar la entidad correspondiente en Wikidata "
        "y comprobar su identidad antes de proponer una asociación."
    ),
    "coordenadas": (
        "Contrastar la ubicación con mapas, fuentes institucionales "
        "y referencias geográficas."
    ),
    "url": (
        "Localizar una fuente documental o institucional "
        "que permita verificar la información."
    ),
    "nombre": (
        "Comprobar el nombre oficial y sus posibles "
        "denominaciones alternativas."
    ),
    "estado": (
        "Consultar fuentes recientes y verificar si el museo "
        "continúa funcionando como institución museística."
    ),
    "fuente": (
        "Buscar una fuente verificable y registrar su procedencia."
    ),
    "similitud": (
        "Revisar manualmente los candidatos y comprobar "
        "que correspondan a la misma institución."
    ),
    "default": (
        "Verificar la información con una fuente independiente "
        "antes de proponer cambios."
    )
}


def convertir_dataframe(propuestas):
    """Convierte los datos recibidos en un DataFrame."""

    if propuestas is None:
        return pd.DataFrame()

    if isinstance(propuestas, pd.DataFrame):
        return propuestas.copy()

    if isinstance(propuestas, list):
        return pd.DataFrame(propuestas)

    return pd.DataFrame()


def obtener_valor(fila, *campos):
    """Obtiene el primer valor disponible de una fila."""

    for campo in campos:

        valor = fila.get(campo, "")

        if valor is None:
            continue

        try:
            if pd.isna(valor):
                continue
        except (TypeError, ValueError):
            pass

        if str(valor).strip():
            return str(valor).strip()

    return ""


def identificar_categoria(problema):
    """Identifica la categoría de un problema."""

    texto = str(problema).lower()

    categorias = {
        "qid": ("qid", "identificador", "wikidata"),
        "coordenadas": ("coordenada", "latitud", "longitud", "ubicación"),
        "url": ("url", "enlace", "sitio web", "página web"),
        "nombre": ("nombre", "denominación"),
        "estado": ("funcionamiento", "cerrado", "abierto", "estado"),
        "fuente": ("fuente", "referencia", "evidencia"),
        "similitud": ("similitud", "coincidencia", "candidato")
    }

    for categoria, palabras in categorias.items():

        if any(palabra in texto for palabra in palabras):
            return categoria

    return "default"


def obtener_prioridad(categoria):
    """Asigna prioridad orientativa según el tipo de problema."""

    prioridades = {
        "qid": "Media",
        "coordenadas": "Alta",
        "url": "Media",
        "nombre": "Media",
        "estado": "Alta",
        "fuente": "Alta",
        "similitud": "Media",
        "default": "Media"
    }

    return prioridades.get(categoria, "Media")


def generar_analisis(propuestas):
    """
    Analiza los hallazgos y genera recomendaciones.

    No confirma problemas ni realiza cambios automáticos
    en Wikidata.
    """

    propuestas = convertir_dataframe(propuestas)

    if propuestas.empty:

        return {
            "total": 0,
            "resumen": (
                "No se encontraron problemas para analizar."
            ),
            "recomendaciones": [],
            "prioridades": {
                "Alta": 0,
                "Media": 0,
                "Baja": 0
            }
        }

    recomendaciones = []

    for _, fila in propuestas.iterrows():

        nombre = obtener_valor(
            fila,
            "museo",
            "museo_referencia",
            "nombre"
        ) or "Museo sin nombre"

        problema = obtener_valor(
            fila,
            "problema",
            "tipo_problema",
            "estado"
        ) or "Información pendiente"

        justificacion = obtener_valor(
            fila,
            "justificacion",
            "descripcion",
            "problemas"
        ) or "Se requiere revisar la información disponible."

        categoria = identificar_categoria(problema)

        accion = ACCIONES_POR_PROBLEMA[categoria]

        prioridad = obtener_prioridad(categoria)

        recomendaciones.append({
            "museo": nombre,
            "problema": problema,
            "categoria": categoria,
            "prioridad": prioridad,
            "justificacion": justificacion,
            "accion": accion,
            "requiere_revision_humana": True
        })

    prioridades = {
        "Alta": sum(
            r["prioridad"] == "Alta"
            for r in recomendaciones
        ),
        "Media": sum(
            r["prioridad"] == "Media"
            for r in recomendaciones
        ),
        "Baja": sum(
            r["prioridad"] == "Baja"
            for r in recomendaciones
        )
    }

    total = len(recomendaciones)

    resumen = (
        f"Se analizaron {total} posibles hallazgos. "
        f"{prioridades['Alta']} tienen prioridad alta y "
        f"{prioridades['Media']} prioridad media. "
        "Todos requieren revisión humana y verificación "
        "con fuentes antes de realizar cambios en Wikidata."
    )

    return {
        "total": total,
        "resumen": resumen,
        "prioridades": prioridades,
        "recomendaciones": recomendaciones
    }

