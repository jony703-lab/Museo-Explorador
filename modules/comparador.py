
import re
import unicodedata
from difflib import SequenceMatcher

import pandas as pd


UMBRAL_SIMILITUD = 0.86


def normalizar_nombre(nombre):
    """Normaliza nombres para facilitar su comparación."""

    if nombre is None:
        return ""

    try:
        if pd.isna(nombre):
            return ""
    except (TypeError, ValueError):
        pass

    nombre = str(nombre).lower().strip()
    nombre = unicodedata.normalize("NFD", nombre)

    nombre = "".join(
        letra for letra in nombre
        if unicodedata.category(letra) != "Mn"
    )

    nombre = re.sub(r"[^a-z0-9 ]", " ", nombre)
    nombre = re.sub(r"\s+", " ", nombre)

    return nombre.strip()


def similitud(nombre1, nombre2):
    """Calcula la similitud entre dos nombres."""

    a = normalizar_nombre(nombre1)
    b = normalizar_nombre(nombre2)

    if not a or not b:
        return 0

    return SequenceMatcher(None, a, b).ratio()


def obtener_valor(registro, *campos):
    """Obtiene el primer campo disponible y no vacío."""

    for campo in campos:
        valor = registro.get(campo)

        if valor is None:
            continue

        try:
            if pd.isna(valor):
                continue
        except (TypeError, ValueError):
            pass

        if str(valor).strip():
            return valor

    return ""


def obtener_nombres(registro):
    """Obtiene el nombre principal y sus nombres alternativos."""

    nombres = [
        obtener_valor(registro, "nombre_es", "nombre")
    ]

    alternativos = registro.get(
        "nombres_alternativos",
        []
    )

    if isinstance(alternativos, str):
        alternativos = [alternativos]

    if isinstance(alternativos, (list, tuple, set)):
        nombres.extend(alternativos)

    return {
        normalizar_nombre(nombre)
        for nombre in nombres
        if normalizar_nombre(nombre)
    }


def localidad_incompatible(referencia, candidato):
    """
    Compara campos geográficos equivalentes.

    Solo descarta un candidato cuando ambos registros
    contienen un valor explícito y contradictorio
    para el mismo campo geográfico.
    """

    campos = (
        "pais",
        "provincia",
        "canton",
        "municipio",
        "ciudad",
        "localidad"
    )

    for campo in campos:
        valor_referencia = normalizar_nombre(
            obtener_valor(referencia, campo)
        )

        valor_candidato = normalizar_nombre(
            obtener_valor(candidato, campo)
        )

        if (
            valor_referencia
            and valor_candidato
            and valor_referencia != valor_candidato
        ):
            return True

    return False


def convertir_registros(datos):
    """Convierte listas o DataFrames en listas de diccionarios."""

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


def comparar_museos(referencias, registros_wikidata):
    """
    Compara museos de referencia con registros de Wikidata.

    No asigna QID automáticamente por coincidencia de nombres.
    Toda posible identificación requiere revisión humana.
    """

    referencias = convertir_registros(referencias)

    registros_wikidata = convertir_registros(
        registros_wikidata
    )

    resultados = []

    qids_conocidos = {
        str(obtener_valor(museo, "qid")).strip()
        for museo in referencias
        if obtener_valor(museo, "qid")
    }

    for museo in referencias:

        nombre = obtener_valor(
            museo,
            "nombre_es",
            "nombre"
        ) or "Sin nombre"

        qid_propio = obtener_valor(museo, "qid")

        # Los QID previamente identificados se conservan.
        if qid_propio:

            resultados.append({
                "museo_referencia": nombre,
                "museo_wikidata": nombre,
                "qid": qid_propio,
                "similitud": 1.0,
                "estado": "Identificado en Wikidata",
                "problemas": "",
                "fuente_externa": obtener_valor(
                    museo,
                    "fuente_url",
                    "url"
                ),
                "fuente": obtener_valor(
                    museo,
                    "fuente",
                    "origen_dato"
                )
            })

            continue

        nombres_referencia = obtener_nombres(museo)

        mejor_coincidencia = None
        mejor_puntaje = 0
        coincidencia_exacta = False

        for registro in registros_wikidata:

            qid_candidato = obtener_valor(
                registro,
                "qid"
            )

            if (
                qid_candidato
                and str(qid_candidato).strip() in qids_conocidos
            ):
                continue

            if localidad_incompatible(museo, registro):
                continue

            nombres_candidato = obtener_nombres(registro)

            if not nombres_candidato:
                continue

            # La coincidencia exacta solo genera un candidato.
            if nombres_referencia & nombres_candidato:

                mejor_coincidencia = registro
                mejor_puntaje = 1.0
                coincidencia_exacta = True
                break

            puntaje = max(
                similitud(nombre_a, nombre_b)
                for nombre_a in nombres_referencia
                for nombre_b in nombres_candidato
            )

            if puntaje > mejor_puntaje:
                mejor_puntaje = puntaje
                mejor_coincidencia = registro

        if mejor_coincidencia:

            nombre_candidato = obtener_valor(
                mejor_coincidencia,
                "nombre_es",
                "nombre"
            )

            # No se presenta el QID como una identificación.
            qid = ""

            if coincidencia_exacta:

                estado = "Candidato por nombre exacto"

                problemas = (
                    "Coincidencia nominal. Verificar identidad, "
                    "ubicación y referencias antes de asociar."
                )

            elif mejor_puntaje >= UMBRAL_SIMILITUD:

                estado = "Candidato de alta similitud"

                problemas = (
                    "Similitud elevada, pero no demuestra "
                    "que sea la misma institución."
                )

            else:

                estado = "Candidato de baja similitud"

                problemas = (
                    "Nombre parecido. No existe identificación "
                    "confirmada."
                )

        else:

            nombre_candidato = ""
            qid = ""
            mejor_puntaje = 0

            estado = "Sin candidato encontrado"

            problemas = (
                "No se encontró un registro que permita "
                "proponer una identificación."
            )

        resultados.append({
            "museo_referencia": nombre,
            "museo_wikidata": nombre_candidato,
            "qid": qid,
            "similitud": round(mejor_puntaje, 3),
            "estado": estado,
            "problemas": problemas,
            "fuente_externa": obtener_valor(
                museo,
                "fuente_url",
                "url"
            ),
            "fuente": obtener_valor(
                museo,
                "fuente",
                "origen_dato"
            )
        })

    return pd.DataFrame(resultados)

