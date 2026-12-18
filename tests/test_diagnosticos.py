import numpy as np

from dengue import diagnosticos
from dengue.evaluacion import NIVELES


def test_pit_uniforme_si_el_pronostico_es_correcto():
    rng = np.random.default_rng(0)
    y = rng.normal(size=4000)
    from statistics import NormalDist

    q = np.tile([NormalDist().inv_cdf(n) for n in NIVELES], (len(y), 1))
    hist = np.histogram(diagnosticos.pit(y, q), bins=10, range=(0, 1))[0] / len(y)
    assert np.all(np.abs(hist - 0.1) < 0.03)


def test_pit_con_ceros_usa_el_punto_medio():
    q = np.zeros((1, len(NIVELES)))
    q[0, -3:] = [1, 2, 3]
    p = diagnosticos.pit(np.array([0.0]), q)[0]
    assert np.isclose(p, (NIVELES[0] + NIVELES[-4]) / 2)


def test_precision_promedio():
    assert diagnosticos.precision_promedio([0.9, 0.8, 0.1, 0.0], [1, 1, 0, 0]) == 1.0
    assert np.isclose(diagnosticos.precision_promedio([0.1, 0.9], [1, 0]), 0.5)


def test_prob_excede_monotona():
    q = np.linspace(0, 10, len(NIVELES))[None, :]
    p = diagnosticos.prob_excede(np.repeat(q, 3, axis=0), np.array([1.0, 5.0, 9.0]))
    assert p[0] > p[1] > p[2]


def test_permutacion_detecta_diferencia_y_respeta_igualdad():
    rng = np.random.default_rng(1)
    b = rng.gamma(2, 1, size=(5, 200, 4))
    assert diagnosticos.prueba_permutacion(b * 1.3, b, n=300) < 0.01
    a = rng.gamma(2, 1, size=(5, 200, 4))
    assert diagnosticos.prueba_permutacion(a, b, n=300) > 0.01
