"""Lectura y limpieza del CSV de vigilancia de dengue (CDC-MINSA).

El archivo publicado trae el carácter de reemplazo U+FFFD donde debía ir una Ñ (por ejemplo
"PARI�AS" en lugar de "PARIÑAS"). Los nombres geográficos se reparan con esa regla.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

COLUMNAS = [
    "departamento", "provincia", "distrito", "localidad", "enfermedad", "ano", "semana", "diagnostic",
    "tipo_dx", "diresa", "ubigeo", "localcod", "edad", "tipo_edad", "sexo",
]
GEOGRAFICAS = ["departamento", "provincia", "distrito", "localidad"]
EDAD_MAXIMA = 110  # edades mayores se tratan como error de digitación
REEMPLAZO = "�"

SIN_SIGNOS = "DENGUE SIN SIGNOS DE ALARMA"
CON_SIGNOS = "DENGUE CON SIGNOS DE ALARMA"
GRAVE = "DENGUE GRAVE"


def reparar_texto(s: pd.Series) -> pd.Series:
    """Quita espacios sobrantes y cambia el carácter dañado por Ñ."""
    return s.str.strip().str.replace(REEMPLAZO, "Ñ", regex=False)


def edad_en_anios(edad: pd.Series, tipo_edad: pd.Series) -> pd.Series:
    """Convierte la edad a años según su unidad (A = años, M = meses, D = días)."""
    factor = tipo_edad.map({"A": 1.0, "M": 1 / 12, "D": 1 / 365.25})
    anios = edad.astype(float) * factor
    return anios.where(anios <= EDAD_MAXIMA)


def limpiar(df: pd.DataFrame) -> pd.DataFrame:
    faltan = set(COLUMNAS) - set(df.columns)
    if faltan:
        raise ValueError(f"Faltan columnas en el CSV: {sorted(faltan)}")
    df = df[COLUMNAS].copy()
    for c in GEOGRAFICAS:
        df[c] = reparar_texto(df[c].fillna(""))
    for c in ["enfermedad", "tipo_dx", "tipo_edad", "sexo", "diagnostic"]:
        df[c] = df[c].fillna("").str.strip()
    df["ano"] = df["ano"].astype(int)
    df["semana"] = df["semana"].astype(int)
    df["edad"] = pd.to_numeric(df["edad"], errors="coerce")
    df["edad_anios"] = edad_en_anios(df["edad"], df["tipo_edad"])
    df["ubigeo"] = df["ubigeo"].fillna("").str.strip().str.zfill(6)
    return df


def leer_texto(ruta: Path) -> pd.DataFrame:
    """Lee el CSV original tal cual, todo como texto."""
    return pd.read_csv(ruta, dtype=str, encoding="utf-8", encoding_errors="replace",
                       keep_default_na=False, na_values=[""])


def leer_crudo(ruta: Path) -> pd.DataFrame:
    """Lee el CSV original y devuelve la tabla limpia (un registro por caso)."""
    return limpiar(leer_texto(ruta))
