"""Cifras del README, calculadas desde reports/*.json. Las usan scripts/cifras.py y tests/test_cifras.py."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

RAIZ = Path(__file__).resolve().parents[2]
MODELO, SECUNDARIO, REF = "lgbm_sin_enso", "lgbm_con_enso", "persistencia"


def num(x: float, d: int = 2) -> str:
    return f"{x:.{d}f}".replace(".", ",")


def ic(t) -> str:
    return f"{num(t[0])} ({num(t[1])}-{num(t[2])})"


def pct(x: float) -> str:
    return f"{100 * x:.0f} %"


def miles(n: int) -> str:
    return f"{n:,}".replace(",", " ")


def leer(nombre: str) -> dict:
    return json.loads((RAIZ / "reports" / f"{nombre}.json").read_text(encoding="utf-8"))


def cifras() -> list[tuple[str, str, str]]:
    """(descripción, valor tal como aparece en el README, fuente)."""
    a, lb, mo = leer("auditoria"), leer("lineas_base"), leer("modelo")
    v4, es, fi = leer("evaluacion_v04"), leer("prueba_estres"), leer("prueba_final")
    esc = leer("prueba_estres_complemento")
    se = leer("sensibilidad")
    dev = v4["central"]["metodos"]
    est = es["resultado"]["metodos"]
    fin = fi["resultado"]["metodos"]
    rel = lb["relativo_central"]
    cob_lb = lb["escenarios"]["central"]["cobertura"]
    wl = lb["escenarios"]
    imp = v4["importancia_departamento_2022"]
    alza = [imp[h]["error_barajado"] / imp[h]["error_original"] - 1 for h in imp]
    pit = np.array(dev[MODELO]["pit_histograma"], dtype=float)
    cob_dep = dev[MODELO]["cobertura80_por_departamento"]
    ret = [v4["retraso"][e]["wis_relativo"] for e in ("sin_retraso", "optimista", "central", "pesimista")]
    oni = v4["oni_propio_vs_oficial"]
    return [
        ("Casos notificados 2000-2025", miles(a["filas"]), "auditoria.json: filas"),
        ("Registros con Ñ reparada", miles(a["registros_con_texto_reparado"]), "auditoria.json"),
        ("Filas idénticas a otra", pct(a["filas_duplicadas_exactas"] / a["filas"]), "auditoria.json"),
        ("Casos con semana 53 inválida", str(a["semana_53_en_anio_de_52"]), "auditoria.json"),
        ("Edades imposibles", str(a["edad_anios"]["sin_dato_o_implausible"]), "auditoria.json"),
        ("Orígenes en desarrollo", str(lb["n_origenes"]), "lineas_base.json"),
        ("Media móvil, WIS relativo", ic(rel["media_movil"]["wis_relativo"]), "lineas_base.json"),
        ("Ingenuo estacional, WIS relativo", ic(rel["estacional"]["wis_relativo"]), "lineas_base.json"),
        ("Climatología, WIS relativo", ic(rel["climatologia"]["wis_relativo"]), "lineas_base.json"),
        ("Cobertura 80 %, persistencia (desarrollo)", pct(cob_lb["persistencia"]["80"]), "lineas_base.json"),
        ("Cobertura 80 %, media móvil", pct(cob_lb["media_movil"]["80"]), "lineas_base.json"),
        ("Cobertura 80 %, estacional", pct(cob_lb["estacional"]["80"]), "lineas_base.json"),
        ("Cobertura 80 %, climatología", pct(cob_lb["climatologia"]["80"]), "lineas_base.json"),
        ("Persistencia sin retraso frente a central",
         pct(1 - wl["sin_retraso"]["wis_medio"][REF] / wl["central"]["wis_medio"][REF]), "lineas_base.json"),
        ("Persistencia pesimista frente a central",
         pct(wl["pesimista"]["wis_medio"][REF] / wl["central"]["wis_medio"][REF] - 1), "lineas_base.json"),
        ("Desarrollo, modelo", ic(dev[MODELO]["wis_relativo"]), "evaluacion_v04.json"),
        ("Desarrollo, modelo con El Niño", ic(dev[SECUNDARIO]["wis_relativo"]), "evaluacion_v04.json"),
        ("Desarrollo, p del modelo", num(v4["permutacion_p"][MODELO]), "evaluacion_v04.json"),
        ("Desarrollo, cobertura 80 % del modelo", pct(dev[MODELO]["cobertura"]["80"]), "evaluacion_v04.json"),
        ("Desarrollo, modelo en escala natural", num(dev[MODELO]["wis_relativo_escala_natural"]),
         "evaluacion_v04.json"),
        ("Con El Niño frente a sin El Niño", ic(mo["ablacion_enso"]["wis_con_sobre_sin"]), "modelo.json"),
        ("p con frente a sin El Niño", num(v4["permutacion_p"]["con_vs_sin_enso"]), "evaluacion_v04.json"),
        ("Cobertura real del IC 95 % por bootstrap", pct(v4["cobertura_ic_bootstrap"]["13"]),
         "evaluacion_v04.json"),
        ("Fracción de PIT bajo 0,5 (modelo)", pct(pit[:5].sum() / pit.sum()), "evaluacion_v04.json"),
        ("Cobertura 80 % en Ica", pct(cob_dep["ICA"]), "evaluacion_v04.json"),
        ("Cobertura 80 % en Ayacucho", pct(cob_dep["AYACUCHO"]), "evaluacion_v04.json"),
        ("Semanas altas, prevalencia (desarrollo)", pct(v4["central"]["prevalencia_evento"]),
         "evaluacion_v04.json"),
        ("Semanas altas, precisión promedio del modelo", num(dev[MODELO]["auc_pr_semana_alta"]),
         "evaluacion_v04.json"),
        ("Semanas altas, precisión promedio de la persistencia", num(dev[REF]["auc_pr_semana_alta"]),
         "evaluacion_v04.json"),
        ("WIS relativo del modelo según el retraso (mínimo)", num(min(ret)), "evaluacion_v04.json"),
        ("WIS relativo del modelo según el retraso (máximo)", num(max(ret)), "evaluacion_v04.json"),
        ("Sin filas repetidas, modelo", ic(v4["sin_repetidos"]["wis_relativo"]), "evaluacion_v04.json"),
        ("ONI propio frente a oficial: correlación", num(oni["correlacion"]), "evaluacion_v04.json"),
        ("ONI propio frente a oficial: diferencia media absoluta", num(oni["diferencia_absoluta_media"]),
         "evaluacion_v04.json"),
        ("ONI propio frente a oficial: misma fase", pct(oni["misma_fase"]), "evaluacion_v04.json"),
        ("Barajar el departamento sube el error (mínimo)", pct(min(alza)), "evaluacion_v04.json"),
        ("Barajar el departamento sube el error (máximo)", pct(max(alza)), "evaluacion_v04.json"),
        ("Estrés, orígenes", str(es["resultado"]["n_origenes"]), "prueba_estres.json"),
        ("Estrés, modelo", ic(est[MODELO]["wis_relativo"]), "prueba_estres.json"),
        ("Estrés, modelo con El Niño", ic(est[SECUNDARIO]["wis_relativo"]), "prueba_estres.json"),
        ("Estrés, p del modelo", num(esc["permutacion_p"][MODELO]), "prueba_estres_complemento.json"),
        ("Estrés, cobertura 80 % del modelo", pct(est[MODELO]["cobertura"]["80"]), "prueba_estres.json"),
        ("Estrés, cobertura 80 % de la persistencia", pct(est[REF]["cobertura"]["80"]), "prueba_estres.json"),
        ("Estrés, media móvil", ic(est["media_movil"]["wis_relativo"]), "prueba_estres.json"),
        ("Estrés, modelo en escala natural", num(est[MODELO]["wis_relativo_escala_natural"]),
         "prueba_estres.json"),
        ("Final, orígenes", str(fi["resultado"]["n_origenes"]), "prueba_final.json"),
        ("Final, modelo", ic(fin[MODELO]["wis_relativo"]), "prueba_final.json"),
        ("Final, modelo con El Niño", ic(fin[SECUNDARIO]["wis_relativo"]), "prueba_final.json"),
        ("Final, p del modelo", num(fin[MODELO]["permutacion_p"]), "prueba_final.json"),
        ("Final, cobertura 80 % del modelo", pct(fin[MODELO]["cobertura"]["80"]), "prueba_final.json"),
        ("Final, modelo en escala natural", num(fin[MODELO]["wis_relativo_escala_natural"]),
         "prueba_final.json"),
        ("Final sin las 8 últimas semanas, modelo",
         ic(fi["sin_semanas_provisionales"]["metodos"][MODELO]["wis_relativo"]), "prueba_final.json"),
        ("Estrés, modelo en número de casos", num(est[MODELO]["wis_relativo_escala_natural"]),
         "prueba_estres.json"),
        ("Final, departamentos peores que la persistencia (log)",
         f"{se['final']['departamentos_peores_log']} de {se['final']['n_departamentos']}",
         "sensibilidad.json"),
        ("Final, departamentos peores que la persistencia (casos)",
         f"{se['final']['departamentos_peores_casos']} de {se['final']['n_departamentos']}",
         "sensibilidad.json"),
        ("Final, errores en casos sumados", num(se["final"]["wis_relativo_casos_total"]),
         "sensibilidad.json"),
        ("Desarrollo, IC con bloques de 26 semanas", ic(se["desarrollo"]["ic_bloques"]["26"]),
         "sensibilidad.json"),
    ]
