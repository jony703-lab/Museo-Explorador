import requests

ENDPOINT = "https://query.wikidata.org/sparql"

def obtener_museos():

    consulta = """
    SELECT DISTINCT ?item ?itemLabel ?coord ?website
    WHERE {
        ?item wdt:P17 wd:Q7366.

        ?item wdt:P31/wdt:P279* wd:Q33506.

        OPTIONAL {
            ?item wdt:P625 ?coord.
        }

        OPTIONAL {
            ?item wdt:P856 ?website.
        }

        SERVICE wikibase:label {
            bd:serviceParam wikibase:language "es,en".
        }
    }
    LIMIT 200
    """

    encabezados = {
        "Accept": "application/sparql-results+json",
        "User-Agent": "MuseoDetectiveEcuador/0.1"
    }

    respuesta = requests.get(
        ENDPOINT,
        params={"query": consulta},
        headers=encabezados,
        timeout=60
    )

    respuesta.raise_for_status()

    resultados = respuesta.json()

    museos = []

    for registro in resultados["results"]["bindings"]:

        museos.append({
            "nombre": registro.get(
                "itemLabel", {}
            ).get("value", "Sin nombre"),

            "qid": registro["item"]["value"].split("/")[-1],

            "coordenadas": registro.get(
                "coord", {}
            ).get("value", None),

            "web": registro.get(
                "website", {}
            ).get("value", None)
        })

    return museos
