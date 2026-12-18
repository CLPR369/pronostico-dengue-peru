"""Índices de El Niño a partir de ERSSTv5 (NOAA NCEI).

Se calculan como el ONI de la NOAA: anomalía de la temperatura superficial del mar, promedio móvil
de 3 meses. Niño 3.4 es el Pacífico central (base del ONI) y Niño 1+2 la costa norte del Perú (base
del ICEN de ENFEN). Las anomalías usan la climatología mensual de 1981-2010, anterior a todo el
periodo evaluado.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

BASE = (1981, 2010)
REZAGO_MESES = 2  # en un origen del mes M se usa el promedio de 3 meses que termina en M − 2


def leer_sst(ruta: Path) -> pd.DataFrame:
    """Columnas del archivo: año, mes, Niño 3, Niño 4, Niño 3.4, Niño 1+2 (°C)."""
    df = pd.read_csv(ruta, sep=r"\s+", header=None,
                     names=["anio", "mes", "nino3", "nino4", "nino34", "nino12"])
    return df[["anio", "mes", "nino34", "nino12"]]


def indices(sst: pd.DataFrame, base: tuple[int, int] = BASE) -> pd.DataFrame:
    """Anomalías de 3 meses (terminan en el mes indicado) para Niño 3.4 y Niño 1+2."""
    out = sst.sort_values(["anio", "mes"]).reset_index(drop=True).copy()
    en_base = out["anio"].between(*base)
    for c in ["nino34", "nino12"]:
        clima = out[en_base].groupby("mes")[c].mean()
        anomalia = out[c] - out["mes"].map(clima)
        out[c] = anomalia.rolling(3).mean()
    return out.dropna().reset_index(drop=True)


def en_origen(ind: pd.DataFrame, anios: np.ndarray, meses: np.ndarray,
              rezago: int = REZAGO_MESES) -> np.ndarray:
    """Valores (n, 4) conocidos en cada origen: Niño 3.4, Niño 1+2 y su cambio en 3 meses."""
    clave = ind["anio"].to_numpy() * 12 + ind["mes"].to_numpy() - 1
    tabla = ind.set_index(clave)
    pedido = np.asarray(anios) * 12 + np.asarray(meses) - 1 - rezago
    actual = tabla.reindex(pedido)[["nino34", "nino12"]].to_numpy()
    antes = tabla.reindex(pedido - 3)[["nino34", "nino12"]].to_numpy()
    return np.column_stack([actual, actual - antes])
