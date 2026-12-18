"""Sistema de evaluación con origen móvil (docs/CONTRATO.md).

Las series se guardan como una matriz departamentos × semanas desde la semana 1 de 2010.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

ANIO_INICIO = 2010
HORIZONTES = (1, 2, 3, 4)
PERIODOS = {"desarrollo": (2015, 2022), "estres": (2023, 2024), "final": (2025, 2025)}

DEPARTAMENTOS = [
    "AMAZONAS", "ANCASH", "AYACUCHO", "CAJAMARCA", "CUSCO", "HUANUCO", "ICA", "JUNIN", "LA LIBERTAD",
    "LAMBAYEQUE", "LIMA", "LORETO", "MADRE DE DIOS", "PASCO", "PIURA", "SAN MARTIN", "TUMBES", "UCAYALI",
]


@dataclass(frozen=True)
class Escenario:
    nombre: str
    embargo: int
    completitud: tuple[float, ...]


ESCENARIOS = {
    "sin_retraso": Escenario("sin_retraso", 0, ()),
    "optimista": Escenario("optimista", 1, (0.80, 0.95, 0.99)),
    "central": Escenario("central", 2, (0.60, 0.85, 0.95)),
    "pesimista": Escenario("pesimista", 3, (0.40, 0.70, 0.90)),
}
SEMILLA = 2026


@dataclass
class Series:
    departamentos: list[str]
    anio: np.ndarray       # año de cada semana, forma (T,)
    semana: np.ndarray     # semana epidemiológica de cada columna
    y: np.ndarray          # casos, forma (D, T)


def cargar_series(panel: pd.DataFrame, columna: str = "casos",
                  departamentos: list[str] = DEPARTAMENTOS) -> Series:
    p = panel[(panel["ano"] >= ANIO_INICIO) & panel["departamento"].isin(departamentos)]
    tabla = p.pivot_table(index="departamento", columns=["ano", "semana"], values=columna, aggfunc="sum")
    tabla = tabla.loc[departamentos].sort_index(axis=1)
    cols = tabla.columns.to_frame(index=False)
    return Series(departamentos, cols["ano"].to_numpy(), cols["semana"].to_numpy(),
                  tabla.to_numpy(dtype=float))


def vista(series: Series, t: int, esc: Escenario) -> np.ndarray:
    """Lo que se conoce en el origen t: semanas hasta t − embargo, las últimas incompletas.

    Devuelve una matriz (D, t − embargo + 1). La misma semilla da la misma vista a todos los métodos.
    """
    fin = t - esc.embargo + 1
    v = series.y[:, :fin].copy()
    if esc.completitud:
        rng = np.random.default_rng([SEMILLA, t, esc.embargo])
        for j, p in enumerate(esc.completitud):
            v[:, fin - 1 - j] = rng.binomial(v[:, fin - 1 - j].astype(np.int64), p)
    return v


def origenes(series: Series, periodo: str, permitir_final: bool = False) -> np.ndarray:
    """Índices de origen cuyas semanas objetivo (t+1 ... t+4) caen dentro del periodo.

    2025 está sellado hasta la v0.4.0: pedirlo exige permitir_final=True.
    """
    if periodo == "final" and not permitir_final:
        raise PermissionError("2025 está sellado (docs/CONTRATO.md, sección 5)")
    a0, a1 = PERIODOS[periodo]
    t = np.arange(len(series.anio) - max(HORIZONTES))
    dentro = (series.anio[t + 1] >= a0) & (series.anio[t + max(HORIZONTES)] <= a1)
    return t[dentro]


def indice_semana(series: Series, anio: int, semana: int) -> int:
    return int(np.flatnonzero((series.anio == anio) & (series.semana == semana))[0])
