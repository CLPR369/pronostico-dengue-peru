import pandas as pd
import pytest

from dengue.ingest import COLUMNAS, limpiar


def fila(**kw):
    base = dict(departamento="PIURA", provincia="TALARA", distrito="PARI�AS", localidad="TALARA",
                enfermedad="DENGUE SIN SIGNOS DE ALARMA", ano="2024", semana="10", diagnostic="A97.0",
                tipo_dx="C", diresa="31", ubigeo="200701", localcod="", edad="30", tipo_edad="A", sexo="F")
    base.update({k: str(v) for k, v in kw.items()})
    return base


@pytest.fixture
def casos_sinteticos():
    """Casos inventados, con la misma estructura del CSV original."""
    filas = [
        fila(), fila(), fila(semana=11, tipo_dx="P"),
        fila(semana=12, enfermedad="DENGUE GRAVE", edad=5, tipo_edad="M"),
        fila(departamento="LORETO", provincia="MAYNAS", distrito="IQUITOS", ubigeo="160101",
             ano=2025, semana=53, enfermedad="DENGUE CON SIGNOS DE ALARMA"),
        fila(ano=2023, semana=53),  # 2023 tiene 52 semanas: debe pasar a la 52
    ]
    return limpiar(pd.DataFrame(filas, columns=COLUMNAS))
