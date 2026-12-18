import numpy as np
import pytest

from dengue.evaluacion import NIVELES, bootstrap_bloques, cubre, veredicto, wis, wis_relativo


def test_niveles():
    assert len(NIVELES) == 23
    assert np.allclose(NIVELES + NIVELES[::-1], 1)


def test_wis_de_pronostico_puntual_es_error_absoluto():
    q = np.full((3, 23), 5.0)
    y = np.array([5.0, 7.0, 2.0])
    assert np.allclose(wis(y, q), [0, 2, 3])


def test_wis_premia_intervalos_que_contienen_el_valor():
    y = np.array([10.0])
    angosto_errado = np.tile(np.linspace(0, 2, 23), (1, 1))
    amplio_centrado = np.tile(np.linspace(5, 15, 23), (1, 1))
    assert wis(y, amplio_centrado)[0] < wis(y, angosto_errado)[0]


def test_cobertura():
    q = np.tile(np.linspace(0, 22, 23), (2, 1))  # cuantil i vale i
    y = np.array([11.0, 0.5])
    assert cubre(y, q, 0.5).tolist() == [1.0, 0.0]
    assert cubre(y, q, 0.95).tolist() == [1.0, 0.0]  # intervalo 95 % = [1, 21]
    assert cubre(y, q, 0.98).tolist() == [1.0, 1.0]


def test_relativo_y_bootstrap_identicos():
    w = np.random.default_rng(0).gamma(2, size=(5, 60, 4))
    assert wis_relativo(w, w) == pytest.approx(1)
    est, lo, hi = bootstrap_bloques(w, w, n=50)
    assert est == pytest.approx(1) and lo == pytest.approx(1) and hi == pytest.approx(1)


def test_bootstrap_detecta_mejora_clara():
    w = np.random.default_rng(1).gamma(2, size=(5, 60, 4))
    _, lo, hi = bootstrap_bloques(0.5 * w, w, n=200)
    assert veredicto(lo, hi) == "mejor que la referencia"


def test_regla_de_empate():
    assert veredicto(0.9, 1.1) == "empate"
    assert veredicto(1.05, 1.2) == "peor que la referencia"
