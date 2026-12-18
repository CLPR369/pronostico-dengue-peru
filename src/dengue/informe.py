"""Cálculo común de pronósticos y métricas para un periodo (v0.4.0 en adelante)."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from dengue import arnes, diagnosticos, evaluacion, lineas_base, modelo

PRINCIPAL = "lgbm_sin_enso"
SECUNDARIO = "lgbm_con_enso"
REF = "persistencia"
PERCENTIL_EVENTO = 90


@dataclass
class Corrida:
    series: arnes.Series
    t_eval: np.ndarray
    y: np.ndarray            # (D, n, H) observado
    q: dict                  # método -> (D, n, H, niveles)
    w: dict                  # método -> WIS log (D, n, H)


def pronosticar(series: arnes.Series, esc: arnes.Escenario, ind, t_eval: np.ndarray,
                con_secundario: bool = True) -> Corrida:
    q = lineas_base.pronosticar(series, esc, t_eval)
    configs = [modelo.Configuracion(PRINCIPAL, con_enso=False)]
    if con_secundario:
        configs.append(modelo.Configuracion(SECUNDARIO, con_enso=True))
    for cfg in configs:
        p = modelo.Modelo(series, esc, ind, cfg).pronosticos_puntuales(int(t_eval.max()))
        q[cfg.nombre] = modelo.cuantiles(series, esc, p, t_eval)
    h = np.array(arnes.HORIZONTES)
    y = series.y[:, t_eval[:, None] + h[None, :]]
    w = {m: evaluacion.wis(np.log1p(y), np.log1p(qq)) for m, qq in q.items()}
    return Corrida(series, t_eval, y, q, w)


def umbral_evento(series: arnes.Series, t_eval: np.ndarray, esc: arnes.Escenario) -> np.ndarray:
    """Percentil 90 de las semanas visibles de cada departamento en cada origen. Forma (D, n)."""
    out = np.empty((series.y.shape[0], len(t_eval)))
    for i, t in enumerate(t_eval):
        out[:, i] = np.percentile(series.y[:, :t - esc.embargo + 1], PERCENTIL_EVENTO, axis=1)
    return out


def metricas(c: Corrida, esc: arnes.Escenario, metodos=None) -> dict:
    metodos = metodos or list(c.q)
    w_ref = c.w[REF]
    h = np.array(arnes.HORIZONTES)
    w_nat = {m: evaluacion.wis(c.y, c.q[m]) for m in metodos}
    umbral = umbral_evento(c.series, c.t_eval, esc)[:, :, None]
    evento = c.y > umbral
    out = {"n_origenes": int(len(c.t_eval)), "prevalencia_evento": float(evento.mean()), "metodos": {}}
    for m in metodos:
        est, lo, hi = evaluacion.bootstrap_bloques(c.w[m], w_ref)
        r = {
            "wis_medio_log": float(c.w[m].mean()),
            "wis_relativo": [est, lo, hi],
            "veredicto": evaluacion.veredicto(lo, hi),
            "wis_relativo_por_horizonte": {
                str(hh): list(evaluacion.bootstrap_bloques(c.w[m][:, :, j:j + 1], w_ref[:, :, j:j + 1]))
                for j, hh in enumerate(h)},
            "wis_relativo_escala_natural": evaluacion.wis_relativo(w_nat[m] + 1e-9, w_nat[REF] + 1e-9),
            "cobertura": {f"{int(n * 100)}": float(evaluacion.cubre(c.y, c.q[m], n).mean())
                          for n in (0.5, 0.8, 0.95)},
            "auc_pr_semana_alta": diagnosticos.precision_promedio(
                diagnosticos.prob_excede(c.q[m], umbral), evento),
            "wis_relativo_por_departamento": dict(zip(
                c.series.departamentos,
                (c.w[m].mean(axis=(1, 2)) / w_ref.mean(axis=(1, 2))).round(4).tolist(), strict=True)),
        }
        cub80 = evaluacion.cubre(c.y, c.q[m], 0.8)
        r["cobertura80_por_horizonte"] = {
            str(hh): diagnosticos.bootstrap_media(cub80[:, :, j], n=300) for j, hh in enumerate(h)}
        r["cobertura80_por_departamento"] = dict(zip(
            c.series.departamentos, cub80.mean(axis=(1, 2)).round(3).tolist(), strict=True))
        p = diagnosticos.pit(c.y, c.q[m])
        r["pit_histograma"] = np.histogram(p, bins=10, range=(0, 1))[0].tolist()
        if m != REF:
            r["permutacion_p"] = diagnosticos.prueba_permutacion(c.w[m], w_ref)
        out["metodos"][m] = r
    return out


def criterio(r: dict) -> dict:
    """Criterio de fallo de docs/PRERREGISTRO.md."""
    m = r["metodos"][PRINCIPAL]
    cob, rel = m["cobertura"]["80"], m["wis_relativo"][0]
    return {"cobertura80": cob, "wis_relativo": rel, "falla_cobertura": cob < 0.60,
            "falla_wis": rel > 1.10, "resultado": "falla" if (cob < 0.60 or rel > 1.10) else "pasa"}
