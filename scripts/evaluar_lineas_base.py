"""Evalúa las líneas base en el periodo de desarrollo (2015-2022) y fija la línea base de referencia.

    uv run python scripts/evaluar_lineas_base.py

Escribe reports/lineas_base.json y las figuras 04-06.
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from dengue import arnes, evaluacion, lineas_base
from dengue.calendario import inicio_semana
from dengue.evaluacion import NIVELES

RAIZ = Path(__file__).resolve().parents[1]
FIG = RAIZ / "reports/figures"
NOMBRES = {"persistencia": "Persistencia", "media_movil": "Media móvil (4 sem.)",
           "estacional": "Ingenuo estacional", "climatologia": "Climatología"}

CIAN, MAGENTA, AMBAR, VIOLETA, CORAL = "#22D3EE", "#E040FB", "#FBBF24", "#8B5CF6", "#FB7185"
COLORES = {"persistencia": CIAN, "media_movil": MAGENTA, "estacional": AMBAR, "climatologia": VIOLETA}
PANEL, TEXTO, TENUE, LINEA = "#15103A", "#ECE9FF", "#A49CC8", "#6B6394"
plt.rcParams.update({
    "figure.dpi": 130, "axes.spines.top": False, "axes.spines.right": False, "axes.titleweight": "bold",
    "font.size": 10, "figure.facecolor": PANEL, "axes.facecolor": PANEL, "savefig.facecolor": PANEL,
    "text.color": TEXTO, "axes.labelcolor": TEXTO, "axes.titlecolor": TEXTO, "xtick.color": TENUE,
    "ytick.color": TENUE, "axes.edgecolor": LINEA, "axes.grid": True, "grid.color": "#2A2357",
    "grid.linewidth": 0.6, "legend.labelcolor": TEXTO, "legend.frameon": False})


def puntuar(series: arnes.Series, q: dict[str, np.ndarray], t_eval: np.ndarray):
    """WIS en escala log y coberturas. Devuelve dicts {método: arreglo (D, n_origenes, H)}."""
    h = np.array(arnes.HORIZONTES)
    y = series.y[:, t_eval[:, None] + h[None, :]]  # (D, n, H)
    w, cob = {}, {}
    for m, qq in q.items():
        w[m] = evaluacion.wis(np.log1p(y), np.log1p(qq))
        cob[m] = {f"{int(n * 100)}": float(evaluacion.cubre(y, qq, n).mean()) for n in (0.5, 0.8, 0.95)}
    return y, w, cob


def correr(columna: str, esc: arnes.Escenario, panel: pd.DataFrame):
    series = arnes.cargar_series(panel, columna)
    t_eval = arnes.origenes(series, "desarrollo")
    q = lineas_base.pronosticar(series, esc, t_eval)
    y, w, cob = puntuar(series, q, t_eval)
    return series, t_eval, q, y, w, cob


def main() -> None:
    panel = pd.read_parquet(RAIZ / "data/processed/panel_departamento_semana.parquet")
    res: dict = {"periodo": arnes.PERIODOS["desarrollo"], "departamentos": arnes.DEPARTAMENTOS,
                 "escenarios": {}}
    central, wis_esc = None, {}
    for nombre, esc in arnes.ESCENARIOS.items():
        print(f"Escenario {nombre}...", flush=True)
        series, t_eval, q, y, w, cob = correr("casos", esc, panel)
        wis_esc[nombre] = w
        res["escenarios"][nombre] = {
            "wis_medio": {m: float(v.mean()) for m, v in w.items()},
            "cobertura": cob,
        }
        if nombre == "central":
            central = (series, t_eval, q, y, w)
    res["n_origenes"] = int(len(central[1]))

    # Regla fija (docs/CONTRATO.md, sección 3): menor WIS medio en el escenario central.
    wis_central = res["escenarios"]["central"]["wis_medio"]
    ref = min(wis_central, key=wis_central.get)
    res["referencia"] = ref

    series, t_eval, q, y, w = central
    rel = {}
    for m in lineas_base.TODAS:
        est, lo, hi = evaluacion.bootstrap_bloques(w[m], w[ref])
        por_h = {}
        for j, h in enumerate(arnes.HORIZONTES):
            e, a, b = evaluacion.bootstrap_bloques(w[m][:, :, j:j + 1], w[ref][:, :, j:j + 1])
            por_h[str(h)] = [e, a, b]
        rel[m] = {"wis_relativo": [est, lo, hi], "veredicto": evaluacion.veredicto(lo, hi),
                  "por_horizonte": por_h}
    res["relativo_central"] = rel

    for nombre in arnes.ESCENARIOS:
        if nombre == "central":
            continue
        w_e = wis_esc[nombre]
        res["escenarios"][nombre]["wis_relativo"] = {
            m: evaluacion.wis_relativo(w_e[m], w_e[ref]) for m in lineas_base.TODAS}

    anio_obj = series.anio[t_eval + 1]
    res["wis_por_anio"] = {m: {int(a): float(w[m][:, anio_obj == a].mean()) for a in np.unique(anio_obj)}
                           for m in lineas_base.TODAS}
    res["wis_por_departamento"] = {
        m: dict(zip(series.departamentos, map(float, w[m].mean(axis=(1, 2))), strict=True))
        for m in lineas_base.TODAS}

    # Sensibilidad: serie sin filas idénticas, escenario central.
    _, _, _, _, w_sr, _ = correr("casos_sin_repetidos", arnes.ESCENARIOS["central"], panel)
    res["sin_repetidos"] = {
        "wis_medio": {m: float(v.mean()) for m, v in w_sr.items()},
        "referencia": min(w_sr, key=lambda m: w_sr[m].mean()),
        "wis_relativo": {m: evaluacion.wis_relativo(w_sr[m], w_sr[ref]) for m in lineas_base.TODAS},
    }

    (RAIZ / "reports/lineas_base.json").write_text(json.dumps(res, ensure_ascii=False, indent=2),
                                                    encoding="utf-8")
    figuras(res, series, t_eval, q, y, ref)
    print(f"Referencia: {ref}. WIS relativo (central): "
          + ", ".join(f"{m} {rel[m]['wis_relativo'][0]:.3f}" for m in lineas_base.TODAS))


def figuras(res: dict, series, t_eval, q, y, ref: str) -> None:
    rel = res["relativo_central"]
    fig, ax = plt.subplots(figsize=(9, 3.6))
    ancho = 0.2
    for k, m in enumerate(lineas_base.TODAS):
        x = np.arange(len(arnes.HORIZONTES)) + (k - 1.5) * ancho
        e = np.array([rel[m]["por_horizonte"][str(h)] for h in arnes.HORIZONTES])
        ax.errorbar(x, e[:, 0], yerr=[e[:, 0] - e[:, 1], e[:, 2] - e[:, 0]], fmt="o", color=COLORES[m],
                    label=NOMBRES[m], capsize=3)
    ax.axhline(1, color=TENUE, lw=1, ls="--")
    ax.set_xticks(range(len(arnes.HORIZONTES)), [f"{h} sem." for h in arnes.HORIZONTES])
    ax.set_xlabel("horizonte")
    ax.set_ylabel(f"WIS relativo a {NOMBRES[ref].lower()}")
    ax.set_title("Líneas base 2015-2022, escenario central de retraso (IC 95 %)")
    ax.legend(ncol=4, fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.2))
    fig.tight_layout()
    fig.savefig(FIG / "04_lineas_base_wis_relativo.png")
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(9, 3.4))
    for m in lineas_base.TODAS:
        s = res["wis_por_anio"][m]
        ax.plot(list(s), list(s.values()), marker="o", color=COLORES[m], label=NOMBRES[m], lw=1.6)
    ax.set_ylabel("WIS medio (escala log)")
    ax.set_title("Error de las líneas base por año, escenario central")
    ax.legend(ncol=4, fontsize=8)
    fig.tight_layout()
    fig.savefig(FIG / "05_lineas_base_por_anio.png")
    plt.close(fig)

    # Ejemplo: pronóstico a 2 semanas de la referencia en Piura.
    d = series.departamentos.index("PIURA")
    j = arnes.HORIZONTES.index(2)
    fechas = pd.to_datetime([inicio_semana(int(a), int(s)) for a, s in zip(series.anio[t_eval + 2],
                             series.semana[t_eval + 2], strict=True)])
    qq = q[ref][d, :, j, :]
    i50, i95 = list(NIVELES).index(0.25), list(NIVELES).index(0.025)
    fig, ax = plt.subplots(figsize=(10, 3.6))
    ax.fill_between(fechas, qq[:, i95], qq[:, -1 - i95], color=CIAN, alpha=0.18, lw=0, label="intervalo 95 %")
    ax.fill_between(fechas, qq[:, i50], qq[:, -1 - i50], color=CIAN, alpha=0.35, lw=0, label="intervalo 50 %")
    ax.plot(fechas, qq[:, evaluacion.I_MEDIANA], color=CIAN, lw=1.2, label="mediana pronosticada")
    ax.plot(fechas, y[d, :, j], color=AMBAR, lw=1.2, label="casos observados")
    ax.set_yscale("symlog", linthresh=10)
    ax.set_title(f"Piura: pronóstico a 2 semanas con {NOMBRES[ref].lower()}, escenario central")
    ax.set_ylabel("casos por semana (escala log)")
    ax.legend(ncol=4, fontsize=8)
    fig.tight_layout()
    fig.savefig(FIG / "06_ejemplo_piura.png")
    plt.close(fig)


if __name__ == "__main__":
    main()
