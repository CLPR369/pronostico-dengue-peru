"""Esquema de la tabla liviana que lee el panel (data/panel/pronosticos.parquet).

El panel no importa LightGBM ni recalcula nada: solo lee esta tabla y data/panel/resumen.json.
`validar` se usa en la prueba automática y al arrancar el panel.
"""
from __future__ import annotations

import pandas as pd

VERSION = "1"
METODOS = ("modelo", "persistencia")
PERIODOS = ("desarrollo", "estres", "final")
NIVELES_PANEL = (0.1, 0.25, 0.5, 0.75, 0.9)
COLUMNAS = {
    "departamento": "object",
    "periodo": "object",
    "metodo": "object",
    "horizonte": "int8",
    "anio_objetivo": "int16",
    "semana_objetivo": "int8",
    "inicio_semana_objetivo": "datetime64[ms]",
    "observado": "int32",
    "q10": "float32",
    "q25": "float32",
    "q50": "float32",
    "q75": "float32",
    "q90": "float32",
}
LIMITE_MB = 5.0


def validar(t: pd.DataFrame) -> None:
    """Lanza ValueError si la tabla no cumple el esquema."""
    if list(t.columns) != list(COLUMNAS):
        raise ValueError(f"columnas {list(t.columns)} != {list(COLUMNAS)}")
    for c, tipo in COLUMNAS.items():
        texto = tipo == "object" and str(t[c].dtype) in ("object", "str", "string")
        if str(t[c].dtype) != tipo and not texto:
            raise ValueError(f"{c}: tipo {t[c].dtype} != {tipo}")
    if t.isna().any().any():
        raise ValueError("hay valores vacíos")
    if not set(t["metodo"]) <= set(METODOS) or not set(t["periodo"]) <= set(PERIODOS):
        raise ValueError("método o periodo desconocido")
    if not t["horizonte"].between(1, 4).all():
        raise ValueError("horizonte fuera de 1-4")
    q = t[["q10", "q25", "q50", "q75", "q90"]].to_numpy()
    if (q < 0).any() or (q[:, 1:] < q[:, :-1] - 1e-6).any():
        raise ValueError("cuantiles negativos o desordenados")
    if t.duplicated(["departamento", "metodo", "horizonte", "anio_objetivo", "semana_objetivo"]).any():
        raise ValueError("filas repetidas")
