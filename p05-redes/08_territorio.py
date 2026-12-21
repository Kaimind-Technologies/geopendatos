"""P05 · 08 · ¿Dónde nacen las redes? (Q8 y N2)

- Ciudad de cada ASN: lacnic.db (política LAC-2018-3), no el RDAP.
- Ciudad → estado: tabla escrita a mano en datos/ciudades_estados.csv, con "ambiguo" para los nombres
  que existen en más de un estado. "Caracas" puede ser el Distrito Capital o Miranda: las dos
  entidades se unen en una sola unidad (24 unidades).
- Regla de descarte (pre-registrada): si la ciudad está vacía o es ambigua en más del 20% de R, Q8 se
  descarta.
- Cruce con NUESTRA API v0 (estados.json, P01 y P03): ASN por cada 100 mil construcciones y
  Spearman con construcciones y población, con IC por bootstrap sobre las unidades (B = 2.000).
- N2: redes con sede registrada en las 11 ciudades de P03 (ciudades.json), según los municipios de
  cada ciudad. Solo descriptivo.

ADVERTENCIA: la ciudad del registro es la sede declarada, no la cobertura.
Licencia de la salida: ODbL (deriva de las construcciones de P01).

Uso: py -3.11 -P -E p05-redes/08_territorio.py   (después de 01 y 02 analizar)
"""

import csv
import json
import sys
import unicodedata
from collections import Counter
from pathlib import Path

import numpy as np
from scipy.stats import spearmanr

sys.path.insert(0, str(Path(__file__).resolve().parent))
from comun import AQUI, DATA, SEMILLA, api_v0, guardar_json, log  # noqa: E402

UNIDAD_CARACAS = "Distrito Capital + Miranda"

# N2: localidades de lacnic.db dentro de los municipios de cada ciudad de P03 (ciudades.json).
# "Caracas" cae en las dos versiones de Caracas de P03 (valle y metropolitana).
N2 = {
    "maracaibo": ["MARACAIBO"],
    "valencia": ["VALENCIA", "TOCUYITO", "GUACARA"],
    "caracas-valle": ["CARACAS", "CARAAS", "CARACAR", "CARACSAS", "EL HATILLO"],
    "caracas-metropolitana": ["CARACAS", "CARAAS", "CARACAR", "CARACSAS", "EL HATILLO", "GUARENAS", "GUATIRE",
                              "SAN ANTONIO DE LOS ALTOS", "SAN ANTONIO DE LOS ATOS", "MAIQUETIA"],
    "maracay-turmero": ["MARACAY", "TURMERO", "PALO NEGRO", "CAGUA"],
    "barquisimeto": ["BARQUISIMETO", "CABUDARE"],
    "ciudad-guayana": ["PUERTO ORDAZ", "GUAYANA"],
    "costa-oriental-del-lago": ["CABIMAS", "OJEDA"],
    "barcelona-puerto-la-cruz": ["BARCELONA", "PUERTO LA CRUZ"],
    "maturin": ["MATURIN"],
    "margarita": ["PORLAMAR", "LA ASUNCION"],
}


def normalizar(c: str | None) -> str:
    if not c:
        return ""
    c = unicodedata.normalize("NFKD", c).encode("ascii", "ignore").decode()
    return " ".join(c.upper().split())


def unidad(estado: str) -> str:
    return UNIDAD_CARACAS if estado in ("Distrito Capital", "Miranda", "Distrito Capital|Miranda") else estado


def main() -> None:
    fichas = {int(k): v for k, v in json.loads((DATA / "registro" / "asn_ve.json").read_text(encoding="utf-8")).items()}
    vis = {int(k): v for k, v in json.loads((DATA / "visibilidad_corte_asn.json").read_text()).items()}
    tabla = {r["ciudad_normalizada"]: r["estado"] for r in csv.DictReader(open(AQUI / "datos" / "ciudades_estados.csv", encoding="utf-8"))}
    R = sorted(a for a, f in fichas.items() if f["vigente"])
    V = [a for a in R if vis.get(a, {}).get("visible")]

    asignado, motivo = {}, Counter()
    sin_mapear = set()
    for a in R:
        c = normalizar(fichas[a]["ciudad"])
        if not c:
            motivo["vacia"] += 1
            continue
        e = tabla.get(c)
        if e is None:
            sin_mapear.add(c)
            motivo["sin_mapear"] += 1
        elif e == "ambiguo":
            motivo["ambigua"] += 1
        else:
            asignado[a] = unidad(e)
    if sin_mapear:
        raise SystemExit(f"ciudades sin fila en datos/ciudades_estados.csv: {sorted(sin_mapear)}")
    dudosos_R = (len(R) - len(asignado)) / len(R)
    dudosos_V = sum(1 for a in V if a not in asignado) / len(V)
    res = {"cobertura": {"R": len(R), "asignados": len(asignado), "vacias": motivo["vacia"], "ambiguas": motivo["ambigua"],
                         "pct_dudoso_R": round(100 * dudosos_R, 1), "pct_dudoso_V": round(100 * dudosos_V, 1),
                         "umbral_pct": 20, "se_descarta": dudosos_R > 0.20},
           "advertencia": "La ciudad del registro es la sede declarada de la organización, no la cobertura de la red."}
    if dudosos_R > 0.20:
        guardar_json("p05_territorio.json", res)
        log("Q8 descartada por cobertura")
        return

    # ---------------------------------------------------------------- cruce con nuestra API (P01/P03)
    estados, origen = api_v0("estados.json")
    unidades = {}
    for e in estados:
        u = unidad(e["nombre"])
        d = unidades.setdefault(u, {"construcciones": 0, "censo_2011": 0, "ghs_pop_2010": 0, "estados": []})
        d["construcciones"] += e["construcciones"]["valor"]
        d["censo_2011"] += e["poblacion"]["censo_2011"]
        d["ghs_pop_2010"] += e["poblacion"]["ghs_pop_2010"]
        d["estados"].append(e["nombre"])
    cR, cV = Counter(asignado[a] for a in R if a in asignado), Counter(asignado[a] for a in V if a in asignado)
    filas = []
    for u, d in sorted(unidades.items()):
        filas.append({"unidad": u, "estados": d["estados"], "asn_R": cR.get(u, 0), "asn_V": cV.get(u, 0),
                      "construcciones_P01": d["construcciones"], "poblacion_censo_2011": d["censo_2011"],
                      "poblacion_ghs_pop_2010": d["ghs_pop_2010"],
                      "asn_V_por_100k_construcciones": round(cV.get(u, 0) / d["construcciones"] * 1e5, 2)})
    faltan = set(cR) - set(unidades)
    assert not faltan, f"unidades sin estado en la API: {faltan}"

    rng = np.random.default_rng(SEMILLA)
    def spear(x, y):
        x, y = np.asarray(x, float), np.asarray(y, float)
        rho = spearmanr(x, y).statistic
        bs = []
        for _ in range(2000):
            i = rng.integers(0, len(x), len(x))
            if len(set(x[i])) > 1 and len(set(y[i])) > 1:
                bs.append(spearmanr(x[i], y[i]).statistic)
        return {"rho": round(float(rho), 3), "ic95": [round(float(np.quantile(bs, q)), 3) for q in (0.025, 0.975)], "n": len(x)}

    x = [f["asn_V"] for f in filas]
    res["unidades"] = filas
    res["spearman"] = {"V_vs_construcciones": spear(x, [f["construcciones_P01"] for f in filas]),
                       "V_vs_poblacion_censo_2011": spear(x, [f["poblacion_censo_2011"] for f in filas]),
                       "V_vs_poblacion_ghs_pop_2010": spear(x, [f["poblacion_ghs_pop_2010"] for f in filas]),
                       "R_vs_construcciones": spear([f["asn_R"] for f in filas], [f["construcciones_P01"] for f in filas])}
    top = sorted(filas, key=lambda f: -f["asn_V"])
    res["concentracion_sede"] = {"unidad_con_mas_V": top[0]["unidad"], "pct_V_en_esa_unidad": round(100 * top[0]["asn_V"] / len(V), 1),
                                 "pct_V_en_top3": round(100 * sum(f["asn_V"] for f in top[:3]) / len(V), 1),
                                 "unidades_sin_ninguna_red_visible": [f["unidad"] for f in filas if f["asn_V"] == 0]}
    res["fuente_api"] = origen

    # ---------------------------------------------------------------- N2: ciudades de P03
    ciudades, origen_c = api_v0("ciudades.json")
    ciudades = ciudades if isinstance(ciudades, list) else ciudades.get("ciudades", [])
    claves = {a: normalizar(fichas[a]["ciudad"]) for a in R}
    res["N2_ciudades_p03"] = {"fuente_api": origen_c, "estado": "amarillo: solo descriptivo; sede, no cobertura",
                              "ciudades": {c["codigo"]: {"nombre": c["nombre"],
                                                         "asn_R": sum(1 for a in R if claves[a] in N2[c["codigo"]]),
                                                         "asn_V": sum(1 for a in V if claves[a] in N2[c["codigo"]]),
                                                         "localidades": N2[c["codigo"]]} for c in ciudades}}
    (DATA / "territorio_asn.json").write_text(json.dumps({a: asignado.get(a) for a in R}, ensure_ascii=False), encoding="utf-8")
    guardar_json("p05_territorio.json", res)
    log(f"Q8: {len(asignado)}/{len(R)} asignados; dudosos {100 * dudosos_R:.1f}%")


if __name__ == "__main__":
    main()
