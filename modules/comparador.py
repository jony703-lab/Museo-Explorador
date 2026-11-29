import re
import unicodedata
from difflib import SequenceMatcher

import pandas as pd


UMBRAL_SIMILITUD = 0.86

MAX_CANDIDATOS = 5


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
        letra
        for letra in nombre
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
        return 0.0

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
        obtener_valor(
            registro,
            "nombre_es",
            "nombre"
        ),
        obtener_valor(
            registro,
            "nombre_en"
        )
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

    Descarta un candidato solamente cuando existen
    valores explícitos y contradictorios.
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


def calcular_mejor_similitud(nombres_referencia, nombres_candidato):
    """Calcula la mejor similitud entre dos conjuntos de nombres."""

    if not nombres_referencia or not nombres_candidato:
        return 0.0

    return max(
        similitud(nombre_a, nombre_b)
        for nombre_a in nombres_referencia
        for nombre_b in nombres_candidato
    )


def comparar_museos(referencias, registros_wikidata):
    """
    Compara museos de referencia con registros de Wikidata.

    No asigna QID automáticamente.
    Las coincidencias son candidatos que requieren revisión humana.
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

        qid_propio = obtener_valor(
            museo,
            "qid"
        )

        fuente = obtener_valor(
            museo,
            "fuente_url",
            "url"
        )

        origen = obtener_valor(
            museo,
            "fuente",
            "origen_dato"
        )

        # Conservar identificaciones existentes.
        if qid_propio:

            resultados.append({
                "museo_referencia": nombre,
                "museo_wikidata": nombre,
                "qid": qid_propio,
                "similitud": 1.0,
                "estado": "Identificado en Wikidata",
                "problemas": "",
                "fuente_externa": fuente,
                "fuente": origen,
                "candidatos": []
            })

            continue

        nombres_referencia = obtener_nombres(museo)

        candidatos = []

        for registro in registros_wikidata:

            qid_candidato = obtener_valor(
                registro,
                "qid"
            )

            # No comparar contra una entidad ya asignada
            # a otro museo del inventario.
            if (
                qid_candidato
                and str(qid_candidato).strip()
                in qids_conocidos
            ):
                continue

            if localidad_incompatible(museo, registro):
                continue

            nombres_candidato = obtener_nombres(registro)

            if not nombres_candidato:
                continue

            puntaje = calcular_mejor_similitud(
                nombres_referencia,
                nombres_candidato
            )

            if puntaje <= 0:
                continue

            candidatos.append({
                "nombre": obtener_valor(
                    registro,
                    "nombre_es",
                    "nombre"
                ),
                "qid_candidato": qid_candidato,
                "similitud": round(puntaje, 3),
                "url_wikidata": obtener_valor(
                    registro,
                    "url_wikidata"
                ),
                "fuente": obtener_valor(
                    registro,
                    "fuente_url"
                )
            })

        # Ordenar los candidatos por similitud.
        candidatos.sort(
            key=lambda candidato: candidato["similitud"],
            reverse=True
        )

        candidatos = candidatos[:MAX_CANDIDATOS]

        if candidatos:

            mejor = candidatos[0]

            nombre_candidato = mejor["nombre"]
            mejor_puntaje = mejor["similitud"]

            # El QID del candidato se conserva separado.
            # Nunca se asigna al campo qid del museo local.
            qid_candidato = mejor["qid_candidato"]

            if mejor_puntaje == 1.0:

                estado = "Candidato por nombre exacto"

                problemas = (
                    "Coincidencia nominal exacta. "
                    "Verificar identidad, ubicación e institución."
                )

            elif mejor_puntaje >= UMBRAL_SIMILITUD:

                estado = "Candidato de alta similitud"

                problemas = (
                    "Existe una similitud elevada, pero no "
                    "demuestra que sea la misma institución."
                )

            else:

                estado = "Candidato de baja similitud"

                problemas = (
                    "Existe un nombre parecido, pero la "
                    "coincidencia es insuficiente."
                )

        else:

            nombre_candidato = ""
            mejor_puntaje = 0.0
            qid_candidato = ""

            estado = "Sin candidato encontrado"

            problemas = (
                "No se encontró una coincidencia entre "
                "los registros consultados. Esto no demuestra "
                "que el museo no exista en Wikidata."
            )

        resultados.append({
            "museo_referencia": nombre,
            "museo_wikidata": nombre_candidato,
            "qid": "",
            "qid_candidato": qid_candidato,
            "similitud": round(mejor_puntaje, 3),
            "estado": estado,
            "problemas": problemas,
            "fuente_externa": fuente,
            "fuente": origen,
            "candidatos": candidatos
        })

    return pd.DataFrame(resultados)

