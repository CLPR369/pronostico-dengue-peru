"""Evalúa el modelo LightGBM frente a la referencia (persistencia) en el periodo de desarrollo.

    uv run python scripts/evaluar_modelo.py

Escenario central de retraso. Compara el modelo con y sin índices de El Niño. Escribe
reports/modelo.json y las figuras 07-09.
"""
from __future__ import annotations

import json
import time
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from dengue import arnes, enso, evaluacion, lineas_base, modelo
from dengue.calendario import inicio_semana
from dengue.evaluacion import NIVELES

RAIZ = Path(__file__).resolve().parents[1]
FIG = RAIZ / "reports/figures"
REF = "persistencia"
CIAN, MAGENTA, AMBAR, VIOLETA = "#22D3EE", "#E040FB", "#FBBF24", "#8B5CF6"
PANEL, TEXTO, TENUE, LINEA = "#15103A", "#ECE9FF", "#A49CC8", "#6B6394"
plt.rcParams.update({
    "figure.dpi": 130, "axes.spines.top": False, "axes.spines.right": False, "axes.titleweight": "bold",
    "font.size": 10, "figure.facecolor": PANEL, "axes.facecolor": PANEL, "savefig.facecolor": PANEL,
    "text.color": TEXTO, "axes.labelcolor": TEXTO, "axes.titlecolor": TEXTO, "xtick.color": TENUE,
    "ytick.color": TENUE, "axes.edgecolor": LINEA, "axes.grid": True, "grid.color": "#2A2357",
    "grid.linewidth": 0.6, "legend.labelcolor": TEXTO, "legend.frameon": False})

CONFIGS = [modelo.Configuracion("lgbm_con_enso", con_enso=True),
           modelo.Configuracion("lgbm_sin_enso", con_enso=False)]


def wis_y_cobertura(series, q, t_eval):
    h = np.array(arnes.HORIZONTES)
    y = series.y[:, t_eval[:, None] + h[None, :]]
    w = evaluacion.wis(np.log1p(y), np.log1p(q))
    cob = {f"{int(n * 100)}": float(evaluacion.cubre(y, q, n).mean()) for n in (0.5, 0.8, 0.95)}
    return y, w, cob


def main() -> None:
    panel = pd.read_parquet(RAIZ / "data/processed/panel_departamento_semana.parquet")
    ind = enso.indices(enso.leer_sst(RAIZ / "data/external/ersst.v5.el_nino.sst.dat"))
    esc = arnes.ESCENARIOS["central"]
    series = arnes.cargar_series(panel)
    t_eval = arnes.origenes(series, "desarrollo")

    q_ref = lineas_base.pronosticar(series, esc, t_eval)[REF]
    y, w_ref, cob_ref = wis_y_cobertura(series, q_ref, t_eval)

    res = {"escenario": esc.nombre, "periodo": arnes.PERIODOS["desarrollo"], "referencia": REF,
           "n_origenes": int(len(t_eval)), "parametros": modelo.PARAMETROS, "n_arboles": modelo.N_ARBOLES,
           "cobertura_referencia": cob_ref, "wis_medio_referencia": float(w_ref.mean()), "modelos": {}}
    resultados = {}
    for cfg in CONFIGS:
        t0 = time.time()
        mod = modelo.Modelo(series, esc, ind, cfg)
        p_log = mod.pronosticos_puntuales(int(t_eval.max()))
        q = modelo.cuantiles(series, esc, p_log, t_eval)
        _, w, cob = wis_y_cobertura(series, q, t_eval)
        est, lo, hi = evaluacion.bootstrap_bloques(w, w_ref)
        por_h, dm = {}, {}
        for j, h in enumerate(arnes.HORIZONTES):
            por_h[str(h)] = list(evaluacion.bootstrap_bloques(w[:, :, j:j + 1], w_ref[:, :, j:j + 1]))
            dm[str(h)] = list(evaluacion.diebold_mariano(w[:, :, j].mean(axis=0),
                                                         w_ref[:, :, j].mean(axis=0)))
        anio_obj = series.anio[t_eval + 1]
        importancia = {}
        for h, m in mod.ultimos.items():
            g = m.feature_importance("gain")
            importancia[str(h)] = dict(sorted(zip(cfg.columnas, (g / g.sum()).round(4).tolist(), strict=True),
                                              key=lambda kv: -kv[1]))
        res["modelos"][cfg.nombre] = {
            "wis_medio": float(w.mean()),
            "wis_relativo": [est, lo, hi], "veredicto": evaluacion.veredicto(lo, hi),
            "por_horizonte": por_h, "diebold_mariano": dm, "cobertura": cob,
            "wis_relativo_por_anio": {
                int(a): float(w[:, anio_obj == a].mean() / w_ref[:, anio_obj == a].mean())
                for a in np.unique(anio_obj)},
            "wis_relativo_por_departamento": dict(zip(
                series.departamentos, (w.mean(axis=(1, 2)) / w_ref.mean(axis=(1, 2))).round(4).tolist(),
                strict=True)),
            "importancia_ultimo_modelo": importancia,
            "segundos": round(time.time() - t0, 1),
        }
        resultados[cfg.nombre] = (q, w)
        print(f"{cfg.nombre}: WIS relativo {est:.3f} ({lo:.3f}-{hi:.3f}), cobertura 80 % {cob['80']:.3f}",
              flush=True)

    # Ablación de El Niño: con frente a sin, mismo bootstrap.
    w_con, w_sin = resultados["lgbm_con_enso"][1], resultados["lgbm_sin_enso"][1]
    res["ablacion_enso"] = {
        "wis_con_sobre_sin": list(evaluacion.bootstrap_bloques(w_con, w_sin)),
        "diebold_mariano": {str(h): list(evaluacion.diebold_mariano(w_con[:, :, j].mean(axis=0),
                                                                    w_sin[:, :, j].mean(axis=0)))
                            for j, h in enumerate(arnes.HORIZONTES)},
    }
    (RAIZ / "reports/modelo.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    figuras(res, series, t_eval, y, q_ref, resultados)


def figuras(res, series, t_eval, y, q_ref, resultados) -> None:
    fig, ax = plt.subplots(figsize=(9, 3.6))
    colores = {"lgbm_con_enso": MAGENTA, "lgbm_sin_enso": VIOLETA}
    nombres = {"lgbm_con_enso": "LightGBM con El Niño", "lgbm_sin_enso": "LightGBM sin El Niño"}
    for k, (nombre, r) in enumerate(res["modelos"].items()):
        x = np.arange(len(arnes.HORIZONTES)) + (k - 0.5) * 0.25
        e = np.array([r["por_horizonte"][str(h)] for h in arnes.HORIZONTES])
        ax.errorbar(x, e[:, 0], yerr=[e[:, 0] - e[:, 1], e[:, 2] - e[:, 0]], fmt="o", color=colores[nombre],
                    label=nombres[nombre], capsize=3)
    ax.axhline(1, color=TENUE, lw=1, ls="--")
    ax.set_xticks(range(len(arnes.HORIZONTES)), [f"{h} sem." for h in arnes.HORIZONTES])
    ax.set_xlabel("horizonte")
    ax.set_ylabel("WIS relativo a persistencia")
    ax.set_title("Modelo frente a persistencia, 2015-2022 (IC 95 %)")
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(FIG / "07_modelo_wis_relativo.png")
    plt.close(fig)

    r = res["modelos"]["lgbm_con_enso"]["wis_relativo_por_departamento"]
    fig, ax = plt.subplots(figsize=(9, 4.6))
    deps = sorted(r)
    ax.barh(deps[::-1], [r[d] for d in deps[::-1]], color=CIAN, alpha=0.8)
    ax.axvline(1, color=TENUE, lw=1, ls="--")
    ax.set_xlabel("WIS relativo a persistencia (menor es mejor)")
    ax.set_title("Modelo con El Niño por departamento, 2015-2022")
    fig.text(0.01, 0.01, "Refleja la estabilidad de cada serie, no la gestión sanitaria del departamento.",
             fontsize=7, color=TENUE)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(FIG / "08_modelo_por_departamento.png")
    plt.close(fig)

    d = series.departamentos.index("PIURA")
    j = arnes.HORIZONTES.index(2)
    fechas = pd.to_datetime([inicio_semana(int(a), int(s)) for a, s in
                             zip(series.anio[t_eval + 2], series.semana[t_eval + 2], strict=True)])
    q = resultados["lgbm_con_enso"][0][d, :, j, :]
    i50, i95, med = list(NIVELES).index(0.25), list(NIVELES).index(0.025), evaluacion.I_MEDIANA
    fig, ax = plt.subplots(figsize=(10, 3.6))
    ax.fill_between(fechas, q[:, i95], q[:, -1 - i95], color=MAGENTA, alpha=0.18, lw=0,
                    label="intervalo 95 %")
    ax.fill_between(fechas, q[:, i50], q[:, -1 - i50], color=MAGENTA, alpha=0.35, lw=0,
                    label="intervalo 50 %")
    ax.plot(fechas, q[:, med], color=MAGENTA, lw=1.2, label="modelo (mediana)")
    ax.plot(fechas, q_ref[d, :, j, med], color=CIAN, lw=1, ls="--", label="persistencia (mediana)")
    ax.plot(fechas, y[d, :, j], color=AMBAR, lw=1.2, label="casos observados")
    ax.set_yscale("symlog", linthresh=10)
    ax.set_title("Piura: pronóstico a 2 semanas, escenario central")
    ax.set_ylabel("casos por semana (escala log)")
    ax.legend(ncol=5, fontsize=7)
    fig.tight_layout()
    fig.savefig(FIG / "09_modelo_ejemplo_piura.png")
    plt.close(fig)


if __name__ == "__main__":
    main()
