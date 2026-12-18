"""Pronóstico prospectivo con el modelo congelado, desde la última sala situacional publicada.

    uv run python scripts/pronostico_prospectivo.py --origen 2026-50

El origen es la semana en curso. Con un embargo de 2 semanas (docs/CONTRATO.md), lo visible llega hasta
la semana origen − 2, que es la última que trae el informe semanal del CDC-MINSA. Se pronostican las
semanas origen + 1 ... origen + 4.

- Modelo: la configuración principal registrada (LightGBM sin El Niño), sin cambios, reentrenada como
  siempre al inicio del año del origen. Sus cuantiles salen de sus errores fuera de muestra hasta 2025.
- Lo visible en el origen es el dato real del informe, tal como se publicó: sin el retraso simulado
  del escenario central, porque el retraso ya viene en el dato.
- Referencias: persistencia (la principal) y las demás líneas base del contrato.
- Sensibilidad (no es el pronóstico registrado): el mismo modelo con lo visible corregido por el
  retraso real medido en reports/retraso_real.json.

Salida: forecasts/<origen>.csv y forecasts/<origen>.json. El script se niega a sobrescribirlos.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd

from dengue import arnes, enso, informe, lineas_base, modelo
from dengue.calendario import inicio_semana, semanas_del_anio
from dengue.evaluacion import NIVELES
from dengue.sello import huella, huella_registrada

RAIZ = Path(__file__).resolve().parents[1]
SERIE_2026 = RAIZ / "data/sala_situacional/serie_2026.csv"
REAL = arnes.Escenario("real", 2, ())
I10, I50, I90 = (int(np.flatnonzero(NIVELES == n)[0]) for n in (0.1, 0.5, 0.9))


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=RAIZ, capture_output=True, text=True, check=True).stdout.strip()


def semanas_desde(anio: int, semana: int, n: int) -> list[tuple[int, int]]:
    out = []
    for _ in range(n):
        semana += 1
        if semana > semanas_del_anio(anio):
            anio, semana = anio + 1, 1
        out.append((anio, semana))
    return out


def construir_series(anio_o: int, sem_o: int) -> arnes.Series:
    """Panel 2010-2025 + serie 2026 del informe + semanas futuras vacías (NaN) hasta origen + 4."""
    panel = pd.read_parquet(RAIZ / "data/processed/panel_departamento_semana.parquet")
    nuevo = pd.read_csv(SERIE_2026)
    ultima = int(nuevo["semana"].max())
    fin = semanas_desde(anio_o, sem_o, 4)[-1]
    faltan = [(a, s) for a, s in semanas_desde(2026, ultima, 60) if (a, s) <= fin]
    todo = pd.concat([panel[["departamento", "ano", "semana", "casos"]],
                      nuevo[["departamento", "ano", "semana", "casos"]]], ignore_index=True)
    p = todo[(todo["ano"] >= arnes.ANIO_INICIO) & todo["departamento"].isin(arnes.DEPARTAMENTOS)]
    tabla = p.pivot_table(index="departamento", columns=["ano", "semana"], values="casos", aggfunc="sum")
    columnas = sorted(set(tabla.columns) | set(faltan))
    indice = pd.MultiIndex.from_tuples(columnas, names=["ano", "semana"])
    tabla = tabla.reindex(index=arnes.DEPARTAMENTOS, columns=indice)
    cols = tabla.columns.to_frame(index=False)
    return arnes.Series(arnes.DEPARTAMENTOS, cols["ano"].to_numpy(), cols["semana"].to_numpy(),
                        tabla.to_numpy(dtype=float))


def corregir(v: np.ndarray) -> np.ndarray:
    """Lo visible dividido por la razón mediana medida para cada antigüedad (sensibilidad)."""
    r = json.loads((RAIZ / "reports/retraso_real.json").read_text(encoding="utf-8"))
    razon = {int(k): x["mediana"] for k, x in r["por_antiguedad"].items()}
    razon[0] = r["ultima_semana_en_su_informe_frente_a_dos_semanas_despues"] * razon[2]
    w = v.copy()
    for k in range(0, 9):
        w[:, -1 - k] = v[:, -1 - k] / razon.get(k, 1.0)
    return w


def pronostico_modelo(series: arnes.Series, ind, t: int, vista_origen: np.ndarray) -> np.ndarray:
    """Cuantiles (D, H, niveles) del modelo principal en el origen t, con lo visible dado."""
    esc = arnes.ESCENARIOS["central"]
    cfg = modelo.Configuracion(informe.PRINCIPAL, con_enso=False)
    m = modelo.Modelo(series, esc, ind, cfg)
    # Lo visible en el origen es el dato real: se fija antes de pronosticar.
    original = arnes.vista
    try:
        modelo.vista = lambda s, tt, e: vista_origen.copy() if tt == t else original(s, tt, e)
        p = m.pronosticos_puntuales(t)
    finally:
        modelo.vista = original
    # Cuantiles solo con errores de orígenes cuyo objetivo es de 2025 o antes.
    ultimo = int(np.flatnonzero(series.anio == 2025).max())
    p_err = p.copy()
    for j, h in enumerate(arnes.HORIZONTES):
        p_err[:, ultimo - h + 1:, j] = np.nan
    p_err[:, t, :] = p[:, t, :]
    return modelo.cuantiles(series, esc, p_err, np.array([t]))[:, 0]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--origen", required=True, help="año-semana en curso, p. ej. 2026-50")
    args = ap.parse_args()
    anio_o, sem_o = map(int, args.origen.split("-"))
    nombre = f"{anio_o}-SE{sem_o:02d}"
    destino = RAIZ / "forecasts"
    destino.mkdir(exist_ok=True)
    if (destino / f"{nombre}.json").exists():
        raise SystemExit(f"forecasts/{nombre}.json ya existe: un pronóstico registrado no se rehace.")
    if huella() != huella_registrada():
        raise SystemExit("El código del modelo cambió desde el prerregistro.")

    series = construir_series(anio_o, sem_o)
    t = arnes.indice_semana(series, anio_o, sem_o)
    visible = arnes.vista(series, t, REAL)
    if np.isnan(visible).any():
        raise SystemExit("Lo visible en el origen tiene huecos: falta la sala situacional de origen − 2.")
    ind = enso.indices(enso.leer_sst(RAIZ / "data/external/ersst.v5.el_nino.sst.dat"))

    q_mod = pronostico_modelo(series, ind, t, visible)
    q_sen = pronostico_modelo(series, ind, t, corregir(visible))
    q_base = {k: v[:, 0] for k, v in lineas_base.pronosticar(series, REAL, np.array([t])).items()}

    objetivos = semanas_desde(anio_o, sem_o, 4)
    filas = []
    for i, d in enumerate(series.departamentos):
        for j, (a, s) in enumerate(objetivos):
            filas.append({
                "departamento": d, "horizonte": j + 1, "anio": a, "semana": s,
                "inicio_semana": inicio_semana(a, s).isoformat(),
                "ultimo_visible": int(visible[i, -1]),
                "persistencia": round(float(q_base["persistencia"][i, j, I50]), 1),
                "modelo_mediana": round(float(q_mod[i, j, I50]), 1),
                "modelo_p10": round(float(q_mod[i, j, I10]), 1),
                "modelo_p90": round(float(q_mod[i, j, I90]), 1),
                "estacional": round(float(q_base["estacional"][i, j, I50]), 1),
                "sensibilidad_retraso_mediana": round(float(q_sen[i, j, I50]), 1),
            })
    tabla = pd.DataFrame(filas)
    tabla.to_csv(destino / f"{nombre}.csv", index=False)

    cuantiles = {
        "niveles": NIVELES.tolist(),
        "departamentos": series.departamentos,
        "objetivos": [f"{a}-SE{s:02d}" for a, s in objetivos],
        **{m: np.round(q, 1).tolist() for m, q in
           [("modelo", q_mod), ("persistencia", q_base["persistencia"]),
            ("climatologia", q_base["climatologia"]), ("estacional", q_base["estacional"])]},
    }
    entrada = SERIE_2026.read_bytes()
    meta = {
        "origen": nombre, "visible_hasta": f"{series.anio[t - 2]}-SE{series.semana[t - 2]:02d}",
        "objetivos": cuantiles["objetivos"],
        "generado": datetime.now(UTC).isoformat(timespec="seconds"),
        "commit": git("rev-parse", "HEAD"), "huella_modelo": huella(),
        "sha256_serie_2026": hashlib.sha256(entrada).hexdigest(),
        "sha256_csv": hashlib.sha256((destino / f"{nombre}.csv").read_bytes()).hexdigest(),
        "aviso": "Ejercicio de evaluación metodológica personal. No es un pronóstico oficial ni una alerta; "
                 "no sustituye la vigilancia del CDC-MINSA y no debe usarse para decidir nada.",
        "cuantiles": cuantiles,
    }
    (destino / f"{nombre}.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    nac = tabla.groupby("semana", sort=False)[["persistencia", "modelo_mediana",
                                                "sensibilidad_retraso_mediana"]].sum().round(0)
    print(nac.to_string())


if __name__ == "__main__":
    main()
