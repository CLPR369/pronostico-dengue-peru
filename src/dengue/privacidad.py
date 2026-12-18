"""Supresión complementaria: que ningún agregado publicado permita deducir una celda oculta de 1-4 casos."""
from __future__ import annotations

import math

import pandas as pd

# Porcentaje anual publicado -> columna de detalle de la tabla departamento × semana.
PCT_COLUMNA = {"pct_probables": "probables", "pct_con_signos": "con_signos", "pct_graves": "graves"}
MINIMO, MAXIMO = 1, 4


def deducible(residuo: int, ocultas: int) -> bool:
    """¿Se puede saber el valor de alguna celda oculta conociendo su suma y cuántas son?

    Cada celda oculta vale entre 1 y 4. Con una sola celda, o si la suma obliga a que todas valgan 1 o
    todas valgan 4, el valor de cada una queda determinado.
    """
    if ocultas == 0:
        return False
    return ocultas == 1 or residuo == MINIMO * ocultas or residuo == MAXIMO * ocultas


def anios_a_proteger(panel_completo: pd.DataFrame, panel_publicado: pd.DataFrame) -> dict[str, list[int]]:
    """Años cuyo total nacional de cada columna de detalle no puede publicarse."""
    out: dict[str, list[int]] = {}
    for pct, col in PCT_COLUMNA.items():
        total = panel_completo.groupby("ano")[col].sum()
        visible = panel_publicado.groupby("ano")[col].sum()
        ocultas = panel_publicado[col].isna().groupby(panel_publicado["ano"]).sum()
        out[pct] = [int(a) for a in total.index
                    if deducible(int(total[a] - visible[a]), int(ocultas[a]))
                    or MINIMO <= int(total[a]) <= MAXIMO]
    return out


def proteger_resumen(por_anio: list[dict], proteger: dict[str, list[int]]) -> list[dict]:
    """Quita los porcentajes anuales que revelarían una celda oculta."""
    out = []
    for fila in por_anio:
        fila = dict(fila)
        for pct, anios in proteger.items():
            if fila["ano"] in anios:
                fila[pct] = None
        out.append(fila)
    return out


def es_nulo(x) -> bool:
    return x is None or (isinstance(x, float) and math.isnan(x))
