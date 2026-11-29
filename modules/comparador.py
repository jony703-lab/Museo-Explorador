
import re
import unicodedata
from difflib import SequenceMatcher

import pandas as pd


def normalizar_nombre(nombre):
    """
    Normaliza nombres para comparar aunque tengan
    diferencias de mayúsculas, tildes o puntuación.
    """

    if not nombre:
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
    """
    Calcula qué tan parecidos son dos nombres.
    El resultado va de 0 a 1.
    """

    a = normalizar_nombre(nombre1)
    b = normalizar_nombre(nombre2)

    if not a or not b:
        return 0

    return SequenceMatcher(None, a, b).ratio()


def comparar_museos(referencias, registros_wikidata):
    """
    Compara museos de referencia con registros de Wikidata.

    No declara que un museo no existe.
    Si no encuentra coincidencias, marca posible ausencia.
    """

    if isinstance(referencias, pd.DataFrame):
        referencias = referencias.to_dict("records")

    resultados = []

    for museo in referencias:

        nombre = museo.get("nombre", "")

        mejor_coincidencia = None
        mejor_puntaje = 0

        for registro in registros_wikidata:

            nombre_wikidata = registro.get("nombre", "")

            puntaje = similitud(
                nombre,
                nombre_wikidata
            )

            if puntaje > mejor_puntaje:
                mejor_puntaje = puntaje
                mejor_coincidencia = registro

        # Coincidencia suficientemente cercana
        if mejor_puntaje >= 0.86:

            coincidencia = mejor_coincidencia

            qid = coincidencia.get("qid", "")
            coordenadas = coincidencia.get("coordenadas")
            web = coincidencia.get("web")

            problemas = []

            if not coordenadas:
                problemas.append("Sin coordenadas")

            if not web:
                problemas.append("Sin página web")

            estado = (
                "Coincidencia encontrada"
                if not problemas
                else "Registro incompleto"
            )

            resultados.append({
                "museo_referencia": nombre,
                "museo_wikidata": coincidencia.get("nombre"),
                "qid": qid,
                "similitud": round(mejor_puntaje, 3),
                "estado": estado,
                "problemas": ", ".join(problemas),
                "fuente_externa": museo.get("url", ""),
                "fuente": museo.get("fuente", "")
            })

        else:

            resultados.append({
                "museo_referencia": nombre,
                "museo_wikidata": (
                    mejor_coincidencia.get("nombre")
                    if mejor_coincidencia
                    else ""
                ),
                "qid": (
                    mejor_coincidencia.get("qid", "")
                    if mejor_coincidencia
                    else ""
                ),
                "similitud": round(mejor_puntaje, 3),
                "estado": "Posible ausencia: investigar",
                "problemas": "No se encontró coincidencia segura",
                "fuente_externa": museo.get("url", ""),
                "fuente": museo.get("fuente", "")
            })

    return pd.DataFrame(resultados)
