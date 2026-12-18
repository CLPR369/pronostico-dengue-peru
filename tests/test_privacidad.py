"""Ningún agregado publicado permite deducir una celda oculta de 1-4 casos."""
import json
from pathlib import Path

import pandas as pd
import pytest

from dengue.privacidad import PCT_COLUMNA, deducible, proteger_resumen

RAIZ = Path(__file__).resolve().parents[1]
PANEL = RAIZ / "data/processed/panel_departamento_semana.parquet"


def test_deducible():
    assert deducible(3, 1)          # una sola celda oculta
    assert deducible(2, 2)          # todas valen 1
    assert deducible(8, 2)          # todas valen 4
    assert not deducible(5, 2)      # 1+4, 2+3, ...
    assert not deducible(0, 0)


def test_proteger_resumen():
    filas = [{"ano": 2002, "pct_graves": 0.1}, {"ano": 2003, "pct_graves": 0.2}]
    out = proteger_resumen(filas, {"pct_graves": [2002]})
    assert out[0]["pct_graves"] is None and out[1]["pct_graves"] == 0.2
    assert filas[0]["pct_graves"] == 0.1


@pytest.mark.skipif(not PANEL.exists(), reason="falta la tabla publicada")
def test_agregados_publicados_no_revelan_celdas_ocultas():
    panel = pd.read_parquet(PANEL)
    a = json.loads((RAIZ / "reports/auditoria.json").read_text(encoding="utf-8"))
    # Totales anuales nacionales, reconstruidos desde los porcentajes publicados.
    for fila in a["por_anio"]:
        anio = panel[panel["ano"] == fila["ano"]]
        for pct, col in PCT_COLUMNA.items():
            if fila[pct] is None:
                assert fila["ano"] in a["supresion_complementaria"][pct]
                continue
            total = round(fila[pct] * fila["casos"] / 100)
            assert not (1 <= total <= 4), (fila["ano"], pct)
            residuo = total - int(anio[col].sum())
            assert not deducible(residuo, int(anio[col].isna().sum())), (fila["ano"], pct)
    # Totales de todo el periodo.
    totales = {"probables": a["tipo_dx"]["P"], "graves": a["enfermedad"]["DENGUE GRAVE"],
               "con_signos": a["enfermedad"]["DENGUE CON SIGNOS DE ALARMA"]}
    for col, total in totales.items():
        assert not deducible(total - int(panel[col].sum()), int(panel[col].isna().sum())), col


def test_sin_edad_maxima_publicada():
    a = json.loads((RAIZ / "reports/auditoria.json").read_text(encoding="utf-8"))
    assert "max" not in a["edad_anios"]
