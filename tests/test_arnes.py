import numpy as np
import pandas as pd
import pytest

from dengue import arnes, lineas_base
from dengue.calendario import semanas_entre


@pytest.fixture
def series():
    semanas = semanas_entre(2010, 2025)
    rng = np.random.default_rng(3)
    filas = []
    for dep in ["A", "B"]:
        for a, s in semanas:
            nivel = 50 + 40 * np.sin(2 * np.pi * s / 52) + (10 if dep == "A" else 0)
            filas.append((dep, a, s, int(rng.poisson(max(nivel, 1)))))
    panel = pd.DataFrame(filas, columns=["departamento", "ano", "semana", "casos"])
    return arnes.cargar_series(panel, departamentos=["A", "B"])


def test_vista_respeta_embargo_y_reduce(series):
    t = arnes.indice_semana(series, 2016, 10)
    esc = arnes.ESCENARIOS["central"]
    v = arnes.vista(series, t, esc)
    assert v.shape[1] == t - esc.embargo + 1
    assert (v[:, -3:] <= series.y[:, t - 4:t - 1]).all()
    assert np.array_equal(v[:, :-3], series.y[:, :t - 4])
    assert np.array_equal(v, arnes.vista(series, t, esc))  # misma semilla, misma vista


def test_sin_retraso_ve_todo_hasta_el_origen(series):
    t = arnes.indice_semana(series, 2016, 10)
    assert np.array_equal(arnes.vista(series, t, arnes.ESCENARIOS["sin_retraso"]), series.y[:, :t + 1])


def test_origenes_dentro_del_periodo(series):
    t = arnes.origenes(series, "desarrollo")
    assert series.anio[t + 1].min() == 2015
    assert series.anio[t + 4].max() == 2022


def test_2025_sellado(series):
    with pytest.raises(PermissionError):
        arnes.origenes(series, "final")
    assert len(arnes.origenes(series, "final", permitir_final=True)) > 0


def test_lineas_base_sin_fuga(series):
    """Cambiar las semanas posteriores al embargo no debe cambiar el pronóstico."""
    esc = arnes.ESCENARIOS["central"]
    t = np.array([arnes.indice_semana(series, 2016, 20)])
    antes = lineas_base.pronosticar(series, esc, t)
    alterada = arnes.Series(series.departamentos, series.anio, series.semana, series.y.copy())
    alterada.y[:, t[0] - esc.embargo + 1:] *= 100
    despues = lineas_base.pronosticar(alterada, esc, t)
    for m in lineas_base.TODAS:
        assert np.allclose(antes[m], despues[m]), m


def test_cuantiles_ordenados_y_no_negativos(series):
    t = arnes.origenes(series, "desarrollo")[:20]
    q = lineas_base.pronosticar(series, arnes.ESCENARIOS["central"], t)
    for m, qq in q.items():
        assert (qq >= 0).all(), m
        assert (np.diff(qq, axis=-1) >= -1e-9).all(), m
