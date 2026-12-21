"""P05 · 06 · IPv6 (Q6)

Métrica (PLAN §3 Q6): % de los ASN de V que originan al menos un prefijo IPv6 visible, con el mismo
umbral k, sobre los pares IPv6 con tabla completa.
- Rejilla de k, bootstrap de los pares IPv6 (B = 2.000), contraste RIS frente a RouteViews.
- Del registro al anuncio: cuántas organizaciones de R tienen un bloque IPv6 asignado por LACNIC y
  cuántas de esas lo anuncian (registro → anuncio).
- Serie anual (15 de junio, rrc00 + route-views2) y comparación con los países de Q2 al corte.

🟡 Solo BGP: anunciar IPv6 no dice cuántos usuarios lo usan. No hay segunda fuente limpia del lado
del usuario (APNIC Labs sin términos publicados; M-Lab ya se trabajó en otro proyecto de Kaimind).

Uso: py -3.11 -P -E p05-redes/06_ipv6.py   (después de 01, 02 analizar y 03 descargar)
"""

import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import visibilidad as vz  # noqa: E402
from comun import (DATA, FECHA_CORTE, PAISES_REGION, RIS, ROUTEVIEWS, SEMILLA, asn_de, carpeta_bgp,  # noqa: E402
                   guardar_json, leer_delegated, log)


def v6_visible(m6: np.ndarray, k, columnas=None) -> np.ndarray:
    """Por origen: ve al menos un prefijo IPv6 suyo una fracción ≥ k de los pares IPv6 con tabla completa."""
    m = m6 if columnas is None else m6[:, columnas]
    if m.shape[1] == 0:
        return np.zeros(m.shape[0], dtype=bool)
    return m.any(1) if k == "1par" else (m.sum(1) / m.shape[1]) >= k


def pct(a, b) -> float | None:
    return round(100 * a / b, 1) if b else None


def main() -> None:
    fichas = {int(k): v for k, v in json.loads((DATA / "registro" / "asn_ve.json").read_text(encoding="utf-8")).items()}
    vis = {int(k): v for k, v in json.loads((DATA / "visibilidad_corte_asn.json").read_text()).items()}
    R = sorted(a for a, f in fichas.items() if f["vigente"])
    V = [a for a in R if vis[a]["visible"]]
    res = {"advertencia": "Solo BGP: anunciar un prefijo IPv6 no dice cuántos usuarios navegan por IPv6.",
           "semaforo": "amarillo (sin segunda fuente del lado del usuario)"}

    # ---------------------------------------------------------------- al corte
    pares, ve, faltan = vz.cargar(RIS + ROUTEVIEWS, FECHA_CORTE)
    res["colectores_faltantes"] = faltan
    rej, n6 = {}, {}
    for th in vz.THETA_GRID:
        ft = vz.tabla_completa(pares, th)
        mats = vz.matrices(ve, ft, V)
        n6[th] = mats[6]["m"].shape[1]
        for k in vz.K_GRID:
            s = int(v6_visible(mats[6]["m"], k).sum())
            rej[f"theta={th}|k={k}"] = {"V_con_ipv6": s, "pct": pct(s, len(V))}
    res["rejilla"] = rej
    zona = [v["pct"] for kk, v in rej.items() if "k=1par" not in kk]
    res["pct_rango_zona"] = [min(zona), max(zona)]

    ft0 = vz.tabla_completa(pares, vz.THETA_PRIMARIO)
    mats0 = vz.matrices(ve, ft0, V)
    m6 = mats0[6]["m"]
    con6 = v6_visible(m6, vz.K_PRIMARIO)
    res["primario"] = {"V": len(V), "V_con_ipv6": int(con6.sum()), "pct": pct(int(con6.sum()), len(V)),
                       "pares_ipv6_tabla_completa": int(m6.shape[1])}
    rng = np.random.default_rng(SEMILLA)
    bs = [100 * v6_visible(m6, vz.K_PRIMARIO, rng.integers(0, m6.shape[1], m6.shape[1])).mean() for _ in range(2000)]
    res["bootstrap_pares"] = {"B": 2000, "ic95_pct": [round(x, 1) for x in vz.ic(np.array(bs))]}

    proy = {}
    for pr in ("RIS", "RouteViews"):
        f = ft0[ft0.colector.map(vz.proyecto_de) == pr]
        s = v6_visible(vz.matrices(ve, f, V)[6]["m"], vz.K_PRIMARIO)
        proy[pr] = {"V_con_ipv6": int(s.sum()), "pct": pct(int(s.sum()), len(V))}
    res["ris_vs_routeviews"] = proy | {"diferencia_puntos": round(abs(proy["RIS"]["pct"] - proy["RouteViews"]["pct"]), 1)}

    # ---------------------------------------------------------------- del registro al anuncio
    filas = leer_delegated(DATA / "registro" / f"delegated-lacnic-extended-{FECHA_CORTE}", tipos=("ipv6",))
    orgs_v6 = {r["opaque_id"] for r in filas if r["cc"] == "VE" and r["status"] in ("allocated", "assigned") and r["opaque_id"]}
    con6_set = {a for a, s in zip(V, con6) if s}
    orgs_R = {fichas[a]["org"] for a in R}
    orgs_R_v6 = orgs_R & orgs_v6
    orgs_anuncian = {fichas[a]["org"] for a in con6_set}
    res["registro_a_anuncio"] = {
        "organizaciones_R": len(orgs_R),
        "con_bloque_ipv6_registrado": len(orgs_R_v6), "pct": pct(len(orgs_R_v6), len(orgs_R)),
        "anuncian_ipv6_visible": len(orgs_anuncian), "pct_de_las_que_tienen_bloque": pct(len(orgs_anuncian & orgs_R_v6), len(orgs_R_v6)),
        "anuncian_sin_bloque_propio_registrado": len(orgs_anuncian - orgs_R_v6),
        "nota": "Una red puede anunciar IPv6 de otra organización o de un bloque registrado fuera de Venezuela."}

    # ---------------------------------------------------------------- serie anual (15-jun)
    from importlib import import_module
    hist = import_module("03_historia")
    fotos = {int(k): v for k, v in json.loads((DATA / "registro" / "fotos_ve.json").read_text()).items()}
    por_anio = {}
    for c, f, h in hist.fotos_historia():  # con reemplazos (Cambios al plan 13)
        por_anio.setdefault(int(f[:4]), []).append((c, f, h))
    serie = {}
    for anio, tareas in sorted(por_anio.items()):
        ps, vs_ = [], []
        for c, f, h in tareas:
            p, v, _ = vz.cargar([c], f, h)
            if len(p):
                ps.append(p)
                vs_.append(v)
        if not ps:
            continue
        p, v = pd.concat(ps), pd.concat(vs_)
        Ra = sorted(fotos[anio])
        ft = vz.tabla_completa(p, vz.THETA_PRIMARIO)
        mats = vz.matrices(v, ft, Ra)
        Va = vz.visibles(mats, vz.K_PRIMARIO)
        n6 = int(mats[6]["m"].shape[1])
        if n6 == 0:                              # p. ej. rrc00 2006 sin IPv6 (Cambios al plan 13): sin dato, no 0%
            serie[anio] = {"V": int(Va.sum()), "V_con_ipv6": None, "pct": None, "pares_ipv6_tabla_completa": 0,
                           "sin_dato_ipv6": True}
            continue
        c6 = v6_visible(mats[6]["m"], vz.K_PRIMARIO) & Va
        serie[anio] = {"V": int(Va.sum()), "V_con_ipv6": int(c6.sum()), "pct": pct(int(c6.sum()), int(Va.sum())),
                       "pares_ipv6_tabla_completa": n6}
    res["serie_anual"] = serie

    # ---------------------------------------------------------------- región (mismo método, al corte)
    res["region"] = region_ipv6()
    guardar_json("p05_ipv6.json", res)
    log(f"Q6: {res['primario']['pct']}% de V con IPv6 · IC {res['bootstrap_pares']['ic95_pct']} · zona {res['pct_rango_zona']}")


def region_ipv6() -> dict:
    import duckdb

    lac = json.loads((DATA / "registro" / "asn_region.json").read_text())
    nro = asn_de(leer_delegated(DATA / "registro" / f"nro-delegated-stats-{FECHA_CORTE}", tipos=("asn",)))
    pais = {a: nro[a]["cc"] for a in lac if a in nro and nro[a]["cc"] in PAISES_REGION}
    con = duckdb.connect()
    pares, reg = [], []
    for c in sorted(RIS + ROUTEVIEWS):
        d = carpeta_bgp(c, FECHA_CORTE)
        if not (d / "ok.json").exists():
            continue
        p = con.execute(f"SELECT * FROM '{(d / 'pares.parquet').as_posix()}'").df()
        r = con.execute(f"SELECT * FROM '{(d / 'region.parquet').as_posix()}'").df()
        p["colector"], r["colector"] = c, c
        pares.append(p)
        reg.append(r)
    con.close()
    pares, reg = pd.concat(pares), pd.concat(reg)
    primero = pares.groupby("peer_ip")["colector"].min()
    pares = pares[pares.colector == pares.peer_ip.map(primero)]
    reg = reg[reg.colector == reg.peer_ip.map(primero)].assign(prefix="x")
    reg["origen"] = reg.origen.astype("int64")
    ft = vz.tabla_completa(pares, vz.THETA_PRIMARIO)
    origenes = sorted(pais)
    mats = vz.matrices(reg, ft, origenes)
    V = vz.visibles(mats, vz.K_PRIMARIO)
    c6 = v6_visible(mats[6]["m"], vz.K_PRIMARIO) & V
    tot, seis = Counter(), Counter()
    for a, v, s in zip(origenes, V, c6):
        tot[pais[a]] += int(v)
        seis[pais[a]] += int(s)
    return {cc: {"V": tot[cc], "V_con_ipv6": seis[cc], "pct": pct(seis[cc], tot[cc])} for cc in sorted(tot)} | {
        "nota": "region.parquet no trae prefijos: no se filtran bogons por prefijo (diferencia mínima frente a VE)."}


if __name__ == "__main__":
    main()
