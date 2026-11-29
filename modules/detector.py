import pandas as pd


def detectar_problemas(comparaciones):
    """
    Detecta posibles problemas en los registros de museos.
    Los resultados son indicios que requieren revisión humana.
    """

    if comparaciones is None:
        return pd.DataFrame()

    if isinstance(comparaciones, list):
        comparaciones = pd.DataFrame(comparaciones)

    if not isinstance(comparaciones, pd.DataFrame):
        return pd.DataFrame()

    if comparaciones.empty:
        return pd.DataFrame()

    propuestas = []

    for _, museo in comparaciones.iterrows():

        nombre = museo.get("museo_referencia", "Sin nombre")
        qid = museo.get("qid", "")
        estado = str(museo.get("estado", ""))
        problemas = str(museo.get("problemas", ""))
        fuente = museo.get("fuente_externa", "")
        similitud = museo.get("similitud", 0)

        if pd.isna(nombre):
            nombre = "Sin nombre"

        if pd.isna(qid):
            qid = ""

        if pd.isna(fuente):
            fuente = ""

        try:
            similitud = float(similitud)
        except (ValueError, TypeError):
            similitud = 0

        # Caso 1: posible museo no encontrado
        if "Posible ausencia" in estado:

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
                "fuente": fuente,
                "similitud": similitud
            })

        # Caso 2: falta de coordenadas
        if "Sin coordenadas" in problemas:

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
                "fuente": fuente,
                "similitud": similitud
            })

        # Caso 3: falta de página web
        if "Sin página web" in problemas:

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
                "fuente": fuente,
                "similitud": similitud
            })

        # Caso 4: coincidencia dudosa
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
                "fuente": fuente,
                "similitud": similitud
            })

    return pd.DataFrame(propuestas)

