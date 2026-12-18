"""Las tolerancias entre plataformas de la CI son las que declara el README."""
import importlib.util
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("comparar", RAIZ / "scripts/comparar_reportes.py")
comparar = importlib.util.module_from_spec(spec)
spec.loader.exec_module(comparar)


def coma(x: float) -> str:
    return f"{x:g}".replace(".", ",")


def test_tolerancias_declaradas_en_el_readme():
    readme = (RAIZ / "README.md").read_text(encoding="utf-8")
    for valor in comparar.TOLERANCIAS.values():
        assert f" {coma(valor)} " in readme, valor


def test_tolerancia_por_ruta():
    t = comparar.TOLERANCIAS
    assert comparar.tolerancia_plataforma("/central/metodos/x/wis_relativo[0]") == t["general"]
    assert comparar.tolerancia_plataforma("/m/cobertura80_por_departamento/ICA") == t["por_departamento"]
    casos = comparar.tolerancia_plataforma("/final/por_departamento_casos/PIURA")
    assert casos == t["por_departamento_casos"]
    assert comparar.tolerancia_plataforma("/permutacion_p/lgbm") == t["permutacion_p"]
    assert comparar.tolerancia_plataforma("/x/pit_histograma[3]") is None


def test_diferencias_fuera_de_tolerancia():
    a = {"wis_relativo": [1.0], "permutacion_p": 0.5}
    assert comparar.diferencias(a, {"wis_relativo": [1.01], "permutacion_p": 0.53}, "r", 0, 0, True) == []
    assert comparar.diferencias(a, {"wis_relativo": [1.02], "permutacion_p": 0.5}, "r", 0, 0, True)
