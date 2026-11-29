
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
    """Carga y valida el inventario principal desde el CSV."""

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

    equivalencias = {
        "url": "url_fuente",
        "estado": "estado_verificacion",
        "tipo_museo": "categoria",
        "institucion_relacionada": "institucion",
    }

    for antigua, nueva in equivalencias.items():
        if antigua in df.columns and nueva not in df.columns:
            df.rename(
                columns={antigua: nueva},
                inplace=True,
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

    # Crear columnas opcionales.
    columnas_opcionales = (
        COLUMNAS_TEXTO
        + ["latitud", "longitud"]
    )

    for columna in columnas_opcionales:
        if columna not in df.columns:
            df[columna] = ""

    # Limpiar texto.
    for columna in COLUMNAS_TEXTO:
        df[columna] = (
            df[columna]
            .fillna("")
            .astype(str)
            .str.strip()
        )

    df = df.replace({
        "nan": "",
        "None": "",
        "NaN": "",
    })

    # Convertir coordenadas.
    for columna in ["latitud", "longitud"]:
        df[columna] = pd.to_numeric(
            df[columna],
            errors="coerce",
        )

    # Validar coordenadas.
    df["tiene_coordenadas"] = (
        df["latitud"].between(-90, 90)
        & df["longitud"].between(-180, 180)
    )

    # Validar QID.
    df["tiene_qid"] = (
        df["qid"].str.fullmatch(r"Q\d+", na=False)
    )

    # Validar URL.
    df["tiene_url"] = (
        df["url_fuente"].str.startswith(
            ("http://", "https://"),
            na=False,
        )
    )

    # Validar nombre.
    df["nombre_valido"] = (
        df["nombre"].str.strip().ne("")
    )

    # Separar nombres alternativos por ; o |.
    df["nombres_alternativos_lista"] = (
        df["nombres_alternativos"].apply(
            lambda valor: [
                nombre.strip()
                for nombre in valor.replace("|", ";").split(";")
                if nombre.strip()
            ]
        )
    )

    # Comprobar identificadores duplicados.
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
    """Calcula estadísticas del inventario."""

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
