"""Genera los proyectos de GeoLibre de P05 (Time Slider por año de asignación, 1994-2026).

  geolibre/p05_video.geolibre.json     cámara del video (el país completo, vertical 1080 × 1350)
  geolibre/p05_explorar.geolibre.json  cámara para explorar

Capas, de abajo hacia arriba: el mar (rectángulo azul), los países vecinos (geoBoundaries), Venezuela y sus
estados (las capas de P03) y un punto por red en la ciudad de su sede registrada, que aparece el año en que
se asignó su ASN (acumulado). Color según el grupo:
  0 · nacida antes de 2019                                       azul    #1F2AA5
  1 · nacida desde 2019                                          verde   #4CAE7E (Data Green)
  2 · nacida desde 2019, anuncia solo IPv4 registrado en otro país violeta #635DC2
Paleta validada con el validador de la guía de visualización (CVD y visión normal, todos los pares).

Sin mapa base de terceros: el fondo claro es el rectángulo del mar y los polígonos de geoBoundaries.
Parte de la misma plantilla de estado de GeoLibre que P02 y P03.

Uso:
    py -3.11 -P -E geolibre_project.py --base http://localhost:8766            (pruebas: raíz del repo servida)
    py -3.11 -P -E geolibre_project.py --base https://raw.githubusercontent.com/Kaimind-Technologies/venezuela-datos-abiertos/main
"""

import argparse
import copy
import json
import uuid
from datetime import datetime, timezone
from pathlib import Path

import duckdb

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
TEMPLATE = REPO / "p02-concentracion" / "geolibre" / "plantilla_estado_geolibre.json"
GEO = HERE / "geolibre"
ANIO_0, ANIO_1 = 1994, 2026
COLORES = {0: "#1F2AA5", 1: "#4CAE7E", 2: "#635DC2"}


def year_ms(y: int) -> int:
    return int(datetime(y, 1, 1, tzinfo=timezone.utc).timestamp() * 1000)


def base_project(name: str, view: dict) -> tuple[dict, dict]:
    p = copy.deepcopy(json.loads(TEMPLATE.read_text(encoding="utf-8")))
    p["name"] = name
    p["basemapVisible"] = False
    p["mapView"] = view
    layer_tpl = p["layers"][0]
    p["layers"], p["styles"] = [], {}
    p["preferences"]["map"]["projection"] = "mercator"
    ts = p["plugins"].setdefault("settings", {}).setdefault("maplibre-gl-time-slider", {})
    ts.update({"startDate": f"{ANIO_0}-01-01T00:00:00.000Z", "endDate": f"{ANIO_1}-01-01T00:00:00.000Z",
               "currentDate": f"{ANIO_1}-01-01T00:00:00.000Z", "interval": 1, "granularity": "year",
               "granularities": ["year"], "speed": 400, "loop": False, "autoPlay": False,
               "collapsed": False, "theme": "light"})
    if "maplibre-gl-time-slider" not in p["plugins"]["activePluginIds"]:
        p["plugins"]["activePluginIds"].append("maplibre-gl-time-slider")
    return p, layer_tpl


def add_layer(p: dict, tpl: dict, name: str, url: str, fields: list[str], count: int, style: dict,
              geometry: str, time_bound: bool) -> None:
    layer = copy.deepcopy(tpl)
    layer["id"] = str(uuid.uuid4())
    layer["name"] = name
    layer["sourcePath"] = url
    if isinstance(layer.get("source"), dict):
        layer["source"]["url"] = url
    layer["style"].update(style)
    md = layer["metadata"]
    md["fields"], md["featureCount"], md["geometryType"] = fields, count, geometry
    md.pop("bounds", None)
    if time_bound:
        md["timeBinding"] = {"property": "anio", "valueKind": "year", "min": year_ms(ANIO_0), "max": year_ms(ANIO_1),
                             "granularity": "year", "window": {"unit": "year", "before": 0, "after": 1}, "cumulative": True}
    else:
        md.pop("timeBinding", None)
    p["layers"].append(layer)
    p["styles"][layer["id"]] = layer["style"]


def poligono(fill: str, opacity: float, stroke: str, width: float) -> dict:
    return {"vectorStyleMode": "single", "fillColor": fill, "fillOpacity": opacity, "strokeColor": stroke,
            "strokeWidth": width, "extrusionEnabled": False}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", required=True, help="URL de la raíz del repo (local o raw de GitHub)")
    args = ap.parse_args()
    GEO.mkdir(exist_ok=True)
    con = duckdb.connect()
    cnt = lambda rel, w="": con.execute(f"SELECT count(*) FROM read_parquet('{(REPO / rel).as_posix()}') {w}").fetchone()[0]
    campos = ["asn", "anio", "grupo", "ciudad", "unidad", "visible_hoy"]
    vistas = {
        "p05_video.geolibre.json": {"center": [-66.6, 7.1], "zoom": 5.55, "bearing": 0, "pitch": 0},
        "p05_explorar.geolibre.json": {"center": [-66.3, 7.6], "zoom": 5.6, "bearing": 0, "pitch": 0},
    }
    for fname, view in vistas.items():
        proj, tpl = base_project("Kaimind · ¿Cuántas redes tiene el internet venezolano? (P05)", view)
        add_layer(proj, tpl, "Mar", f"{args.base}/p05-redes/output/mar.parquet", ["nombre"], cnt("p05-redes/output/mar.parquet"),
                  poligono("#D6E2F3", 1, "#D6E2F3", 0), "polygon", False)
        add_layer(proj, tpl, "Países vecinos", f"{args.base}/p05-redes/output/vecinos.parquet", ["pais"],
                  cnt("p05-redes/output/vecinos.parquet"), poligono("#F1F2EE", 1, "#C5CBD6", 1), "polygon", False)
        add_layer(proj, tpl, "Venezuela", f"{args.base}/p03-crecimiento/output/ven_contorno.parquet", ["nombre"],
                  cnt("p03-crecimiento/output/ven_contorno.parquet"), poligono("#FFFFFF", 1, "#1F2AA5", 2.2), "polygon", False)
        add_layer(proj, tpl, "Estados", f"{args.base}/p03-crecimiento/output/ven_estados.parquet", ["nombre"],
                  cnt("p03-crecimiento/output/ven_estados.parquet"), poligono("#000000", 0, "#C9D0E0", 0.8), "polygon", False)
        nombres = {0: "Redes nacidas antes de 2019", 1: "Redes nacidas desde 2019",
                   2: "Nacidas desde 2019, con IPv4 registrado solo en otro país"}
        for g in (0, 1, 2):
            # Una capa por grupo (un solo color cada una): no depende de cómo GeoLibre clasifica categorías
            url = f"{args.base}/p05-redes/output/redes_sedes_g{g}.parquet"     # las escribe 10_capas.py
            add_layer(proj, tpl, nombres[g], url, campos, cnt(f"p05-redes/output/redes_sedes_g{g}.parquet"),
                      {"vectorStyleMode": "single", "fillColor": COLORES[g], "fillOpacity": 0.95,
                       "strokeColor": "#FFFFFF", "strokeWidth": 0.9, "circleRadius": 6,
                       "extrusionEnabled": False}, "point", True)
        (GEO / fname).write_text(json.dumps(proj, ensure_ascii=False, indent=2), encoding="utf-8")
    print("proyectos:", sorted(f.name for f in GEO.glob("*.geolibre.json")))


if __name__ == "__main__":
    main()
