
import pandas as pd


def valor_valido(valor):
    if valor is None:
        return False

    try:
        if pd.isna(valor):
            return False
    except (TypeError, ValueError):
        pass

    return str(valor).strip() != ""


def detectar_problemas(comparaciones):
    """
    Detecta problemas en la comparación de museos.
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

        if not valor_valido(nombre):
            nombre = "Sin nombre"

        if not valor_valido(qid):
            qid = ""

        if not valor_valido(fuente):
            fuente = ""

        try:
            similitud = float(similitud)
        except (ValueError, TypeError):
            similitud = 0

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

        if "Sin página web" in problemas:
            propuestas.append({
                "museo": nombre,
                "qid": qid,
                "tipo": "Página web faltante",
                "prioridad": "Baja",
                "hallazgo": "El registro no tiene página web.",
                "accion": (
                    "Buscar una página institucional u otra "
                    "fuente independiente."
                ),
                "fuente": fuente,
                "similitud": similitud
            })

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


def detectar_estado_funcionamiento(museos):
    """
    Analiza el estado de funcionamiento de los museos.

    No confirma cierres automáticamente.
    Las noticias y observaciones se presentan como indicios.
    """

    if museos is None:
        return pd.DataFrame()

    if isinstance(museos, pd.DataFrame):
        registros = museos.to_dict("records")

    elif isinstance(museos, list):
        registros = museos

    else:
        return pd.DataFrame()

    resultados = []

    for museo in registros:

        if not isinstance(museo, dict):
            continue

        nombre = museo.get(
            "nombre_es",
            museo.get("nombre", "Sin nombre")
        )

        estado = museo.get(
            "estado_funcionamiento",
            "Funcionamiento no confirmado"
        )

        observaciones = museo.get("observaciones", "")
        evidencia = museo.get("evidencia_estado", "")
        fuente = museo.get("fuente_estado_url", "")

        if not valor_valido(nombre):
            nombre = "Sin nombre"

        if not valor_valido(estado):
            estado = "Funcionamiento no confirmado"

        if not valor_valido(observaciones):
            observaciones = "No existen observaciones registradas."

        if not valor_valido(evidencia):
            evidencia = "Sin evidencia específica registrada."

        if not valor_valido(fuente):
            fuente = ""

        if estado == "Cerrado permanentemente":
            prioridad = "Alta"
            hallazgo = (
                "El registro indica un cierre permanente. "
                "Debe comprobarse mediante evidencia actual."
            )
            accion = (
                "Verificar el cierre con una fuente institucional "
                "o documental antes de actualizar Wikidata."
            )

        elif estado == "Cerrado temporalmente":
            prioridad = "Alta"
            hallazgo = (
                "Existe un indicio de cierre temporal."
            )
            accion = (
                "Investigar la fecha de reapertura y "
                "comprobar si el museo volvió a funcionar."
            )

        elif estado == "Funcionamiento no confirmado":
            prioridad = "Media"
            hallazgo = (
                "No se ha confirmado si el museo atiende "
                "actualmente al público."
            )
            accion = (
                "Buscar horarios vigentes, comunicados "
                "institucionales o información de contacto."
            )

        elif estado == "Estado histórico desconocido":
            prioridad = "Baja"
            hallazgo = (
                "No se dispone de información suficiente "
                "sobre su funcionamiento."
            )
            accion = (
                "Investigar antecedentes y estado actual."
            )

        else:
            prioridad = "Baja"
            hallazgo = (
                "El museo figura como abierto o en funcionamiento. "
                "La vigencia de este dato debe verificarse."
            )
            accion = (
                "Comprobar horarios y atención al público."
            )

        resultados.append({
            "museo": nombre,
            "qid": museo.get("qid") or "",
            "estado_funcionamiento": estado,
            "prioridad": prioridad,
            "hallazgo": hallazgo,
            "observaciones": observaciones,
            "evidencia": evidencia,
            "fuente": fuente
        })

    return pd.DataFrame(resultados)


def detectar_informacion_faltante(museos):
    """
    Detecta campos importantes que faltan en los registros.
    """

    if museos is None:
        return pd.DataFrame()

    if isinstance(museos, pd.DataFrame):
        registros = museos.to_dict("records")

    elif isinstance(museos, list):
        registros = museos

    else:
        return pd.DataFrame()

    resultados = []

    campos = {
        "direccion": "Dirección",
        "latitud": "Latitud",
        "longitud": "Longitud",
        "website": "Página web",
        "institucion_relacionada": "Institución relacionada"
    }

    for museo in registros:

        if not isinstance(museo, dict):
            continue

        nombre = museo.get(
            "nombre_es",
            museo.get("nombre", "Sin nombre")
        )

        faltantes = []

        for campo, etiqueta in campos.items():
            if not valor_valido(museo.get(campo)):
                faltantes.append(etiqueta)

        if faltantes:
            resultados.append({
                "museo": nombre,
                "qid": museo.get("qid") or "",
                "campos_faltantes": ", ".join(faltantes),
                "cantidad_faltantes": len(faltantes),
                "prioridad": (
                    "Alta" if (
                        "Dirección" in faltantes
                        or "Latitud" in faltantes
                        or "Longitud" in faltantes
                    )
                    else "Media"
                )
            })

    return pd.DataFrame(resultados)

