import pandas as pd

from dengue.calendario import semanas_del_anio
from dengue.panel import construir_panel, corregir_semana_53, panel_publicable, suprimir_celdas


def test_corrige_semana_53_solo_en_anios_de_52(casos_sinteticos):
    corregido, n = corregir_semana_53(casos_sinteticos)
    assert n == 1
    assert (corregido["semana"] <= corregido["ano"].map(semanas_del_anio)).all()
    assert ((corregido["ano"] == 2025) & (corregido["semana"] == 53)).sum() == 1


def test_panel_completo_y_suma_total(casos_sinteticos):
    p = construir_panel(casos_sinteticos, 2023, 2025)
    semanas = 52 + 52 + 53
    assert len(p) == 2 * semanas  # 2 departamentos con ceros explícitos
    assert p["casos"].sum() == len(casos_sinteticos)
    assert not p.duplicated(["departamento", "ano", "semana"]).any()
    piura = p[(p["departamento"] == "PIURA") & (p["ano"] == 2024)].set_index("semana")
    assert piura.loc[10, "casos"] == 2
    assert piura.loc[10, "casos_sin_repetidos"] == 1  # las dos filas de la semana 10 son idénticas
    assert piura.loc[11, "probables"] == 1
    assert piura.loc[12, "graves"] == 1
    assert piura.loc[13, "casos"] == 0


def test_fechas_semanales_consecutivas(casos_sinteticos):
    p = construir_panel(casos_sinteticos, 2023, 2025)
    f = p[p["departamento"] == "LORETO"]["inicio_semana"]
    assert f.diff().dropna().dt.days.eq(7).all()


def test_supresion_celdas_pequenas():
    df = pd.DataFrame({"x": [0, 1, 4, 5, 20]})
    s = suprimir_celdas(df, ["x"])
    assert s["x"].isna().tolist() == [False, True, True, False, False]
    assert s["x"].iloc[0] == 0


def test_panel_publicable_conserva_total(casos_sinteticos):
    p = construir_panel(casos_sinteticos, 2023, 2025)
    pub = panel_publicable(p)
    assert pub["casos"].equals(p["casos"])
    assert pub["graves"].dropna().pipe(lambda s: ~s.between(1, 4)).all()


def test_supresion_no_se_revierte_restando_del_total():
    p = pd.DataFrame({"casos": [20, 3, 0], "casos_sin_repetidos": [20, 3, 0], "confirmados": [18, 3, 0],
                      "probables": [2, 0, 0], "con_signos": [0, 0, 0], "graves": [0, 0, 0]})
    pub = panel_publicable(p)
    assert pub.loc[0, ["confirmados", "probables"]].isna().all()  # 18 se deduciría como 20 - 2
    assert pub.loc[1, ["confirmados", "probables"]].isna().all()
    assert (pub.loc[2, ["confirmados", "probables"]] == 0).all()
