"""Diagnósticos de la v0.4.0: calibración, eventos y validez del intervalo de confianza.

No cambia los pronósticos: trabaja sobre cuantiles ya calculados.
"""
from __future__ import annotations

import numpy as np

from dengue.evaluacion import NIVELES, bootstrap_bloques


def pit(y: np.ndarray, q: np.ndarray, niveles: np.ndarray = NIVELES) -> np.ndarray:
    """Transformada integral de probabilidad aproximada: nivel del valor observado dentro de sus cuantiles.

    Si el valor coincide con varios cuantiles iguales (por ejemplo, ceros), se usa el punto medio de esos
    niveles. Fuera del rango de cuantiles se usa el punto medio de la cola.
    """
    y = np.asarray(y, dtype=float).ravel()
    q = np.asarray(q, dtype=float).reshape(len(y), -1)
    izq, der = niveles[0] / 2, 1 - (1 - niveles[-1]) / 2
    out = np.empty(len(y))
    for i in range(len(y)):
        iguales = np.flatnonzero(q[i] == y[i])
        if len(iguales):
            out[i] = (niveles[iguales[0]] + niveles[iguales[-1]]) / 2
        else:
            out[i] = np.interp(y[i], q[i], niveles, left=izq, right=der)
    return out


def prob_excede(q: np.ndarray, umbral: np.ndarray, niveles: np.ndarray = NIVELES) -> np.ndarray:
    """P(Y > umbral) leída de los cuantiles (interpolación lineal, colas acotadas a 1 % y 99 %)."""
    q = np.asarray(q, dtype=float)
    plano = q.reshape(-1, q.shape[-1])
    u = np.broadcast_to(umbral, q.shape[:-1]).ravel()
    cdf = np.array([np.interp(u[i], plano[i], niveles, left=niveles[0], right=niveles[-1])
                    for i in range(len(u))])
    return (1 - cdf).reshape(q.shape[:-1])


def precision_promedio(puntaje: np.ndarray, etiqueta: np.ndarray) -> float:
    """Área bajo la curva precisión-sensibilidad (precisión promedio). Línea base = prevalencia."""
    puntaje = np.asarray(puntaje, dtype=float).ravel()
    etiqueta = np.asarray(etiqueta, dtype=bool).ravel()
    if etiqueta.sum() == 0:
        return float("nan")
    orden = np.argsort(-puntaje, kind="mergesort")
    e = etiqueta[orden]
    vp = np.cumsum(e)
    precision = vp / np.arange(1, len(e) + 1)
    return float((precision * e).sum() / e.sum())


def bootstrap_media(x: np.ndarray, bloque: int = 13, n: int = 1000, semilla: int = 2026):
    """Media e IC 95 % de un estadístico por origen (eje 1), remuestreando bloques de orígenes.

    x: forma (..., n_origenes, ...). Devuelve (media, lo, hi) del promedio total.
    """
    rng = np.random.default_rng(semilla)
    n_o = x.shape[1]
    n_b = int(np.ceil(n_o / bloque))
    reps = np.empty(n)
    for b in range(n):
        ini = rng.integers(0, n_o - bloque + 1, size=n_b)
        idx = (ini[:, None] + np.arange(bloque)).ravel()[:n_o]
        reps[b] = np.nanmean(x[:, idx])
    lo, hi = np.quantile(reps, [0.025, 0.975])
    return float(np.nanmean(x)), float(lo), float(hi)


def cobertura_del_ic(w_a: np.ndarray, w_b: np.ndarray, n_sim: int = 200, n_boot: int = 200,
                     bloque: int = 13, semilla: int = 7) -> float:
    """Cobertura real del IC 95 % del WIS relativo bajo la hipótesis de igualdad.

    En cada simulación se intercambian al azar, por bloques de orígenes, las pérdidas de A y B: los dos
    métodos simulados son intercambiables (WIS relativo verdadero = 1) y conservan la dependencia real
    entre semanas y departamentos. Devuelve la fracción de IC que contienen 1 (ideal: 0,95).
    """
    rng = np.random.default_rng(semilla)
    n_o = w_a.shape[1]
    cubre = 0
    for s in range(n_sim):
        cambio = np.repeat(rng.random(int(np.ceil(n_o / bloque))) < 0.5, bloque)[:n_o]
        a = np.where(cambio[None, :, None], w_b, w_a)
        b = np.where(cambio[None, :, None], w_a, w_b)
        _, lo, hi = bootstrap_bloques(a, b, bloque=bloque, n=n_boot, semilla=semilla + s)
        cubre += lo <= 1 <= hi
    return cubre / n_sim


def prueba_permutacion(w_a: np.ndarray, w_b: np.ndarray, bloque: int = 13, n: int = 2000,
                       semilla: int = 2026) -> float:
    """Valor p bilateral de "A y B tienen el mismo error", intercambiando A y B por bloques de orígenes.

    Es exacta si, bajo la hipótesis nula, los dos métodos son intercambiables dentro de cada bloque.
    Complementa el IC por bootstrap, que en este problema cubre menos de lo nominal (pocos años).
    """
    from dengue.evaluacion import wis_relativo

    rng = np.random.default_rng(semilla)
    n_o = w_a.shape[1]
    obs = abs(np.log(wis_relativo(w_a, w_b)))
    n_b = int(np.ceil(n_o / bloque))
    extremos = 0
    for _ in range(n):
        cambio = np.repeat(rng.random(n_b) < 0.5, bloque)[:n_o][None, :, None]
        a = np.where(cambio, w_b, w_a)
        b = np.where(cambio, w_a, w_b)
        extremos += abs(np.log(wis_relativo(a, b))) >= obs - 1e-12
    return (extremos + 1) / (n + 1)
