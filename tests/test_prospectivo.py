"""Transcripciones de las salas situacionales, serie 2026 y pronósticos registrados (docs/PROSPECTIVO.md)."""
import csv
import importlib.util
import json
from pathlib import Path

import pandas as pd
import pytest

RAIZ = Path(__file__).resolve().parents[1]
DIR = RAIZ / "data/sala_situacional"


def cargar(nombre):
    spec = importlib.util.spec_from_file_location(nombre, RAIZ / f"scripts/{nombre}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_cada_transcripcion_cuadra_con_sus_totales():
    serie = cargar("serie_2026")
    versiones = [r["version"] for r in csv.DictReader((DIR / "fuentes.csv").open(encoding="utf-8"))]
    assert versiones
    for v in versiones:
        serie.leer(v)  # lanza AssertionError si una fila o columna no suma su total


def test_fuentes_tienen_url_oficial_y_huella():
    for r in csv.DictReader((DIR / "fuentes.csv").open(encoding="utf-8")):
        assert r["url"].startswith("https://www.dge.gob.pe/portal/docs/vigilancia/sala/")
        assert len(r["sha256"]) == 64


def test_serie_2026_respeta_el_informe_mas_reciente():
    s = pd.read_csv(DIR / "serie_2026.csv")
    filas = list(csv.reader((DIR / "transcripcion/2026-SE48.csv").open(encoding="utf-8")))
    cab = filas[0]
    for f in filas[1:-1]:
        d = s[s.departamento == f[0]].set_index("semana")["casos"]
        for j, c in enumerate(cab):
            if c.isdigit():
                assert d[int(c)] == int(f[j]), (f[0], c)
        # las semanas 1-33 suman el acumulado del informe (con tolerancia de redondeo)
        assert abs(d.loc[1:33].sum() - int(f[cab.index("acum_previo")])) <= 33


def test_observado_usa_el_informe_ocho_semanas_despues():
    ev = cargar("evaluar_prospectivo")
    inf = {(2027, s): {"TOTAL PERU": {k: k for k in range(max(1, s - 14), s + 1)},
                       "LIMA": {k: 10 * k for k in range(max(1, s - 14), s + 1)}} for s in range(1, 12)}
    valores, version, edad = ev.observado(inf, 2027, 2, 8)
    assert (version, edad, valores["LIMA"]) == ("2027-SE10", 8, 20)
    assert ev.observado(inf, 2027, 5, 8) is None  # el informe SE 13 aún no existe


def test_objetivo_de_fin_de_anio_usa_el_ultimo_informe_del_anio():
    ev = cargar("evaluar_prospectivo")
    inf = {(2026, 52): {"TOTAL PERU": {51: 5, 52: 6}}, (2027, 1): {"TOTAL PERU": {1: 7}}}
    _, version, edad = ev.observado(inf, 2026, 51, 8)
    assert (version, edad) == ("2026-SE52", 1)


@pytest.mark.parametrize("f", sorted((RAIZ / "forecasts").glob("*.json")), ids=lambda p: p.stem)
def test_pronostico_registrado_tiene_aviso_y_objetivos_futuros(f):
    fc = json.loads(f.read_text(encoding="utf-8"))
    assert "No es un pronóstico oficial" in fc["aviso"]
    assert all(o > fc["origen"] for o in fc["objetivos"])
    assert fc["visible_hasta"] < fc["origen"]
    assert len(fc["cuantiles"]["departamentos"]) == 18


def test_segunda_lectura_coincide_celda_a_celda():
    """Cada tabla se leyó dos veces de la imagen del PDF; las dos lecturas deben ser idénticas."""
    base = RAIZ / "data/sala_situacional"
    for f in sorted((base / "transcripcion").glob("*.csv")):
        segunda = base / "verificacion" / f.name
        assert segunda.exists(), f.name
        assert f.read_text(encoding="utf-8").split() == segunda.read_text(encoding="utf-8").split(), f.name
