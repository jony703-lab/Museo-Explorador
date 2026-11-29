
import pandas as pd


def detectar_problemas(comparaciones):
    """
    Analiza las comparaciones y detecta problemas
    en los registros de museos.
    """

    if isinstance(comparaciones, list):
        comparaciones = pd.DataFrame(comparaciones)

    if comparaciones.empty:
        return pd.DataFrame()

    propuestas = []

    for _, museo in comparaciones.iterrows():

        nombre = museo.get("museo_referencia", "Sin nombre")
        qid = museo.get("qid", "")
        estado = museo.get("estado", "")
        problemas = museo.get("problemas", "")
        similitud = museo.get("similitud", 0)

        # Caso 1: posible museo no encontrado
        if "Posible ausencia" in str(estado):

            propuestas.append({
                "museo": nombre,
                "qid": "",
                "tipo": "Posible elemento ausente",
                "prioridad": "Alta",
                "hallazgo": (
                    "No se encontró una coincidencia segura "
                    "en los registros consultados."
                ),
                "accion": (
                    "Buscar otras denominaciones y comprobar "
                    "si el museo ya tiene un elemento en Wikidata."
                ),
                "similitud": similitud
            })

        # Caso 2: museo registrado sin coordenadas
        if "Sin coordenadas" in str(problemas):

            propuestas.append({
                "museo": nombre,
                "qid": qid,
                "tipo": "Dato geográfico faltante",
                "prioridad": "Media",
                "hallazgo": "El registro no tiene coordenadas.",
                "accion": (
                    "Investigar su ubicación y verificar "
                    "una fuente fiable antes de proponerla."
                ),
                "similitud": similitud
            })

        # Caso 3: museo sin página web
        if "Sin página web" in str(problemas):

            propuestas.append({
                "museo": nombre,
                "qid": qid,
                "tipo": "Página web faltante",
                "prioridad": "Baja",
                "hallazgo": "El registro no tiene página web.",
                "accion": (
                    "Buscar una página institucional u otra "
                    "fuente independiente. No inventar una URL."
                ),
                "similitud": similitud
            })

        # Caso 4: coincidencia que requiere revisión
        if 0 < similitud < 0.86:

            propuestas.append({
                "museo": nombre,
                "qid": qid,
                "tipo": "Coincidencia dudosa",
                "prioridad": "Media",
                "hallazgo": (
                    "Existe un registro con nombre parecido, "
                    "pero no alcanza el umbral de coincidencia."
                ),
                "accion": (
                    "Revisar nombres alternativos, ubicación "
                    "y fuentes antes de relacionar los registros."
                ),
                "similitud": similitud
            })

    return pd.DataFrame(propuestas)
