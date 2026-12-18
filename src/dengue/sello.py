"""Huella del código que define los pronósticos y la evaluación (docs/PRERREGISTRO.md)."""
from __future__ import annotations

import hashlib
import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
ARCHIVOS = ["src/dengue/arnes.py", "src/dengue/enso.py", "src/dengue/evaluacion.py",
            "src/dengue/lineas_base.py", "src/dengue/modelo.py", "uv.lock"]
VERSION_PROPIA = re.compile(rb'(name = "pronostico-dengue-peru"\nversion = )"[^"]*"')


def huella(normalizada: bool = True) -> str:
    """SHA-256 de los archivos que fijan modelo, vista, líneas base y métricas.

    Normaliza los saltos de línea para que la huella sea igual en Windows y Linux. La versión normalizada
    ignora además el número de versión del propio proyecto en uv.lock, que cambia en cada entrega sin
    tocar el código ni las dependencias. Las pruebas de estrés y final guardaron la huella sin normalizar.
    """
    h = hashlib.sha256()
    for nombre in ARCHIVOS:
        datos = (RAIZ / nombre).read_bytes().replace(b"\r\n", b"\n")
        if normalizada and nombre == "uv.lock":
            datos = VERSION_PROPIA.sub(rb'\1"X"', datos)
        h.update(nombre.encode())
        h.update(datos)
    return h.hexdigest()


def huella_registrada(normalizada: bool = True) -> str:
    texto = (RAIZ / "docs/PRERREGISTRO.md").read_text(encoding="utf-8")
    marca = "Huella normalizada: `" if normalizada else "Huella SHA-256 del código: `"
    return texto.split(marca)[1].split("`")[0]
