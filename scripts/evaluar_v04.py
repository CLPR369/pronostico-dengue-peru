"""Diagnósticos de la v0.4.0 en el periodo de desarrollo (2015-2022), con el modelo ya congelado.

    uv run python scripts/evaluar_v04.py

Calibración, validez del IC por bootstrap, escenarios de retraso, filas repetidas, eventos,
escala natural, ONI propio frente al oficial e importancia del departamento.
Escribe reports/evaluacion_v04.json y las figuras 10-11. No pronostica 2023-2025.
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from dengue import arnes, diagnosticos, enso, informe, modelo
from dengue.sello import huella, huella_registrada

RAIZ = Path(__file__).resolve().parents[1]
FIG = RAIZ / "reports/figures"
CIAN, MAGENTA, AMBAR, VIOLETA = "#22D3EE", "#E040FB", "#FBBF24", "#8B5CF6"
PANEL, TEXTO, TENUE, LINEA = "#15103A", "#ECE9FF", "#A49CC8", "#6B6394"
plt.rcParams.update({
    "figure.dpi": 130, "axes.spines.top": False, "axes.spines.right": False, "axes.titleweight": "bold",
    "font.size": 10, "figure.facecolor": PANEL, "axes.facecolor": PANEL, "savefig.facecolor": PANEL,
    "text.color": TEXTO, "axes.labelcolor": TEXTO, "axes.titlecolor": TEXTO, "xtick.color": TENUE,
    "ytick.color": TENUE, "axes.edgecolor": LINEA, "axes.grid": True, "grid.color": "#2A2357",
    "grid.linewidth": 0.6, "legend.labelcolor": TEXTO, "legend.frameon": False})
ESTACION_MES = {"DJF": 2, "JFM": 3, "FMA": 4, "MAM": 5, "AMJ": 6, "MJJ": 7, "JJA": 8, "JAS": 9, "ASO": 10,
                "SON": 11, "OND": 12, "NDJ": 1}


def validar_oni(ind: pd.DataFrame) -> dict:
    of = pd.read_csv(RAIZ / "data/external/oni_oficial_2009_2025.txt", sep=" ", comment="#",
                     names=["estacion", "anio", "oni"])
    of["mes"] = of["estacion"].map(ESTACION_MES)
    of["anio_fin"] = of["anio"] + (of["estacion"] == "NDJ")
    m = of.merge(ind, left_on=["anio_fin", "mes"], right_on=["anio", "mes"], suffixes=("", "_propio"))
    dif = m["nino34"] - m["oni"]
    return {"n": int(len(m)), "correlacion": float(np.corrcoef(m["nino34"], m["oni"])[0, 1]),
            "diferencia_media": float(dif.mean()), "diferencia_absoluta_media": float(dif.abs().mean()),
            "diferencia_maxima": float(dif.abs().max()),
            "misma_fase": float(((m["nino34"] >= 0.5) == (m["oni"] >= 0.5)).mean())}


def importancia_departamento(series, esc, ind) -> dict:
    """Diagnóstico: cuánto empeora el modelo de 2022 si se barajan los códigos de departamento."""
    cfg = modelo.Configuracion(informe.PRINCIPAL, con_enso=False)
    mod = modelo.Modelo(series, esc, ind, cfg)
    t_2022 = np.flatnonzero(series.anio == 2022)
    t_2022 = t_2022[t_2022 <= mod.t_max]
    mod.pronosticos_puntuales(int(t_2022.max()))
    rng = np.random.default_rng(11)
    log_y = np.log1p(series.y)
    out = {}
    for j, h in enumerate(arnes.HORIZONTES):
        m = mod.ultimos[h]
        e_orig, e_perm = [], []
        for t in t_2022:
            x, base = mod._matriz(int(t), j)
            real = log_y[:, t + h]
            e_orig.append(np.abs(base + m.predict(x) - real))
            xp = x.copy()
            xp[:, 0] = rng.permutation(xp[:, 0])
            e_perm.append(np.abs(base + m.predict(xp) - real))
        out[str(h)] = {"error_original": float(np.mean(e_orig)), "error_barajado": float(np.mean(e_perm))}
    return out


def main() -> None:
    assert huella() == huella_registrada(), "el código cambió desde el prerregistro"
    panel = pd.read_parquet(RAIZ / "data/processed/panel_departamento_semana.parquet")
    ind = enso.indices(enso.leer_sst(RAIZ / "data/external/ersst.v5.el_nino.sst.dat"))
    series = arnes.cargar_series(panel)
    t_eval = arnes.origenes(series, "desarrollo")
    res: dict = {"huella": huella(), "periodo": arnes.PERIODOS["desarrollo"]}

    print("Escenario central...", flush=True)
    central = arnes.ESCENARIOS["central"]
    c = informe.pronosticar(series, central, ind, t_eval)
    res["central"] = informe.metricas(c, central)
    res["central"]["criterio_prerregistrado"] = informe.criterio(res["central"])

    print("Validez del IC (simulación)...", flush=True)
    a, b = c.w[informe.PRINCIPAL], c.w[informe.REF]
    res["cobertura_ic_bootstrap"] = {str(bl): diagnosticos.cobertura_del_ic(a, b, bloque=bl)
                                     for bl in (13, 26, 52)}
    res["permutacion_p"] = {m: diagnosticos.prueba_permutacion(c.w[m], b) for m in c.w if m != informe.REF}
    res["permutacion_p"]["con_vs_sin_enso"] = diagnosticos.prueba_permutacion(c.w[informe.SECUNDARIO], a)

    print("Escenarios de retraso...", flush=True)
    res["retraso"] = {"central": {m: float(c.w[m].mean()) for m in (informe.REF, informe.PRINCIPAL)}}
    for nombre in ("sin_retraso", "optimista", "pesimista"):
        esc = arnes.ESCENARIOS[nombre]
        ce = informe.pronosticar(series, esc, ind, t_eval, con_secundario=False)
        res["retraso"][nombre] = {m: float(ce.w[m].mean()) for m in (informe.REF, informe.PRINCIPAL)}
    for r in res["retraso"].values():
        r["wis_relativo"] = r[informe.PRINCIPAL] / r[informe.REF]

    print("Filas repetidas...", flush=True)
    s_sr = arnes.cargar_series(panel, "casos_sin_repetidos")
    c_sr = informe.pronosticar(s_sr, central, ind, t_eval, con_secundario=False)
    m_sr = informe.metricas(c_sr, central, [informe.REF, informe.PRINCIPAL])
    res["sin_repetidos"] = {"wis_relativo": m_sr["metodos"][informe.PRINCIPAL]["wis_relativo"],
                            "cobertura80": m_sr["metodos"][informe.PRINCIPAL]["cobertura"]["80"]}
    p = panel[panel["departamento"].isin(arnes.DEPARTAMENTOS) & panel["ano"].between(2015, 2022)]
    g = p.groupby("departamento")[["casos", "casos_sin_repetidos"]].sum()
    pct = 100 * (1 - g["casos_sin_repetidos"] / g["casos"])
    res["pct_repetidas_por_departamento"] = pct.round(1).to_dict()

    print("ONI e importancia del departamento...", flush=True)
    res["oni_propio_vs_oficial"] = validar_oni(ind)
    res["importancia_departamento_2022"] = importancia_departamento(series, central, ind)

    (RAIZ / "reports/evaluacion_v04.json").write_text(json.dumps(res, ensure_ascii=False, indent=2),
                                                      encoding="utf-8")
    figuras(res)
    m = res["central"]["metodos"][informe.PRINCIPAL]
    print(f"Principal: WIS relativo {m['wis_relativo']}, cobertura {m['cobertura']}, "
          f"IC bootstrap cubre {res['cobertura_ic_bootstrap']}, permutación {res['permutacion_p']}")


def figuras(res: dict) -> None:
    m = res["central"]["metodos"]
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.6))
    pares = [(informe.PRINCIPAL, MAGENTA, "modelo"), (informe.REF, CIAN, "persistencia")]
    for nombre, color, etiqueta in pares:
        hist = np.array(m[nombre]["pit_histograma"], dtype=float)
        axes[0].step(np.arange(0.05, 1, 0.1), hist / hist.sum() * 10, where="mid", color=color,
                     label=etiqueta)
    axes[0].axhline(1, color=TENUE, ls="--", lw=1)
    axes[0].set_title("Histograma PIT (plano = bien calibrado)")
    axes[0].set_xlabel("nivel del valor observado")
    axes[0].set_ylabel("densidad")
    axes[0].legend(fontsize=8)
    for k, (nombre, color) in enumerate([(informe.PRINCIPAL, MAGENTA), (informe.REF, CIAN)]):
        e = np.array([m[nombre]["cobertura80_por_horizonte"][str(h)] for h in arnes.HORIZONTES])
        x = np.arange(4) + (k - 0.5) * 0.2
        axes[1].errorbar(x, e[:, 0], yerr=[e[:, 0] - e[:, 1], e[:, 2] - e[:, 0]], fmt="o", color=color,
                         capsize=3)
    axes[1].axhline(0.8, color=TENUE, ls="--", lw=1)
    axes[1].set_xticks(range(4), [f"{h} sem." for h in arnes.HORIZONTES])
    axes[1].set_title("Cobertura del intervalo 80 % (IC 95 %)")
    axes[1].set_ylim(0.6, 0.95)
    fig.tight_layout()
    fig.savefig(FIG / "10_calibracion.png")
    plt.close(fig)

    r = res["retraso"]
    orden = ["sin_retraso", "optimista", "central", "pesimista"]
    nombres = ["sin retraso", "optimista", "central", "pesimista"]
    fig, ax = plt.subplots(figsize=(8, 3.4))
    ax.plot(nombres, [r[o][informe.REF] for o in orden], "o-", color=CIAN, label="persistencia")
    ax.plot(nombres, [r[o][informe.PRINCIPAL] for o in orden], "o-", color=MAGENTA, label="modelo")
    ax.set_ylabel("WIS medio (escala log)")
    ax.set_title("Cuánto empeora el pronóstico con el retraso de notificación")
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(FIG / "11_retraso.png")
    plt.close(fig)


if __name__ == "__main__":
    main()
