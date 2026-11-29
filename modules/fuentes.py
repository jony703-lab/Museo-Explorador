from pathlib import Path
import pandas as pd

# Ubicación del archivo CSV
RUTA_DATOS = (
    Path(__file__).resolve().parent.parent
    / "data"
    / "museos_referencia.csv"
)


def cargar_museos_referencia():
    """
    Carga museos identificados en fuentes externas.
    """

    if not RUTA_DATOS.exists():
        raise FileNotFoundError(
            "No se encontró data/museos_referencia.csv. "
            "Comprueba que exista la carpeta data."
        )

    df = pd.read_csv(RUTA_DATOS, encoding="utf-8-sig")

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
            f"Faltan columnas en el CSV: "
            f"{', '.join(sorted(faltantes))}"
        )

    # Limpiar los campos de texto
    for columna in columnas:
        df[columna] = (
            df[columna]
            .fillna("")
            .astype(str)
            .str.strip()
        )

    # Identificar registros con URL disponible
    df["tiene_url"] = df["url"] != ""

    # Identificar registros sin nombre
    df["nombre_valido"] = df["nombre"] != ""

    return df


def obtener_resumen_fuentes():
    """
    Genera estadísticas de los museos de referencia.
    """

    museos = cargar_museos_referencia()

    return {
        "total": len(museos),
        "con_url": int(museos["tiene_url"].sum()),
        "sin_url": int((~museos["tiene_url"]).sum()),
        "con_nombre": int(museos["nombre_valido"].sum()),
        "museos": museos
    }
