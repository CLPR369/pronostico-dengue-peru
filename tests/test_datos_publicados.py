"""Revisa la tabla que se publica en el repositorio contra la auditoría."""
import json
from pathlib import Path

import pandas as pd
import pytest

RAIZ = Path(__file__).resolve().parents[1]
PANEL = RAIZ / "data/processed/panel_departamento_semana.parquet"
AUDITORIA = RAIZ / "reports/auditoria.json"

pytestmark = pytest.mark.skipif(not PANEL.exists(), reason="falta la tabla publicada")


@pytest.fixture(scope="module")
def panel():
    return pd.read_parquet(PANEL)


@pytest.fixture(scope="module")
def cifras():
    return json.loads(AUDITORIA.read_text(encoding="utf-8"))


def test_columnas_sin_datos_individuales(panel):
    assert list(panel.columns) == ["departamento", "ano", "semana", "inicio_semana", "casos",
                                   "casos_sin_repetidos", "confirmados",
                                   "probables", "con_signos", "graves"]


def test_total_coincide_con_auditoria(panel, cifras):
    assert int(panel["casos"].sum()) == cifras["filas"]
    assert panel["departamento"].nunique() == cifras["departamentos"]
    por_anio = panel.groupby("ano")["casos"].sum()
    for r in cifras["por_anio"]:
        assert por_anio[r["ano"]] == r["casos"]


def test_detalle_suprimido(panel):
    for c in ["confirmados", "probables", "con_signos", "graves"]:
        assert not panel[c].dropna().between(1, 4).any()


def test_rejilla_completa(panel):
    n = panel.groupby("departamento").size()
    assert n.nunique() == 1
    assert not panel.duplicated(["departamento", "ano", "semana"]).any()


def test_confirmados_no_deducibles(panel):
    assert not (panel["confirmados"].isna() ^ panel["probables"].isna()).any()


def test_referencia_fijada():
    """La línea base de referencia se fijó en la v0.2.0 (docs/CONTRATO.md, sección 3)."""
    r = json.loads((RAIZ / "reports/lineas_base.json").read_text(encoding="utf-8"))
    assert r["referencia"] == "persistencia"
    assert r["n_origenes"] == 414


def test_codigo_coincide_con_prerregistro():
    """El modelo y la evaluación no cambiaron desde el prerregistro."""
    from dengue.sello import huella, huella_registrada

    assert huella() == huella_registrada()
