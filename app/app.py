"""Panel: validación retrospectiva de pronósticos semanales de dengue por departamento en el Perú.

En español por defecto, con opción en inglés (?lang=en).

    streamlit run app/app.py

Reads only data/panel/pronosticos.parquet and data/panel/resumen.json (written by scripts/tabla_panel.py)
and data/panel/prospectivo.json (written by scripts/evaluar_prospectivo.py).
It does not import LightGBM or recompute any result: every figure comes from those two files.
"""
from __future__ import annotations

import json
import sys
import unicodedata
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))
from dengue import esquema  # noqa: E402  (solo pandas)
from dengue.paleta import AMBAR, CIAN, FONDO, MAGENTA, PANEL_BG, REJILLA, TENUE, TEXTO, VIOLETA  # noqa: E402

PANEL = RAIZ / "data/panel"
REPO = "https://github.com/CLPR369/pronostico-dengue-peru"

IDIOMA = {"en": False}


def t(es: str, en: str) -> str:
    """Texto en el idioma elegido."""
    return en if IDIOMA["en"] else es


def vistas() -> dict:
    return {"prospectivo": t("Pronóstico 2027", "2027 forecast"),
            "serie": t("Por departamento (2015-2025)", "By department (2015-2025)"),
            "validacion": t("¿Funciona el modelo?", "Does the model work?"),
            "metodo": t("Método", "Method")}


# Nombres de vista anteriores, para que los enlaces viejos sigan funcionando.
ALIAS = {"evaluacion": "validacion"}


def periodos() -> dict:
    return {"desarrollo": t("Desarrollo 2015-2022", "Development 2015-2022"),
            "estres": t("Estrés 2023-2024 (p exploratoria)", "Stress test 2023-2024 (exploratory p)"),
            "final": t("Prueba final 2025 (plan fijado antes)", "Final test 2025 (plan fixed beforehand)")}


NOMBRE = {"AMAZONAS": "Amazonas", "ANCASH": "Áncash", "AYACUCHO": "Ayacucho", "CAJAMARCA": "Cajamarca",
          "CUSCO": "Cusco", "HUANUCO": "Huánuco", "ICA": "Ica", "JUNIN": "Junín", "LA LIBERTAD": "La Libertad",
          "LAMBAYEQUE": "Lambayeque", "LIMA": "Lima", "LORETO": "Loreto", "MADRE DE DIOS": "Madre de Dios",
          "PASCO": "Pasco", "PIURA": "Piura", "SAN MARTIN": "San Martín", "TUMBES": "Tumbes",
          "UCAYALI": "Ucayali", "APURIMAC": "Apurímac", "AREQUIPA": "Arequipa", "CALLAO": "Callao",
          "MOQUEGUA": "Moquegua", "PUNO": "Puno"}
SEMANAS_PROVISIONALES = 8

DESCARGO_EN = ("Personal academic project that tests a forecasting method. It shows reported dengue cases (those "
               "that reached the health system, not every case), by week of symptom onset. It is not an alert, "
               "not for outbreak or resource decisions, and does not replace official surveillance by CDC Peru.")
DESCARGO_ES = ("Proyecto académico personal que pone a prueba un método de pronóstico. Muestra los casos de "
               "dengue notificados (los que llegaron al sistema de salud, no todos los que hubo), por semana de "
               "inicio de síntomas. No es una alerta, no sirve para decisiones de brote ni de recursos y no "
               "reemplaza la información oficial del CDC-MINSA.")
TITULAR_EN = ("The model was not clearly distinguishable from persistence (repeating the last observed week). "
              "In 2025 it had somewhat less relative error, but more error in number of cases.")
TITULAR_ES = ("El modelo no se distinguió claramente de la persistencia (repetir la última semana observada). "
              "En 2025 tuvo algo menos de error relativo, pero más error en número de casos.")
EXPLICACION_EN = ("Why both? The log scale measures relative errors and weighs every department equally; in "
                  "number of cases, weeks and departments with many cases weigh more.")
EXPLICACION_ES = ("¿Por qué las dos? La escala logarítmica mide errores relativos y da el mismo peso a cada "
                  "departamento; en número de casos pesan más las semanas y los departamentos con muchos casos.")


def css() -> str:
    return f"""<style>
.stApp {{ background: radial-gradient(1200px 600px at 10% -10%, #2A1660 0%, {FONDO} 55%) fixed; }}
section[data-testid="stSidebar"] {{ background: linear-gradient(180deg, #1B1540 0%, #120D2E 100%); }}
.block-container {{ padding-top: 2rem; }}
.subtitulo {{ color: {TENUE}; margin-top: -0.6rem; margin-bottom: 1rem; }}
.subtitulo a, .stMarkdown a {{ color: {MAGENTA}; }}
.descargo {{ border: 1px solid rgba(251,191,36,0.45); border-radius: 14px; padding: 10px 14px;
            background: rgba(251,191,36,0.06); color: {TEXTO}; font-size: 0.88rem; margin-bottom: 1rem; }}
.descargo .es {{ color: {TENUE}; }}
.tarjeta {{ background: linear-gradient(145deg, #231B52 0%, #17123A 100%); border-radius: 18px;
           padding: 16px 18px; border: 1px solid rgba(139,92,246,0.25); height: 100%;
           box-shadow: 0 8px 24px rgba(0,0,0,0.35); min-height: 150px; }}
.tarjeta .num {{ font-size: 0.78rem; color: {TENUE}; font-weight: 600; letter-spacing: 1px; }}
.tarjeta .valor {{ font-size: 1.9rem; font-weight: 700; margin: 4px 0 0 0; }}
.tarjeta .etiqueta {{ color: {TENUE}; font-size: 0.84rem; }}
.titular {{ font-size: 1.15rem; font-weight: 600; color: {TEXTO}; margin-bottom: 0.2rem; }}
.titular-es {{ color: {TENUE}; margin-bottom: 1rem; }}
.nota {{ color: {TENUE}; font-size: 0.84rem; }}
.franja {{ border-left: 4px solid {CIAN}; background: rgba(34,211,238,0.06); border-radius: 10px;
          padding: 10px 14px; color: {TEXTO}; font-size: 0.9rem; margin-bottom: 1.2rem; }}
div[data-testid="stPlotlyChart"] {{ background: linear-gradient(145deg, #1E1747 0%, #15103A 100%);
    border-radius: 18px; padding: 10px 6px 4px 6px; border: 1px solid rgba(139,92,246,0.18); }}
.modebar-container {{ display: none; }}
@media (max-width: 640px) {{ h1 {{ font-size: 1.7rem !important; }} }}
</style>"""


def transparente(color: str, alfa: float) -> str:
    return f"rgba({int(color[1:3], 16)},{int(color[3:5], 16)},{int(color[5:7], 16)},{alfa})"


def orden(departamento: str) -> str:
    """Orden alfabético en español, sin que las tildes manden Áncash al final."""
    return unicodedata.normalize("NFD", NOMBRE[departamento]).encode("ascii", "ignore").decode()


def num(x: float, d: int = 2) -> str:
    return f"{x:.{d}f}"


def estilo(fig: go.Figure, titulo: str, alto: int = 380, nota: str | None = None) -> go.Figure:
    # El aviso va dentro de cada gráfico, debajo del título, para que una captura suelta no lo pierda.
    nota = nota or t("Retrospectivo · no sirve para decisiones de brote", "Retrospective · not for outbreak decisions")
    texto = f'{titulo}<br><span style="font-size:11px;color:{AMBAR}">{nota}</span>'
    fig.update_layout(
        title=dict(text=texto, font=dict(size=15, color=TEXTO), x=0.02),
        height=alto, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color=TEXTO, size=12), margin=dict(l=10, r=10, t=76, b=10),
        legend=dict(bgcolor="rgba(0,0,0,0)", orientation="h", y=-0.2), hoverlabel=dict(bgcolor=PANEL_BG))
    fig.update_xaxes(gridcolor=REJILLA, zeroline=False, linecolor=REJILLA)
    fig.update_yaxes(gridcolor=REJILLA, zeroline=False, linecolor=REJILLA)
    return fig


def tarjeta(col, etiqueta_sup: str, valor: str, etiqueta: str, color: str) -> None:
    col.markdown(f'<div class="tarjeta"><div class="num">{etiqueta_sup}</div>'
                 f'<div class="valor" style="color:{color}">{valor}</div>'
                 f'<div class="etiqueta">{etiqueta}</div></div>', unsafe_allow_html=True)


def rango_historico(tb: pd.DataFrame) -> dict[int, tuple[float, float]]:
    """Por horizonte, entre qué múltiplos de la cifra del modelo quedó el total nacional real en 8 de cada 10
    semanas de 2015-2025 (suma de los departamentos, percentiles 10 y 90 de observado / mediana)."""
    m = tb[tb["metodo"] == "modelo"]
    out = {}
    for h, g in m.groupby("horizonte"):
        s = g.groupby(["anio_objetivo", "semana_objetivo"])[["observado", "q50"]].sum()
        s = s[s["q50"] > 0]
        q = (s["observado"] / s["q50"]).quantile([0.1, 0.9])
        out[int(h)] = (float(q.iloc[0]), float(q.iloc[1]))
    return out


def redondo(v: float) -> str:
    return f"{round(v, -2):,.0f}".replace(",", " ")


def huella_datos() -> str:
    """Fecha de modificación de los datos del panel: si cambian, la caché se renueva sin reiniciar la app."""
    return "|".join(str((PANEL / f).stat().st_mtime_ns) for f in ("pronosticos.parquet", "resumen.json",
                                                                   "prospectivo.json"))


@st.cache_resource
def cargar_prospectivo(huella: str = "") -> dict:
    return json.loads((PANEL / "prospectivo.json").read_text(encoding="utf-8"))


@st.cache_resource
def cargar(huella: str = "") -> tuple[pd.DataFrame, dict]:
    tabla = pd.read_parquet(PANEL / "pronosticos.parquet")
    esquema.validar(tabla)
    resumen = json.loads((PANEL / "resumen.json").read_text(encoding="utf-8"))
    if resumen["version_esquema"] != esquema.VERSION:
        raise ValueError("resumen.json no corresponde a la versión del esquema")
    return tabla, resumen


# --------------------------------------------------------------------------------------------- vistas
def vista_evaluacion(r: dict) -> None:
    primero, segundo = (TITULAR_EN, TITULAR_ES) if IDIOMA["en"] else (TITULAR_ES, TITULAR_EN)
    st.markdown(f'<div class="titular">{primero}</div><div class="titular-es">{segundo}</div>'
                f'<div class="nota" style="margin:-0.6rem 0 1rem 0">{t(EXPLICACION_ES, EXPLICACION_EN)}</div>',
                unsafe_allow_html=True)
    p = r["periodos"]
    cobertura_ic = r["cobertura_real_ic_bootstrap"]
    fi = p["final"]
    c1, c2, c3, c4 = st.columns(4)
    tarjeta(c1, t("2025 · ESCALA LOGARÍTMICA", "2025 · LOG SCALE"), num(fi["wis_relativo"][0]),
            t(f"WIS relativo a la persistencia (menos de 1 = menos error). IC {num(fi['wis_relativo'][1])}-"
              f"{num(fi['wis_relativo'][2])} (demasiado estrecho*); permutación p = {num(fi['permutacion_p'])}",
              f"Relative WIS vs persistence (below 1 = less error). CI {num(fi['wis_relativo'][1])}-"
              f"{num(fi['wis_relativo'][2])} (too narrow*); permutation p = {num(fi['permutacion_p'])}"), CIAN)
    tarjeta(c2, t("2025 · NÚMERO DE CASOS", "2025 · NUMBER OF CASES"), num(fi["wis_relativo_casos"]),
            t("WIS relativo en casos (más de 1 = más error que la persistencia)",
              "Relative WIS in cases (above 1 = more error than persistence)"), AMBAR)
    tarjeta(c3, t("2025 · SEMANAS DENTRO DEL INTERVALO DEL 80 %", "2025 · WEEKS INSIDE THE 80 % FORECAST INTERVAL"),
            f"{fi['cobertura80_modelo']:.0%}",
            t(f"Meta: 80 %. Persistencia: {fi['cobertura80_persistencia']:.0%}",
              f"Target: 80 %. Persistence: {fi['cobertura80_persistencia']:.0%}"), CIAN)
    tarjeta(c4, t("2025 · DEPARTAMENTOS CON MÁS ERROR", "2025 · DEPARTMENTS WITH MORE ERROR"),
            f"{fi['departamentos_peores_log']} / 18",
            t(f"que la persistencia en escala logarítmica; {fi['departamentos_peores_casos']} / 18 en número de "
              "casos", f"than persistence on the log scale; {fi['departamentos_peores_casos']} / 18 in number "
              "of cases"), AMBAR)
    st.write("")

    filas = []
    for k, nombre in periodos().items():
        x = p[k]
        filas.append({t("Periodo", "Period"): nombre, t("Semanas pronosticadas", "Forecast weeks"): x["n_origenes"],
                      t("WIS relativo, log (IC 95 %*)", "Relative WIS, log (95 % CI*)"):
                          f"{num(x['wis_relativo'][0])} ({num(x['wis_relativo'][1])}-{num(x['wis_relativo'][2])})",
                      t("Permutación p", "Permutation p"): num(x["permutacion_p"]),
                      t("WIS relativo, casos", "Relative WIS, cases"): num(x["wis_relativo_casos"]),
                      t("Cobertura 80 %", "80 % coverage"): f"{x['cobertura80_modelo']:.0%}"})
    st.dataframe(pd.DataFrame(filas), hide_index=True, width="stretch")
    st.markdown('<div class="nota">' + t(
        f"* Intervalo bootstrap por bloques, nominal del 95 %, de la razón de errores; en simulación contuvo el "
        f"valor verdadero solo ≈{cobertura_ic:.0%} de las veces, así que es demasiado estrecho. Por eso el "
        f"intervalo de 2025 excluye el 1 mientras la prueba de permutación (exacta si ambos métodos son igual de "
        f"buenos) da p = {num(fi['permutacion_p'])}: la conclusión se apoya en la permutación. La p de 2023-2024 "
        f"se calculó después de la prueba. Las comparaciones exploratorias no se corrigen por multiplicidad.",
        f"* Nominal 95 % block-bootstrap interval of the error ratio; in simulation it covered the true value "
        f"only ≈{cobertura_ic:.0%} of the time, so it is too narrow. That is why the 2025 interval excludes 1 "
        f"while the permutation test (exact when both methods are equally good) gives p = "
        f"{num(fi['permutacion_p'])}: the conclusion rests on the permutation test. The 2023-2024 p value was "
        f"computed after the test. Exploratory comparisons are not corrected for multiplicity.")
        + '</div>', unsafe_allow_html=True)


def vista_evaluacion_detalle(r: dict) -> None:
    p = r["periodos"]
    cobertura_ic = r["cobertura_real_ic_bootstrap"]
    fig = go.Figure()
    etiquetas = list(periodos().values())
    for i, k in enumerate(periodos()):
        x = p[k]
        y = etiquetas[i]
        fig.add_trace(go.Scatter(
            x=[x["wis_relativo"][0]], y=[y], mode="markers", marker=dict(size=13, color=CIAN, symbol="circle"),
            error_x=dict(type="data", symmetric=False, array=[x["wis_relativo"][2] - x["wis_relativo"][0]],
                         arrayminus=[x["wis_relativo"][0] - x["wis_relativo"][1]], color=CIAN, thickness=2),
            name=t("Escala logarítmica (IC nominal 95 %)", "Log scale (nominal 95 % CI)"), showlegend=i == 0,
            hovertemplate=f"{y}<br>{t('escala log', 'log scale')}: %{{x:.2f}}<extra></extra>"))
        fig.add_trace(go.Scatter(
            x=[x["wis_relativo_casos"]], y=[y], mode="markers",
            marker=dict(size=13, color=AMBAR, symbol="diamond"), name=t("Número de casos", "Number of cases"),
            showlegend=i == 0,
            hovertemplate=f"{y}<br>{t('número de casos', 'number of cases')}: %{{x:.2f}}<extra></extra>"))
    fig.add_vline(x=1, line=dict(color=TENUE, dash="dash", width=1.5))
    fig.add_annotation(x=1, y=1.0, yref="paper", text=t("empate con la persistencia", "tie with persistence"),
                       showarrow=False, font=dict(color=TENUE, size=11), xanchor="left", yanchor="bottom")
    fig.add_annotation(text=t(f"El IC nominal del 95 % cubre ≈{cobertura_ic:.0%}",
                              f"Nominal 95 % CI covers ≈{cobertura_ic:.0%}"), xref="paper", yref="paper", x=0,
                       y=1.0, showarrow=False, xanchor="left", yanchor="bottom", font=dict(size=11, color=TENUE))
    fig.update_yaxes(autorange="reversed")
    fig.update_xaxes(title=t("WIS relativo a la persistencia (menos de 1 = menos error)",
                             "Relative WIS vs persistence (below 1 = less error)"))
    st.plotly_chart(estilo(fig, t("Error del modelo relativo a la persistencia",
                                  "Model error relative to persistence"), alto=360), width="stretch")

    st.subheader(t("Calibración de los intervalos del 80 %", "Calibration of the 80 % intervals"))
    periodo = st.radio(t("Periodo", "Period"), list(periodos()), format_func=periodos().get, horizontal=True,
                       key="cob_periodo")
    x = p[periodo]
    c1, c2 = st.columns([1, 2])
    h = x["cobertura80_por_horizonte"]
    sem = t("sem", "wk")
    fig = go.Figure(go.Scatter(
        x=[f"{k} {sem}" for k in h], y=[v[0] for v in h.values()], mode="markers+lines",
        marker=dict(size=11, color=CIAN), line=dict(color=CIAN),
        error_y=dict(type="data", symmetric=False, array=[v[2] - v[0] for v in h.values()],
                     arrayminus=[v[0] - v[1] for v in h.values()], color=CIAN),
        hovertemplate="%{x}: %{y:.0%}<extra></extra>", name=t("Modelo", "Model")))
    fig.add_hline(y=0.8, line=dict(color=TENUE, dash="dash"))
    fig.update_yaxes(tickformat=".0%", range=[0.5, 1])
    fig.update_xaxes(title=t("Semanas de anticipación", "Forecast horizon"))
    c1.plotly_chart(estilo(fig, t("Cobertura por horizonte", "Coverage by horizon"), alto=380), width="stretch")

    cob = x["cobertura80_por_departamento"]
    deps = sorted(cob, key=orden, reverse=True)
    bajas = set(r["calibracion_baja"])
    fig = go.Figure(go.Scatter(
        x=[cob[d] for d in deps], y=[NOMBRE[d] for d in deps], mode="markers+text",
        marker=dict(size=10, color=CIAN), textposition="middle right", textfont=dict(size=11, color=TENUE),
        text=[t("  calibración baja del modelo", "  low model calibration") if d in bajas else "" for d in deps],
        hovertemplate="%{y}: %{x:.0%}<extra></extra>", name=t("Modelo", "Model")))
    fig.add_vline(x=0.8, line=dict(color=TENUE, dash="dash"))
    fig.update_xaxes(tickformat=".0%", range=[0.4, 1], title=t("Semanas dentro del intervalo del 80 %",
                                                               "Share of weeks inside the 80 % interval"))
    c2.plotly_chart(estilo(fig, t("Cobertura por departamento (orden alfabético)",
                                  "Coverage by department (alphabetical)"), alto=520), width="stretch")
    lista = ", ".join(NOMBRE[d] for d in r["calibracion_baja"])
    umbral = f"{r['umbral_calibracion_baja']:.0%}"
    st.markdown('<div class="nota">' + t(
        f"Calibración baja del modelo (cobertura menor que {umbral} en 2015-2022): {lista}. Ahí los intervalos "
        "del modelo son poco fiables; la causa no se estudió. El error y la cobertura por departamento describen "
        "al modelo y a los datos notificados, no el trabajo de las oficinas regionales de salud, y no sirven para "
        "comparar departamentos entre sí.",
        f"Low model calibration (coverage below {umbral} in 2015-2022): {lista}. The model's intervals there are "
        "unreliable; the cause was not studied. Errors and coverage by department describe the model and the "
        "reported data, not the work of regional health offices, and do not rank departments against each other.") + '</div>', unsafe_allow_html=True)


def franja(r: dict) -> None:
    """Resultado retrospectivo en una línea, siempre visible sobre la evaluación en curso."""
    p = r["periodos"]
    w = " / ".join(num(p[k]["wis_relativo"][0]) for k in ("desarrollo", "estres", "final"))
    pf = num(p["final"]["permutacion_p"])
    st.markdown('<div class="franja">' + t(
        f"<b>Validación 2015-2025:</b> el modelo no se distinguió claramente de la persistencia (repetir la "
        f"última semana). WIS relativo {w} en 2015-2022 / 2023-2024 / 2025; en 2025, permutación p = {pf} y "
        f"{num(p['final']['wis_relativo_casos'])} en número de casos. Detalle en «Cómo se validó».",
        f"<b>Validation 2015-2025:</b> the model was not clearly distinguishable from persistence (repeating "
        f"the last week). Relative WIS {w} in 2015-2022 / 2023-2024 / 2025; in 2025, permutation p = {pf} and "
        f"{num(p['final']['wis_relativo_casos'])} in number of cases. Details under “How it was validated”.")
        + '</div>', unsafe_allow_html=True)


def sencillo(es: str, en: str) -> None:
    st.markdown(f'<div class="franja">{t(es, en)}</div>', unsafe_allow_html=True)


def vista_validacion(r: dict) -> None:
    sencillo("<b>En pocas palabras.</b> Antes de confiar en un pronóstico hay que probarlo con el pasado. Se "
             "pronosticó cada semana de 2015 a 2025 usando solo lo que se sabía en ese momento, como si fuera en "
             "vivo, y se comparó con una regla simple: «la próxima semana habrá tantos casos como esta». El "
             "modelo acertó casi igual que esa regla. Ese es el resultado y se cuenta tal cual; por eso ahora "
             "se pone a prueba con 2027. Abajo están las cifras técnicas.",
             "<b>In short.</b> Before trusting a forecast you have to test it on the past. Every week from 2015 "
             "to 2025 was forecast using only what was known at the time, as if live, and compared with a simple "
             "rule: “next week will have as many cases as this one”. The model did about as well as that rule. "
             "That is the result, stated openly, and it is why the model is now being tested on 2027. The "
             "technical figures are below.")
    vista_evaluacion(r)
    with st.expander(t("Más detalle: error por periodo y calibración de los intervalos",
                       "More detail: error by period and interval calibration")):
        vista_evaluacion_detalle(r)


def vista_prospectivo(p: dict, r: dict, tb: pd.DataFrame) -> None:
    x = p["pronostico_nacional"][-1]
    j1 = next(j for j, o in enumerate(x["objetivos"]) if o["objetivo"] == "2027-SE01")
    o1 = x["objetivos"][j1]
    bajo, alto = rango_historico(tb)[j1 + 1]
    obs = x["observado_18"]
    k_max = max(range(len(obs["casos"])), key=obs["casos"].__getitem__)
    f_max = INICIO_SE1_2026 + pd.Timedelta(weeks=obs["semanas"][k_max] - 1)
    mes_max = (MESES if not IDIOMA["en"] else MONTHS)[f_max.month - 1]
    st.markdown('<div class="titular">' + t(
        "¿Cuántos casos de dengue habrá en el Perú al empezar 2027?",
        "How many dengue cases will Peru have as 2027 begins?") + '</div><div class="titular-es">' + t(
        "El 18 de diciembre de 2026 un modelo hizo su pronóstico y quedó guardado con fecha, antes de que existan "
        "las cifras. Cuando el CDC publique los datos de esas semanas, se verá si acertó. Así se comprueba un "
        "pronóstico de verdad: sin poder corregirlo después.",
        "On 18 December 2026 a model made its forecast and it was saved with a date, before the numbers exist. "
        "When CDC Peru publishes those weeks, we will see whether it was right. That is how a forecast is "
        "really tested: with no chance to fix it afterwards.") + '</div>', unsafe_allow_html=True)
    st.markdown('<div class="nota" style="margin:-0.4rem 0 1rem 0">' + t(
        "¿Buscas tu departamento? Más abajo puedes elegirlo; su historia está en la pestaña «Por departamento "
        "(2015-2025)».",
        "Looking for your department? You can pick it further down; its history is in the “By department "
        "(2015-2025)” tab.") + '</div>',
        unsafe_allow_html=True)
    c1, c2, c3 = st.columns(3)
    tarjeta(c1, t("PRIMERA SEMANA DE 2027 (3 AL 9 DE ENERO)", "FIRST WEEK OF 2027 (3-9 JANUARY)"),
            f"~{redondo(o1['mediana'])}",
            t(f"casos según el modelo, aunque podría ser bastante menos o bastante más: en el pasado, en 8 de cada "
              f"10 semanas la cifra real quedó entre ~{redondo(o1['mediana'] * bajo)} y "
              f"~{redondo(o1['mediana'] * alto)}. Para comparar, la semana más alta de 2026 hasta ahora tuvo "
              f"~{redondo(obs['casos'][k_max])} ({f_max.day} de {mes_max}).",
              f"cases according to the model, though it could be quite a bit lower or higher: in the past, in 8 "
              f"of 10 weeks the real figure landed between ~{redondo(o1['mediana'] * bajo)} and "
              f"~{redondo(o1['mediana'] * alto)}. For comparison, the highest week of 2026 so far had "
              f"~{redondo(obs['casos'][k_max])} ({mes_max} {f_max.day})."), MAGENTA)
    tarjeta(c2, t("¿ACERTÓ?", "WAS IT RIGHT?"), t("Se sabrá en marzo", "Known in March"),
            t("Las cifras de cada semana se corrigen durante semanas. El pronóstico se compara con el informe del "
              "Ministerio de Salud (CDC-MINSA) de marzo de 2027.",
              "Each week's numbers keep being corrected for weeks. The forecast will be compared with the Ministry "
              "of Health (CDC Peru) report of March 2027."), TEXTO)
    tarjeta(c3, t("¿ES UN BUEN MODELO?", "IS IT A GOOD MODEL?"), t("Aún no lo demuestra", "Not proven yet"),
            t("Probado con 2015-2025, acertó casi igual que una regla simple: «la próxima semana habrá tantos "
              "casos como esta». Por eso se pone a prueba en 2027.",
              "Tested on 2015-2025, it did about as well as a simple rule: “next week will have as many cases "
              "as this one”. That is why it is being tested in 2027."), TEXTO)
    st.write("")
    grafico_pronostico(p, tb)
    pronostico_departamento(p, tb, r)
    with st.expander(t("Detalle técnico: resultado 2015-2025, cómo cambian los informes y cómo se juzga",
                       "Technical detail: 2015-2025 result, how reports change and how it is judged")):
        franja(r)
        detalle_prospectivo(p)


def detalle_prospectivo(p: dict) -> None:
    fc = p["pronosticos"]
    evaluados = sum(f["evaluados"] for f in fc)
    total = sum(len(f["objetivos"]) for f in fc)
    st.markdown(t(
        f"- **Pronósticos registrados:** {len(fc)} (piloto, hecho en la semana 50 de 2026). **Semanas ya "
        f"evaluadas:** {evaluados} de {total}. **Prueba formal:** semanas 1 a 13 de 2027, con éxito, fracaso o "
        "no concluyente fijados de antemano.\n"
        "- El panel no muestra el pronóstico por departamento; está en los "
        f"[Releases]({REPO}/releases).",
        f"- **Registered forecasts:** {len(fc)} (pilot, made in week 50 of 2026). **Weeks evaluated:** "
        f"{evaluados} of {total}. **Formal test:** weeks 1 to 13 of 2027, with success, failure or inconclusive "
        "set in advance.\n"
        f"- The panel does not show the forecast by department; it is in the [Releases]({REPO}/releases)."))
    fig = go.Figure()
    colores = [VIOLETA, CIAN, AMBAR, MAGENTA]
    informes = [k for k in p["informes_nacionales"] if int(k[-2:]) >= 38]
    for color, k in zip(colores, informes, strict=False):
        x = p["informes_nacionales"][k]
        sem = [s for s in x["semanas"] if s >= 24]
        cas = [c for s, c in zip(x["semanas"], x["casos"], strict=True) if s >= 24]
        fig.add_trace(go.Scatter(x=sem, y=cas, mode="lines+markers", name=t("Informe de la SE ", "Report of week ")
                                 + k[-2:], line=dict(color=color, width=2.4), marker=dict(size=5)))
    fig.update_xaxes(title=t("Semana de inicio de síntomas, 2026", "Week of symptom onset, 2026"))
    fig.update_yaxes(title=t("Casos notificados, Perú", "Reported cases, Peru"))
    st.plotly_chart(estilo(fig, t("La misma semana cambia de un informe al siguiente",
                                  "The same week changes from one report to the next"), 420,
                           nota=t("Datos reales de los informes semanales del CDC · no es una alerta",
                                  "Real data from CDC weekly reports · not an alert")), width="stretch")
    r = p["retraso_por_antiguedad"]
    infl = max(r.get(str(k), 1) for k in (1, 2, 3))
    st.markdown('<div class="nota">' + t(
        f"Una semana aparece primero hasta {infl - 1:.0%} más alta de lo que quedará y luego baja, a medida que "
        f"se descartan casos aún no confirmados; a las 8 semanas la diferencia es de ~{r.get('8', 1) - 1:.0%}. La última "
        f"semana de cada informe llega incompleta (~{p['ultima_semana']:.0%}). La validación retrospectiva solo "
        "simulaba lo segundo. Son pocas comparaciones y a nivel nacional.",
        f"A week first appears up to {infl - 1:.0%} higher than it will end up, then falls as unconfirmed cases are "
        f"discarded; after 8 weeks the gap is ~{r.get('8', 1) - 1:.0%}. The last week of each report arrives "
        f"incomplete (~{p['ultima_semana']:.0%}). The retrospective validation only simulated the latter. Few "
        "comparisons, national level only.") + '</div>', unsafe_allow_html=True)
    st.markdown("**" + t("Cómo se juzga", "How it is judged") + "**")
    st.markdown(t(
        "- **Comparación:** el modelo frente a la persistencia (repetir la última semana publicada).\n"
        "- **Éxito:** error a 1 semana menor que 0,90 veces el de la persistencia, con el intervalo de confianza "
        "bajo 1. **Fracaso:** 1 o más. **Lo demás:** no concluyente, un resultado esperable con 13 semanas.\n"
        "- **El piloto** (un solo origen) es no concluyente por diseño; su resultado se publica igual.\n"
        f"- Protocolo completo y pronósticos registrados: [docs/PROSPECTIVO.md]({REPO}/blob/main/docs/PROSPECTIVO.md)"
        f" y [Releases]({REPO}/releases).",
        "- **Comparison:** the model against persistence (repeating the last published week).\n"
        "- **Success:** 1-week error below 0.90 times that of persistence, with the confidence interval below 1. "
        "**Failure:** 1 or more. **Anything else:** inconclusive, an expected outcome with 13 weeks.\n"
        "- **The pilot** (a single origin) is inconclusive by design; its result will be published anyway.\n"
        f"- Full protocol and registered forecasts: [docs/PROSPECTIVO.md]({REPO}/blob/main/docs/PROSPECTIVO.md)"
        f" and [Releases]({REPO}/releases)."))
    st.markdown('<div class="nota">' + t(
        "Situación oficial del dengue: sala situacional del CDC-MINSA (dge.gob.pe). Datos de 2026 transcritos de "
        "sus informes semanales; la transcripción puede tener errores.",
        "Official dengue situation: CDC-MINSA situation room (dge.gob.pe). 2026 data transcribed from its weekly "
        "reports; transcription may contain errors.") + '</div>', unsafe_allow_html=True)


MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
INICIO_SE1_2026 = pd.Timestamp("2026-01-04")   # domingo de inicio de la semana epidemiológica 1 de 2026


def cobertura_80(tb: pd.DataFrame) -> pd.Series:
    """Por departamento, qué fracción de las semanas de 2015-2025 cayó dentro del intervalo del 80 % del modelo."""
    m = tb[tb["metodo"] == "modelo"]
    return ((m["observado"] >= m["q10"]) & (m["observado"] <= m["q90"])).groupby(m["departamento"]).mean()


def regla_simple_en_enero(tb: pd.DataFrame, h: int) -> int:
    """De cada 10 veces, cuántas quedó más cerca la persistencia que la mediana del modelo en las semanas 1-2 de
    enero de 2016-2025, a la misma anticipación (todos los departamentos)."""
    k = ["departamento", "anio_objetivo", "semana_objetivo", "horizonte"]
    s = tb[(tb["horizonte"] == h) & tb["semana_objetivo"].isin([1, 2])]
    m = s[s["metodo"] == "modelo"].set_index(k)
    q = s[s["metodo"] == "persistencia"].set_index(k)["q50"].rename("q50_p")
    j = m.join(q, how="inner")
    return round(10 * ((j["q50_p"] - j["observado"]).abs() < (j["q50"] - j["observado"]).abs()).mean())


def pronostico_departamento(p: dict, tb: pd.DataFrame, r: dict) -> None:
    """Pronóstico registrado de un departamento, con su intervalo y la regla simple."""
    x = p["pronostico_nacional"][-1]
    deps = x.get("por_departamento")
    if not deps:
        return
    st.markdown('<div class="titular" style="font-size:1.25rem">' + t(
        "¿Y en cada departamento?", "And in each department?") + '</div><div class="titular-es">' + t(
        "El modelo pronostica cada departamento por separado; la cifra nacional de arriba es su suma. En un "
        "departamento los casos son menos y cambian más de una semana a otra, así que el margen es más ancho.",
        "The model forecasts each department separately; the national figure above is their sum. A department "
        "has fewer cases that change more from week to week, so its range is wider.") + '</div>',
        unsafe_allow_html=True)
    opciones = sorted(deps, key=lambda d: NOMBRE.get(d, d.title()))
    dep = st.selectbox(t("Elige un departamento", "Pick a department"), opciones, index=None,
                       placeholder=t("Elige un departamento…", "Pick a department…"),
                       format_func=lambda d: NOMBRE.get(d, d.title()), key="dep_2027")
    if dep is None:
        st.write("")
        return
    nombre = NOMBRE.get(dep, dep.title())
    d = deps[dep]
    objs = [{**o, **dict(objetivo=b["objetivo"], inicio_semana=b["inicio_semana"])}
            for o, b in zip(d["objetivos"], x["objetivos"], strict=True)]
    j1 = next(j for j, o in enumerate(objs) if o["objetivo"] == "2027-SE01")
    o1 = objs[j1]
    cob = cobertura_80(tb).get(dep)
    veces = f"{round(cob * 10):d}" if cob is not None else "?"
    gana = regla_simple_en_enero(tb, j1 + 1)

    def n(v: float) -> str:
        v = round(v, -2 if v >= 1000 else -1 if v >= 100 else 0)
        return f"{v:,.0f}".replace(",", "\u00a0")

    c1, c2 = st.columns(2)
    tarjeta(c1, t(f"{nombre.upper()} · PRIMERA SEMANA DE 2027", f"{nombre.upper()} · FIRST WEEK OF 2027"),
            f"~{n(o1['p10'])} a ~{n(o1['p90'])}",
            t(f"casos notificados según el modelo, con ~{n(o1['mediana'])} como cifra central. En 2015-2025, la "
              f"cifra notificada de {nombre} cayó dentro de un margen así {veces} de cada 10 semanas (lo esperado "
              "es 8). No es una alerta.",
              f"reported cases according to the model, with ~{n(o1['mediana'])} as the central figure. In "
              f"2015-2025, {nombre}'s reported figure landed inside such a range {veces} weeks out of 10 (8 is "
              "expected). It is not an alert."), MAGENTA)
    tarjeta(c2, t("REGLA SIMPLE", "SIMPLE RULE"), f"~{n(o1['persistencia'])}",
            t(f"casos notificados: repetir la última semana conocida de {nombre} (la 48, que aún estaba "
              f"incompleta). Que el modelo dé más no significa que se espere un aumento: en las primeras semanas de "
              f"enero de 2016-2025, la regla simple quedó más cerca {gana} de cada 10 veces.",
              f"reported cases: repeat {nombre}'s last known week (week 48, still incomplete). The model giving "
              f"more does not mean a rise is expected: in the first weeks of January 2016-2025, the simple rule "
              f"landed closer {gana} times out of 10."), TEXTO)
    obs_sem = x["observado_18"]["semanas"]
    sem = [s for s in obs_sem if s >= 22]
    cas = [c for s, c in zip(obs_sem, d["observado"], strict=True) if s >= 22]
    fechas = [INICIO_SE1_2026 + pd.Timedelta(weeks=s - 1) for s in sem]
    f_obj = [pd.Timestamp(o["inicio_semana"]) for o in objs]
    etiq = [o["objetivo"].replace("-SE", t(", sem. ", ", wk ")) for o in objs]
    fig = go.Figure()
    fig.add_vrect(x0=fechas[-2] - pd.Timedelta(days=3), x1=fechas[-1] + pd.Timedelta(days=3), fillcolor=AMBAR,
                  opacity=0.10, line_width=0)
    fig.add_annotation(x=fechas[-2], y=1, yref="paper", text=t("incompletas", "incomplete"), showarrow=False,
                       xanchor="center", yanchor="top", font=dict(color=AMBAR, size=11))
    fig.add_trace(go.Scatter(
        x=f_obj + f_obj[::-1], y=[o["p90"] for o in objs] + [o["p10"] for o in objs][::-1], fill="toself",
        fillcolor="rgba(232,121,249,0.22)", line=dict(width=1, color="rgba(232,121,249,0.5)"), hoverinfo="skip",
        mode="lines", name=t("Margen del modelo (80 %)", "Model range (80 %)")))
    fig.add_trace(go.Scatter(
        x=fechas, y=cas, mode="lines+markers", line=dict(color=CIAN, width=2.6), marker=dict(size=5),
        name=t("Casos notificados en 2026", "Reported cases in 2026"), customdata=sem,
        hovertemplate=t("Sem. %{customdata} de 2026: %{y:,.0f}", "Wk %{customdata} 2026: %{y:,.0f}")
        + "<extra></extra>"))
    fig.add_trace(go.Scatter(
        x=[fechas[-1]] + f_obj, y=[cas[-1]] + [o["persistencia"] for o in objs], mode="lines",
        line=dict(color=AMBAR, width=2, dash="dash"), name=t("Regla simple", "Simple rule"),
        hoverinfo="skip"))
    fig.add_trace(go.Scatter(
        x=f_obj, y=[o["mediana"] for o in objs], mode="markers+lines", line=dict(color=MAGENTA, width=2, dash="dot"),
        marker=dict(size=11, color=MAGENTA, symbol="diamond"), name=t("Lo que espera el modelo",
                                                                      "What the model expects"),
        customdata=etiq, hovertemplate="%{customdata}: %{y:,.0f}<extra></extra>"))
    fig.add_vline(x=pd.Timestamp("2027-01-03"), line=dict(color=TEXTO, width=1.5, dash="dot"))
    meses = pd.date_range(fechas[0], f_obj[-1], freq="MS")
    nombres = MESES if not IDIOMA["en"] else MONTHS
    fig.update_xaxes(range=[fechas[0] - pd.Timedelta(days=4), f_obj[-1] + pd.Timedelta(days=10)], tickvals=meses,
                     ticktext=[nombres[m.month - 1] + (f" {m.year}" if m.month == 1 else "") for m in meses],
                     title=None)
    fig.update_yaxes(title=t("Casos por semana", "Cases per week"), rangemode="tozero", tickformat=",d")
    if not IDIOMA["en"]:
        fig.update_layout(separators=", ")
    st.plotly_chart(estilo(fig, t(f"{nombre}: casos por semana y pronóstico", f"{nombre}: weekly cases and "
                                  "forecast"), 430,
                           nota=t("Pronóstico experimental · no es una alerta para el departamento",
                                  "Experimental forecast · not an alert for the department")).update_layout(
                        legend=dict(y=-0.25)), width="stretch")
    st.markdown('<div class="nota">' + t(
        "Un departamento solo no decide si el modelo sirve: la prueba registrada junta los 18 departamentos y "
        "las semanas 1 a 13 de 2027, y se juzga con el informe publicado 8 semanas después de cada semana (ver "
        "«Detalle técnico»). Para saber cómo está el dengue hoy en tu departamento, consulta la sala situacional "
        "del CDC-MINSA o tu DIRESA, GERESA o DIRIS.",
        "One department alone does not decide whether the model works: the registered test pools the 18 "
        "departments and weeks 1 to 13 of 2027, judged with the report published 8 weeks after each week (see "
        "“Technical detail”). For the current dengue situation in your department, see CDC Peru's situation "
        "room or your regional health office.") + '</div>', unsafe_allow_html=True)
    st.write("")


def grafico_pronostico(p: dict, tb: pd.DataFrame) -> None:
    """Serie nacional del último informe y el pronóstico registrado, con fechas reales en el eje x."""
    if not p.get("pronostico_nacional"):
        return
    x = p["pronostico_nacional"][-1]
    obs = x["observado_18"]
    sem = [s for s in obs["semanas"] if s >= 22]
    cas = [c for s, c in zip(obs["semanas"], obs["casos"], strict=True) if s >= 22]
    fechas = [INICIO_SE1_2026 + pd.Timedelta(weeks=s - 1) for s in sem]
    objs = x["objetivos"]
    f_obj = [pd.Timestamp(o["inicio_semana"]) for o in objs]
    etiq = [o["objetivo"].replace("-SE", t(", sem. ", ", wk ")) for o in objs]
    ini_2027 = pd.Timestamp("2027-01-03")
    fin = f_obj[-1] + pd.Timedelta(days=10)
    reciente = fechas[-4]
    fig = go.Figure()
    fig.add_vrect(x0=reciente - pd.Timedelta(days=3), x1=fechas[-1] + pd.Timedelta(days=3),
                  fillcolor=AMBAR, opacity=0.07, line_width=0)
    rango = rango_historico(tb)
    sup = [o["mediana"] * rango[j + 1][1] for j, o in enumerate(objs)]
    inf = [o["mediana"] * rango[j + 1][0] for j, o in enumerate(objs)]
    fig.add_trace(go.Scatter(
        x=f_obj + f_obj[::-1], y=sup + inf[::-1],
        fill="toself", fillcolor="rgba(232,121,249,0.22)", line=dict(width=1, color="rgba(232,121,249,0.5)"),
        hoverinfo="skip", mode="lines",
        name=t("Margen (acertó 8 de cada 10 veces)", "Range (right 8 times out of 10)")))
    fig.add_trace(go.Scatter(
        x=fechas, y=cas, mode="lines+markers", line=dict(color=CIAN, width=2.6), marker=dict(size=5),
        name=t("Casos registrados en 2026", "Cases recorded in 2026"),
        customdata=sem, hovertemplate=t("Sem. %{customdata} de 2026: %{y:,.0f}", "Wk %{customdata} 2026: %{y:,.0f}")
        + "<extra></extra>"))
    fig.add_trace(go.Scatter(
        x=[fechas[-1]] + f_obj, y=[cas[-1]] + [o["persistencia"] for o in objs], mode="lines",
        line=dict(color=AMBAR, width=2, dash="dash"), name=t("Si todo siguiera igual",
                                                              "If nothing changed"),
        hoverinfo="skip"))
    fig.add_trace(go.Scatter(
        x=f_obj, y=[o["mediana"] for o in objs], mode="markers+lines",
        line=dict(color=MAGENTA, width=2, dash="dot"), marker=dict(size=11, color=MAGENTA, symbol="diamond"),
        name=t("Lo que espera el modelo", "What the model expects"), customdata=etiq,
        hovertemplate="%{customdata}: %{y:,.0f}<extra></extra>"))
    fig.add_vline(x=ini_2027, line=dict(color=TEXTO, width=1.5, dash="dot"))
    fig.add_annotation(x=ini_2027, y=0.12, yref="paper", text="<b>2027 →</b>", showarrow=False,
                       xanchor="right", yanchor="top", xshift=-3, font=dict(color=TEXTO, size=13))
    fig.add_annotation(x=reciente, y=1, yref="paper", text=t("aún cambiarán", "will change"),
                       showarrow=False, xanchor="left", yanchor="top", font=dict(color=AMBAR, size=11))
    tope = max(cas + sup) * 1.06
    fig.add_annotation(x=fechas[-1], y=cas[-1], ax=-70, ay=55, showarrow=True, arrowcolor=AMBAR, arrowhead=2,
                       text=t("baja porque aún faltan<br>casos por llegar", "drops because cases<br>are still arriving"),
                       font=dict(color=AMBAR, size=11), bgcolor="rgba(15,11,36,0.85)")
    fig.add_annotation(x=fechas[-1] + pd.Timedelta(weeks=1.5), y=0.04, yref="paper",
                       text=t("sin<br>publicar", "not<br>published"), showarrow=False,
                       font=dict(color=TENUE, size=10))
    nombres = MESES if not IDIOMA["en"] else MONTHS
    ticks = [(f, s, 2026) for f, s in zip(fechas, sem, strict=True) if s % 4 == 2]
    ticks += [(f, int(o["objetivo"][-2:]), int(o["objetivo"][:4])) for f, o in zip(f_obj, objs, strict=True)
              if o["objetivo"] in ("2026-SE51", "2027-SE01")]
    texto_ticks, mes_previo = [], None
    for f, s, a in ticks:
        mes = (a, f.month)
        if s == 51:
            mes_previo = mes  # diciembre: sin etiqueta de mes, para no chocar con "ene 2027" en el celular
        etiqueta = f"{s}"
        if mes != mes_previo:
            etiqueta += f"<br><b>{nombres[f.month - 1]}{' ' + str(f.year) if f.month == 1 or mes_previo is None else ''}</b>"
            mes_previo = mes
        texto_ticks.append(etiqueta)
    fig.update_xaxes(range=[fechas[0] - pd.Timedelta(days=4), fin], tickvals=[f for f, _, _ in ticks],
                     ticktext=texto_ticks, tickfont=dict(size=12), tickangle=0,
                     title=t("Semana del año y mes", "Week of the year and month"))
    fig.update_yaxes(title=t("Casos de dengue por semana", "Dengue cases per week"),
                     range=[0, tope], tickformat=",d")
    if not IDIOMA["en"]:
        fig.update_layout(separators=", ")
    st.plotly_chart(estilo(fig, t("Casos de dengue por semana en el Perú<br>y lo que espera el modelo para 2027",
                                  "Weekly dengue cases in Peru<br>and what the model expects for 2027"), 500,
                           nota=t("Pronóstico experimental · no es una alerta ni una proyección oficial",
                                  "Experimental forecast · not an alert or an official projection")).update_layout(
                        legend=dict(y=-0.3), margin=dict(t=96, b=40)), width="stretch")
    st.markdown(t(
        "**Cómo leer el gráfico.** La línea celeste son los casos registrados cada semana de 2026; la última "
        "semana baja porque todavía faltan casos por llegar, no porque el dengue esté bajando. Los rombos "
        "rosados son lo que espera el modelo para las dos últimas semanas de 2026 y las dos primeras de 2027, y "
        "la zona rosada es su margen: en el pasado, la cifra real cayó ahí 8 de cada 10 veces. La línea amarilla "
        "punteada es la regla simple: repetir la última semana conocida. Si en marzo los casos reales quedan más "
        "cerca de los rombos que de la línea amarilla, el modelo habrá servido en estas semanas.",
        "**How to read the chart.** The light blue line is the cases recorded each week of 2026; the last week "
        "drops because cases are still arriving, not because dengue is falling. The pink diamonds are what the "
        "model expects for the last two weeks of 2026 and the first two of 2027, and the pink area is its range: "
        "in the past, the real figure landed there 8 times out of 10. The dashed yellow line is the simple rule: "
        "repeat the last known week. If in March the real cases land closer to the diamonds than to the yellow "
        "line, the model will have helped in these weeks."))
    st.markdown(t(
        "**¿Por qué el modelo espera más que la regla simple?** Probablemente por dos razones. Los casos venían "
        "subiendo con fuerza desde septiembre, y en 6 de los últimos 10 años la primera semana de enero tuvo más "
        "casos que la última de noviembre. Hay también una razón para desconfiar: las semanas más recientes "
        "suelen publicarse infladas (cerca de un 27 % más de lo que quedará) y el modelo las usa tal como llegan, lo "
        "que puede empujar su cifra hacia arriba. La prueba de 2027 dirá cuál de las dos pesa más.",
        "**Why does the model expect more than the simple rule?** Probably for two reasons. Cases had been "
        "rising sharply since September, and in 6 of the last 10 years the first week of January had more cases "
        "than the last week of November. There is also a reason for caution: the most recent weeks are usually "
        "published inflated (about 27 % above where they end up) and the model uses them as they arrive, which "
        "can push its figure up. The 2027 test will show which effect matters more."))
    st.markdown('<div class="nota">' + t(
        f"Total de los {x['departamentos']} departamentos con pronóstico (casi todos los casos del país). Las "
        "semanas 49 y 50 no estaban publicadas al hacer el pronóstico. El margen sale de comparar, en 2015-2025, "
        "el total nacional real con la cifra del modelo a la misma anticipación.",
        f"Total of the {x['departamentos']} departments with a forecast (almost all of the country's cases). "
        "Weeks 49 and 50 were not published when the forecast was made. The range comes from comparing, in "
        "2015-2025, the real national total with the model's figure at the same lead time.")
        + '</div>', unsafe_allow_html=True)
    st.write("")


def vista_serie(tb: pd.DataFrame, r: dict) -> None:
    deps = sorted(tb["departamento"].unique(), key=orden)
    c1, c2, c3 = st.columns([2, 2, 1])
    pedido = st.query_params.get("dep", deps[0])
    dep = c1.selectbox(t("Departamento (orden alfabético)", "Department (alphabetical)"), deps,
                       format_func=NOMBRE.get, key="dep", index=deps.index(pedido) if pedido in deps else 0)
    periodo = c2.selectbox(t("Periodo", "Period"), list(periodos()), format_func=periodos().get, index=2,
                           key="periodo")
    h = c3.selectbox(t("Semanas de anticipación", "Weeks ahead"), [1, 2, 3, 4], key="h")

    if dep in r["calibracion_baja"]:
        cob = r["periodos"]["desarrollo"]["cobertura80_por_departamento"][dep]
        st.warning(t(f"Calibración baja en {NOMBRE[dep]}: en 2015-2022 sus intervalos del 80 % contuvieron el "
                     f"valor observado solo el {cob:.0%} de las veces. Intervalos poco fiables.",
                     f"Low calibration in {NOMBRE[dep]}: in 2015-2022 its 80 % intervals contained the observed "
                     f"value only {cob:.0%} of the time. Intervals unreliable."))

    d = tb[(tb["departamento"] == dep) & (tb["periodo"] == periodo) & (tb["horizonte"] == h)]
    m = d[d["metodo"] == "modelo"].sort_values("inicio_semana_objetivo")
    pe = d[d["metodo"] == "persistencia"].sort_values("inicio_semana_objetivo")
    x = m["inicio_semana_objetivo"]
    emitido = (x - pd.Timedelta(weeks=h)).dt.strftime("%Y-%m-%d")

    fig = go.Figure()
    for lo, hi, alfa, nombre in (("q10", "q90", 0.16, t("Intervalo del 80 % del modelo", "Model 80 % interval")),
                                 ("q25", "q75", 0.32, t("Intervalo del 50 % del modelo", "Model 50 % interval"))):
        fig.add_trace(go.Scatter(x=x, y=m[hi], mode="lines", line=dict(width=0), showlegend=False,
                                 hoverinfo="skip"))
        fig.add_trace(go.Scatter(x=x, y=m[lo], mode="lines", line=dict(width=0), fill="tonexty",
                                 fillcolor=transparente(CIAN, alfa), name=nombre, hoverinfo="skip"))
    fig.add_trace(go.Scatter(x=x, y=pe["q50"], mode="lines", line=dict(color=AMBAR, width=2, dash="dash"),
                             name=t("Persistencia", "Persistence"),
                             hovertemplate=t("persistencia", "persistence") + ": %{y:.0f}<extra></extra>"))
    fig.add_trace(go.Scatter(
        x=x, y=m["q50"], mode="lines", line=dict(color=CIAN, width=2.2), name=t("Mediana del modelo", "Model median"),
        customdata=emitido, hovertemplate=t("mediana del modelo: %{y:.0f}<br>emitido la semana del %{customdata}",
                                            "model median: %{y:.0f}<br>issued week of %{customdata}")
        + "<extra></extra>"))
    fig.add_trace(go.Scatter(x=x, y=m["observado"], mode="markers", marker=dict(color=TEXTO, size=5),
                             name=t("Casos notificados", "Reported cases"),
                             hovertemplate=t("notificados", "reported") + ": %{y}<extra></extra>"))
    if periodo == "final" and len(x) > SEMANAS_PROVISIONALES:
        inicio = x.iloc[-SEMANAS_PROVISIONALES]
        fig.add_vrect(x0=inicio, x1=x.iloc[-1] + pd.Timedelta(days=6), fillcolor=transparente(VIOLETA, 0.18),
                      line_width=0)
        fig.add_annotation(x=inicio, y=0.98, yref="paper", xanchor="right", align="right", showarrow=False,
                           text=t("últimas 8 semanas (sombreadas):<br>pueden estar subnotificadas ",
                                  "last 8 weeks (shaded):<br>may be under-reported "),
                           font=dict(size=11, color=TENUE))
    fig.update_yaxes(title=t("Casos por semana", "Cases per week"), rangemode="tozero")
    fig.update_xaxes(range=[x.iloc[0] - pd.Timedelta(days=4), x.iloc[-1] + pd.Timedelta(days=7)])
    titulo = t(f"{NOMBRE[dep]} · pronóstico emitido {h} semana{'s' if h > 1 else ''} antes de cada semana",
               f"{NOMBRE[dep]} · forecast issued {h} week{'s' if h > 1 else ''} before each week")
    st.plotly_chart(estilo(fig, titulo, alto=460), width="stretch")
    st.markdown('<div class="nota">' + t(
        "Cada pronóstico se hizo con los datos que habrían estado disponibles en ese momento: las 2 últimas "
        "semanas ocultas y las 3 anteriores incompletas (retraso de notificación simulado). Los casos notificados "
        "que se muestran son los de la versión de octubre de 2026 de los datos abiertos.",
        "Each forecast was made with the data that would have been available at the time: the last 2 weeks were "
        "hidden and the next 3 counted as incomplete (simulated reporting delay). The reported cases shown are "
        "those in the October 2026 version of the open data.") + '</div>', unsafe_allow_html=True)

    casos = r["casos_2010_2022_sin_datos_suficientes"]
    caso = t("caso", "case")
    lista = ", ".join(f"{NOMBRE[d]} ({casos[d]} {caso}{'' if casos[d] == 1 else 's'})"
                      for d in r["sin_datos_suficientes"])
    st.info(t("Sin pronóstico (muy pocos casos para evaluar pronósticos semanales; criterio: al menos 500 casos "
              "y casos en al menos 8 años en 2010-2022): ",
              "Not forecast (too few cases to evaluate weekly forecasts; criterion: at least 500 cases and cases "
              "in at least 8 years in 2010-2022): ") + lista + ".")


def vista_metodo(tb: pd.DataFrame, r: dict) -> None:
    pr = r["prerregistro"]
    datos = r["datos"]
    comun = dict(commit=pr["commit"][:7], fecha=pr["fecha"], huella=pr["huella"][:12],
                 fuente=datos["fuente"], version=datos["version_portal"], descarga=datos["descarga"],
                 sha=datos["sha256"][:12], tabla=r["tabla_sha256"][:12], esquema=r["version_esquema"],
                 repo=REPO, repo_corto=REPO.removeprefix("https://"))
    st.markdown(t(METODO_ES, METODO_EN).format(**comun))
    st.download_button(t("Descargar la tabla de pronósticos (parquet)", "Download the forecast table (parquet)"),
                       (PANEL / "pronosticos.parquet").read_bytes(), file_name="pronosticos_dengue_peru.parquet",
                       mime="application/octet-stream")


METODO_ES = """
**Qué se pronostica.** Casos de dengue notificados al sistema nacional de vigilancia (CDC Perú, Ministerio de
Salud) por semana de inicio de síntomas, con 1 a 4 semanas de anticipación, en los 18 departamentos con casos
suficientes. Los casos notificados no son incidencia: menos notificaciones pueden reflejar menos vigilancia, y
la definición de caso (confirmado, probable) y la vigilancia varían entre las oficinas regionales de salud
(DIRESA) y en el tiempo. La cobertura baja en Ica y Ayacucho no se estudió: puede venir del retraso supuesto o
de la llegada reciente del dengue, y no dice nada sobre la calidad de la notificación local.

**Cómo se validó.** Origen móvil: cada semana de 2015-2025 se pronostica de nuevo usando solo los datos que
habrían estado disponibles, con el modelo reentrenado una vez al año. El retraso de notificación es un supuesto
(los datos no traen fecha de notificación): las 2 últimas semanas ocultas y las 3 anteriores al 60 %, 85 % y
95 %. El error se mide con el WIS (puntuación de intervalos ponderada, 23 cuantiles, escala logarítmica)
relativo a la persistencia, con la media geométrica entre departamentos.

**Plan de análisis fijado antes (autodeclarado).** El modelo (LightGBM sin índices de El Niño), el criterio de
fallo y una huella SHA-256 del código se guardaron en un commit antes de pronosticar cualquier semana de
2023-2025: commit `{commit}`, {fecha}, huella `{huella}…`. La fecha es autodeclarada: el historial de git
muestra el orden de los commits pero no prueba cuándo se hicieron, y los totales semanales nacionales de 2025 ya
se habían visto en la auditoría de los datos. El criterio de fallo (WIS relativo mayor que 1,10 o cobertura del
80 % menor que 60 %) era permisivo; pasarlo no valida el modelo.

**Privacidad.** Solo conteos agregados por departamento y semana. Las celdas de detalle (casos con signos de
alarma, de dengue grave o con diagnóstico probable) con 1 a 4 casos se ocultan, junto con cualquier porcentaje anual que permita
deducirlas. Esta regla de 1 a 4 es propia del proyecto, no una regla oficial. Este panel solo muestra casos
totales y pronósticos.

**Reproducibilidad.** En la plataforma donde se calcularon las cifras publicadas (Windows) los resultados son
idénticos. En Linux, LightGBM da números algo distintos (WIS relativo ±0,01, valores p ±0,03, conteos de
departamentos ±1) sin cambiar ninguna conclusión; la integración continua verifica esas tolerancias.

**Datos.** {fuente} Versión del portal {version}, descargada el {descarga}, SHA-256 `{sha}…`. Los datos se
transformaron (agregados y en parte ocultos); las tablas derivadas se comparten bajo ODC-BY. Índices de El
Niño: NOAA (dominio público). Código: MIT. No se usa ningún logo ni se sugiere respaldo de ninguna institución.

**Tabla de este panel:** SHA-256 `{tabla}…`, versión del esquema {esquema}. Método completo, código y figuras:
[{repo_corto}]({repo}).
"""

METODO_EN = """
**What is forecast.** Dengue cases reported to the national surveillance system (CDC Peru, Ministry of
Health) by week of symptom onset, 1 to 4 weeks ahead, in the 18 departments with enough cases. Reported cases
are not incidence: fewer reports can mean less surveillance, and case definitions (confirmed, probable) and
surveillance practices vary across regional health offices (DIRESA) and over time. Low coverage in Ica and
Ayacucho was not studied: it may come from the assumed reporting delay or from dengue arriving there recently,
and it says nothing about the quality of local reporting.

**How it was validated.** Rolling origin: every week of 2015-2025 is forecast again using only the data that
would have been available then, with the model retrained once a year. The reporting delay is an assumption
(the data have no notification date): the last 2 weeks hidden and the next 3 at 60 %, 85 % and 95 %.
The error measure is the weighted interval score (WIS, 23 quantiles, log scale) relative to persistence,
averaged geometrically across departments.

**Analysis plan fixed beforehand (self-declared).** The model (LightGBM without El Niño indices), the failure
criterion and a SHA-256 fingerprint of the code were committed before forecasting any week of 2023-2025: commit
`{commit}`, {fecha}, fingerprint `{huella}…`. The date is self-declared: a git history shows the order of the
commits but cannot prove when they were made, and the national weekly totals of 2025 had been seen during the
data audit. The failure criterion (relative WIS above 1.10 or 80 % coverage below 60 %) was permissive; passing
it does not validate the model.

**Privacy.** Only aggregated counts by department and week. Detail cells (cases with warning signs, severe
or probable) with 1 to 4 cases are hidden, together with any annual percentage that would let them be deduced.
This 1-4 rule is the project's own, not an official rule. This panel shows only total cases and forecasts.

**Reproducibility.** On the platform where the published figures were computed (Windows) the results are
identical. On Linux, LightGBM gives slightly different numbers (relative WIS ±0.01, p values ±0.03, counts of
departments ±1) without changing any conclusion; continuous integration checks those tolerances.

**Data.** {fuente} Portal version {version}, downloaded {descarga}, SHA-256 `{sha}…`. The data were transformed
(aggregated and partly hidden); derived tables are shared under ODC-BY. El Niño indices: NOAA (public domain).
Code: MIT. No logo or endorsement of any institution is implied.

**This panel's table:** SHA-256 `{tabla}…`, schema version {esquema}. Full method, code and figures:
[{repo_corto}]({repo}).
"""


# ---------------------------------------------------------------------------------------------- página
def main() -> None:
    st.set_page_config(page_title="Pronósticos de dengue · Perú", layout="wide")
    st.markdown(css(), unsafe_allow_html=True)
    tabla, resumen = cargar(huella_datos())

    _, c_idioma = st.columns([5, 1])
    pedido = st.query_params.get("lang", "es")
    idioma = c_idioma.radio("Idioma / Language", ["es", "en"], index=1 if pedido == "en" else 0,
                            format_func={"es": "Español", "en": "English"}.get, horizontal=True, key="idioma",
                            label_visibility="collapsed")
    IDIOMA["en"] = idioma == "en"

    st.title(t("Pronósticos semanales de dengue · Perú",
               "Weekly dengue forecasts · Peru"))
    st.markdown('<div class="subtitulo">' + t("Un modelo pronostica los casos semanales de dengue y aquí se "
                                              "comprueba si acierta: por departamento en 2015-2025 y a nivel "
                                              "nacional en 2026-2027",
                                              "A model forecasts weekly dengue cases and this panel checks "
                                              "whether it is right: by department in 2015-2025 and nationally in "
                                              "2026-2027")
                + f' · Christian Polo Rosas · <a href="{REPO}">{t("código y método", "code and method")}</a></div>',
                unsafe_allow_html=True)
    primero, segundo = (DESCARGO_EN, DESCARGO_ES) if IDIOMA["en"] else (DESCARGO_ES, DESCARGO_EN)
    st.markdown(f'<div class="descargo">{primero}<br><span class="es">{segundo}</span></div>',
                unsafe_allow_html=True)

    pedida = st.query_params.get("vista", "prospectivo")
    pedida = ALIAS.get(pedida, pedida)
    vista = st.radio(t("Vista", "View"), list(vistas()), format_func=vistas().get, horizontal=True,
                     index=list(vistas()).index(pedida) if pedida in vistas() else 0, key="vista",
                     label_visibility="collapsed")
    if vista == "prospectivo":
        vista_prospectivo(cargar_prospectivo(huella_datos()), resumen, tabla)
    elif vista == "serie":
        st.markdown('<div class="nota" style="margin-bottom:0.8rem">' + t(
            "Elige un departamento. Los puntos blancos son los casos que hubo cada semana; la línea celeste es lo "
            "que el modelo había pronosticado antes, con su margen sombreado; la línea amarilla es la regla "
            "simple de repetir la última semana. Son años pasados (2015-2025): sirven para ver cuánto acertó. "
            "Para 2026-2027 el panel no muestra cifras por departamento.",
            "Pick a department. White dots are the cases each week; the light blue line is what the model had "
            "forecast beforehand, with its shaded range; the yellow line is the simple rule of repeating the last "
            "week. These are past years (2015-2025): they show how often it was right. For 2026-2027 the panel "
            "shows no department figures.") + '</div>', unsafe_allow_html=True)
        vista_serie(tabla, resumen)
    elif vista == "validacion":
        vista_validacion(resumen)
    else:
        sencillo("<b>Para quien quiera revisar todo.</b> Esta parte explica de dónde salen los datos, qué modelo se "
                 "usó y cómo repetir cada cálculo. Es más técnica que el resto.",
                 "<b>For anyone who wants to check everything.</b> This part explains where the data come from, "
                 "which model was used and how to repeat every calculation. It is more technical than the rest.")
        vista_metodo(tabla, resumen)

    st.markdown('<div class="nota" style="margin-top:2rem">' + t(
        "Datos: CDC Perú, Ministerio de Salud, Vigilancia Epidemiológica de dengue (Plataforma Nacional de Datos "
        "Abiertos), ODC-BY; transformados. 2026: salas situacionales semanales del CDC-MINSA. Proyecto académico independiente, no afiliado al MINSA ni al CDC Perú; "
        "no es una fuente oficial.",
        "Data: CDC Peru, Ministry of Health, Vigilancia Epidemiológica de dengue (Plataforma Nacional de Datos "
        "Abiertos), ODC-BY; transformed. 2026: CDC-MINSA weekly situation reports. Independent academic project, not affiliated with MINSA or CDC Peru and "
        "not an official source.") + '</div>', unsafe_allow_html=True)


main()
