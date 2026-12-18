"""Líneas base con pronóstico por cuantiles (docs/CONTRATO.md, sección 2).

Todo se calcula en el origen t con `arnes.vista`, sin mirar semanas posteriores a t − embargo.
"""
from __future__ import annotations

import numpy as np

from dengue.arnes import HORIZONTES, Escenario, Series, vista
from dengue.evaluacion import NIVELES

PUNTUALES = ("persistencia", "media_movil", "estacional")
TODAS = (*PUNTUALES, "climatologia")
ANIO_INICIO_ERRORES = 2011
VENTANA_CLIMA = 2  # semanas a cada lado


def puntuales(v: np.ndarray, t: int) -> dict[str, np.ndarray]:
    """Pronósticos puntuales para t+1 ... t+4. Cada valor tiene forma (D, len(HORIZONTES))."""
    n_h = len(HORIZONTES)
    pers = np.repeat(v[:, -1:], n_h, axis=1)
    media = np.repeat(v[:, -4:].mean(axis=1, keepdims=True), n_h, axis=1)
    estac = np.stack([v[:, t + h - 52] for h in HORIZONTES], axis=1)
    return {"persistencia": pers, "media_movil": media, "estacional": estac}


def climatologia(v: np.ndarray, t: int) -> np.ndarray:
    """Cuantiles de las mismas semanas (± 2) de los años anteriores visibles. Forma (D, H, niveles)."""
    out = np.empty((v.shape[0], len(HORIZONTES), len(NIVELES)))
    for j, h in enumerate(HORIZONTES):
        objetivo = t + h
        idx = [objetivo - 52 * k + d for k in range(1, objetivo // 52 + 1)
               for d in range(-VENTANA_CLIMA, VENTANA_CLIMA + 1)]
        idx = [i for i in idx if 0 <= i < v.shape[1]]
        out[:, j, :] = np.expm1(np.quantile(np.log1p(v[:, idx]), NIVELES, axis=1).T)
    return out


def pronosticar(series: Series, esc: Escenario, t_eval: np.ndarray) -> dict[str, np.ndarray]:
    """Cuantiles de las cuatro líneas base para cada origen de t_eval.

    Devuelve {método: arreglo (D, len(t_eval), H, niveles)} en casos.
    """
    t_ini = int(np.flatnonzero(series.anio == ANIO_INICIO_ERRORES)[0])
    t_todos = np.arange(t_ini, int(t_eval.max()) + 1)
    d_, n_h = series.y.shape[0], len(HORIZONTES)
    p = {m: np.full((d_, len(series.anio), n_h), np.nan) for m in PUNTUALES}
    clima = {}
    eval_set = set(t_eval.tolist())
    for t in t_todos:
        v = vista(series, t, esc)
        for m, val in puntuales(v, t).items():
            p[m][:, t, :] = val
        if t in eval_set:
            clima[t] = climatologia(v, t)

    out = {m: np.empty((d_, len(t_eval), n_h, len(NIVELES))) for m in TODAS}
    log_y = np.log1p(series.y)
    for i, t in enumerate(t_eval):
        out["climatologia"][:, i] = clima[t]
        for j, h in enumerate(HORIZONTES):
            # Errores pasados cuyo objetivo ya era visible en t: s + h <= t − embargo.
            s = np.arange(t_ini, t - esc.embargo - h + 1)
            for m in PUNTUALES:
                err = log_y[:, s + h] - np.log1p(p[m][:, s, j])
                q_err = np.quantile(err, NIVELES, axis=1).T  # (D, niveles)
                out[m][:, i, j, :] = np.maximum(np.expm1(np.log1p(p[m][:, t, j])[:, None] + q_err), 0)
    return out
