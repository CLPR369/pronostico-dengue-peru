"""Análisis de sensibilidad exploratorio, calculado después de las pruebas (v0.5.0).

    uv run python scripts/sensibilidad.py

Regenera los pronósticos de los tres periodos con el código congelado, comprueba que el WIS coincide con
los resultados guardados y calcula:
- cuántos departamentos tuvieron más error que la persistencia, en escala log y en número de casos;
- el WIS relativo con IC por bootstrap de bloques de 26 y 52 semanas.
No reemplaza los resultados prerregistrados. Escribe reports/sensibilidad.json.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from dengue import arnes, enso, evaluacion, informe
from dengue.sello import huella, huella_registrada

RAIZ = Path(__file__).resolve().parents[1]
# Mismos pronósticos que los guardados: idénticos en la misma plataforma; en otra, LightGBM varía un poco.
RTOL = 0.02
GUARDADOS = {"desarrollo": ("evaluacion_v04", ["central"]), "estres": ("prueba_estres", ["resultado"]),
             "final": ("prueba_final", ["resultado"])}


def main() -> None:
    assert huella() == huella_registrada(), "el código cambió desde el prerregistro"
    panel = pd.read_parquet(RAIZ / "data/processed/panel_departamento_semana.parquet")
    ind = enso.indices(enso.leer_sst(RAIZ / "data/external/ersst.v5.el_nino.sst.dat"))
    series = arnes.cargar_series(panel)
    esc = arnes.ESCENARIOS["central"]
    out: dict = {"nota": "Exploratorio, calculado después de las pruebas con los mismos pronósticos."}
    for periodo, (archivo, ruta) in GUARDADOS.items():
        print(periodo, flush=True)
        t_eval = arnes.origenes(series, periodo, permitir_final=(periodo == "final"))
        c = informe.pronosticar(series, esc, ind, t_eval, con_secundario=False)
        guardado = json.loads((RAIZ / f"reports/{archivo}.json").read_text(encoding="utf-8"))
        for clave in ruta:
            guardado = guardado[clave]
        for m in (informe.REF, informe.PRINCIPAL):
            assert np.isclose(c.w[m].mean(), guardado["metodos"][m]["wis_medio_log"], rtol=RTOL), (periodo, m)
        a, b = c.w[informe.PRINCIPAL], c.w[informe.REF]
        nat_a = evaluacion.wis(c.y, c.q[informe.PRINCIPAL])
        nat_b = evaluacion.wis(c.y, c.q[informe.REF])
        r_log = a.mean(axis=(1, 2)) / b.mean(axis=(1, 2))
        r_nat = nat_a.mean(axis=(1, 2)) / np.maximum(nat_b.mean(axis=(1, 2)), 1e-9)
        out[periodo] = {
            "n_origenes": int(len(t_eval)),
            "departamentos_peores_log": int((r_log > 1).sum()),
            "departamentos_peores_casos": int((r_nat > 1).sum()),
            "n_departamentos": int(len(r_log)),
            "wis_relativo_casos_total": float(nat_a.sum() / nat_b.sum()),
            "ic_bloques": {str(bl): list(evaluacion.bootstrap_bloques(a, b, bloque=bl))
                           for bl in (13, 26, 52) if bl < len(t_eval)},
            "por_departamento_log": dict(zip(series.departamentos, r_log.round(3).tolist(), strict=True)),
            "por_departamento_casos": dict(zip(series.departamentos, r_nat.round(3).tolist(), strict=True)),
        }
    (RAIZ / "reports/sensibilidad.json").write_text(json.dumps(out, ensure_ascii=False, indent=2),
                                                    encoding="utf-8")
    for p in GUARDADOS:
        o = out[p]
        print(p, o["departamentos_peores_log"], o["departamentos_peores_casos"],
              round(o["wis_relativo_casos_total"], 3),
              {k: [round(x, 3) for x in v] for k, v in o["ic_bloques"].items()})


if __name__ == "__main__":
    main()
