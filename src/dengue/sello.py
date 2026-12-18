"""Huella del código que define los pronósticos y la evaluación (docs/PRERREGISTRO.md)."""
from __future__ import annotations

import hashlib
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
ARCHIVOS = ["src/dengue/arnes.py", "src/dengue/enso.py", "src/dengue/evaluacion.py",
            "src/dengue/lineas_base.py", "src/dengue/modelo.py", "uv.lock"]


def huella() -> str:
    """SHA-256 de los archivos que fijan modelo, vista, líneas base y métricas.

    Normaliza los saltos de línea para que la huella sea igual en Windows y Linux.
    """
    h = hashlib.sha256()
    for nombre in ARCHIVOS:
        h.update(nombre.encode())
        h.update((RAIZ / nombre).read_bytes().replace(b"\r\n", b"\n"))
    return h.hexdigest()


def huella_registrada() -> str:
    texto = (RAIZ / "docs/PRERREGISTRO.md").read_text(encoding="utf-8")
    return texto.split("Huella SHA-256 del código: `")[1].split("`")[0]
