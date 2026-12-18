"""Serie 2026 por departamento y semana, reconstruida desde las salas situacionales del CDC-MINSA.

    uv run python scripts/serie_2026.py

Entrada: data/sala_situacional/transcripcion/2026-SE*.csv, transcritas a mano de la tabla "Dengue según semana
epidemiológica y departamentos" de cada PDF (data/sala_situacional/fuentes.csv). Cada tabla se valida con
sus propios totales por fila y columna; si uno no cuadra, el script se detiene.

Salida:
- data/sala_situacional/serie_2026.csv: casos por departamento y semana 1-48 de 2026. Cada semana se toma
  de la versión más reciente que la trae semana a semana; luego, de la versión más antigua a la más reciente,
  las semanas que cada versión resume en un acumulado (1-15, 1-27, 1-30, 1-33) se escalan para que sumen ese
  acumulado. Así la suma de las semanas 1-33 coincide con la versión SE 48, la más madura disponible.
- reports/retraso_real.json: cómo cambia el valor de una semana entre versiones sucesivas del informe.
- reports/figures/13_retraso_real.png: la misma semana en cada versión del informe.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

RAIZ = Path(__file__).resolve().parents[1]
DIR = RAIZ / "data/sala_situacional"
TOTAL = "TOTAL PERU"
ULTIMA = 48


def leer(version: str) -> tuple[dict[str, dict[int, int]], dict[str, int]]:
    """Semanas sueltas y acumulado previo (si lo hay) de una versión, validados con sus totales."""
    filas = list(csv.reader((DIR / f"transcripcion/{version}.csv").open(encoding="utf-8")))
    cab, cuerpo = filas[0], [[f[0], *map(int, f[1:])] for f in filas[1:]]
    deps, tot = cuerpo[:-1], cuerpo[-1]
    assert tot[0] == TOTAL, version
    for f in deps:
        assert sum(f[1:-1]) == f[-1], f"{version}: la fila {f[0]} no suma su total"
    for j in range(1, len(cab)):
        assert sum(f[j] for f in deps) == tot[j], f"{version}: la columna {cab[j]} no suma su total"
    semanas = {f[0]: {int(c): f[j] for j, c in enumerate(cab) if c.isdigit()} for f in cuerpo}
    previo = {f[0]: f[cab.index("acum_previo")] for f in cuerpo} if "acum_previo" in cab else {}
    return semanas, previo


def main() -> None:
    versiones = [r["version"] for r in csv.DictReader((DIR / "fuentes.csv").open(encoding="utf-8"))]
    datos = {v: leer(v) for v in versiones}
    edad = {v: int(v[-2:]) for v in versiones}

    # 1) Serie: cada semana, de la versión más reciente que la trae suelta.
    deps = sorted(set().union(*(d[0].keys() for d in datos.values())) - {TOTAL})
    serie = {d: np.zeros(ULTIMA) for d in deps}
    origen = {}
    for s in range(1, ULTIMA + 1):
        v = max((v for v in versiones if s in datos[v][0][TOTAL]), key=edad.get)
        origen[s] = v
        for d in deps:
            serie[d][s - 1] = datos[v][0].get(d, {}).get(s, 0)
    # 2) Escala en cascada: cada versión con un acumulado previo (semanas 1..B) fija la suma de esas
    #    semanas; se aplican de la más antigua a la más reciente, así manda el dato más maduro.
    factores = {d: 1.0 for d in deps}
    for v in sorted(versiones, key=edad.get):
        semanas_v, previo = datos[v]
        if not previo:
            continue
        b = min(semanas_v[TOTAL]) - 1
        for d in deps:
            suma = serie[d][:b].sum()
            if suma:
                f = previo.get(d, 0) / suma
                serie[d][:b] *= f
                factores[d] *= f
    factores = {d: round(f, 4) for d, f in factores.items()}
    filas = [("departamento", "ano", "semana", "casos", "version_origen")]
    for d in deps:
        enteros = np.round(serie[d]).astype(int)
        filas += [(d, 2026, s, int(enteros[s - 1]), origen[s]) for s in range(1, ULTIMA + 1)]
    with (DIR / "serie_2026.csv").open("w", newline="", encoding="utf-8") as fh:
        csv.writer(fh).writerows(filas)

    # 3) Retraso real: valor de la semana s en la versión v (de edad v - s) frente a la versión SE 48,
    #    solo para semanas que en SE 48 ya tienen al menos 6 semanas de antigüedad.
    ref = datos[f"2026-SE{ULTIMA}"][0][TOTAL]
    por_edad: dict[int, list[float]] = {}
    for v in versiones[:-1]:
        for s, x in datos[v][0][TOTAL].items():
            if s in ref and ULTIMA - s >= 6:
                por_edad.setdefault(edad[v] - s, []).append(x / ref[s])
    # Completitud de la última semana: SE 46 en la versión SE 46 frente a SE 48.
    ultima = datos["2026-SE46"][0][TOTAL][46] / ref[46]
    res = {
        "descripcion": "Razón entre el valor de una semana publicado k semanas después y su valor en la "
                       "versión SE 48 (nacional, semanas con al menos 6 semanas de antigüedad en SE 48).",
        "por_antiguedad": {str(k): {"mediana": round(float(np.median(r)), 3), "n": len(r)}
                           for k, r in sorted(por_edad.items())},
        "ultima_semana_en_su_informe_frente_a_dos_semanas_despues": round(ultima, 3),
        "factor_escala_total_por_departamento": factores,
        "version_por_semana": origen,
    }
    (RAIZ / "reports/retraso_real.json").write_text(json.dumps(res, ensure_ascii=False, indent=2),
                                                     encoding="utf-8")
    figura(datos, versiones)
    print(json.dumps(res["por_antiguedad"]), res["ultima_semana_en_su_informe_frente_a_dos_semanas_despues"])
    print({d: factores[d] for d in ("PIURA", "LIMA", "LA LIBERTAD", "LAMBAYEQUE", "SAN MARTIN")})


def figura(datos, versiones) -> None:
    panel, texto, tenue, linea = "#15103A", "#ECE9FF", "#A49CC8", "#6B6394"
    colores = {"2026-SE38": "#8B5CF6", "2026-SE42": "#22D3EE", "2026-SE46": "#FBBF24", "2026-SE48": "#E040FB"}
    plt.rcParams.update({
        "figure.dpi": 130, "axes.spines.top": False, "axes.spines.right": False, "font.size": 10,
        "figure.facecolor": panel, "axes.facecolor": panel, "savefig.facecolor": panel, "text.color": texto,
        "axes.labelcolor": texto, "axes.titlecolor": texto, "xtick.color": tenue, "ytick.color": tenue,
        "axes.edgecolor": linea, "axes.grid": True, "grid.color": "#2A2357", "legend.frameon": False,
        "legend.labelcolor": texto, "axes.titleweight": "bold"})
    fig, ax = plt.subplots(figsize=(8, 4.2))
    for v in versiones:
        if v not in colores:
            continue
        sem = sorted(s for s in datos[v][0][TOTAL] if s >= 24)
        ax.plot(sem, [datos[v][0][TOTAL][s] for s in sem], marker="o", ms=3, lw=1.8, color=colores[v],
                label=f"Informe de la SE {v[-2:]}")
    ax.set_xlabel("Semana epidemiológica de inicio de síntomas, 2026")
    ax.set_ylabel("Casos notificados en el Perú")
    ax.set_title("La misma semana cambia de un informe al siguiente")
    ax.legend(loc="upper left")
    fig.text(0.01, 0.01, "Fuente: salas situacionales de dengue del CDC-MINSA, transcritas. "
             "Cada línea termina en la última semana de su informe.", fontsize=7.5, color=tenue)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(RAIZ / "reports/figures/13_retraso_real.png")


if __name__ == "__main__":
    main()
