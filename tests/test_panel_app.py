"""El panel arranca con la tabla real, muestra las tres vistas y no contiene lo que no debe mostrar.

Necesita las dependencias del panel (app/requirements.txt), que no están en uv.lock:

    uv run --with-requirements app/requirements.txt pytest tests/test_panel_app.py

Con PANEL_REQUERIDO=1 (en la CI) la prueba falla en vez de omitirse si falta Streamlit.
"""
import json
import os
import re
from pathlib import Path

import pytest

from dengue import paleta

if os.environ.get("PANEL_REQUERIDO") != "1":
    pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest

RAIZ = Path(__file__).resolve().parents[1]
APP = RAIZ / "app/app.py"
RESUMEN = json.loads((RAIZ / "data/panel/resumen.json").read_text(encoding="utf-8"))
PROHIBIDO = re.compile(r"riesgo|\brisks?\b|ranking|semáforo|traffic.light|\bbest\b|\bworst\b|\bmejores?\b|"
                       r"\bpeores?\b", re.I)
COLORES_PROHIBIDOS = re.compile(r"#(?:ff0000|f00|00ff00|0f0|ef4444|dc2626|22c55e|16a34a|34d399|fb7185)\b|"
                                r"['\"](?:red|green)['\"]", re.I)
COLUMNAS_SUPRIMIDAS = ("con_signos", "graves", "probables", "pct_")


def texto(at: AppTest) -> str:
    partes = [str(e.value) for tipo in ("markdown", "title", "subheader", "info", "warning", "caption")
              for e in getattr(at, tipo)]
    partes += [e.label for e in at.radio] + [e.label for e in at.selectbox]
    return "\n".join(partes)


def correr(vista: str | None = None, lang: str | None = None, **elegir) -> AppTest:
    at = AppTest.from_file(str(APP), default_timeout=60)
    if vista:
        at.query_params["vista"] = vista
    if lang:
        at.query_params["lang"] = lang
    at.run()
    for clave, valor in elegir.items():
        at.selectbox(key=clave).select(valor)
    if elegir:
        at.run()
    assert not at.exception, at.exception
    return at


@pytest.fixture(scope="module")
def vistas():
    v = {"inicio": correr(), "evaluacion": correr("validacion"), "serie": correr("serie"),
         "metodo": correr("metodo"), "prospectivo": correr("prospectivo"),
         "serie_baja": correr("serie", dep="ICA", periodo="desarrollo")}
    v.update({f"{k}_en": correr(k if k != "evaluacion" else "validacion", lang="en")
              for k in ("evaluacion", "serie", "metodo", "prospectivo")})
    v["inicio_en"] = correr(lang="en")
    v["serie_baja_en"] = correr("serie", lang="en", dep="ICA", periodo="desarrollo")
    return v


def test_abre_en_lo_prospectivo_con_el_resultado_nulo_visible(vistas):
    es, en = texto(vistas["inicio"]), texto(vistas["inicio_en"])
    assert "¿Cuántos casos de dengue habrá en el Perú al empezar 2027?" in es
    assert "acertó casi igual que una regla simple" in es and "no se distinguió claramente" in es
    assert "did about as well as a simple rule" in en and "not clearly distinguishable from persistence" in en
    fi = RESUMEN["periodos"]["final"]
    assert f"p = {fi['permutacion_p']:.2f}" in es and f"{fi['wis_relativo_casos']:.2f}" in es


def test_abre_en_espanol(vistas):
    t = texto(vistas["evaluacion"])
    assert "El modelo no se distinguió claramente de la persistencia" in t
    assert "Pronósticos semanales de dengue" in t
    assert "Weekly dengue forecasts" in texto(vistas["evaluacion_en"])


def test_abre_en_la_evaluacion_con_el_descargo(vistas):
    t = texto(vistas["evaluacion_en"])
    assert "not clearly distinguishable from persistence" in t
    assert "does not replace official surveillance" in t
    assert "It is not an alert, not for outbreak or resource decisions" in t
    assert "no sirve para decisiones de brote" in t
    fi = RESUMEN["periodos"]["final"]
    assert f"{fi['wis_relativo'][0]:.2f}" in t and f"{fi['wis_relativo_casos']:.2f}" in t
    assert f"≈{RESUMEN['cobertura_real_ic_bootstrap']:.0%}" in t


def test_descargo_en_todas_las_vistas(vistas):
    for at in vistas.values():
        assert "not for outbreak" in texto(at)


def test_serie_avisa_calibracion_baja_y_departamentos_sin_datos(vistas):
    assert "Calibración baja en Ica" in texto(vistas["serie_baja"])
    t = texto(vistas["serie_baja_en"])
    assert "Low calibration in Ica" in t
    for d in ("Apurímac", "Arequipa", "Callao", "Moquegua", "Puno"):
        assert d in t
    assert not vistas["serie"].warning and not vistas["serie_en"].warning


def test_metodo_declara_prerregistro_y_privacidad(vistas):
    es = texto(vistas["metodo"])
    assert "autodeclarado" in es and "propia del proyecto" in es and RESUMEN["tabla_sha256"][:12] in es
    t = texto(vistas["metodo_en"])
    assert RESUMEN["prerregistro"]["commit"][:7] in t
    assert "self-declared" in t and "vary across regional health offices" in t
    assert "project's own, not an official rule" in t
    assert RESUMEN["tabla_sha256"][:12] in t


def test_sin_palabras_colores_ni_columnas_prohibidas(vistas):
    fuente = APP.read_text(encoding="utf-8") + (RAIZ / "src/dengue/paleta.py").read_text(encoding="utf-8")
    for nombre, at in vistas.items():
        t = texto(at)
        assert not PROHIBIDO.search(t), (nombre, PROHIBIDO.search(t))
        for c in COLUMNAS_SUPRIMIDAS:
            assert c not in t, (nombre, c)
    assert not PROHIBIDO.search(fuente)
    assert not COLORES_PROHIBIDOS.search(fuente)
    assert not re.search(r"^\s*(import|from)\s+(lightgbm|dengue\.(modelo|arnes|informe))", fuente, re.M)


def test_contraste_wcag():
    for texto_c, fondo in paleta.PARES_TEXTO:
        assert paleta.contraste(texto_c, fondo) >= 4.5, (texto_c, fondo)


def test_dependencias_del_panel_sin_lightgbm():
    req = (RAIZ / "app/requirements.txt").read_text(encoding="utf-8").lower()
    assert "lightgbm" not in req and "--hash=sha256:" in req


def test_prospectivo_avisa_que_no_es_alerta(vistas):
    es, en = texto(vistas["prospectivo"]), texto(vistas["prospectivo_en"])
    assert "No es una alerta" in es and "no concluyente por diseño" in es and "transcripción" in es
    assert "It is not an alert" in en and "inconclusive by design" in en


def test_pronostico_2027_por_departamento_con_regla_simple_y_aviso(vistas):
    at = vistas["prospectivo"]
    es, en = texto(at), texto(vistas["prospectivo_en"])
    assert "¿Y en cada departamento?" in es and "And in each department?" in en
    sel = next(s for s in at.selectbox if s.key == "dep_2027")
    assert len(sel.options) == 18 and sel.value is None  # ningún departamento destacado por defecto
    assert "REGLA SIMPLE" not in es
    sel.set_value("ICA").run()
    es = texto(at)
    assert "ICA · PRIMERA SEMANA DE 2027" in es and "REGLA SIMPLE" in es and "No es una alerta." in es
    assert "no significa que se espere un aumento" in es and "6 de cada 10 semanas (lo esperado es 8)" in es
    assert "la prueba registrada junta los 18 departamentos" in es


def test_vista_por_departamento_a_un_clic_y_titulo_honesto(vistas):
    es, en = texto(vistas["inicio"]), texto(vistas["inicio_en"])
    assert "Por departamento (2015-2025)" in es and "By department (2015-2025)" in en
    assert "Pronósticos semanales de dengue por departamento" not in es
    assert "a nivel nacional en 2026-2027" in es
    assert "Departamento (orden alfabético)" in texto(vistas["serie"])


def test_grafico_principal_muestra_el_inicio_de_2027(vistas):
    import json
    from pathlib import Path
    ruta = Path(__file__).resolve().parents[1] / "data/panel/prospectivo.json"
    p = json.loads(ruta.read_text(encoding="utf-8"))
    objs = p["pronostico_nacional"][0]["objetivos"]
    assert [o["objetivo"] for o in objs][-2:] == ["2027-SE01", "2027-SE02"]
    es = texto(vistas["inicio"])
    assert "Total de los 18 departamentos con pronóstico" in es and "Cómo leer el gráfico" in es
