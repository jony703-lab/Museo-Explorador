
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
    """Calcula la similitud entre dos nombres, de 0 a 1."""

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
    """Obtiene el nombre principal y sus denominaciones alternativas."""

    nombres = [
        obtener_valor(registro, "nombre_es", "nombre")
    ]

    alternativos = registro.get(
        "nombres_alternativos",
        []
    )

    if isinstance(alternativos, str):
        alternativos = [alternativos]

    if isinstance(alternativos, list):
        nombres.extend(alternativos)

    return {
        normalizar_nombre(nombre)
        for nombre in nombres
        if normalizar_nombre(nombre)
    }


def obtener_localidad(registro):
    """Extrae información geográfica disponible."""

    campos = (
        "canton",
        "municipio",
        "ciudad",
        "localidad",
        "parroquia",
        "location",
        "ubicacion",
        "ubicado_en"
    )

    valores = []

    for campo in campos:
        valor = obtener_valor(registro, campo)

        if valor:
            valores.append(normalizar_nombre(valor))

    return set(valores)


def localidad_incompatible(referencia, candidato):
    """
    Comprueba si las localidades conocidas son incompatibles.

    Si falta información geográfica, no supone que exista
    una coincidencia ni que exista una incompatibilidad.
    """

    localidad_referencia = obtener_localidad(referencia)
    localidad_candidato = obtener_localidad(candidato)

    if not localidad_referencia or not localidad_candidato:
        return False

    return localidad_referencia.isdisjoint(
        localidad_candidato
    )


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

    Una similitud de nombres no demuestra que dos museos
    sean la misma entidad.

    Las coincidencias requieren revisión humana.
    """

    referencias = convertir_registros(referencias)
    registros_wikidata = convertir_registros(
        registros_wikidata
    )

    resultados = []

    # QID que ya pertenecen a museos del inventario.
    # No deben proponerse como candidatos de otro museo.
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

        nombres_referencia = obtener_nombres(museo)

        # Si el museo ya tiene QID, no es necesario
        # buscarle otro registro como si estuviera ausente.
        if qid_propio:

            resultados.append({
                "museo_referencia": nombre,
                "museo_wikidata": nombre,
                "qid": qid_propio,
                "similitud": 1.0,
                "estado": "Ya identificado en Wikidata",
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

        mejor_coincidencia = None
        mejor_puntaje = 0
        coincidencia_exacta = None

        for registro in registros_wikidata:

            nombre_wikidata = obtener_valor(
                registro,
                "nombre_es",
                "nombre"
            )

            qid_candidato = obtener_valor(
                registro,
                "qid"
            )

            # No utilizar un QID que ya pertenece
            # a otro museo conocido del inventario.
            if qid_candidato and str(qid_candidato) in qids_conocidos:
                continue

            # Descartar candidatos con localidad conocida
            # incompatible con la localidad de referencia.
            if localidad_incompatible(museo, registro):
                continue

            nombres_candidato = obtener_nombres(registro)

            if not nombres_candidato:
                continue

            # Coincidencia exacta entre nombre principal
            # y denominaciones alternativas.
            nombres_iguales = (
                nombres_referencia & nombres_candidato
            )

            if nombres_iguales:
                coincidencia_exacta = registro
                mejor_puntaje = 1.0
                break

            # La similitud aproximada solo sirve para
            # mostrar candidatos que merecen investigación.
            puntaje = max(
                similitud(nombre_referencia, nombre_candidato)
                for nombre_referencia in nombres_referencia
                for nombre_candidato in nombres_candidato
            )

            if puntaje > mejor_puntaje:
                mejor_puntaje = puntaje
                mejor_coincidencia = registro

        if coincidencia_exacta:

            coincidencia = coincidencia_exacta

            qid = obtener_valor(coincidencia, "qid")

            nombre_wikidata = obtener_valor(
                coincidencia,
                "nombre_es",
                "nombre"
            )

            estado = (
                "Coincidencia nominal exacta "
                "pendiente de verificación"
            )

            problemas = (
                "Verificar ubicación, identidad y referencias."
            )

        elif mejor_coincidencia:

            coincidencia = mejor_coincidencia

            qid = obtener_valor(coincidencia, "qid")

            nombre_wikidata = obtener_valor(
                coincidencia,
                "nombre_es",
                "nombre"
            )

            estado = "Sin coincidencia clara"

            problemas = (
                "Nombre parecido, pero identidad no confirmada."
            )

        else:

            coincidencia = {}

            qid = ""
            nombre_wikidata = ""

            estado = "Sin coincidencia clara"

            problemas = (
                "No se encontró un registro que permita "
                "confirmar la identidad del museo."
            )

        resultados.append({
            "museo_referencia": nombre,
            "museo_wikidata": nombre_wikidata,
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

