"""Modelo global de gradient boosting (LightGBM) para pronosticar t+1 ... t+4.

- Un modelo por horizonte, común a los 18 departamentos.
- Aprende la corrección a la persistencia: objetivo = log(1 + y[t+h]) − log(1 + último valor visible).
- Ve exactamente lo mismo que las líneas base (`arnes.vista`), también al entrenar.
- Se reentrena al inicio de cada año con los pares (origen, objetivo) ya visibles en esa fecha.
- Los 23 cuantiles salen de los errores fuera de muestra pasados, como en las líneas base.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import timedelta

import lightgbm as lgb
import numpy as np

from dengue.arnes import HORIZONTES, Escenario, Series, vista
from dengue.calendario import inicio_semana
from dengue.enso import en_origen
from dengue.evaluacion import NIVELES

ANIO_PRIMER_PRONOSTICO = 2012   # los errores fuera de muestra empiezan aquí
MARGEN_COMPLETO = 3             # semanas tras el embargo que se consideran completas para entrenar
PARAMETROS = {
    "objective": "regression", "learning_rate": 0.05, "num_leaves": 15, "min_data_in_leaf": 40,
    "feature_fraction": 0.8, "bagging_fraction": 0.8, "bagging_freq": 1, "lambda_l2": 1.0,
    "verbose": -1, "seed": 2026, "deterministic": True, "num_threads": 4,
}
N_ARBOLES = 300

BASE_FEATURES = [f"lag{k}" for k in range(8)] + [
    "media4", "crec4", "crec8", "nac0", "nac_crec4", "escala3a", "max3a"]
OBJ_FEATURES = ["anio_pasado", "anio_pasado_ventana", "crec_anio_pasado", "sen_semana", "cos_semana"]
ENSO_FEATURES = ["nino34", "nino12", "nino34_cambio3m", "nino12_cambio3m"]


@dataclass
class Configuracion:
    nombre: str
    con_enso: bool = True
    parametros: dict = field(default_factory=lambda: dict(PARAMETROS))
    n_arboles: int = N_ARBOLES

    @property
    def columnas(self) -> list[str]:
        return ["departamento", *BASE_FEATURES, *OBJ_FEATURES, *(ENSO_FEATURES if self.con_enso else [])]


def mes_de_semana(series: Series) -> tuple[np.ndarray, np.ndarray]:
    """Año y mes calendario del miércoles de cada semana epidemiológica."""
    miercoles = [inicio_semana(int(a), int(s)) + timedelta(days=3)
                 for a, s in zip(series.anio, series.semana, strict=True)]
    return np.array([f.year for f in miercoles]), np.array([f.month for f in miercoles])


def caracteristicas_base(v: np.ndarray) -> np.ndarray:
    """Características que solo dependen de la vista. Forma (D, len(BASE_FEATURES))."""
    lv = np.log1p(v)
    last = v.shape[1] - 1
    nac = np.log1p(v.sum(axis=0))
    d_ = v.shape[0]
    cols = [lv[:, last - k] for k in range(8)]
    cols += [np.log1p(v[:, last - 3:last + 1].mean(axis=1)), lv[:, last] - lv[:, last - 4],
             lv[:, last] - lv[:, last - 8], np.full(d_, nac[last]), np.full(d_, nac[last] - nac[last - 4]),
             np.log1p(v[:, max(0, last - 155):last + 1].mean(axis=1)),
             np.log1p(v[:, max(0, last - 155):last + 1].max(axis=1))]
    return np.column_stack(cols)


def caracteristicas_objetivo(v: np.ndarray, objetivo: int, semana_obj: int) -> np.ndarray:
    """Características que dependen de la semana objetivo (mismo periodo del año anterior, estación)."""
    lv = np.log1p(v)
    last = v.shape[1] - 1
    a = objetivo - 52
    d_ = v.shape[0]
    angulo = 2 * np.pi * semana_obj / 52.18
    return np.column_stack([
        lv[:, a], np.log1p(v[:, a - 2:a + 3].mean(axis=1)), lv[:, a] - lv[:, last - 52],
        np.full(d_, np.sin(angulo)), np.full(d_, np.cos(angulo)),
    ])


class Modelo:
    """Pronósticos fuera de muestra para todos los orígenes desde 2012, reentrenando cada año."""

    def __init__(self, series: Series, esc: Escenario, enso_ind, config: Configuracion):
        self.s, self.esc, self.cfg = series, esc, config
        anios, meses = mes_de_semana(series)
        self.enso = en_origen(enso_ind, anios, meses)  # (T, 4), conocido en cada origen
        self.t_min = 60  # historia mínima para las características
        self.t_max = len(series.anio) - max(HORIZONTES) - 1
        self._x: dict[int, list[np.ndarray]] = {}
        self._base: dict[int, np.ndarray] = {}
        self.ultimos: dict[int, lgb.Booster] = {}  # último modelo entrenado por horizonte

    def _matriz(self, t: int, j: int) -> tuple[np.ndarray, np.ndarray]:
        """Características (D, p) y valor base log(1 + último visible) para el origen t y horizonte j."""
        if t not in self._x:
            v = vista(self.s, t, self.esc)
            xb = caracteristicas_base(v)
            d_ = v.shape[0]
            mats = []
            for h in HORIZONTES:
                partes = [np.arange(d_)[:, None], xb,
                          caracteristicas_objetivo(v, t + h, int(self.s.semana[t + h]))]
                if self.cfg.con_enso:
                    partes.append(np.repeat(self.enso[t][None, :], d_, axis=0))
                mats.append(np.column_stack(partes))
            self._x[t] = mats
            self._base[t] = np.log1p(v[:, -1])
        return self._x[t][j], self._base[t]

    def pronosticos_puntuales(self, t_hasta: int) -> np.ndarray:
        """Pronóstico (escala log1p) fuera de muestra para cada origen. Forma (D, T, H), NaN si no hay."""
        s = self.s
        d_, n_h = s.y.shape[0], len(HORIZONTES)
        p = np.full((d_, len(s.anio), n_h), np.nan)
        log_y = np.log1p(s.y)
        anios = range(ANIO_PRIMER_PRONOSTICO, int(s.anio[t_hasta]) + 1)
        for anio in anios:
            t_anio = np.flatnonzero((s.anio == anio) & (np.arange(len(s.anio)) <= t_hasta))
            t_anio = t_anio[(t_anio >= self.t_min) & (t_anio <= self.t_max)]
            if len(t_anio) == 0:
                continue
            tau = int(t_anio[0])  # inicio del año: momento del reentrenamiento
            for j, h in enumerate(HORIZONTES):
                limite = tau - self.esc.embargo - MARGEN_COMPLETO - h
                entren = np.arange(self.t_min, limite + 1)
                xs, ys = [], []
                for t in entren:
                    x, base = self._matriz(int(t), j)
                    xs.append(x)
                    ys.append(log_y[:, t + h] - base)
                x_tr = np.vstack(xs)
                y_tr = np.concatenate(ys)
                datos = lgb.Dataset(x_tr, y_tr, feature_name=self.cfg.columnas, categorical_feature=[0],
                                    free_raw_data=False)
                m = lgb.train(self.cfg.parametros, datos, num_boost_round=self.cfg.n_arboles)
                self.ultimos[h] = m
                for t in t_anio:
                    x, base = self._matriz(int(t), j)
                    p[:, t, j] = base + m.predict(x)
        return p


def cuantiles(series: Series, esc: Escenario, p_log: np.ndarray, t_eval: np.ndarray) -> np.ndarray:
    """23 cuantiles a partir de los errores fuera de muestra pasados. Forma (D, n, H, niveles), en casos."""
    log_y = np.log1p(series.y)
    t_ini = int(np.flatnonzero(series.anio == ANIO_PRIMER_PRONOSTICO)[0])
    out = np.empty((series.y.shape[0], len(t_eval), len(HORIZONTES), len(NIVELES)))
    for i, t in enumerate(t_eval):
        for j, h in enumerate(HORIZONTES):
            s = np.arange(t_ini, t - esc.embargo - h + 1)
            s = s[~np.isnan(p_log[0, s, j])]
            err = log_y[:, s + h] - p_log[:, s, j]
            q_err = np.quantile(err, NIVELES, axis=1).T
            out[:, i, j, :] = np.maximum(np.expm1(p_log[:, t, j][:, None] + q_err), 0)
    return out
