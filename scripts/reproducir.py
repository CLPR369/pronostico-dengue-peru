"""Reproduce el proyecto con un solo comando.

    uv run python scripts/reproducir.py               # usa el CSV de data/raw
    uv run python scripts/reproducir.py --descargar   # descarga el CSV del portal y parte de cero
    uv run python scripts/reproducir.py --sin-crudo   # usa la tabla agregada incluida en el repo

Pasos: verificación SHA-256 -> auditoría y tabla departamento × semana -> líneas base -> modelo
-> diagnósticos -> cifras -> pruebas.
Las pruebas de estrés y final no se repiten: sus resultados quedan en reports/prueba_*.json.
"""
from __future__ import annotations

import argparse
import hashlib
import os
import subprocess
import sys
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
URL_BASE = "https://www.datosabiertos.gob.pe/sites/default/files/"


def esperados() -> dict[str, str]:
    out = {}
    for linea in (RAIZ / "data/raw/SHA256SUMS").read_text(encoding="utf-8").splitlines():
        h, nombre = linea.split(maxsplit=1)
        out[nombre.lstrip("*")] = h
    return out


def descargar(destino: Path) -> None:
    destino.mkdir(parents=True, exist_ok=True)
    for nombre in esperados():
        p = destino / nombre
        if not p.exists():
            print(f"Descargando {nombre} (~118 MB)...", flush=True)
            urllib.request.urlretrieve(URL_BASE + nombre, p)


def verificar_hashes(crudo: Path) -> None:
    for nombre, h in esperados().items():
        p = crudo / nombre
        if not p.exists():
            sys.exit(f"Falta {p}. Usa --descargar o bájalo de {URL_BASE}{nombre}")
        if hashlib.sha256(p.read_bytes()).hexdigest() != h:
            print(f"AVISO: {nombre} no coincide con la versión usada en el análisis "
                  "(el MINSA pudo actualizar el archivo); los números pueden variar.")


def correr(*args: str) -> None:
    print("\n$", " ".join(args), flush=True)
    subprocess.run([sys.executable, *args], cwd=RAIZ, check=True,
                   env={**os.environ, "PYTHONPATH": str(RAIZ / "src")})


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--crudo", type=Path, default=RAIZ / "data/raw", help="carpeta con el CSV original")
    ap.add_argument("--descargar", action="store_true", help="descarga el CSV en la carpeta --crudo")
    ap.add_argument("--sin-crudo", action="store_true", help="omite la auditoría y usa la tabla del repo")
    ap.add_argument("--solo-calculo", action="store_true",
                    help="no regenera CIFRAS.md ni corre las pruebas (para comparar entre plataformas)")
    a = ap.parse_args()
    if not a.sin_crudo:
        if a.descargar:
            descargar(a.crudo)
        verificar_hashes(a.crudo)
        correr("scripts/auditar.py", "--crudo", str(a.crudo))
    correr("scripts/evaluar_lineas_base.py")
    correr("scripts/evaluar_modelo.py")
    correr("scripts/evaluar_v04.py")
    correr("scripts/sensibilidad.py")
    correr("scripts/tabla_panel.py")
    if a.solo_calculo:
        return
    correr("scripts/cifras.py")
    correr("-m", "pytest", "-q")


if __name__ == "__main__":
    main()
