
from pathlib import Path
import pandas as pd

# Ubicación del archivo de datos
RUTA_DATOS = (
    Path(__file__).resolve().parent.parent
    / "data"
    / "museos_referencia.csv"
)


def cargar_museos_referencia():
    """
    Carga los museos encontrados en fuentes externas.
    """

    if not RUTA_DATOS.exists():
        raise FileNotFoundError(
            "No se encontró data/museos_referencia.csv"
        )

    df = pd.read_csv(RUTA_DATOS)

    columnas = {
        "nombre",
        "ciudad",
        "provincia",
        "categoria",
        "fuente",
        "url",
        "estado"
    }

    faltantes = columnas - set(df.columns)

    if faltantes:
        raise ValueError(
            f"Faltan columnas: {', '.join(sorted(faltantes))}"
        )

    # Limpiar espacios y valores vacíos
    df["nombre"] = df["nombre"].fillna("").str.strip()
    df["fuente"] = df["fuente"].fillna("").str.strip()
    df["url"] = df["url"].fillna("").str.strip()

    # Identificar registros sin página web
    df["tiene_url"] = df["url"] != ""

    return df


def obtener_resumen_fuentes():
    """
    Genera un resumen de los museos registrados.
    """

    museos = cargar_museos_referencia()

    return {
        "total": len(museos),
        "con_url": int(museos["tiene_url"].sum()),
        "sin_url": int((~museos["tiene_url"]).sum()),
        "museos": museos
    }
