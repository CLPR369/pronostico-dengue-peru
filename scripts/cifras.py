"""Genera docs/CIFRAS.md y la figura resumen de las tres evaluaciones.

    uv run python scripts/cifras.py

Cada cifra del README sale de reports/*.json; tests/test_cifras.py comprueba que el README las use tal cual.
"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from dengue.cifras import MODELO, SECUNDARIO, cifras, leer

RAIZ = Path(__file__).resolve().parents[1]
CIAN, MAGENTA, AMBAR = "#22D3EE", "#E040FB", "#FBBF24"
PANEL, TEXTO, TENUE, LINEA = "#15103A", "#ECE9FF", "#A49CC8", "#6B6394"
plt.rcParams.update({
    "figure.dpi": 130, "axes.spines.top": False, "axes.spines.right": False, "axes.titleweight": "bold",
    "font.size": 10, "figure.facecolor": PANEL, "axes.facecolor": PANEL, "savefig.facecolor": PANEL,
    "text.color": TEXTO, "axes.labelcolor": TEXTO, "axes.titlecolor": TEXTO, "xtick.color": TENUE,
    "ytick.color": TENUE, "axes.edgecolor": LINEA, "axes.grid": True, "grid.color": "#2A2357",
    "grid.linewidth": 0.6, "legend.labelcolor": TEXTO, "legend.frameon": False})


def escribir_md() -> None:
    filas = ["| Cifra | Valor | Fuente |", "|---|---|---|"]
    filas += [f"| {d} | {v} | `reports/{f.split(':')[0]}` |" for d, v, f in cifras()]
    texto = ("# Cifras del README\n\nGenerado por `scripts/cifras.py` desde `reports/*.json`. "
             "`tests/test_cifras.py` falla si el README no usa estos valores.\n\n" + "\n".join(filas) + "\n")
    (RAIZ / "docs/CIFRAS.md").write_text(texto, encoding="utf-8", newline="\n")


def figura() -> None:
    v4, es, fi = leer("evaluacion_v04"), leer("prueba_estres"), leer("prueba_final")
    periodos = [("Desarrollo\n2015-2022", v4["central"]), ("Estrés\n2023-2024", es["resultado"]),
                ("Final\n2025", fi["resultado"])]
    metodos = [(MODELO, MAGENTA, "modelo"), (SECUNDARIO, AMBAR, "modelo con El Niño"),
               ("media_movil", CIAN, "media móvil")]
    fig, ax = plt.subplots(figsize=(8.5, 3.8))
    for k, (m, color, etiqueta) in enumerate(metodos):
        for i, (_, r) in enumerate(periodos):
            e, lo, hi = r["metodos"][m]["wis_relativo"]
            y = i + (k - 1) * 0.22
            ax.errorbar(e, y, xerr=[[e - lo], [hi - e]], fmt="o", color=color, capsize=3,
                        label=etiqueta if i == 0 else None)
    ax.axvline(1, color=TENUE, ls="--", lw=1)
    ax.set_yticks(range(3), [p for p, _ in periodos])
    ax.invert_yaxis()
    ax.set_xlabel("WIS relativo a la persistencia (menor es mejor)\n"
                  "IC bootstrap nominal 95 %, cobertura real ≈84 %")
    ax.set_title("El modelo frente a la persistencia en las tres evaluaciones")
    ax.legend(fontsize=8, loc="lower right")
    fig.tight_layout()
    fig.savefig(RAIZ / "reports/figures/12_tres_evaluaciones.png")
    plt.close(fig)


if __name__ == "__main__":
    escribir_md()
    figura()
    for d, v, _ in cifras():
        print(f"{d}: {v}")
