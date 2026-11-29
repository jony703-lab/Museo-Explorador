import re
import unicodedata
from difflib import SequenceMatcher

import pandas as pd


def normalizar_nombre(nombre):
    """Normaliza nombres para facilitar su comparación."""

    if nombre is None or pd.isna(nombre):
        return ""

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

        if isinstance(valor, float) and pd.isna(valor):
            continue

        if str(valor).strip():
            return valor

    return ""


def comparar_museos(referencias, registros_wikidata):
    """
    Compara museos de referencia con registros de Wikidata.
    Las coincidencias son aproximadas y requieren revisión humana.
    """

    if isinstance(referencias, pd.DataFrame):
        referencias = referencias.to_dict("records")

    if isinstance(registros_wikidata, pd.DataFrame):
        registros_wikidata = registros_wikidata.to_dict("records")

    resultados = []

    for museo in referencias:

        nombre = obtener_valor(
            museo, "nombre_es", "nombre"
        )

        mejor_coincidencia = None
        mejor_puntaje = 0

        for registro in registros_wikidata:

            nombre_wikidata = obtener_valor(
                registro, "nombre_es", "nombre"
            )

            puntaje = similitud(nombre, nombre_wikidata)

            if puntaje > mejor_puntaje:
                mejor_puntaje = puntaje
                mejor_coincidencia = registro

        if mejor_coincidencia and mejor_puntaje >= 0.86:

            coincidencia = mejor_coincidencia

            qid = obtener_valor(coincidencia, "qid")

            coordenadas = obtener_valor(
                coincidencia, "coordenadas"
            )

            latitud = obtener_valor(
                coincidencia, "latitud"
            )

            longitud = obtener_valor(
                coincidencia, "longitud"
            )

            tiene_coordenadas = bool(coordenadas) or (
                latitud != "" and longitud != ""
            )

            web = obtener_valor(
                coincidencia, "website", "web"
            )

            problemas = []

            if not tiene_coordenadas:
                problemas.append("Sin coordenadas")

            if not web:
                problemas.append("Sin página web")

            estado = (
                "Coincidencia encontrada"
                if not problemas
                else "Registro incompleto"
            )

            nombre_wikidata = obtener_valor(
                coincidencia, "nombre_es", "nombre"
            )

        else:

            coincidencia = mejor_coincidencia or {}

            qid = obtener_valor(coincidencia, "qid")

            nombre_wikidata = obtener_valor(
                coincidencia, "nombre_es", "nombre"
            )

            problemas = [
                "No se encontró coincidencia segura"
            ]

            estado = "Posible ausencia: investigar"

        resultados.append({
            "museo_referencia": nombre,
            "museo_wikidata": nombre_wikidata,
            "qid": qid,
            "similitud": round(mejor_puntaje, 3),
            "estado": estado,
            "problemas": ", ".join(problemas),
            "fuente_externa": obtener_valor(
                museo, "fuente_url", "url"
            ),
            "fuente": obtener_valor(
                museo, "fuente", "origen_dato"
            )
        })

    return pd.DataFrame(resultados)
