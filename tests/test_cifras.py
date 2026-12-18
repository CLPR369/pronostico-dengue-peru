"""Las cifras del README salen de reports/*.json (docs/CIFRAS.md)."""
from pathlib import Path

from dengue.cifras import cifras

RAIZ = Path(__file__).resolve().parents[1]


def test_readme_usa_las_cifras_calculadas():
    readme = (RAIZ / "README.md").read_text(encoding="utf-8")
    faltan = [(d, v) for d, v, _ in cifras() if v not in readme]
    assert not faltan, faltan


def test_cifras_md_al_dia():
    md = (RAIZ / "docs/CIFRAS.md").read_text(encoding="utf-8")
    for d, v, _ in cifras():
        assert f"| {d} | {v} |" in md, d


def test_pruebas_unicas_ligadas_al_prerregistro():
    import json

    from dengue.sello import huella_registrada

    for nombre in ("estres", "final"):
        r = json.loads((RAIZ / f"reports/prueba_{nombre}.json").read_text(encoding="utf-8"))
        assert r["huella"] == huella_registrada(normalizada=False)
        assert len(r["commit"]) == 40


TEXTOS_OBLIGATORIOS = [
    "Casos de dengue *notificados* (no incidencia) por semana de inicio de síntomas; menos notificación "
    "puede reflejar menos vigilancia. Proyecto académico personal: no sirve para decisiones de brote, "
    "alerta ni asignación de recursos.",
    "en número de casos, 1,13 (peor)",
    "Conclusión: el modelo no supera claramente a la persistencia.",
    "El criterio de fallo (>1,10) era permisivo: pasarlo no equivale a validar el modelo.",
    "El retraso de notificación de la validación es un supuesto, no un dato observado",
    "es no concluyente por diseño",
    "no es una fuente oficial y no tiene relación con mi empleador",
    "Los demás contrastes son exploratorios y no tienen corrección por multiplicidad.",
    "Ica (58 %) y Ayacucho (64 %): calibración baja; intervalos poco fiables.",
]


def test_readme_tiene_las_advertencias():
    readme = (RAIZ / "README.md").read_text(encoding="utf-8")
    faltan = [t for t in TEXTOS_OBLIGATORIOS if t not in readme]
    assert not faltan, faltan
    assert readme.index("0,93 (IC bootstrap") < readme.index("1,13 (peor)")
    # Ninguna figura antes del resultado honesto: el resumen en inglés lo da antes de su captura.
    assert readme.index("0.93 on the log scale but 1.13 (worse)") < readme.index("![")
    assert readme.index("not clearly distinguishable from persistence") < readme.index("![")
