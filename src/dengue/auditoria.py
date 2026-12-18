"""Cifras de calidad y cobertura de los datos (alimentan docs/DATOS.md y reports/auditoria.json)."""
from __future__ import annotations

import pandas as pd

from dengue.calendario import semanas_del_anio
from dengue.ingest import CON_SIGNOS, GRAVE, REEMPLAZO

# Criterio fijado en docs/DECISIONES.md: departamentos con señal suficiente para pronosticar.
SENAL_ANIOS = (2010, 2022)
SENAL_MIN_CASOS = 500
SENAL_MIN_ANIOS_CON_CASOS = 8


def resumen_por_anio(casos: pd.DataFrame) -> pd.DataFrame:
    g = casos.groupby("ano")
    out = pd.DataFrame({
        "casos": g.size(),
        "pct_probables": g["tipo_dx"].apply(lambda s: 100 * s.eq("P").mean()),
        "pct_con_signos": g["enfermedad"].apply(lambda s: 100 * s.eq(CON_SIGNOS).mean()),
        "pct_graves": g["enfermedad"].apply(lambda s: 100 * s.eq(GRAVE).mean()),
        "departamentos": g["departamento"].nunique(),
        "distritos": g["ubigeo"].nunique(),
        "semanas_del_anio": [semanas_del_anio(a) for a in g.size().index],
        "casos_semana_53": g["semana"].apply(lambda s: int(s.eq(53).sum())),
        "pct_filas_repetidas": casos.duplicated().groupby(casos["ano"]).mean().mul(100),
    })
    return out.round(2)


def departamentos_con_senal(casos: pd.DataFrame) -> pd.DataFrame:
    a0, a1 = SENAL_ANIOS
    ventana = casos[casos["ano"].between(a0, a1)]
    g = ventana.groupby("departamento")
    t = pd.DataFrame({"casos": g.size(), "anios_con_casos": g["ano"].nunique()})
    t["con_senal"] = (t["casos"] >= SENAL_MIN_CASOS) & (t["anios_con_casos"] >= SENAL_MIN_ANIOS_CON_CASOS)
    return t.sort_values("casos", ascending=False)


def ubigeo_inconsistente(casos: pd.DataFrame) -> int:
    """Ubigeos que aparecen con más de un nombre de departamento, provincia o distrito."""
    nombres = casos.groupby("ubigeo")[["departamento", "provincia", "distrito"]].nunique()
    return int((nombres > 1).any(axis=1).sum())


def auditar(casos: pd.DataFrame, n_reparados: int) -> dict:
    vacios = (casos.isna() | casos.eq("")).mean().mul(100).round(2)
    por_anio = resumen_por_anio(casos)
    senal = departamentos_con_senal(casos)
    edad = casos["edad_anios"]
    return {
        "filas": int(len(casos)),
        "anios": [int(casos["ano"].min()), int(casos["ano"].max())],
        "departamentos": int(casos["departamento"].nunique()),
        "distritos": int(casos["ubigeo"].nunique()),
        "registros_con_texto_reparado": int(n_reparados),
        "filas_duplicadas_exactas": int(casos.duplicated().sum()),
        "ubigeos_con_nombres_distintos": ubigeo_inconsistente(casos),
        "pct_vacios": {k: float(v) for k, v in vacios.items() if v > 0},
        "enfermedad": casos["enfermedad"].value_counts().to_dict(),
        "tipo_dx": casos["tipo_dx"].value_counts().to_dict(),
        "sexo": casos["sexo"].value_counts().to_dict(),
        "edad_anios": {"mediana": float(edad.median()), "p05": float(edad.quantile(0.05)),
                       "p95": float(edad.quantile(0.95)), "max": float(edad.max()),
                       "sin_dato_o_implausible": int(edad.isna().sum())},
        "semana_53_en_anio_de_52": int((casos["semana"] > casos["ano"].map(semanas_del_anio)).sum()),
        "por_anio": por_anio.reset_index().to_dict(orient="records"),
        "senal_criterio": {"anios": list(SENAL_ANIOS), "min_casos": SENAL_MIN_CASOS,
                           "min_anios_con_casos": SENAL_MIN_ANIOS_CON_CASOS},
        "senal_por_departamento": senal.reset_index().to_dict(orient="records"),
        "departamentos_con_senal": senal.index[senal["con_senal"]].tolist(),
    }


def contar_reparados(crudo_texto: pd.DataFrame, columnas: list[str]) -> int:
    """Registros con al menos un carácter dañado en las columnas geográficas (antes de reparar)."""
    danado = crudo_texto[columnas].apply(lambda s: s.str.contains(REEMPLAZO, regex=False))
    return int(danado.any(axis=1).sum())
