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
