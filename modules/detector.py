
import pandas as pd


ESTADO_NO_CONFIRMADO = "Funcionamiento no confirmado"

ESTADOS_VALIDOS = {
    "Abierto o en funcionamiento",
    "Ya no funciona como museo",
    "Cerrado temporalmente",
    "Cerrado permanentemente",
    "Funcionamiento no confirmado",
    "Estado histórico desconocido",
}

UMBRAL_SIMILITUD = 0.86


def valor_valido(valor):
    """Comprueba si un dato contiene información utilizable."""

    if valor is None:
        return False

    try:
        if pd.isna(valor):
            return False
    except (TypeError, ValueError):
        pass

    return str(valor).strip() != ""


def convertir_registros(datos):
    """Convierte listas o DataFrames en diccionarios."""

    if datos is None:
        return []

    if isinstance(datos, pd.DataFrame):
        return datos.to_dict("records")

    if isinstance(datos, list):
        return [
            registro
            for registro in datos
            if isinstance(registro, dict)
        ]

    return []


def coordenadas_validas(latitud, longitud):
    """Comprueba que las coordenadas geográficas sean válidas."""

    if not valor_valido(latitud) or not valor_valido(longitud):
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


def obtener_valor(museo, *campos):
    """Obtiene el primer campo disponible."""

    for campo in campos:
        valor = museo.get(campo)

        if valor_valido(valor):
            return valor

    return ""


def detectar_problemas(comparaciones):
    """
    Detecta problemas en la comparación de museos.

    Los hallazgos son indicios que requieren revisión humana.
    """

    registros = convertir_registros(comparaciones)

    if not registros:
        return pd.DataFrame()

    propuestas = []

    for museo in registros:

        nombre = obtener_valor(
            museo,
            "museo_referencia",
            "nombre",
        ) or "Sin nombre"

        qid = obtener_valor(museo, "qid")
        estado = str(museo.get("estado", ""))
        problemas = str(museo.get("problemas", ""))

        fuente = obtener_valor(
            museo,
            "fuente_externa",
            "fuente",
        )

        similitud = museo.get("similitud")

        try:
            similitud = float(similitud)
        except (ValueError, TypeError):
            similitud = None

        # Museos sin identificación confirmada.
        if (
            not valor_valido(qid)
            and estado in {
                "Sin candidato encontrado",
                "Sin coincidencia",
                "Posible ausencia",
            }
        ):
            propuestas.append({
                "museo": nombre,
                "qid": "",
                "tipo": "Posible elemento sin identificar",
                "prioridad": "Alta",
                "hallazgo": (
                    "No se encontró una coincidencia entre los "
                    "registros consultados. Esto no demuestra "
                    "que el museo no exista en Wikidata."
                ),
                "accion": (
                    "Buscar otras denominaciones, revisar fuentes "
                    "y comprobar si existe una entidad equivalente."
                ),
                "fuente": fuente,
                "similitud": similitud,
            })

        # Candidatos que requieren revisión.
        if estado in {
            "Candidato por nombre exacto",
            "Candidato de alta similitud",
        }:
            propuestas.append({
                "museo": nombre,
                "qid": "",
                "tipo": "Candidato pendiente de verificación",
                "prioridad": "Alta",
                "hallazgo": (
                    "Se encontró un posible registro relacionado, "
                    "pero todavía no se ha confirmado su identidad."
                ),
                "accion": (
                    "Comparar dirección, institución, historia "
                    "y fuentes antes de confirmar la relación."
                ),
                "fuente": fuente,
                "similitud": similitud,
            })

        if "Sin coordenadas" in problemas:
            propuestas.append({
                "museo": nombre,
                "qid": qid,
                "tipo": "Dato geográfico faltante",
                "prioridad": "Media",
                "hallazgo": (
                    "El registro no tiene coordenadas completas."
                ),
                "accion": (
                    "Investigar su ubicación y verificar una "
                    "fuente fiable antes de proponer coordenadas."
                ),
                "fuente": fuente,
                "similitud": similitud,
            })

        if "Sin página web" in problemas:
            propuestas.append({
                "museo": nombre,
                "qid": qid,
                "tipo": "Página web faltante",
                "prioridad": "Baja",
                "hallazgo": (
                    "El registro no tiene una página web registrada."
                ),
                "accion": (
                    "Buscar una página institucional u otra "
                    "fuente independiente."
                ),
                "fuente": fuente,
                "similitud": similitud,
            })

        if (
            similitud is not None
            and 0 < similitud < UMBRAL_SIMILITUD
        ):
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
                "similitud": similitud,
            })

    return pd.DataFrame(propuestas)


def detectar_estado_funcionamiento(museos):
    """
    Analiza el estado de funcionamiento de los museos.

    No confirma cierres automáticamente.
    """

    registros = convertir_registros(museos)

    if not registros:
        return pd.DataFrame()

    resultados = []

    for museo in registros:

        nombre = obtener_valor(
            museo,
            "nombre_es",
            "nombre",
        ) or "Sin nombre"

        estado = obtener_valor(
            museo,
            "estado_funcionamiento",
        ) or ESTADO_NO_CONFIRMADO

        observaciones = obtener_valor(
            museo,
            "observaciones",
        ) or "No existen observaciones registradas."

        evidencia = obtener_valor(
            museo,
            "evidencia_estado",
        ) or "Sin evidencia específica registrada."

        fuente = obtener_valor(
            museo,
            "fuente_estado_url",
            "fuente_url",
            "url_fuente",
        )

        if estado not in ESTADOS_VALIDOS:
            estado = ESTADO_NO_CONFIRMADO

        if estado == "Ya no funciona como museo":

            prioridad = "Alta"

            hallazgo = (
                "La información registrada indica que el espacio "
                "ya no funciona como museo. Esto no significa "
                "necesariamente que el inmueble esté cerrado."
            )

            accion = (
                "Investigar el cambio de uso y buscar evidencia "
                "documental que confirme esta situación."
            )

        elif estado == "Cerrado permanentemente":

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
                "Investigar la fecha de reapertura y comprobar "
                "si el museo volvió a funcionar."
            )

        elif estado == ESTADO_NO_CONFIRMADO:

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
                "sobre su funcionamiento histórico o actual."
            )

            accion = (
                "Investigar antecedentes, cambios institucionales "
                "y estado actual."
            )

        else:

            prioridad = "Baja"

            hallazgo = (
                "El museo figura como abierto o en funcionamiento. "
                "La vigencia de este dato debe verificarse."
            )

            accion = (
                "Comprobar horarios, atención al público "
                "y fuentes institucionales."
            )

        resultados.append({
            "museo": nombre,
            "qid": museo.get("qid") or "",
            "estado_funcionamiento": estado,
            "prioridad": prioridad,
            "hallazgo": hallazgo,
            "accion": accion,
            "observaciones": observaciones,
            "evidencia": evidencia,
            "fuente": fuente,
            "estado_identificacion": museo.get(
                "estado_identificacion",
                "Sin información",
            ),
        })

    return pd.DataFrame(resultados)


def detectar_informacion_faltante(museos):
    """
    Detecta campos importantes que faltan en los registros.

    Un campo vacío representa información pendiente,
    no una prueba de inexistencia.
    """

    registros = convertir_registros(museos)

    if not registros:
        return pd.DataFrame()

    resultados = []

    campos = {
        "qid": "Identificador Wikidata",
        "direccion": "Dirección",
        "website": "Página web",
        "fuente_url": "Fuente documental",
    }

    for museo in registros:

        nombre = obtener_valor(
            museo,
            "nombre_es",
            "nombre",
        ) or "Sin nombre"

        faltantes = []

        for campo, etiqueta in campos.items():

            valor = obtener_valor(museo, campo)

            # Compatibilidad entre nombres de columnas.
            if campo == "website" and not valor_valido(valor):
                valor = obtener_valor(museo, "web")

            if campo == "fuente_url" and not valor_valido(valor):
                valor = obtener_valor(museo, "url_fuente")

            if campo == "qid" and not valor_valido(valor):
                faltantes.append(etiqueta)

            elif not valor_valido(valor):
                faltantes.append(etiqueta)

        institucion = obtener_valor(
            museo,
            "institucion_relacionada",
            "institucion",
        )

        if not valor_valido(institucion):
            faltantes.append("Institución relacionada")

        latitud = museo.get("latitud")
        longitud = museo.get("longitud")

        if not coordenadas_validas(latitud, longitud):
            faltantes.append("Coordenadas geográficas")

        if not faltantes:
            continue

        campos_geograficos = (
            "Coordenadas geográficas" in faltantes
            or "Dirección" in faltantes
        )

        resultados.append({
            "museo": nombre,
            "qid": museo.get("qid") or "",
            "campos_faltantes": ", ".join(faltantes),
            "cantidad_faltantes": len(faltantes),
            "prioridad": (
                "Alta" if campos_geograficos else "Media"
            ),
            "estado_funcionamiento": museo.get(
                "estado_funcionamiento",
                ESTADO_NO_CONFIRMADO,
            ),
            "observacion": (
                "Información pendiente de investigación. "
                "No implica que el museo esté cerrado."
            ),
        })

    return pd.DataFrame(resultados)
