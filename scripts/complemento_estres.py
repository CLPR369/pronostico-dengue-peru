"""Complemento de la prueba de estrés, calculado después de verla: valor p por permutación de bloques.

    uv run python scripts/complemento_estres.py

La v0.4.0 mostró que el IC por bootstrap cubre menos de lo nominal, así que se añadió la prueba de
permutación. Este script vuelve a generar los pronósticos de 2023-2024 con el mismo código congelado,
comprueba que el WIS coincide exactamente con reports/prueba_estres.json y solo añade los valores p.
No cambia ni reemplaza el resultado de la prueba.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from dengue import arnes, diagnosticos, enso, informe
from dengue.sello import huella, huella_registrada

RAIZ = Path(__file__).resolve().parents[1]
# Mismos pronósticos que los guardados: idénticos en la misma plataforma; en otra, LightGBM varía un poco.
RTOL = 0.02


def main() -> None:
    assert huella() == huella_registrada()
    previo = json.loads((RAIZ / "reports/prueba_estres.json").read_text(encoding="utf-8"))
    panel = pd.read_parquet(RAIZ / "data/processed/panel_departamento_semana.parquet")
    ind = enso.indices(enso.leer_sst(RAIZ / "data/external/ersst.v5.el_nino.sst.dat"))
    series = arnes.cargar_series(panel)
    t_eval = arnes.origenes(series, "estres")
    c = informe.pronosticar(series, arnes.ESCENARIOS["central"], ind, t_eval)
    for m, v in previo["resultado"]["metodos"].items():
        assert np.isclose(c.w[m].mean(), v["wis_medio_log"], rtol=RTOL), m
    p = {m: diagnosticos.prueba_permutacion(c.w[m], c.w[informe.REF]) for m in c.w if m != informe.REF}
    out = {"nota": "Calculado después de la prueba de estrés, con los mismos pronósticos (verificados).",
           "permutacion_p": p}
    (RAIZ / "reports/prueba_estres_complemento.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(out)


if __name__ == "__main__":
    main()
