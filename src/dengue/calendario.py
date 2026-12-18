"""Calendario de semanas epidemiológicas.

El Perú usa semanas de domingo a sábado. La semana 1 es la que contiene el 4 de enero, así que
un año tiene 52 o 53 semanas.
"""
from __future__ import annotations

from datetime import date, timedelta


def inicio_semana1(anio: int) -> date:
    """Domingo en que empieza la semana epidemiológica 1 del año."""
    cuatro_enero = date(anio, 1, 4)
    return cuatro_enero - timedelta(days=cuatro_enero.isoweekday() % 7)


def semanas_del_anio(anio: int) -> int:
    """Número de semanas epidemiológicas del año (52 o 53)."""
    return (inicio_semana1(anio + 1) - inicio_semana1(anio)).days // 7


def inicio_semana(anio: int, semana: int) -> date:
    """Domingo en que empieza la semana epidemiológica indicada."""
    if not 1 <= semana <= semanas_del_anio(anio):
        raise ValueError(f"{anio} no tiene semana {semana}")
    return inicio_semana1(anio) + timedelta(weeks=semana - 1)


def semanas_entre(anio_ini: int, anio_fin: int) -> list[tuple[int, int]]:
    """Todas las semanas (año, semana) desde anio_ini hasta anio_fin, ambos incluidos."""
    return [(a, s) for a in range(anio_ini, anio_fin + 1) for s in range(1, semanas_del_anio(a) + 1)]
