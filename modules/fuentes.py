from pathlib import Path

import pandas as pd


RUTA_DATOS = (
    Path(__file__).resolve().parent.parent
    / "data"
    / "museos_referencia.csv"
)


COLUMNAS_OBLIGATORIAS = {
    "nombre",
    "ciudad",
    "provincia",
    "categoria",
    "fuente",
    "url",
    "estado"
}


COLUMNAS_TEXTO = [
    "id",
    "nombre",
    "ciudad",
    "provincia",
    "categoria",
    "fuente",
    "url",
    "estado",
    "qid",
    "direccion",
    "observaciones"
]


def cargar_museos_referencia():
    """
    Carga y valida los museos del archivo CSV.

    Conserva las columnas adicionales del archivo
    para no perder información del inventario.
    """

    if not RUTA_DATOS.exists():
        raise FileNotFoundError(
            "No se encontró data/museos_referencia.csv. "
            "Comprueba que exista la carpeta data."
        )

    try:
        df = pd.read_csv(
            RUTA_DATOS,
            encoding="utf-8-sig",
            dtype=str,
            keep_default_na=False
        )

    except pd.errors.EmptyDataError:
        raise ValueError(
            "El archivo museos_referencia.csv está vacío."
        )

    except pd.errors.ParserError as error:
        raise ValueError(
            "No se pudo interpretar el CSV. "
            "Comprueba que todas las filas tengan "
            "el mismo número de columnas."
        ) from error

    # Limpiar nombres de columnas.
    df.columns = (
        df.columns
        .str.strip()
        .str.lower()
    )

    # Comprobar columnas obligatorias.
    faltantes = COLUMNAS_OBLIGATORIAS - set(df.columns)

    if faltantes:
        raise ValueError(
            "Faltan columnas obligatorias en el CSV: "
            + ", ".join(sorted(faltantes))
        )

    # Limpiar las columnas de texto disponibles.
    for columna in COLUMNAS_TEXTO:

        if columna in df.columns:
            df[columna] = (
                df[columna]
                .fillna("")
                .astype(str)
                .str.strip()
            )

    # Normalizar campos numéricos.
    for columna in ("latitud", "longitud"):

        if columna in df.columns:

            df[columna] = pd.to_numeric(
                df[columna].replace("", pd.NA),
                errors="coerce"
            )

    # Identificar información disponible.
    df["tiene_url"] = df["url"].str.strip() != ""

    df["nombre_valido"] = (
        df["nombre"].str.strip() != ""
    )

    if "qid" in df.columns:
        df["tiene_qid"] = df["qid"].str.strip() != ""
    else:
        df["tiene_qid"] = False

    if "latitud" in df.columns and "longitud" in df.columns:

        df["tiene_coordenadas"] = (
            df["latitud"].notna()
            & df["longitud"].notna()
            & df["latitud"].between(-90, 90)
            & df["longitud"].between(-180, 180)
        )

    else:
        df["tiene_coordenadas"] = False

    # Identificar registros sin nombre.
    df["registro_incompleto"] = ~df["nombre_valido"]

    return df


def obtener_resumen_fuentes():
    """
    Genera estadísticas del inventario de referencia.
    """

    museos = cargar_museos_referencia()

    return {
        "total": len(museos),
        "con_url": int(museos["tiene_url"].sum()),
        "sin_url": int((~museos["tiene_url"]).sum()),
        "con_nombre": int(museos["nombre_valido"].sum()),
        "sin_nombre": int(museos["registro_incompleto"].sum()),
        "con_qid": int(museos["tiene_qid"].sum()),
        "sin_qid": int((~museos["tiene_qid"]).sum()),
        "con_coordenadas": int(
            museos["tiene_coordenadas"].sum()
        ),
        "sin_coordenadas": int(
            (~museos["tiene_coordenadas"]).sum()
        ),
        "museos": museos
    }
