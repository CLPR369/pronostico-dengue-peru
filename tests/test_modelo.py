from datetime import date

import numpy as np
import pandas as pd
import pytest

from dengue import arnes, enso, modelo
from dengue.calendario import semanas_entre


@pytest.fixture
def series():
    rng = np.random.default_rng(5)
    filas = []
    for dep in ["A", "B", "C"]:
        for a, s in semanas_entre(2010, 2016):
            nivel = 30 + 25 * np.sin(2 * np.pi * s / 52) + (a - 2010) * 3
            filas.append((dep, a, s, int(rng.poisson(max(nivel, 1)))))
    panel = pd.DataFrame(filas, columns=["departamento", "ano", "semana", "casos"])
    return arnes.cargar_series(panel, departamentos=["A", "B", "C"])


@pytest.fixture
def indices():
    meses = [(a, m) for a in range(1975, 2017) for m in range(1, 13)]
    sst = pd.DataFrame({"anio": [a for a, _ in meses], "mes": [m for _, m in meses],
                        "nino34": 27 + np.sin(np.arange(len(meses)) / 7),
                        "nino12": 24 + np.cos(np.arange(len(meses)) / 9)})
    return enso.indices(sst)


def test_indices_enso_son_anomalias_de_3_meses(indices):
    base = indices[indices["anio"].between(1981, 2010)]
    assert abs(base["nino34"].mean()) < 0.1
    assert indices["nino34"].notna().all()


def test_enso_usa_dos_meses_de_rezago(indices):
    v = enso.en_origen(indices, np.array([2015]), np.array([5]))
    esperado = indices.set_index(["anio", "mes"]).loc[(2015, 3), "nino34"]
    assert v[0, 0] == pytest.approx(esperado)


def test_mes_de_semana(series):
    anios, meses = modelo.mes_de_semana(series)
    i = arnes.indice_semana(series, 2011, 1)  # 2 al 8 de enero de 2011
    assert (anios[i], meses[i]) == (2011, 1)
    assert date(2011, 1, 5).month == meses[i]


def test_modelo_sin_fuga(series, indices):
    """Alterar semanas posteriores a t − embargo no cambia el pronóstico hecho en t."""
    esc = arnes.ESCENARIOS["central"]
    cfg = modelo.Configuracion("prueba", parametros={**modelo.PARAMETROS, "num_threads": 1}, n_arboles=20)
    t = arnes.indice_semana(series, 2015, 20)
    p1 = modelo.Modelo(series, esc, indices, cfg).pronosticos_puntuales(t)
    alterada = arnes.Series(series.departamentos, series.anio, series.semana, series.y.copy())
    alterada.y[:, t - esc.embargo + 1:] *= 50
    p2 = modelo.Modelo(alterada, esc, indices, cfg).pronosticos_puntuales(t)
    assert np.allclose(p1[:, t], p2[:, t])
    assert not np.isnan(p1[:, t]).any()


def test_cuantiles_del_modelo(series, indices):
    esc = arnes.ESCENARIOS["central"]
    cfg = modelo.Configuracion("prueba", con_enso=False, n_arboles=20)
    t_eval = arnes.origenes(series, "desarrollo")[:10]
    p = modelo.Modelo(series, esc, indices, cfg).pronosticos_puntuales(int(t_eval.max()))
    q = modelo.cuantiles(series, esc, p, t_eval)
    assert q.shape == (3, 10, 4, 23)
    assert (q >= 0).all()
    assert (np.diff(q, axis=-1) >= -1e-9).all()
