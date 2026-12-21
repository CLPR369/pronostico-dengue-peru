"""Evaluación de los pronósticos registrados en forecasts/, según docs/PROSPECTIVO.md.

    uv run python scripts/evaluar_prospectivo.py

Valor observado de una semana objetivo: el del informe del CDC publicado 8 semanas después de ella
(transcripcion/<año>-SE<objetivo + 8>.csv) o, si falta, el siguiente informe del mismo año que la traiga.
Si el año terminó antes, se usa el último informe de ese año (lectura informativa, edad menor que 8).
Se informa también la lectura preliminar a 4 semanas. Un objetivo sin informe todavía queda pendiente.

Salida: reports/prospectivo.json y data/panel/prospectivo.json (lo que lee el panel: informes nacionales,
pronóstico nacional y por departamento, retraso medido y estado de la evaluación).
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

import numpy as np

from dengue.evaluacion import NIVELES, wis

RAIZ = Path(__file__).resolve().parents[1]
TRANSCRIPCION = RAIZ / "data/sala_situacional/transcripcion"
EDAD_FINAL, EDAD_PRELIMINAR = 8, 4
ETAPA = {"2026-SE50": "piloto"}  # el resto, prueba formal (2027-SE01 a 2027-SE13)
UMBRAL_EXITO = 0.90
SEMILLA, REMUESTRAS, BLOQUE = 2026, 2000, 4
I50 = int(np.flatnonzero(NIVELES == 0.5)[0])


def informes() -> dict[tuple[int, int], dict[str, dict[int, int]]]:
    out = {}
    for f in TRANSCRIPCION.glob("*-SE*.csv"):
        anio, sem = int(f.stem[:4]), int(f.stem[-2:])
        filas = list(csv.reader(f.open(encoding="utf-8")))
        cab = filas[0]
        out[(anio, sem)] = {r[0]: {int(c): int(r[j]) for j, c in enumerate(cab) if c.isdigit()}
                            for r in filas[1:]}
    return out


def observado(inf, anio: int, sem: int, edad: int):
    """(valores por departamento, versión usada, edad) o None si aún no hay informe."""
    candidatos = sorted(k for k in inf if k[0] == anio and k[1] >= sem + edad and sem in inf[k]["TOTAL PERU"])
    if candidatos:
        v = candidatos[0]
    else:
        del_anio = sorted(k for k in inf if k[0] == anio and sem in inf[k]["TOTAL PERU"] and k[1] >= sem)
        anio_cerrado = any(k[0] > anio for k in inf)
        if not del_anio or not anio_cerrado:
            return None
        v = del_anio[-1]
    return {d: x.get(sem) for d, x in inf[v].items()}, f"{v[0]}-SE{v[1]:02d}", v[1] - sem


def razon_bootstrap(err_m: np.ndarray, err_p: np.ndarray) -> tuple[float, float, float]:
    """Razón de errores medios y su IC 95 % por bloques de orígenes. Entradas (orígenes, departamentos)."""
    r = err_m.mean() / err_p.mean()
    n = err_m.shape[0]
    if n < 2 * BLOQUE:
        return float(r), float("nan"), float("nan")
    rng = np.random.default_rng(SEMILLA)
    inicios = np.arange(n - BLOQUE + 1)
    rs = []
    for _ in range(REMUESTRAS):
        idx = np.concatenate([np.arange(i, i + BLOQUE) for i in rng.choice(inicios, n // BLOQUE)])
        rs.append(err_m[idx].mean() / err_p[idx].mean())
    lo, hi = np.quantile(rs, [0.025, 0.975])
    return float(r), float(lo), float(hi)


def main() -> None:
    inf = informes()
    res = {"protocolo": "docs/PROSPECTIVO.md", "pronosticos": [], "veredicto": None}
    formal = {"m": [], "p": []}
    for f in sorted((RAIZ / "forecasts").glob("*.json")):
        fc = json.loads(f.read_text(encoding="utf-8"))
        q = fc["cuantiles"]
        deps = q["departamentos"]
        qm, qp = np.array(q["modelo"]), np.array(q["persistencia"])  # (D, H, niveles)
        fila = {"origen": fc["origen"], "etapa": ETAPA.get(fc["origen"], "formal"), "objetivos": []}
        for j, obj in enumerate(fc["objetivos"]):
            anio, sem = int(obj[:4]), int(obj[-2:])
            for nombre, edad in (("final", EDAD_FINAL), ("preliminar", EDAD_PRELIMINAR)):
                o = observado(inf, anio, sem, edad)
                if o is None:
                    fila["objetivos"].append({"objetivo": obj, "lectura": nombre, "estado": "pendiente"})
                    continue
                valores, version, edad_real = o
                y = np.array([valores.get(d) or 0 for d in deps], dtype=float)
                em = np.abs(np.log1p(y) - np.log1p(qm[:, j, I50]))
                ep = np.abs(np.log1p(y) - np.log1p(qp[:, j, I50]))
                wm, wp = wis(np.log1p(y), np.log1p(qm[:, j])), wis(np.log1p(y), np.log1p(qp[:, j]))
                cob = float(np.mean((y >= qm[:, j, NIVELES.tolist().index(0.1)])
                                    & (y <= qm[:, j, NIVELES.tolist().index(0.9)])))
                fila["objetivos"].append({
                    "objetivo": obj, "horizonte": j + 1, "lectura": nombre, "informe": version,
                    "edad_semanas": edad_real, "razon_error_log": round(float(em.mean() / ep.mean()), 3),
                    "wis_relativo_log": round(float(wm.mean() / wp.mean()), 3), "cobertura_80": round(cob, 3),
                    "observado_nacional_18_dptos": int(y.sum()),
                    "modelo_nacional": round(float(qm[:, j, I50].sum())),
                    "persistencia_nacional": round(float(qp[:, j, I50].sum()))})
                if fila["etapa"] == "formal" and nombre == "final" and j == 0 and edad_real >= EDAD_FINAL:
                    formal["m"].append(em)
                    formal["p"].append(ep)
        res["pronosticos"].append(fila)
    if formal["m"]:
        r, lo, hi = razon_bootstrap(np.array(formal["m"]), np.array(formal["p"]))
        res["prueba_formal"] = {"origenes_evaluados": len(formal["m"]), "razon_error_log_h1": round(r, 3),
                                "ic95": [round(lo, 3), round(hi, 3)]}
        if len(formal["m"]) == 13:
            res["veredicto"] = ("exito" if r < UMBRAL_EXITO and hi < 1 else "fracaso" if r >= 1
                                else "no concluyente")
    (RAIZ / "reports/prospectivo.json").write_text(json.dumps(res, ensure_ascii=False, indent=2),
                                                   encoding="utf-8")
    panel(inf, res)
    print(json.dumps(res, ensure_ascii=False)[:800])


def panel(inf, res: dict) -> None:
    retraso = json.loads((RAIZ / "reports/retraso_real.json").read_text(encoding="utf-8"))
    nacional = {f"{a}-SE{s:02d}": {"semanas": sorted(x["TOTAL PERU"]),
                                   "casos": [x["TOTAL PERU"][k] for k in sorted(x["TOTAL PERU"])]}
                for (a, s), x in sorted(inf.items())}
    estado = []
    for f in res["pronosticos"]:
        finales = [o for o in f["objetivos"] if o["lectura"] == "final"]
        estado.append({"origen": f["origen"], "etapa": f["etapa"],
                       "objetivos": [o["objetivo"] for o in finales],
                       "evaluados": sum(o.get("estado") != "pendiente" for o in finales),
                       "razon_error_log": [o.get("razon_error_log") for o in finales]})
    # Pronóstico nacional: suma de los 18 departamentos pronosticados. La banda suma los límites del 80 % por
    # departamento: es más ancha que un intervalo nacional verdadero y se muestra como aproximada.
    i10, i90 = NIVELES.tolist().index(0.1), NIVELES.tolist().index(0.9)
    nac_pron = []
    for f in sorted((RAIZ / "forecasts").glob("*.json")):
        fc = json.loads(f.read_text(encoding="utf-8"))
        q = fc["cuantiles"]
        qm, qp = np.array(q["modelo"]), np.array(q["persistencia"])
        tabla = {}
        with open(f.with_suffix(".csv"), encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                tabla[(int(r["anio"]), int(r["semana"]))] = r["inicio_semana"]
        ultimo = max(inf)
        obs = inf[ultimo]
        semanas = sorted(obs["TOTAL PERU"])
        nac_pron.append({
            "origen": fc["origen"], "departamentos": len(q["departamentos"]),
            "informe_visible": f"{ultimo[0]}-SE{ultimo[1]:02d}",
            "observado_18": {"semanas": semanas,
                             "casos": [sum(obs[d].get(s, 0) for d in q["departamentos"]) for s in semanas]},
            "objetivos": [{"objetivo": o, "inicio_semana": tabla[(int(o[:4]), int(o[-2:]))],
                           "mediana": round(float(qm[:, j, I50].sum())),
                           "p10_suma": round(float(qm[:, j, i10].sum())),
                           "p90_suma": round(float(qm[:, j, i90].sum())),
                           "persistencia": round(float(qp[:, j, I50].sum()))}
                          for j, o in enumerate(fc["objetivos"])],
            # Por departamento: serie del último informe e intervalo del 80 % del propio modelo.
            "por_departamento": {
                d: {"observado": [obs[d].get(s, 0) for s in semanas],
                    "objetivos": [{"mediana": round(float(qm[i, j, I50]), 1),
                                   "p10": round(float(qm[i, j, i10]), 1),
                                   "p90": round(float(qm[i, j, i90]), 1),
                                   "persistencia": round(float(qp[i, j, I50]), 1)}
                                  for j in range(len(fc["objetivos"]))]}
                for i, d in enumerate(q["departamentos"])}})
    salida = {"informes_nacionales": nacional, "pronostico_nacional": nac_pron,
              "retraso_por_antiguedad": {k: v["mediana"] for k, v in retraso["por_antiguedad"].items()},
              "ultima_semana": retraso["ultima_semana_en_su_informe_frente_a_dos_semanas_despues"],
              "pronosticos": estado, "prueba_formal": res.get("prueba_formal"), "veredicto": res["veredicto"]}
    (RAIZ / "data/panel/prospectivo.json").write_text(json.dumps(salida, ensure_ascii=False, indent=1),
                                                      encoding="utf-8")


if __name__ == "__main__":
    main()
