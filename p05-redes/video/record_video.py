"""Graba los cuadros del video de P05 dentro de GeoLibre.

Sirve el repo con lectura por rangos (common/serve_range.py), abre geolibre/p05_video.geolibre.json (generado con
--base http://localhost:8766), esconde la interfaz de GeoLibre y captura SOLO el lienzo del mapa, ajustando la
ventana para que mida exactamente 1080 × 1350. Después recorre el Time Slider año por año (⏮ retrocede un año,
⏭ avanza uno) y guarda una imagen por año en video/cuadros/ (anio_1994.png ... anio_2026.png).

edit_video.py arma el video con esas imágenes.

Uso:
    py -3.11 -P -E geolibre_project.py --base http://localhost:8766
    py -3.11 -P -E video/record_video.py
"""

import json
import shutil
import sys
import time
from pathlib import Path
from urllib.parse import quote

from playwright.sync_api import sync_playwright

VIDEO = Path(__file__).resolve().parent
REPO = VIDEO.parents[1]
sys.path.insert(0, str(REPO / "common"))
from serve_range import serve  # noqa: E402

PORT = 8766
W, H = 1080, 1350
ANIO_0, ANIO_1 = 1994, 2026
CUADROS = VIDEO / "cuadros"
FLAGS = ["--disable-features=LocalNetworkAccessChecks,BlockInsecurePrivateNetworkRequests"]
PROYECTO = f"http://localhost:{PORT}/p05-redes/geolibre/p05_video.geolibre.json"
BOTON = "[...document.querySelectorAll('button')].find(b => b.innerText.trim() === '{}')"
ESCONDER_DOCK = f"""() => {{
  let el = {BOTON.format('⏭')};
  while (el.parentElement && el.parentElement.getBoundingClientRect().width < window.innerWidth * 0.6) el = el.parentElement;
  (el.parentElement || el).style.display = 'none';
}}"""
CSS = """::-webkit-scrollbar{display:none!important} *{scrollbar-width:none!important}
.maplibregl-ctrl-top-right,.maplibregl-ctrl-top-left,.maplibregl-ctrl-bottom-left,.maplibregl-ctrl-bottom-right{display:none!important}"""
LIENZO = "() => { const r = document.querySelector('canvas.maplibregl-canvas').getBoundingClientRect(); return [r.x, r.y, r.width, r.height]; }"


def main() -> None:
    server = serve(str(REPO), PORT)
    shutil.rmtree(CUADROS, ignore_errors=True)
    CUADROS.mkdir(parents=True)
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(channel="chrome", headless=False, args=FLAGS)
            vw, vh = W + 100, H + 120
            page = browser.new_page(viewport={"width": vw, "height": vh})
            page.goto(f"https://web.geolibre.app/?welcome=0&theme=light&panels=collapsed&url={quote(PROYECTO, safe='')}",
                      wait_until="load", timeout=180000)
            page.wait_for_function(f"!!({BOTON.format('⏭')})", timeout=120000)
            time.sleep(30)
            page.add_style_tag(content=CSS)
            page.evaluate(ESCONDER_DOCK)
            for _ in range(4):                      # la ventana tal que el lienzo mida W × H
                time.sleep(3)
                x, y, w, h = page.evaluate(LIENZO)
                if round(w) == W and round(h) == H:
                    break
                vw, vh = vw + (W - round(w)), vh + (H - round(h))
                page.set_viewport_size({"width": vw, "height": vh})
            x, y, w, h = page.evaluate(LIENZO)
            assert round(w) == W and round(h) == H, f"el lienzo mide {w} × {h}"
            clip = {"x": x, "y": y, "width": W, "height": H}
            time.sleep(6)
            print("diagnósticos de GeoLibre:", page.evaluate("(document.body.innerText.match(/Diagn\\S*:\\s*(\\d+)/) || [])[1]"))
            page.screenshot(path=str(CUADROS / f"final_{ANIO_1}.png"), clip=clip)
            for _ in range(ANIO_1 - ANIO_0):        # ⏮ retrocede un año: de 2026 a 1994
                page.evaluate(f"() => {BOTON.format('⏮')}.click()")
                time.sleep(0.3)
            time.sleep(3)
            for anio in range(ANIO_0, ANIO_1 + 1):
                if anio > ANIO_0:
                    page.evaluate(f"() => {BOTON.format('⏭')}.click()")
                time.sleep(1.2)
                page.screenshot(path=str(CUADROS / f"anio_{anio}.png"), clip=clip)
            browser.close()
    finally:
        server.shutdown()
    (CUADROS / "cuadros.json").write_text(json.dumps({"ancho": W, "alto": H, "anios": [ANIO_0, ANIO_1]}), encoding="utf-8")
    print(f"{ANIO_1 - ANIO_0 + 2} imágenes en {CUADROS}")


if __name__ == "__main__":
    main()
