import pandas as pd
import pytest

from dengue.ingest import COLUMNAS, edad_en_anios, limpiar


def test_repara_enie(casos_sinteticos):
    assert (casos_sinteticos.loc[casos_sinteticos["departamento"] == "PIURA", "distrito"] == "PARIÑAS").all()
    assert not casos_sinteticos["distrito"].str.contains("�").any()


def test_edad_en_anios():
    e = edad_en_anios(pd.Series([30, 6, 73, 814]), pd.Series(["A", "M", "D", "A"]))
    assert e[0] == 30
    assert e[1] == pytest.approx(0.5)
    assert e[2] == pytest.approx(0.2, abs=0.01)
    assert pd.isna(e[3])  # edad imposible


def test_tipos(casos_sinteticos):
    assert casos_sinteticos["ano"].dtype.kind == "i"
    assert casos_sinteticos["semana"].dtype.kind == "i"
    assert casos_sinteticos["ubigeo"].str.len().eq(6).all()


def test_falla_si_falta_columna():
    with pytest.raises(ValueError):
        limpiar(pd.DataFrame(columns=[c for c in COLUMNAS if c != "semana"]))
