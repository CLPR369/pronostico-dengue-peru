"""Capturas del panel para el README: reports/figures/panel_<vista>.png.

    uv run --with-requirements app/requirements.txt --with playwright python scripts/capturas.py

Arranca el panel en un puerto local y fotografía cada vista con Playwright, usando un navegador ya instalado
(Chrome, Edge o Chromium; otro con NAVEGADOR=<ruta>), sin descargar navegadores. Así las capturas se rehacen
igual cada vez que cambia el panel.
"""
from __future__ import annotations

import os
import shutil
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
SALIDA = RAIZ / "reports/figures"
# Vista -> alto de la ventana. Streamlit desplaza un contenedor interno, así que la captura de página
# completa no sirve: se usa una ventana alta.
TITULO = "Pronósticos semanales de dengue por departamento"
VISTAS = {"prospectivo": 1600, "validacion": 1300, "serie&dep=PIURA": 2600, "metodo": 1050}
ANCHO = 1400
CANDIDATOS = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "google-chrome", "chromium", "chromium-browser", "/opt/pw-browsers/chromium",
]


def navegador() -> str:
    for c in [os.environ.get("NAVEGADOR", ""), *CANDIDATOS]:
        if c and (Path(c).is_file() or shutil.which(c)):
            return c
    sys.exit("no encontré Chrome, Edge ni Chromium; indica uno con NAVEGADOR=<ruta>")


def puerto_libre() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def esperar(url: str, segundos: int = 90) -> None:
    fin = time.time() + segundos
    while time.time() < fin:
        try:
            if urllib.request.urlopen(url, timeout=2).status == 200:
                return
        except OSError:
            time.sleep(1)
    sys.exit(f"el panel no respondió en {url}")


def main() -> None:
    nav = navegador()
    puerto = puerto_libre()
    servidor = subprocess.Popen(
        [sys.executable, "-m", "streamlit", "run", str(RAIZ / "app/app.py"), "--server.headless", "true",
         "--server.port", str(puerto), "--browser.gatherUsageStats", "false",
         "--client.toolbarMode", "viewer"],
        cwd=RAIZ, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        esperar(f"http://127.0.0.1:{puerto}/_stcore/health")
        SALIDA.mkdir(parents=True, exist_ok=True)
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            nav_pw = pw.chromium.launch(executable_path=shutil.which(nav) or nav)
            for vista, alto in VISTAS.items():
                pagina = nav_pw.new_page(viewport={"width": ANCHO, "height": alto}, device_scale_factor=1)
                destino = SALIDA / f"panel_{vista.split('&')[0]}.png"
                pagina.goto(f"http://127.0.0.1:{puerto}/?vista={vista}")
                pagina.get_by_text(TITULO).wait_for(timeout=60_000)
                pagina.wait_for_load_state("networkidle")
                if vista.startswith(("prospectivo", "serie")):
                    pagina.locator(".js-plotly-plot >> visible=true").first.wait_for(timeout=60_000)
                pagina.wait_for_timeout(3000)            # deja terminar las animaciones de Plotly
                pagina.screenshot(path=str(destino))
                pagina.close()
                print(destino.relative_to(RAIZ))
            nav_pw.close()
    finally:
        servidor.terminate()
        servidor.wait(timeout=30)


if __name__ == "__main__":
    main()
