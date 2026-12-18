"""Panel: retrospective validation of weekly dengue forecasts by department in Peru.

    streamlit run app/app.py

Reads only data/panel/pronosticos.parquet and data/panel/resumen.json (written by scripts/tabla_panel.py).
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
from dengue.paleta import AMBAR, CIAN, FONDO, PANEL_BG, REJILLA, TENUE, TEXTO, VIOLETA  # noqa: E402

PANEL = RAIZ / "data/panel"
REPO = "https://github.com/CLPR369/pronostico-dengue-peru"

VISTAS = {"evaluacion": "Evaluation", "serie": "Forecasts by department", "metodo": "Method"}
PERIODOS = {"desarrollo": "Development 2015-2022", "estres": "Stress test 2023-2024 (exploratory p)",
            "final": "Final test 2025 (plan fixed beforehand)"}
NOMBRE = {"AMAZONAS": "Amazonas", "ANCASH": "Áncash", "AYACUCHO": "Ayacucho", "CAJAMARCA": "Cajamarca",
          "CUSCO": "Cusco", "HUANUCO": "Huánuco", "ICA": "Ica", "JUNIN": "Junín", "LA LIBERTAD": "La Libertad",
          "LAMBAYEQUE": "Lambayeque", "LIMA": "Lima", "LORETO": "Loreto", "MADRE DE DIOS": "Madre de Dios",
          "PASCO": "Pasco", "PIURA": "Piura", "SAN MARTIN": "San Martín", "TUMBES": "Tumbes",
          "UCAYALI": "Ucayali", "APURIMAC": "Apurímac", "AREQUIPA": "Arequipa", "CALLAO": "Callao",
          "MOQUEGUA": "Moquegua", "PUNO": "Puno"}
SEMANAS_PROVISIONALES = 8

DESCARGO_EN = ("Reported dengue cases (not incidence), by week of symptom onset; fewer reports can mean less "
               "surveillance. Academic project with retrospective forecasts only: not for outbreak, alert or "
               "resource-allocation decisions, and does not replace official surveillance by CDC Peru.")
DESCARGO_ES = ("Casos de dengue notificados (no incidencia), por semana de inicio de síntomas. Proyecto "
               "académico con pronósticos retrospectivos: no sirve para decisiones de brote, alerta ni "
               "asignación de recursos, y no sustituye la vigilancia oficial del CDC-MINSA.")
TITULAR_EN = ("The model was not clearly distinguishable from persistence (repeating the last observed week). "
              "In 2025 it had somewhat less relative error, but more error in number of cases.")
TITULAR_ES = ("El modelo no se distinguió claramente de la persistencia (repetir la última semana observada). "
              "En 2025 tuvo algo menos de error relativo, pero más error en número de casos.")
EXPLICACION = ("Why both? The log scale measures relative errors and weighs every department equally; in number "
               "of cases, weeks and departments with many cases weigh more.")
NOTA_GRAFICO = "Retrospective · not for outbreak decisions"


def css() -> str:
    return f"""<style>
.stApp {{ background: radial-gradient(1200px 600px at 10% -10%, #2A1660 0%, {FONDO} 55%) fixed; }}
section[data-testid="stSidebar"] {{ background: linear-gradient(180deg, #1B1540 0%, #120D2E 100%); }}
.block-container {{ padding-top: 2rem; }}
.subtitulo {{ color: {TENUE}; margin-top: -0.6rem; margin-bottom: 1rem; }}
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


def estilo(fig: go.Figure, titulo: str, alto: int = 380) -> go.Figure:
    # El aviso va dentro de cada gráfico, debajo del título, para que una captura suelta no lo pierda.
    texto = f'{titulo}<br><span style="font-size:11px;color:{AMBAR}">{NOTA_GRAFICO}</span>'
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


@st.cache_resource
def cargar() -> tuple[pd.DataFrame, dict]:
    tabla = pd.read_parquet(PANEL / "pronosticos.parquet")
    esquema.validar(tabla)
    resumen = json.loads((PANEL / "resumen.json").read_text(encoding="utf-8"))
    if resumen["version_esquema"] != esquema.VERSION:
        raise ValueError("resumen.json no corresponde a la versión del esquema")
    return tabla, resumen


# --------------------------------------------------------------------------------------------- vistas
def vista_evaluacion(r: dict) -> None:
    st.markdown(f'<div class="titular">{TITULAR_EN}</div><div class="titular-es">{TITULAR_ES}</div>'
                f'<div class="nota" style="margin:-0.6rem 0 1rem 0">{EXPLICACION}</div>', unsafe_allow_html=True)
    p = r["periodos"]
    cobertura_ic = r["cobertura_real_ic_bootstrap"]
    fi = p["final"]
    c1, c2, c3, c4 = st.columns(4)
    tarjeta(c1, "2025 · LOG SCALE", num(fi["wis_relativo"][0]),
            f"Relative WIS vs persistence (below 1 = less error). CI {num(fi['wis_relativo'][1])}-"
            f"{num(fi['wis_relativo'][2])} (too narrow*); permutation p = {num(fi['permutacion_p'])}", CIAN)
    tarjeta(c2, "2025 · NUMBER OF CASES", num(fi["wis_relativo_casos"]),
            "Relative WIS in cases (above 1 = more error than persistence)", AMBAR)
    tarjeta(c3, "2025 · WEEKS INSIDE THE 80 % FORECAST INTERVAL", f"{fi['cobertura80_modelo']:.0%}",
            f"Target: 80 %. Persistence: {fi['cobertura80_persistencia']:.0%}", CIAN)
    tarjeta(c4, "2025 · DEPARTMENTS WITH MORE ERROR", f"{fi['departamentos_peores_log']} / 18",
            f"than persistence on the log scale; {fi['departamentos_peores_casos']} / 18 in number of cases",
            AMBAR)
    st.write("")

    filas = []
    for k, nombre in PERIODOS.items():
        x = p[k]
        filas.append({"Period": nombre, "Forecast weeks": x["n_origenes"],
                      "Relative WIS, log (95 % CI*)": f"{num(x['wis_relativo'][0])} "
                                                      f"({num(x['wis_relativo'][1])}-{num(x['wis_relativo'][2])})",
                      "Permutation p": num(x["permutacion_p"]),
                      "Relative WIS, cases": num(x["wis_relativo_casos"]),
                      "80 % coverage": f"{x['cobertura80_modelo']:.0%}"})
    st.dataframe(pd.DataFrame(filas), hide_index=True, width="stretch")
    st.markdown(f'<div class="nota">* Nominal 95 % block-bootstrap interval of the error ratio; in simulation it '
                f'covered the true value only ≈{cobertura_ic:.0%} of the time, so it is too narrow. That is why '
                f'the 2025 interval excludes 1 while the permutation test (exact when both methods are equally '
                f'good) gives p = {num(fi["permutacion_p"])}: the conclusion rests on the permutation test. The '
                f'2023-2024 p value was computed after the test. Exploratory comparisons are not corrected for '
                f'multiplicity.</div>', unsafe_allow_html=True)

    fig = go.Figure()
    etiquetas = list(PERIODOS.values())
    for i, k in enumerate(PERIODOS):
        x = p[k]
        y = etiquetas[i]
        fig.add_trace(go.Scatter(
            x=[x["wis_relativo"][0]], y=[y], mode="markers", marker=dict(size=13, color=CIAN, symbol="circle"),
            error_x=dict(type="data", symmetric=False, array=[x["wis_relativo"][2] - x["wis_relativo"][0]],
                         arrayminus=[x["wis_relativo"][0] - x["wis_relativo"][1]], color=CIAN, thickness=2),
            name="Log scale (nominal 95 % CI)", showlegend=i == 0,
            hovertemplate=f"{y}<br>log scale: %{{x:.2f}}<extra></extra>"))
        fig.add_trace(go.Scatter(
            x=[x["wis_relativo_casos"]], y=[y], mode="markers",
            marker=dict(size=13, color=AMBAR, symbol="diamond"), name="Number of cases", showlegend=i == 0,
            hovertemplate=f"{y}<br>number of cases: %{{x:.2f}}<extra></extra>"))
    fig.add_vline(x=1, line=dict(color=TENUE, dash="dash", width=1.5))
    fig.add_annotation(x=1, y=1.0, yref="paper", text="tie with persistence", showarrow=False,
                       font=dict(color=TENUE, size=11), xanchor="left", yanchor="bottom")
    fig.add_annotation(text=f"Nominal 95 % CI covers ≈{cobertura_ic:.0%}", xref="paper", yref="paper", x=0,
                       y=1.0, showarrow=False, xanchor="left", yanchor="bottom", font=dict(size=11, color=TENUE))
    fig.update_yaxes(autorange="reversed")
    fig.update_xaxes(title="Relative WIS vs persistence (below 1 = less error)")
    st.plotly_chart(estilo(fig, "Model error relative to persistence", alto=360), width="stretch")

    st.subheader("Calibration of the 80 % intervals")
    periodo = st.radio("Period", list(PERIODOS), format_func=PERIODOS.get, horizontal=True, key="cob_periodo")
    x = p[periodo]
    c1, c2 = st.columns([1, 2])
    h = x["cobertura80_por_horizonte"]
    fig = go.Figure(go.Scatter(
        x=[f"{k} wk" for k in h], y=[v[0] for v in h.values()], mode="markers+lines",
        marker=dict(size=11, color=CIAN), line=dict(color=CIAN),
        error_y=dict(type="data", symmetric=False, array=[v[2] - v[0] for v in h.values()],
                     arrayminus=[v[0] - v[1] for v in h.values()], color=CIAN),
        hovertemplate="%{x} ahead: %{y:.0%}<extra></extra>", name="Model"))
    fig.add_hline(y=0.8, line=dict(color=TENUE, dash="dash"))
    fig.update_yaxes(tickformat=".0%", range=[0.5, 1])
    fig.update_xaxes(title="Forecast horizon")
    c1.plotly_chart(estilo(fig, "Coverage by horizon", alto=380), width="stretch")

    cob = x["cobertura80_por_departamento"]
    deps = sorted(cob, key=orden, reverse=True)
    bajas = set(r["calibracion_baja"])
    fig = go.Figure(go.Scatter(
        x=[cob[d] for d in deps], y=[NOMBRE[d] for d in deps], mode="markers+text",
        marker=dict(size=10, color=CIAN), textposition="middle right", textfont=dict(size=11, color=TENUE),
        text=["  low model calibration" if d in bajas else "" for d in deps],
        hovertemplate="%{y}: %{x:.0%}<extra></extra>", name="Model"))
    fig.add_vline(x=0.8, line=dict(color=TENUE, dash="dash"))
    fig.update_xaxes(tickformat=".0%", range=[0.4, 1], title="Share of weeks inside the 80 % interval")
    c2.plotly_chart(estilo(fig, "Coverage by department (alphabetical)", alto=520),
                    width="stretch")
    st.markdown(
        f'<div class="nota">Low model calibration (coverage below {r["umbral_calibracion_baja"]:.0%} in '
        f'2015-2022): {", ".join(NOMBRE[d] for d in r["calibracion_baja"])}. The model\'s intervals there are '
        'unreliable; the cause was not studied. Errors and coverage by department describe the model and the '
        'reported data, not the work of regional health offices.</div>', unsafe_allow_html=True)


def vista_serie(t: pd.DataFrame, r: dict) -> None:
    deps = sorted(t["departamento"].unique(), key=orden)
    c1, c2, c3 = st.columns([2, 2, 1])
    pedido = st.query_params.get("dep", deps[0])
    dep = c1.selectbox("Department (alphabetical)", deps, format_func=NOMBRE.get, key="dep",
                       index=deps.index(pedido) if pedido in deps else 0)
    periodo = c2.selectbox("Period", list(PERIODOS), format_func=PERIODOS.get, index=2, key="periodo")
    h = c3.selectbox("Weeks ahead", [1, 2, 3, 4], key="h")

    if dep in r["calibracion_baja"]:
        cob = r["periodos"]["desarrollo"]["cobertura80_por_departamento"][dep]
        st.warning(f"Low calibration in {NOMBRE[dep]}: in 2015-2022 its 80 % intervals contained the observed "
                   f"value only {cob:.0%} of the time. Intervals unreliable.")

    d = t[(t["departamento"] == dep) & (t["periodo"] == periodo) & (t["horizonte"] == h)]
    m = d[d["metodo"] == "modelo"].sort_values("inicio_semana_objetivo")
    pe = d[d["metodo"] == "persistencia"].sort_values("inicio_semana_objetivo")
    x = m["inicio_semana_objetivo"]
    emitido = (x - pd.Timedelta(weeks=h)).dt.strftime("%Y-%m-%d")

    fig = go.Figure()
    for lo, hi, alfa, nombre in (("q10", "q90", 0.16, "Model 80 % interval"),
                                 ("q25", "q75", 0.32, "Model 50 % interval")):
        fig.add_trace(go.Scatter(x=x, y=m[hi], mode="lines", line=dict(width=0), showlegend=False,
                                 hoverinfo="skip"))
        fig.add_trace(go.Scatter(x=x, y=m[lo], mode="lines", line=dict(width=0), fill="tonexty",
                                 fillcolor=transparente(CIAN, alfa), name=nombre, hoverinfo="skip"))
    fig.add_trace(go.Scatter(x=x, y=pe["q50"], mode="lines", line=dict(color=AMBAR, width=2, dash="dash"),
                             name="Persistence", hovertemplate="persistence: %{y:.0f}<extra></extra>"))
    fig.add_trace(go.Scatter(
        x=x, y=m["q50"], mode="lines", line=dict(color=CIAN, width=2.2), name="Model median",
        customdata=emitido, hovertemplate="model median: %{y:.0f}<br>issued week of %{customdata}"
                                          "<extra></extra>"))
    fig.add_trace(go.Scatter(x=x, y=m["observado"], mode="markers", marker=dict(color=TEXTO, size=5),
                             name="Reported cases", hovertemplate="reported: %{y}<extra></extra>"))
    if periodo == "final" and len(x) > SEMANAS_PROVISIONALES:
        inicio = x.iloc[-SEMANAS_PROVISIONALES]
        fig.add_vrect(x0=inicio, x1=x.iloc[-1] + pd.Timedelta(days=6), fillcolor=transparente(VIOLETA, 0.18),
                      line_width=0)
        fig.add_annotation(x=inicio, y=0.98, yref="paper", xanchor="right", align="right", showarrow=False,
                           text="last 8 weeks (shaded):<br>may be under-reported ",
                           font=dict(size=11, color=TENUE))
    fig.update_yaxes(title="Cases per week", rangemode="tozero")
    fig.update_xaxes(range=[x.iloc[0] - pd.Timedelta(days=4), x.iloc[-1] + pd.Timedelta(days=7)])
    titulo = f"{NOMBRE[dep]} · forecast issued {h} week{'s' if h > 1 else ''} before each week"
    st.plotly_chart(estilo(fig, titulo, alto=460), width="stretch")
    st.markdown(
        '<div class="nota">Each forecast was made with the data that would have been available at the time: '
        'the last 2 weeks were hidden and the next 3 counted as incomplete (simulated reporting delay). '
        'The reported cases shown are those in the October 2026 version of the open data.</div>',
        unsafe_allow_html=True)

    casos = r["casos_2010_2022_sin_datos_suficientes"]
    st.info("Not forecast (too few cases to evaluate weekly forecasts; criterion: at least 500 cases and cases "
            "in at least 8 years in 2010-2022): " + ", ".join(f"{NOMBRE[d]} ({casos[d]} case{'' if casos[d] == 1 else 's'})"
                                                               for d in r["sin_datos_suficientes"]) + ".")


def vista_metodo(t: pd.DataFrame, r: dict) -> None:
    pr = r["prerregistro"]
    st.markdown(f"""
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

**Analysis plan fixed beforehand (self-declared).** The model (LightGBM without El Niño indices), the failure criterion and a SHA-256
fingerprint of the code were committed before forecasting any week of 2023-2025: commit `{pr['commit'][:7]}`,
{pr['fecha']}, fingerprint `{pr['huella'][:12]}…`. The date is self-declared: a git history shows the order of
the commits but cannot prove when they were made, and the national weekly totals of 2025 had been seen
during the data audit. The failure criterion (relative WIS above 1.10 or 80 %
coverage below 60 %) was permissive; passing it does not validate the model.

**Privacy.** Only aggregated counts by department and week. Detail cells (cases with warning signs, severe
or probable) with 1 to 4 cases are hidden, together with any annual percentage that would let them be deduced.
This 1-4 rule is the project's own, not an official rule. This panel shows only total cases and forecasts.

**Reproducibility.** On the platform where the published figures were computed (Windows) the results are
identical. On Linux, LightGBM gives slightly different numbers (relative WIS ±0.01, p values ±0.03, counts of
departments ±1) without changing any conclusion; continuous integration checks those tolerances.

**Data.** {r['datos']['fuente']} Portal version {r['datos']['version_portal']}, downloaded
{r['datos']['descarga']}, SHA-256 `{r['datos']['sha256'][:12]}…`. The data were transformed (aggregated and
partly hidden); derived tables are shared under ODC-BY. El Niño indices: NOAA (public domain). Code: MIT.
No logo or endorsement of any institution is implied.

**This panel's table:** SHA-256 `{r['tabla_sha256'][:12]}…`, schema version {r['version_esquema']}.
Full method, code and figures: [{REPO.removeprefix('https://')}]({REPO}).
""")
    st.download_button("Download the forecast table (parquet)", (PANEL / "pronosticos.parquet").read_bytes(),
                       file_name="pronosticos_dengue_peru.parquet", mime="application/octet-stream")


# ---------------------------------------------------------------------------------------------- página
def main() -> None:
    st.set_page_config(page_title="Dengue forecasts · Peru", layout="wide")
    st.markdown(css(), unsafe_allow_html=True)
    tabla, resumen = cargar()

    st.title("Weekly dengue forecasts by department · Peru")
    st.markdown('<div class="subtitulo">Retrospective validation against simple baselines, 2015-2025 · '
                f'Christian Polo Rosas · <a href="{REPO}">code and method</a></div>', unsafe_allow_html=True)
    st.markdown(f'<div class="descargo">{DESCARGO_EN}<br><span class="es">{DESCARGO_ES}</span></div>',
                unsafe_allow_html=True)

    pedida = st.query_params.get("vista", "evaluacion")
    vista = st.radio("View", list(VISTAS), format_func=VISTAS.get, horizontal=True,
                     index=list(VISTAS).index(pedida) if pedida in VISTAS else 0, key="vista",
                     label_visibility="collapsed")
    if vista == "evaluacion":
        vista_evaluacion(resumen)
    elif vista == "serie":
        vista_serie(tabla, resumen)
    else:
        vista_metodo(tabla, resumen)

    st.markdown('<div class="nota" style="margin-top:2rem">Data: CDC Peru, Ministry of Health, Vigilancia '
                'Epidemiológica de dengue (Plataforma Nacional de Datos Abiertos), ODC-BY; transformed. '
                'Independent academic project, not affiliated with MINSA or CDC Peru and not an official source.</div>', unsafe_allow_html=True)


main()
