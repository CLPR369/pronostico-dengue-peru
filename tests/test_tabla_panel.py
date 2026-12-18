"""La tabla que lee el panel cumple su esquema, pesa poco y concuerda con las evaluaciones."""
import json
from pathlib import Path

import pandas as pd
import pytest

from dengue import esquema

RAIZ = Path(__file__).resolve().parents[1]
TABLA = RAIZ / "data/panel/pronosticos.parquet"
RESUMEN = RAIZ / "data/panel/resumen.json"

pytestmark = pytest.mark.skipif(not TABLA.exists(), reason="falta la tabla del panel")


@pytest.fixture(scope="module")
def tabla():
    return pd.read_parquet(TABLA)


def test_esquema(tabla):
    esquema.validar(tabla)
    assert TABLA.stat().st_size / 1e6 < esquema.LIMITE_MB


def test_esquema_rechaza_cuantiles_desordenados(tabla):
    mala = tabla.head(5).copy()
    mala.loc[mala.index[0], "q10"] = mala.loc[mala.index[0], "q90"] + 10
    with pytest.raises(ValueError):
        esquema.validar(mala)


def test_observado_coincide_con_la_tabla_publicada(tabla):
    pub = pd.read_parquet(RAIZ / "data/processed/panel_departamento_semana.parquet")
    m = tabla.merge(pub, left_on=["departamento", "anio_objetivo", "semana_objetivo"],
                    right_on=["departamento", "ano", "semana"], how="left", validate="many_to_one")
    assert (m["observado"] == m["casos"]).all()


def test_cobertura_coincide_con_la_prueba_final(tabla):
    final = json.loads((RAIZ / "reports/prueba_final.json").read_text(encoding="utf-8"))
    t = tabla[(tabla["periodo"] == "final") & (tabla["metodo"] == "modelo")]
    cob = ((t["observado"] >= t["q10"]) & (t["observado"] <= t["q90"])).mean()
    assert cob == pytest.approx(final["resultado"]["metodos"]["lgbm_sin_enso"]["cobertura"]["80"], abs=1e-6)


def test_resumen():
    r = json.loads(RESUMEN.read_text(encoding="utf-8"))
    assert r["version_esquema"] == esquema.VERSION
    assert r["calibracion_baja"] == ["AYACUCHO", "ICA"]
    assert set(r["periodos"]) == set(esquema.PERIODOS)
    assert len(r["sin_datos_suficientes"]) == 5
