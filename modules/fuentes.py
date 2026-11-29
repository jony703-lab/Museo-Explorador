from pathlib import Path

import pandas as pd


RUTA_DATOS = (
    Path(__file__).resolve().parent.parent
    / "data"
    / "museos_referencia.csv"
)


COLUMNAS_OBLIGATORIAS = [
    "id",
    "nombre",
    "ciudad",
    "provincia",
    "categoria",
    "fuente",
    "estado_verificacion",
]


COLUMNAS_TEXTO = [
    "id",
    "nombre",
    "nombre_en",
    "nombres_alternativos",
    "ciudad",
    "provincia",
    "parroquia",
    "categoria",
    "institucion",
    "direccion",
    "qid",
    "estado_verificacion",
    "estado_funcionamiento",
    "estado_reportado",
    "evidencia_estado",
    "fuente",
    "url_fuente",
    "fuente_coordenadas",
    "descripcion",
    "observaciones",
]


def cargar_museos_referencia():
    """
    Carga el inventario principal desde el CSV.

    El CSV es la fuente de verdad de los museos locales.
    No se generan registros automáticamente desde Wikidata.
    """

    if not RUTA_DATOS.exists():
        raise FileNotFoundError(
            f"No se encontró el inventario: {RUTA_DATOS}"
        )

    try:
        df = pd.read_csv(
            RUTA_DATOS,
            encoding="utf-8-sig",
            dtype=str,
            keep_default_na=False,
        )

    except pd.errors.EmptyDataError as error:
        raise ValueError(
            "El archivo CSV está vacío."
        ) from error

    except pd.errors.ParserError as error:
        raise ValueError(
            "El CSV tiene errores de estructura. "
            "Revisa que todas las filas tengan el mismo "
            "número de columnas."
        ) from error

    df.columns = (
        df.columns
        .str.strip()
        .str.lower()
    )

    # Compatibilidad con versiones anteriores del CSV.
    equivalencias = {
        "url": "url_fuente",
        "estado": "estado_verificacion",
        "tipo_museo": "categoria",
        "institucion_relacionada": "institucion",
    }

    for columna_antigua, columna_nueva in equivalencias.items():
        if (
            columna_antigua in df.columns
            and columna_nueva not in df.columns
        ):
            df = df.rename(
                columns={
                    columna_antigua: columna_nueva
                }
            )

    faltantes = [
        columna
        for columna in COLUMNAS_OBLIGATORIAS
        if columna not in df.columns
    ]

    if faltantes:
        raise ValueError(
            "Faltan columnas obligatorias en el CSV: "
            + ", ".join(faltantes)
        )

    # Crear columnas opcionales que todavía no existan.
    for columna in COLUMNAS_TEXTO:
        if columna not in df.columns:
            df[columna] = ""

    # Limpiar campos de texto.
    for columna in COLUMNAS_TEXTO:
        df[columna] = (
            df[columna]
            .fillna("")
            .astype(str)
            .str.strip()
        )

    # Normalizar valores vacíos.
    df = df.replace(
        {
            "nan": "",
            "None": "",
            "NaN": "",
        }
    )

    # Convertir coordenadas.
    for columna in ["latitud", "longitud"]:
        df[columna] = pd.to_numeric(
            df[columna],
            errors="coerce",
        )

    # Identificar coordenadas válidas.
    df["tiene_coordenadas"] = (
        df["latitud"].notna()
        & df["longitud"].notna()
        & df["latitud"].between(-90, 90)
        & df["longitud"].between(-180, 180)
    )

    df["tiene_qid"] = (
        df["qid"].str.fullmatch(r"Q\d+", na=False)
    )

    df["tiene_url"] = (
        df["url_fuente"].str.startswith(
            ("http://", "https://"),
            na=False,
        )
    )

    df["nombre_valido"] = (
        df["nombre"].str.strip().ne("")
    )

    # Normalizar nombres alternativos.
    df["nombres_alternativos_lista"] = (
        df["nombres_alternativos"]
        .apply(
            lambda valor: [
                nombre.strip()
                for nombre in valor.split(";")
                if nombre.strip()
            ]
        )
    )

    # Evitar identificadores repetidos.
    duplicados = df[
        df["id"].duplicated(keep=False)
    ]

    if not duplicados.empty:
        ids = ", ".join(
            duplicados["id"].astype(str).tolist()
        )

        raise ValueError(
            f"Hay identificadores duplicados en el CSV: {ids}"
        )

    return df


def obtener_resumen_fuentes(df=None):
    """
    Calcula un resumen de los registros del inventario.
    """

    if df is None:
        df = cargar_museos_referencia()

    return {
        "total": len(df),
        "con_qid": int(df["tiene_qid"].sum()),
        "sin_qid": int((~df["tiene_qid"]).sum()),
        "con_coordenadas": int(
            df["tiene_coordenadas"].sum()
        ),
        "sin_coordenadas": int(
            (~df["tiene_coordenadas"]).sum()
        ),
        "con_url": int(df["tiene_url"].sum()),
        "sin_url": int((~df["tiene_url"]).sum()),
        "museos": df,
    }
