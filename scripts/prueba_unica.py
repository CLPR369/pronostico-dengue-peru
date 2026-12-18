"""Pruebas de una sola ejecución: estrés (2023-2024) y final (2025). Ver docs/PRERREGISTRO.md.

    uv run python scripts/prueba_unica.py estres
    uv run python scripts/prueba_unica.py final

Cada prueba se niega a correr si el código cambió desde el prerregistro, si hay cambios sin commit o si
su resultado ya existe. La final exige que la de estrés ya esté hecha. El resultado se guarda tal cual,
con el commit y la huella del código, en reports/prueba_<nombre>.json.
"""
from __future__ import annotations

import argparse
import json
import subprocess
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd

from dengue import arnes, enso, informe
from dengue.sello import huella, huella_registrada

RAIZ = Path(__file__).resolve().parents[1]
PERIODO = {"estres": "estres", "final": "final"}
SEMANAS_PROVISIONALES = 8


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=RAIZ, capture_output=True, text=True, check=True).stdout.strip()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("prueba", choices=list(PERIODO))
    nombre = ap.parse_args().prueba
    salida = RAIZ / f"reports/prueba_{nombre}.json"
    if salida.exists():
        raise SystemExit(f"{salida.name} ya existe: la prueba se ejecuta una sola vez.")
    if nombre == "final" and not (RAIZ / "reports/prueba_estres.json").exists():
        raise SystemExit("Primero va la prueba de estrés.")
    if huella() != huella_registrada():
        raise SystemExit("El código cambió desde el prerregistro.")
    if git("status", "--porcelain", "--untracked-files=no"):
        raise SystemExit("Hay cambios sin commit: la prueba debe quedar ligada a un commit.")

    panel = pd.read_parquet(RAIZ / "data/processed/panel_departamento_semana.parquet")
    ind = enso.indices(enso.leer_sst(RAIZ / "data/external/ersst.v5.el_nino.sst.dat"))
    series = arnes.cargar_series(panel)
    esc = arnes.ESCENARIOS["central"]
    t_eval = arnes.origenes(series, PERIODO[nombre], permitir_final=(nombre == "final"))

    res = {"prueba": nombre, "periodo": arnes.PERIODOS[PERIODO[nombre]],
           "ejecutada": datetime.now(UTC).isoformat(timespec="seconds"),
           "commit": git("rev-parse", "HEAD"), "huella": huella()}
    c = informe.pronosticar(series, esc, ind, t_eval)
    res["resultado"] = informe.metricas(c, esc)
    res["criterio_prerregistrado"] = informe.criterio(res["resultado"])

    if nombre == "final":
        # Sin las últimas semanas de 2025, que pueden tener notificaciones tardías pendientes.
        ultima = int(np.flatnonzero(series.anio == 2025).max())
        t_sin = t_eval[t_eval + max(arnes.HORIZONTES) <= ultima - SEMANAS_PROVISIONALES]
        c2 = informe.pronosticar(series, esc, ind, t_sin)
        res["sin_semanas_provisionales"] = informe.metricas(c2, esc)
        res["sin_semanas_provisionales"]["criterio_prerregistrado"] = informe.criterio(
            res["sin_semanas_provisionales"])

    salida.write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    m = res["resultado"]["metodos"][informe.PRINCIPAL]
    veredicto = res['criterio_prerregistrado']['resultado'].upper()
    print(f"{nombre}: {veredicto} | WIS relativo {m['wis_relativo']}"
          f" | cobertura 80 % {m['cobertura']['80']:.3f} | orígenes {res['resultado']['n_origenes']}")


if __name__ == "__main__":
    main()
