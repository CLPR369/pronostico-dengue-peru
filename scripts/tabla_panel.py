"""Genera la tabla liviana del panel: data/panel/pronosticos.parquet y data/panel/resumen.json.

    uv run python scripts/tabla_panel.py                  # pronósticos y resumen (unos minutos)
    uv run python scripts/tabla_panel.py --solo-resumen   # solo resumen.json, a partir de la tabla existente

Regenera los pronósticos de los tres periodos con el código congelado y comprueba que el WIS coincide con
los resultados guardados (no es una nueva evaluación). Guarda, por departamento, semana objetivo, horizonte
y método, el valor observado y los cuantiles 10, 25, 50, 75 y 90 %. El panel solo lee estos archivos.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

from dengue import arnes, calendario, enso, esquema, informe
from dengue.evaluacion import NIVELES
from dengue.sello import huella, huella_registrada

RAIZ = Path(__file__).resolve().parents[1]
# Mismos pronósticos que los guardados: idénticos en la misma plataforma; en otra, LightGBM varía un poco.
RTOL = 0.02
SALIDA = RAIZ / "data/panel"
GUARDADOS = {"desarrollo": ("evaluacion_v04", "central"), "estres": ("prueba_estres", "resultado"),
             "final": ("prueba_final", "resultado")}
COBERTURA_BAJA = 0.70
NOMBRE_METODO = {informe.PRINCIPAL: "modelo", informe.REF: "persistencia"}
COMMIT_PRERREGISTRO = "55a784328cac16d1a26b2d212676099b1899f1df"
FECHA_PRERREGISTRO = "2026-12-17 22:55 (hora de Lima, UTC-5)"
SHA_DATOS = "7865e8b2f5a7aef1e8dce159444891f2c2e59b311d574f28c55aaca5a9abb8ba"
ANIOS_SENAL = (2010, 2022)


def sha256(ruta: Path) -> str:
    return hashlib.sha256(ruta.read_bytes()).hexdigest()


def leer(nombre: str) -> dict:
    return json.loads((RAIZ / f"reports/{nombre}.json").read_text(encoding="utf-8"))


def filas(series: arnes.Series, periodo: str, c: informe.Corrida) -> pd.DataFrame:
    idx = [int(np.flatnonzero(np.isclose(NIVELES, n))[0]) for n in esquema.NIVELES_PANEL]
    h = np.array(arnes.HORIZONTES)
    t_obj = c.t_eval[:, None] + h[None, :]                      # (n, H)
    partes = []
    for m, nombre in NOMBRE_METODO.items():
        q = c.q[m][..., idx]                                    # (D, n, H, 5)
        d_, n_, h_ = c.y.shape
        dd, nn, hh = np.meshgrid(np.arange(d_), np.arange(n_), np.arange(h_), indexing="ij")
        t = t_obj[nn, hh].ravel()
        partes.append(pd.DataFrame({
            "departamento": np.array(series.departamentos, dtype=object)[dd.ravel()],
            "periodo": periodo,
            "metodo": nombre,
            "horizonte": h[hh.ravel()].astype("int8"),
            "anio_objetivo": series.anio[t].astype("int16"),
            "semana_objetivo": series.semana[t].astype("int8"),
            "inicio_semana_objetivo": pd.to_datetime(
                [calendario.inicio_semana(int(a), int(s)) for a, s in zip(series.anio[t], series.semana[t],
                                                                          strict=True)]).astype("datetime64[ms]"),
            "observado": c.y.ravel().astype("int32"),
            **{f"q{int(n * 100)}": np.maximum(q[..., j].ravel(), 0).astype("float32")
               for j, n in enumerate(esquema.NIVELES_PANEL)},
        }))
    return pd.concat(partes, ignore_index=True)


def resumen() -> dict:
    v4, es, fi, se, au = (leer(n) for n in ("evaluacion_v04", "prueba_estres", "prueba_final", "sensibilidad",
                                             "auditoria"))
    comp = leer("prueba_estres_complemento")
    bloques = {"desarrollo": v4["central"], "estres": es["resultado"], "final": fi["resultado"]}
    p_perm = {"desarrollo": v4["permutacion_p"][informe.PRINCIPAL],
              "estres": comp["permutacion_p"][informe.PRINCIPAL],
              "final": fi["resultado"]["metodos"][informe.PRINCIPAL]["permutacion_p"]}
    periodos = {}
    for p, r in bloques.items():
        m = r["metodos"][informe.PRINCIPAL]
        periodos[p] = {
            "n_origenes": r["n_origenes"],
            "wis_relativo": m["wis_relativo"],
            "permutacion_p": p_perm[p],
            "wis_relativo_casos": m["wis_relativo_escala_natural"],
            "cobertura80_modelo": m["cobertura"]["80"],
            "cobertura80_persistencia": r["metodos"][informe.REF]["cobertura"]["80"],
            "departamentos_peores_log": se[p]["departamentos_peores_log"],
            "departamentos_peores_casos": se[p]["departamentos_peores_casos"],
            "wis_relativo_por_departamento": m["wis_relativo_por_departamento"],
            "cobertura80_por_departamento": m["cobertura80_por_departamento"],
            "cobertura80_por_horizonte": m["cobertura80_por_horizonte"],
        }
    cob_dev = v4["central"]["metodos"][informe.PRINCIPAL]["cobertura80_por_departamento"]
    pub = pd.read_parquet(RAIZ / "data/processed/panel_departamento_semana.parquet",
                          columns=["departamento", "ano", "casos"])
    sin_senal = sorted(set(pub["departamento"]) - set(arnes.DEPARTAMENTOS))
    ventana = pub[pub["ano"].between(*ANIOS_SENAL) & pub["departamento"].isin(sin_senal)]
    casos_sin_senal = {d: int(n) for d, n in ventana.groupby("departamento")["casos"].sum().items()}
    return {
        "version_esquema": esquema.VERSION,
        "commit_estres": es["commit"], "commit_final": fi["commit"],
        "cobertura_real_ic_bootstrap": v4["cobertura_ic_bootstrap"]["13"],
        "periodos": periodos,
        "calibracion_baja": sorted(d for d, c in cob_dev.items() if c < COBERTURA_BAJA),
        "umbral_calibracion_baja": COBERTURA_BAJA,
        "sin_datos_suficientes": sin_senal,
        "casos_2010_2022_sin_datos_suficientes": casos_sin_senal,
        "criterio_senal": "al menos 500 casos y casos en al menos 8 años entre 2010 y 2022",
        "prerregistro": {"commit": COMMIT_PRERREGISTRO, "fecha": FECHA_PRERREGISTRO,
                         "huella": huella_registrada(normalizada=False)},
        "tabla_sha256": sha256(SALIDA / "pronosticos.parquet"),
        "datos": {"fuente": "CDC Perú, MINSA. Vigilancia Epidemiológica de dengue. Plataforma Nacional de "
                            "Datos Abiertos. Licencia ODC-BY.",
                  "version_portal": "2026-10-21", "descarga": "2026-12-16", "sha256": SHA_DATOS},
    }


def escribir_resumen() -> None:
    (SALIDA / "resumen.json").write_text(json.dumps(resumen(), ensure_ascii=False, indent=2) + "\n",
                                         encoding="utf-8")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--solo-resumen", action="store_true")
    if ap.parse_args().solo_resumen:
        escribir_resumen()
        return
    assert huella() == huella_registrada(), "el código cambió desde el prerregistro"
    panel = pd.read_parquet(RAIZ / "data/processed/panel_departamento_semana.parquet")
    ind = enso.indices(enso.leer_sst(RAIZ / "data/external/ersst.v5.el_nino.sst.dat"))
    series = arnes.cargar_series(panel)
    esc = arnes.ESCENARIOS["central"]
    partes = []
    for periodo, (archivo, clave) in GUARDADOS.items():
        print(periodo, flush=True)
        t_eval = arnes.origenes(series, periodo, permitir_final=(periodo == "final"))
        c = informe.pronosticar(series, esc, ind, t_eval, con_secundario=False)
        guardado = leer(archivo)[clave]["metodos"]
        for m in NOMBRE_METODO:
            assert np.isclose(c.w[m].mean(), guardado[m]["wis_medio_log"], rtol=RTOL), (periodo, m)
        partes.append(filas(series, periodo, c))
    tabla = pd.concat(partes, ignore_index=True)
    esquema.validar(tabla)
    SALIDA.mkdir(parents=True, exist_ok=True)
    tabla.to_parquet(SALIDA / "pronosticos.parquet", index=False, compression="zstd")
    escribir_resumen()
    mb = (SALIDA / "pronosticos.parquet").stat().st_size / 1e6
    print(f"{len(tabla)} filas, {mb:.2f} MB")


if __name__ == "__main__":
    main()
