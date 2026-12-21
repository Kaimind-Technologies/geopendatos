"""P05 · 10 · Capas GeoParquet para GeoLibre (video y exploración).

  output/redes_sedes.parquet   un punto por red registrada con ciudad en el registro, en la ciudad de su
                               sede declarada (lacnic.db), con su año de asignación y su grupo de color
  output/redes_sedes_g{0,1,2}.parquet   lo mismo, separado por grupo de color (una capa por grupo en GeoLibre)
  output/mar.parquet           un rectángulo azul debajo de todo (el "mar" del mapa base claro)
  output/vecinos.parquet       países vecinos (geoBoundaries ADM0: Colombia, Brasil, Guyana, Trinidad y Tobago)

Coordenadas de cada ciudad: GeoNames (CC BY 4.0), lugar poblado (clase P) con el mismo nombre en el mismo
estado, el más poblado si hay varios. Las redes de una misma ciudad se separan en una espiral fija (ángulo
áureo, sin azar) para que se vean una por una: **la posición exacta dentro de la ciudad no significa nada**.

La sede es la ciudad declarada en el registro, no la cobertura de la red. Las redes sin ciudad, o cuya
"ciudad" es el nombre de un estado, no se dibujan (se informan en el log y en output/p05_capas.json).

Uso: py -3.11 -P -E p05-redes/10_capas.py   (después de 09)
"""

import csv
import json
import math
import sys
import unicodedata
from pathlib import Path

import duckdb

sys.path.insert(0, str(Path(__file__).resolve().parent))
from comun import AQUI, DATA, ROOT, guardar_json, log  # noqa: E402

OUT = AQUI / "output"
GEONAMES = DATA / "geonames" / "VE.txt"
ADMIN1 = DATA / "geonames" / "admin1CodesASCII.txt"
VECINOS = ["COL", "BRA", "GUY", "TTO"]
MAR = (-82.0, -9.0, -50.0, 23.0)          # lon_min, lat_min, lon_max, lat_max (cubre toda la vista del video)
PASO_ESPIRAL = 0.038                      # grados; radio = paso × √i
DESDE = 2019
# Nombres de estado distintos en geoBoundaries (P08) y en GeoNames
EQUIVALENCIAS = {"LA GUAIRA": "VARGAS", "DISTRITO CAPITAL": "DISTRITO FEDERAL"}
# Nombres cortos del registro → nombre del lugar en GeoNames (mismo estado; revisados a mano)
ALIAS = {"GUAYANA": "CIUDAD GUAYANA", "OJEDA": "CIUDAD OJEDA", "VILLA DEL ROSARIO": "LA VILLA DEL ROSARIO"}


def norm(s: str | None) -> str:
    if not s:
        return ""
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return " ".join(s.upper().split())


def estados_de_unidad(unidad: str | None) -> set[str]:
    if not unidad:
        return set()
    if unidad == "Distrito Capital + Miranda":
        return {"DISTRITO FEDERAL", "MIRANDA"}
    e = norm(unidad)
    return {EQUIVALENCIAS.get(e, e)}


def lugares() -> dict[str, list[tuple]]:
    """Nombre normalizado → [(estado, población, lat, lon)] de los lugares poblados de GeoNames."""
    adm = {}
    for linea in open(ADMIN1, encoding="utf-8"):
        c = linea.rstrip("\n").split("\t")
        if c[0].startswith("VE."):
            adm[c[0][3:]] = norm(c[2])
    out = {}
    with open(GEONAMES, encoding="utf-8") as f:
        for r in csv.reader(f, delimiter="\t", quoting=csv.QUOTE_NONE):
            if r[6] != "P":
                continue
            item = (adm.get(r[10], ""), int(r[14] or 0), float(r[4]), float(r[5]))
            for n in {norm(r[1]), norm(r[2])}:
                out.setdefault(n, []).append(item)
    return out


def main() -> None:
    fichas = json.loads((OUT / "p05_asn.json").read_text(encoding="utf-8"))["redes"]
    L = lugares()
    puntos, sin_ciudad, sin_lugar = [], [], {}
    por_ciudad = {}
    for r in sorted(fichas, key=lambda r: r["asn"]):
        ciudad, unidad = r["sede"]["ciudad"], r["sede"]["unidad"]
        if not ciudad:
            sin_ciudad.append(r["asn"])
            continue
        clave = ALIAS.get(norm(ciudad), norm(ciudad))
        cands = [x for x in L.get(clave, []) if x[0] in estados_de_unidad(unidad)]
        if not cands:
            sin_lugar.setdefault(ciudad, []).append(r["asn"])
            continue
        _, _, lat, lon = max(cands, key=lambda x: x[1])
        por_ciudad.setdefault((ciudad, lat, lon), []).append(r)
    oro = math.pi * (3 - math.sqrt(5))
    for (ciudad, lat0, lon0), rs in sorted(por_ciudad.items()):
        for i, r in enumerate(sorted(rs, key=lambda r: (r["fecha_asignacion"] or "", r["asn"]))):
            rad, ang = PASO_ESPIRAL * math.sqrt(i), i * oro
            anio = int(r["fecha_asignacion"][:4])
            grupo = 0 if anio < DESDE else (2 if r["ipv4_solo_registrado_fuera_de_ve"] else 1)
            puntos.append({"asn": r["asn"], "anio": anio, "grupo": grupo, "ciudad": ciudad, "unidad": r["sede"]["unidad"],
                           "visible_hoy": r["visible_hoy"], "lat_ciudad": lat0, "lon_ciudad": lon0,
                           "lon": lon0 + rad * math.cos(ang) / math.cos(math.radians(lat0)), "lat": lat0 + rad * math.sin(ang)})

    con = duckdb.connect()
    con.execute("INSTALL spatial; LOAD spatial; SET enable_progress_bar=false;")
    tmp = DATA / "_capas_puntos.json"
    tmp.write_text(json.dumps(puntos), encoding="utf-8")
    con.execute(f"""COPY (SELECT asn, anio, grupo, ciudad, unidad, visible_hoy, lat_ciudad, lon_ciudad,
                         ST_Point(lon, lat) AS geometry
                  FROM read_json_auto('{tmp.as_posix()}') ORDER BY anio, asn)
                  TO '{(OUT / 'redes_sedes.parquet').as_posix()}' (FORMAT PARQUET)""")
    tmp.unlink()
    for g in (0, 1, 2):     # una capa por grupo de color, para GeoLibre (geolibre_project.py)
        con.execute(f"COPY (SELECT * FROM read_parquet('{(OUT / 'redes_sedes.parquet').as_posix()}') WHERE grupo = {g}) "
                    f"TO '{(OUT / f'redes_sedes_g{g}.parquet').as_posix()}' (FORMAT PARQUET)")
    x0, y0, x1, y1 = MAR
    con.execute(f"""COPY (SELECT 'mar' AS nombre, ST_GeomFromText('POLYGON(({x0} {y0}, {x1} {y0}, {x1} {y1}, {x0} {y1}, {x0} {y0}))') AS geometry)
                  TO '{(OUT / 'mar.parquet').as_posix()}' (FORMAT PARQUET)""")
    partes = " UNION ALL ".join(
        f"SELECT '{p}' AS pais, ST_Intersection(ST_SimplifyPreserveTopology(geom, 0.01), "
        f"ST_GeomFromText('POLYGON(({x0} {y0}, {x1} {y0}, {x1} {y1}, {x0} {y1}, {x0} {y0}))')) AS geometry "
        f"FROM ST_Read('{(ROOT / 'data' / 'boundaries' / f'gb-{p}-ADM0.geojson').as_posix()}')" for p in VECINOS)
    con.execute(f"COPY ({partes}) TO '{(OUT / 'vecinos.parquet').as_posix()}' (FORMAT PARQUET)")

    n_grupo = {g: sum(1 for p in puntos if p["grupo"] == g) for g in (0, 1, 2)}
    res = {"redes_registradas": len(fichas), "dibujadas": len(puntos), "sin_ciudad": len(sin_ciudad),
           "ciudad_sin_lugar_en_geonames": {k: len(v) for k, v in sorted(sin_lugar.items())},
           "por_grupo": {"antes_de_2019": n_grupo[0], "desde_2019": n_grupo[1], "desde_2019_ipv4_solo_registrado_fuera": n_grupo[2]},
           "ciudades": len(por_ciudad),
           "nota": "La posición dentro de cada ciudad es una espiral fija para separar los puntos; no significa nada. "
                   "Sede declarada, no cobertura. Coordenadas: GeoNames (CC BY 4.0)."}
    guardar_json("p05_capas.json", res)
    log(f"10: {len(puntos)} de {len(fichas)} redes dibujadas en {len(por_ciudad)} ciudades; sin ciudad {len(sin_ciudad)}; "
        f"sin lugar en GeoNames: {res['ciudad_sin_lugar_en_geonames']}")


if __name__ == "__main__":
    main()
