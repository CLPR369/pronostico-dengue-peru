"""Compara reports/*.json con la versión de un commit, con tolerancia numérica.

    uv run python scripts/comparar_reportes.py [--ref HEAD] [--rtol 1e-6]

Lo usa la CI después de `reproducir.py --sin-crudo` para comprobar que un clon limpio en Linux obtiene las
mismas cifras. LightGBM y las sumas en coma flotante pueden variar en los últimos dígitos entre sistemas,
por eso se tolera una diferencia relativa (por defecto 1e-6). Los tiempos de ejecución se ignoran.

Con --entre-plataformas (Linux frente a las cifras publicadas, calculadas en Windows) se usan tolerancias
absolutas: LightGBM y los redondeos en los bordes de los intervalos cambian algo los resultados entre
sistemas. Se toleran 0,02 en WIS y coberturas, 0,05 en coberturas por departamento y en valores p, y se
toleran ±1 en los conteos de departamentos peores que la persistencia y 0,15 en sus
razones en número de casos, y se omiten el histograma PIT y el estadístico de Diebold-Mariano.
"""
from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
IGNORAR = {"segundos", "ejecutada"}
OMITIR_PLATAFORMA = ("pit_histograma", "diebold_mariano")


def tolerancia_plataforma(ruta: str) -> float | None:
    if any(k in ruta for k in OMITIR_PLATAFORMA):
        return None
    if "departamentos_peores" in ruta:
        return 1          # un departamento con razón cercana a 1 puede cambiar de lado
    if "por_departamento_casos" in ruta:
        return 0.15       # en número de casos, las semanas grandes amplifican las diferencias
    if "permutacion_p" in ruta or "por_departamento" in ruta:
        return 0.05
    return 0.02
REPORTES = ["lineas_base", "modelo", "evaluacion_v04", "sensibilidad", "auditoria"]


def diferencias(a, b, ruta: str, rtol: float, atol: float, plataforma: bool = False) -> list[str]:
    if isinstance(a, dict) and isinstance(b, dict):
        out = [f"{ruta}: claves distintas {sorted(set(a) ^ set(b))}"] if set(a) != set(b) else []
        for k in set(a) & set(b):
            if k not in IGNORAR:
                out += diferencias(a[k], b[k], f"{ruta}/{k}", rtol, atol, plataforma)
        return out
    if isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            return [f"{ruta}: largo {len(a)} != {len(b)}"]
        return [d for i, (x, y) in enumerate(zip(a, b, strict=True))
                for d in diferencias(x, y, f"{ruta}[{i}]", rtol, atol, plataforma)]
    if isinstance(a, (int, float)) and isinstance(b, (int, float)) and not isinstance(a, bool):
        if plataforma:
            tol = tolerancia_plataforma(ruta)
            if tol is None or abs(a - b) <= tol:
                return []
        elif math.isclose(a, b, rel_tol=rtol, abs_tol=atol):
            return []
        return [f"{ruta}: {a} != {b}"]
    return [] if a == b else [f"{ruta}: {a!r} != {b!r}"]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ref", default="HEAD")
    ap.add_argument("--rtol", type=float, default=1e-6)
    ap.add_argument("--atol", type=float, default=1e-9)
    ap.add_argument("--entre-plataformas", action="store_true")
    a = ap.parse_args()
    total = []
    for nombre in REPORTES:
        ruta = f"reports/{nombre}.json"
        if not (RAIZ / ruta).exists():
            continue
        previo = json.loads(subprocess.run(["git", "show", f"{a.ref}:{ruta}"], cwd=RAIZ, check=True,
                                           capture_output=True, text=True, encoding="utf-8").stdout)
        actual = json.loads((RAIZ / ruta).read_text(encoding="utf-8"))
        d = diferencias(previo, actual, nombre, a.rtol, a.atol, a.entre_plataformas)
        print(f"{nombre}: {'igual' if not d else f'{len(d)} diferencias'}")
        total += d
    for linea in total[:30]:
        print("  ", linea)
    sys.exit(1 if total else 0)


if __name__ == "__main__":
    main()
