"""Tabla departamento × semana epidemiológica (la unidad de pronóstico).

La columna `semana` del CSV es la semana de inicio de síntomas (diccionario del portal).
"""
from __future__ import annotations

import pandas as pd

from dengue.calendario import inicio_semana, semanas_del_anio, semanas_entre
from dengue.ingest import CON_SIGNOS, GRAVE

UMBRAL_SUPRESION = 5


def corregir_semana_53(df: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    """Pasa a la semana 52 los casos con semana 53 en años que solo tienen 52 semanas.

    Devuelve la tabla corregida y cuántos registros se movieron.
    """
    df = df.copy()
    invalida = df["semana"] > df["ano"].map(semanas_del_anio)
    df.loc[invalida, "semana"] = 52
    return df, int(invalida.sum())


def construir_panel(casos: pd.DataFrame, anio_ini: int, anio_fin: int) -> pd.DataFrame:
    """Cuenta casos por departamento y semana, con ceros explícitos en las semanas sin casos."""
    casos, _ = corregir_semana_53(casos)
    casos = casos.assign(
        unico=~casos.duplicated(),
        confirmado=casos["tipo_dx"].eq("C"),
        probable=casos["tipo_dx"].eq("P"),
        con_signos=casos["enfermedad"].eq(CON_SIGNOS),
        grave=casos["enfermedad"].eq(GRAVE),
    )
    claves = ["departamento", "ano", "semana"]
    conteo = casos.groupby(claves).agg(
        casos=("tipo_dx", "size"),
        casos_sin_repetidos=("unico", "sum"),
        confirmados=("confirmado", "sum"),
        probables=("probable", "sum"),
        con_signos=("con_signos", "sum"),
        graves=("grave", "sum"),
    )
    semanas = pd.DataFrame(semanas_entre(anio_ini, anio_fin), columns=["ano", "semana"])
    deptos = pd.DataFrame({"departamento": sorted(casos["departamento"].unique())})
    rejilla = deptos.merge(semanas, how="cross")
    panel = rejilla.merge(conteo.reset_index(), on=claves, how="left").fillna(0)
    for c in ["casos", "casos_sin_repetidos", "confirmados", "probables", "con_signos", "graves"]:
        panel[c] = panel[c].astype("int64")
    panel["inicio_semana"] = pd.to_datetime(
        [inicio_semana(a, s) for a, s in zip(panel["ano"], panel["semana"], strict=True)])
    return panel[["departamento", "ano", "semana", "inicio_semana", "casos", "casos_sin_repetidos",
                  "confirmados", "probables", "con_signos", "graves"]]


def suprimir_celdas(panel: pd.DataFrame, columnas: list[str], umbral: int = UMBRAL_SUPRESION) -> pd.DataFrame:
    """Oculta (NA) los conteos entre 1 y umbral-1 de las columnas indicadas. El cero se mantiene."""
    out = panel.copy()
    for c in columnas:
        pequena = out[c].between(1, umbral - 1)
        out[c] = out[c].astype("Int64").mask(pequena)
    return out


def panel_publicable(panel: pd.DataFrame) -> pd.DataFrame:
    """Versión que se guarda en el repo.

    `casos` (el total que se pronostica) y `casos_sin_repetidos` (el mismo total sin filas idénticas,
    para el análisis de sensibilidad) se publican completos: es un conteo por departamento y semana,
    sin edad, sexo ni localidad. Las columnas de detalle se suprimen si tienen menos de 5 casos.
    """
    out = suprimir_celdas(panel, ["confirmados", "probables", "con_signos", "graves"])
    # confirmados + probables = casos: si solo uno está oculto, se podría deducir restando del total.
    una_oculta = out["confirmados"].isna() ^ out["probables"].isna()
    out.loc[una_oculta, ["confirmados", "probables"]] = pd.NA
    return out
