"""Métricas de pronósticos por cuantiles: WIS, cobertura y bootstrap por bloques."""
from __future__ import annotations

import numpy as np

# 23 cuantiles: mediana y 11 intervalos centrales (98 %, 95 %, 90 %, 80 %, ..., 10 %).
NIVELES = np.round(np.concatenate([[0.01, 0.025], np.arange(0.05, 0.951, 0.05), [0.975, 0.99]]), 3)
I_MEDIANA = int(np.flatnonzero(NIVELES == 0.5)[0])


def wis(y: np.ndarray, q: np.ndarray, niveles: np.ndarray = NIVELES) -> np.ndarray:
    """Puntuación de intervalos ponderada (Bracher et al., 2021).

    y: valores observados, forma (...). q: cuantiles ordenados, forma (..., n_niveles).
    """
    y = np.asarray(y, dtype=float)
    q = np.asarray(q, dtype=float)
    k = len(niveles) // 2
    total = 0.5 * np.abs(y - q[..., k])
    for i in range(k):
        alfa = 2 * niveles[i]
        lo, hi = q[..., i], q[..., -1 - i]
        intervalo = (hi - lo) + (2 / alfa) * np.maximum(lo - y, 0) + (2 / alfa) * np.maximum(y - hi, 0)
        total = total + (alfa / 2) * intervalo
    return total / (k + 0.5)


def cubre(y: np.ndarray, q: np.ndarray, nivel_central: float, niveles: np.ndarray = NIVELES) -> np.ndarray:
    """1 si y cae dentro del intervalo central del nivel indicado (por ejemplo 0.8)."""
    lo_nivel = round((1 - nivel_central) / 2, 3)
    i = int(np.flatnonzero(np.isclose(niveles, lo_nivel))[0])
    return ((q[..., i] <= y) & (y <= q[..., -1 - i])).astype(float)


def media_geometrica(x: np.ndarray, eje: int = -1) -> np.ndarray:
    return np.exp(np.mean(np.log(x), axis=eje))


def wis_relativo(w_metodo: np.ndarray, w_ref: np.ndarray) -> float:
    """w_*: forma (departamentos, orígenes, horizontes). Media por departamento y luego media geométrica."""
    r = w_metodo.mean(axis=(1, 2)) / w_ref.mean(axis=(1, 2))
    return float(media_geometrica(r))


def bootstrap_bloques(w_metodo: np.ndarray, w_ref: np.ndarray, bloque: int = 13, n: int = 1000,
                      semilla: int = 2026) -> tuple[float, float, float]:
    """Estimación e IC del 95 % del WIS relativo, remuestreando bloques móviles de orígenes.

    Los mismos bloques se usan para todos los departamentos, para respetar su correlación.
    """
    rng = np.random.default_rng(semilla)
    n_origenes = w_metodo.shape[1]
    n_bloques = int(np.ceil(n_origenes / bloque))
    est = wis_relativo(w_metodo, w_ref)
    reps = np.empty(n)
    for b in range(n):
        inicios = rng.integers(0, n_origenes - bloque + 1, size=n_bloques)
        idx = (inicios[:, None] + np.arange(bloque)).ravel()[:n_origenes]
        reps[b] = wis_relativo(w_metodo[:, idx], w_ref[:, idx])
    lo, hi = np.quantile(reps, [0.025, 0.975])
    return est, float(lo), float(hi)


def veredicto(lo: float, hi: float) -> str:
    """Regla de empate de docs/CONTRATO.md."""
    if hi < 1:
        return "mejor que la referencia"
    if lo > 1:
        return "peor que la referencia"
    return "empate"


def diebold_mariano(perdida_a: np.ndarray, perdida_b: np.ndarray, rezagos: int = 13) -> tuple[float, float]:
    """Prueba de Diebold-Mariano (dos colas) sobre series de pérdida por origen.

    Varianza de Newey-West con `rezagos` autocovarianzas. Devuelve (estadístico, valor p).
    Estadístico negativo: A tiene menor pérdida que B.
    """
    from math import erf, sqrt

    d = np.asarray(perdida_a, dtype=float) - np.asarray(perdida_b, dtype=float)
    n = len(d)
    dc = d - d.mean()
    var = dc @ dc / n
    for k in range(1, rezagos + 1):
        var += 2 * (1 - k / (rezagos + 1)) * (dc[k:] @ dc[:-k]) / n
    est = d.mean() / sqrt(var / n)
    p = 2 * (1 - 0.5 * (1 + erf(abs(est) / sqrt(2))))
    return float(est), float(p)
