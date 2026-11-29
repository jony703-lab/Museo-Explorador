
import pandas as pd


def generar_analisis(propuestas):
    """
    Analiza las propuestas detectadas y genera
    un resumen comprensible para el usuario.
    """

    if isinstance(propuestas, list):
        propuestas = pd.DataFrame(propuestas)

    if propuestas is None or propuestas.empty:
        return {
            "total": 0,
            "resumen": "No se encontraron problemas para analizar.",
            "recomendaciones": []
        }

    total = len(propuestas)
    recomendaciones = []

    for _, fila in propuestas.iterrows():
        nombre = fila.get(
            "museo",
            fila.get("museo_referencia", "Museo sin nombre")
        )

        problema = fila.get(
            "problema",
            fila.get("tipo_problema", "Información pendiente")
        )

        justificacion = fila.get(
            "justificacion",
            fila.get("descripcion", "")
        )

        recomendaciones.append({
            "museo": nombre,
            "problema": problema,
            "justificacion": justificacion,
            "accion": (
                "Verificar la información con una fuente "
                "independiente antes de proponer cambios."
            )
        })

    resumen = (
        f"Se identificaron {total} posibles mejoras "
        "en los registros analizados. "
        "Los resultados requieren revisión humana "
        "antes de realizar cambios en Wikidata."
    )

    return {
        "total": total,
        "resumen": resumen,
        "recomendaciones": recomendaciones
    }

