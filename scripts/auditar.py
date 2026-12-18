"""Auditoría de los datos y tabla departamento × semana.

    uv run python scripts/auditar.py [--crudo data/raw]

Escribe:
  data/processed/panel_departamento_semana.parquet   tabla publicable (solo agregados)
  reports/auditoria.json                             cifras de calidad y cobertura
  docs/DATOS.md                                      diccionario de datos
  reports/figures/0*.png                             figuras de la auditoría
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from dengue import auditoria, ingest, panel, privacidad

RAIZ = Path(__file__).resolve().parents[1]
ARCHIVO = "datos_abiertos_vigilancia_dengue_2000_2025_0.csv"
URL_DATASET = "https://www.datosabiertos.gob.pe/dataset/vigilancia-epidemiol%C3%B3gica-de-dengue"
URL_CSV = f"https://www.datosabiertos.gob.pe/sites/default/files/{ARCHIVO}"
FECHA_DESCARGA = "2026-12-16"
VERSION_PORTAL = "2026-10-21"

CIAN, MAGENTA, AMBAR, VIOLETA = "#22D3EE", "#E040FB", "#FBBF24", "#8B5CF6"
PANEL, TEXTO, TENUE, LINEA = "#15103A", "#ECE9FF", "#A49CC8", "#6B6394"
plt.rcParams.update({
    "figure.dpi": 130, "axes.spines.top": False, "axes.spines.right": False, "axes.titleweight": "bold",
    "font.size": 10, "figure.facecolor": PANEL, "axes.facecolor": PANEL, "savefig.facecolor": PANEL,
    "text.color": TEXTO, "axes.labelcolor": TEXTO, "axes.titlecolor": TEXTO, "xtick.color": TENUE,
    "ytick.color": TENUE, "axes.edgecolor": LINEA, "axes.grid": True, "grid.color": "#2A2357",
    "grid.linewidth": 0.6, "legend.labelcolor": TEXTO})

DICCIONARIO = {
    "departamento": "Departamento del lugar probable de infección",
    "provincia": "Provincia",
    "distrito": "Distrito",
    "localidad": "Localidad o centro poblado (no se publica)",
    "enfermedad": "Clasificación clínica: sin signos de alarma, con signos de alarma, grave",
    "ano": "Año epidemiológico",
    "semana": "Semana epidemiológica de inicio de síntomas (1-52 o 53)",
    "diagnostic": "Código CIE-10 (A97.0, A97.1, A97.2)",
    "tipo_dx": "Tipo de diagnóstico: C confirmado, P probable, S sospechoso",
    "diresa": "Código de la DIRESA/GERESA que notifica",
    "ubigeo": "Código INEI del distrito",
    "localcod": "Código de la localidad probable de infección (no se publica)",
    "edad": "Edad en la unidad de tipo_edad (no se publica a nivel individual)",
    "tipo_edad": "Unidad de la edad: A años, M meses, D días",
    "sexo": "M masculino, F femenino (no se publica a nivel individual)",
}


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for bloque in iter(lambda: f.read(1 << 20), b""):
            h.update(bloque)
    return h.hexdigest()


def figuras(pan: pd.DataFrame, cifras: dict, destino: Path) -> None:
    destino.mkdir(parents=True, exist_ok=True)
    nac = pan.groupby("inicio_semana")["casos"].sum()
    fig, ax = plt.subplots(figsize=(10, 3.6))
    ax.fill_between(nac.index, nac.values, color=CIAN, alpha=0.25, lw=0)
    ax.plot(nac.index, nac.values, color=CIAN, lw=1.2)
    ax.set_title("Casos de dengue por semana de inicio de síntomas, Perú 2000-2025")
    ax.set_ylabel("casos notificados")
    fig.tight_layout()
    fig.savefig(destino / "01_serie_semanal_nacional.png")
    plt.close(fig)

    anual = pd.DataFrame(cifras["por_anio"]).set_index("ano")
    fig, ax = plt.subplots(figsize=(10, 3.2))
    ax.bar(anual.index, anual["pct_probables"], color=MAGENTA, alpha=0.85)
    ax.set_title("Porcentaje de casos clasificados como probables, por año")
    ax.set_ylabel("% probables")
    ax.set_xticks(anual.index[::2])
    fig.tight_layout()
    fig.savefig(destino / "02_probables_por_anio.png")
    plt.close(fig)

    con_senal = cifras["departamentos_con_senal"]
    tabla = (pan[pan["departamento"].isin(con_senal)].groupby(["departamento", "ano"])["casos"].sum()
             .unstack("ano"))
    tabla = tabla.sort_index()  # orden alfabético: la figura describe, no compara departamentos
    fig, ax = plt.subplots(figsize=(10, 0.32 * len(tabla) + 1.2))
    im = ax.imshow(np.log10(tabla.values + 1), aspect="auto", cmap="magma")
    ax.set_yticks(range(len(tabla)), tabla.index)
    ax.set_xticks(range(0, tabla.shape[1], 2), tabla.columns[::2])
    ax.grid(False)
    ax.set_title("Casos por departamento y año (escala logarítmica)")
    cb = fig.colorbar(im, ax=ax, pad=0.01)
    cb.set_label("log10(casos + 1)")
    fig.tight_layout()
    fig.savefig(destino / "03_departamento_anio.png")
    plt.close(fig)


def n(x: float) -> str:
    """Número con espacio como separador de miles."""
    return f"{int(x):,}".replace(",", " ")


def pct(x, d: int) -> str:
    """Porcentaje con d decimales; "oculto" si se suprimió para no revelar una celda pequeña."""
    return "oculto" if privacidad.es_nulo(x) else f"{x:.{d}f}"


def escribir_datos_md(cifras: dict, hash_csv: str, destino: Path) -> None:
    anual = pd.DataFrame(cifras["por_anio"])
    senal = pd.DataFrame(cifras["senal_por_departamento"])
    vacios = cifras["pct_vacios"]
    filas_dicc = "\n".join(
        f"| `{c}` | {d} | {vacios.get(c, 0):.2f} |" for c, d in DICCIONARIO.items())
    tabla_anual = "\n".join(
        f"| {int(r.ano)} | {n(r.casos)} | {pct(r.pct_probables, 1)} | {pct(r.pct_con_signos, 1)} | "
        f"{pct(r.pct_graves, 2)} | {int(r.departamentos)} | {int(r.distritos)} | {int(r.semanas_del_anio)} | "
        f"{int(r.casos_semana_53)} | {r.pct_filas_repetidas:.1f} |"
        for r in anual.itertuples())
    tabla_senal = "\n".join(
        f"| {r.departamento} | {n(r.casos)} | {int(r.anios_con_casos)} | {'sí' if r.con_senal else 'no'} |"
        for r in senal.itertuples())
    c = cifras["senal_criterio"]
    texto = f"""# Diccionario de datos

Generado por `scripts/auditar.py`. No editar a mano.

## Procedencia

| Campo | Valor |
|---|---|
| Conjunto | Vigilancia Epidemiológica de dengue |
| Publicador | Ministerio de Salud (MINSA), Centro Nacional de Epidemiología, Prevención y Control de Enfermedades (CDC Perú); datos de la Red Nacional de Epidemiología (RENACE) |
| Página | {URL_DATASET} |
| Archivo | [{ARCHIVO}]({URL_CSV}) |
| Licencia | Open Data Commons Attribution License (ODC-BY) |
| Fecha de modificación en el portal | {VERSION_PORTAL} |
| Fecha de descarga | {FECHA_DESCARGA} |
| SHA-256 | `{hash_csv}` |

El portal indica que los datos son provisionales y se actualizan de forma periódica.

## Estructura

- Filas: {n(cifras['filas'])} (un registro por caso notificado). Años {cifras['anios'][0]}-{cifras['anios'][1]}.
- {cifras['departamentos']} departamentos y {cifras['distritos']} distritos con al menos un caso.
- Llave: no hay identificador de caso. Filas idénticas en todas las columnas: {n(cifras['filas_duplicadas_exactas'])}. No se eliminan: sin identificador no se puede distinguir un duplicado de dos personas con la misma localidad, edad, sexo y semana, algo esperable en grandes brotes urbanos. Se concentran en los años de brote (columna "% filas repetidas"); la v0.4.0 mide cuánto cambian los resultados si se eliminan.
- Edades mayores de {ingest.EDAD_MAXIMA} años (error de digitación, se dejan sin edad): {cifras['edad_anios']['sin_dato_o_implausible']}. La edad no se usa en el pronóstico.
- Registros con una Ñ dañada en el nombre geográfico (se reparan): {n(cifras['registros_con_texto_reparado'])}.
- Ubigeos con más de un nombre de departamento, provincia o distrito: {cifras['ubigeos_con_nombres_distintos']}.
- Casos con semana 53 en años de 52 semanas (se pasan a la semana 52): {cifras['semana_53_en_anio_de_52']}.

| Columna | Significado | % vacíos |
|---|---|---|
{filas_dicc}

## Cobertura por año

| Año | Casos | % probables | % con signos de alarma | % graves | Departamentos | Distritos | Semanas del año | Casos en semana 53 | % filas repetidas |
|---|---|---|---|---|---|---|---|---|---|
{tabla_anual}

La clasificación "con signos de alarma" aparece desde 2010 (clasificación de la OMS de 2009); antes los casos se registraban como clásicos o graves. La proporción de probables cambia por épocas de vigilancia, por eso el pronóstico usa el total de casos notificados.

## Departamentos con señal suficiente

Criterio fijado antes de modelar: al menos {c['min_casos']} casos y casos en al menos {c['min_anios_con_casos']} años entre {c['anios'][0]} y {c['anios'][1]}.

| Departamento | Casos {c['anios'][0]}-{c['anios'][1]} | Años con casos | Con señal |
|---|---|---|---|
{tabla_senal}

## Tabla publicada

`data/processed/panel_departamento_semana.parquet`: una fila por departamento y semana epidemiológica, con ceros explícitos. `casos` es el total notificado (confirmados, probables y sospechosos) y `casos_sin_repetidos` el mismo total sin las filas idénticas (para el análisis de sensibilidad). Las columnas de detalle (`confirmados`, `probables`, `con_signos`, `graves`) se ocultan cuando tienen entre 1 y 4 casos. Si el porcentaje anual nacional de una de esas columnas permitiría deducir una celda oculta, ese porcentaje aparece como "oculto" (supresión complementaria). El repositorio no contiene registros individuales.
"""
    destino.write_text(texto, encoding="utf-8")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--crudo", type=Path, default=RAIZ / "data/raw", help="carpeta con el CSV original")
    a = ap.parse_args()
    ruta = a.crudo / ARCHIVO
    hash_csv = sha256(ruta)

    texto = ingest.leer_texto(ruta)
    n_reparados = auditoria.contar_reparados(texto, ingest.GEOGRAFICAS)
    casos = ingest.limpiar(texto)
    del texto

    cifras = auditoria.auditar(casos, n_reparados)
    cifras["sha256"] = hash_csv
    pan = panel.construir_panel(casos, cifras["anios"][0], cifras["anios"][1])
    assert pan["casos"].sum() == len(casos), "el panel no suma el total de casos"

    publicable = panel.panel_publicable(pan)
    proteger = privacidad.anios_a_proteger(pan, publicable)
    cifras["por_anio"] = privacidad.proteger_resumen(cifras["por_anio"], proteger)
    cifras["supresion_complementaria"] = proteger

    salida = RAIZ / "data/processed"
    salida.mkdir(parents=True, exist_ok=True)
    publicable.to_parquet(salida / "panel_departamento_semana.parquet", index=False)
    (RAIZ / "reports").mkdir(exist_ok=True)
    (RAIZ / "reports/auditoria.json").write_text(
        json.dumps(cifras, ensure_ascii=False, indent=2, default=int), encoding="utf-8")
    escribir_datos_md(cifras, hash_csv, RAIZ / "docs/DATOS.md")
    figuras(pan, cifras, RAIZ / "reports/figures")
    print(f"{n(len(casos))} casos -> {n(len(pan))} filas departamento-semana. "
          f"Con señal: {', '.join(cifras['departamentos_con_senal'])}")


if __name__ == "__main__":
    main()
