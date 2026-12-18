from datetime import date

import pytest

from dengue.calendario import inicio_semana, inicio_semana1, semanas_del_anio, semanas_entre


@pytest.mark.parametrize("anio", [2003, 2008, 2014, 2020, 2025])
def test_anios_con_53_semanas(anio):
    assert semanas_del_anio(anio) == 53


@pytest.mark.parametrize("anio", [2009, 2019, 2023, 2024])
def test_anios_con_52_semanas(anio):
    assert semanas_del_anio(anio) == 52


def test_semana1_empieza_en_domingo_y_contiene_4_de_enero():
    for anio in range(2000, 2030):
        ini = inicio_semana1(anio)
        assert ini.isoweekday() == 7
        assert ini <= date(anio, 1, 4) < date.fromordinal(ini.toordinal() + 7)


def test_fechas_conocidas():
    assert inicio_semana(2024, 1) == date(2023, 12, 31)
    assert inicio_semana(2025, 53) == date(2025, 12, 28)


def test_semana_inexistente():
    with pytest.raises(ValueError):
        inicio_semana(2023, 53)


def test_semanas_entre_es_continuo():
    s = semanas_entre(2019, 2021)
    assert len(s) == 52 + 53 + 52
    fechas = [inicio_semana(a, w) for a, w in s]
    assert all((b - a).days == 7 for a, b in zip(fechas, fechas[1:], strict=False))
