"""P05 · 05 · ¿Cómo se conecta Venezuela con el mundo? (Q5)

Definiciones (PLAN §3 Q5):
- Vecino aguas arriba observado de un ASN venezolano: el AS inmediatamente a la izquierda del origen
  en el camino (hacia el colector), sin prepending ni ASN de uso especial. Una adyacencia cuenta si
  la ven ≥ 2 pares con tabla completa (sensibilidad: 1 par, 5% y 10% de los pares).
- Primer AS extranjero: recorriendo el camino desde el origen hacia el colector, el primer AS cuyo
  país (archivo combinado de la NRO al corte) no es VE.
- "Un solo vecino aguas arriba": cota SUPERIOR de "un solo proveedor" (los colectores no ven bien
  los enlaces de respaldo ni muchos acuerdos entre pares).
- Dependencia: fracción del espacio IPv4 venezolano anunciado (/24 propios, regla del más específico)
  cuyos caminos pasan por cada AS extranjero, repartida en proporción a los pares.
- Contraste RIS frente a RouteViews (kappa de Cohen por ASN) y bootstrap de pares (B = 2.000).

Sin nombres de organizaciones: los AS se identifican por número y país.

Uso: py -3.11 -P -E p05-redes/05_transito.py   (después de 02 analizar y 04)
"""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import visibilidad as vz  # noqa: E402
from comun import DATA, FECHA_CORTE, RIS, ROUTEVIEWS, SEMILLA, asn_de, guardar_json, leer_delegated, log  # noqa: E402

UMBRALES = {"1par": 1, "2pares": 2, "5pct": 0.05, "10pct": 0.10}
PRIMARIO = "2pares"


def kappa(a: list[bool], b: list[bool]) -> float | None:
    a, b = np.asarray(a), np.asarray(b)
    if len(a) == 0:
        return None
    po = (a == b).mean()
    pe = a.mean() * b.mean() + (1 - a.mean()) * (1 - b.mean())
    return None if pe == 1 else float((po - pe) / (1 - pe))


def main() -> None:
    import importlib
    conc = importlib.import_module("04_concentracion")
    fichas = {int(k): v for k, v in json.loads((DATA / "registro" / "asn_ve.json").read_text(encoding="utf-8")).items()}
    vis = {int(k): v for k, v in json.loads((DATA / "visibilidad_corte_asn.json").read_text()).items()}
    R = sorted(a for a, f in fichas.items() if f["vigente"])
    V = sorted(a for a in R if vis[a]["visible"])
    nro = asn_de(leer_delegated(DATA / "registro" / f"nro-delegated-stats-{FECHA_CORTE}", tipos=("asn",)))
    pais = lambda a: nro[a]["cc"] if a in nro else "desconocido"

    pares, ve, faltan = vz.cargar(RIS + ROUTEVIEWS, FECHA_CORTE)
    ft = vz.tabla_completa(pares, vz.THETA_PRIMARIO)
    peers_ft = sorted(set(ft.peer_ip))
    ve = ve[ve.origen.isin(V) & ve.peer_ip.isin(peers_ft)].copy()
    caminos = {p: vz.limpiar_camino(p) for p in ve.as_path.unique()}
    ve["camino"] = ve.as_path.map(caminos)
    ve = ve[ve.camino.notna()]
    ve["arriba"] = ve.camino.map(lambda c: c[-2] if len(c) >= 2 else None)

    def primer_extranjero(c):
        for a in reversed(c[:-1]):
            if pais(a) != "VE":
                return a
        return None

    ve["extranjero"] = ve.camino.map(primer_extranjero)
    ve["proyecto"] = ve.colector.map(vz.proyecto_de)
    proyecto_peer = dict(zip(ft.peer_ip, ft.colector.map(vz.proyecto_de)))

    # ---------------------------------------------------------------- adyacencias origen-vecino
    ady = ve.dropna(subset=["arriba"])[["origen", "arriba", "peer_ip"]].drop_duplicates()
    ady["arriba"] = ady.arriba.astype("int64")
    cnt = ady.groupby(["origen", "arriba"]).peer_ip.nunique()
    n_peers = len(peers_ft)

    def vecinos(umbral, sub_cnt=None, n=None) -> dict[int, set]:
        c = cnt if sub_cnt is None else sub_cnt
        n = n_peers if n is None else n
        lim = umbral if isinstance(umbral, int) else umbral * n
        ok = c[c >= lim]
        out = defaultdict(set)
        for (o, u), _ in ok.items():
            out[o].add(u)
        return out

    def resumen(vec: dict[int, set]) -> dict:
        con = [a for a in V if vec.get(a)]
        uno = [a for a in con if len(vec[a]) == 1]
        solo_ve = [a for a in con if all(pais(u) == "VE" for u in vec[a])]
        return {"con_vecino_observado": len(con), "sin_vecino_observado": len(V) - len(con),
                "un_solo_vecino": len(uno), "pct_un_solo_vecino": round(100 * len(uno) / len(con), 1) if con else None,
                "solo_vecinos_venezolanos": len(solo_ve), "pct_solo_vecinos_venezolanos": round(100 * len(solo_ve) / len(con), 1) if con else None}

    res = {"advertencia": "'Un solo vecino aguas arriba observado' es una cota superior de 'un solo proveedor': "
                          "los colectores no ven bien los enlaces de respaldo.",
           "pares_tabla_completa": n_peers, "colectores_faltantes": faltan}
    res["por_umbral"] = {k: resumen(vecinos(u)) for k, u in UMBRALES.items()}
    vec0 = vecinos(UMBRALES[PRIMARIO])
    res["primario"] = res["por_umbral"][PRIMARIO]

    # ---------------------------------------------------------------- bootstrap de pares (% un solo vecino)
    A = ady.assign(j=ady.peer_ip.map({p: i for i, p in enumerate(peers_ft)}))
    pares_ady = A[["origen", "arriba"]].drop_duplicates().sort_values(["origen", "arriba"]).reset_index(drop=True)
    idx = {(o, u): i for i, (o, u) in enumerate(zip(pares_ady.origen, pares_ady.arriba))}
    M = np.zeros((len(pares_ady), n_peers), dtype=bool)
    M[[idx[(o, u)] for o, u in zip(A.origen, A.arriba)], A.j.to_numpy()] = True
    orig_idx = {o: i for i, o in enumerate(V)}
    oi = pares_ady.origen.map(orig_idx).to_numpy()
    rng = np.random.default_rng(SEMILLA)
    pcts = []
    for _ in range(2000):
        cols = rng.integers(0, n_peers, n_peers)
        ok = M[:, cols].sum(1) >= UMBRALES[PRIMARIO]
        nv = np.bincount(oi[ok], minlength=len(V))
        con = (nv > 0).sum()
        pcts.append(100 * (nv == 1).sum() / con if con else np.nan)
    res["bootstrap_pct_un_solo_vecino"] = {"B": 2000, "ic95": [round(x, 1) for x in vz.ic(np.array(pcts))]}

    # ---------------------------------------------------------------- RIS frente a RouteViews
    clas = {}
    for pr in ("RIS", "RouteViews"):
        peers_pr = [p for p in peers_ft if proyecto_peer[p] == pr]
        c_pr = ady[ady.peer_ip.isin(peers_pr)].groupby(["origen", "arriba"]).peer_ip.nunique()
        clas[pr] = vecinos(UMBRALES[PRIMARIO], c_pr, len(peers_pr))
    ambos = [a for a in V if clas["RIS"].get(a) and clas["RouteViews"].get(a)]
    k = kappa([len(clas["RIS"][a]) == 1 for a in ambos], [len(clas["RouteViews"][a]) == 1 for a in ambos])
    p_ris = resumen(clas["RIS"])["pct_un_solo_vecino"]
    p_rv = resumen(clas["RouteViews"])["pct_un_solo_vecino"]
    res["T_Q5_ris_vs_routeviews"] = {"asn_con_vecino_en_ambos": len(ambos), "kappa": None if k is None else round(k, 3),
                                     "pct_un_solo_vecino_ris": p_ris, "pct_un_solo_vecino_routeviews": p_rv,
                                     "diferencia_puntos": round(abs(p_ris - p_rv), 1),
                                     "veredicto": "verde" if k is not None and k >= 0.6 and abs(p_ris - p_rv) <= 5 else
                                     ("amarillo" if k is not None and k >= 0.4 and abs(p_ris - p_rv) <= 10 else "rojo")}

    # ---------------------------------------------------------------- salidas al exterior y dependencia
    p4, _ = conc.prefijos_visibles(ve, ft, vz.K_PRIMARIO)
    propio = {p: m for p, m in vz.propio(p4, 4).items() if m > 0}   # /24 propios (regla del más específico)
    v4 = ve[(ve.afi == 4) & ve.prefix.isin(propio)]
    dep = defaultdict(float)
    sin_ext = 0.0
    total = sum(propio.values())
    for pfx, g in v4.groupby("prefix"):
        n = g.peer_ip.nunique()
        ff = g.drop_duplicates("peer_ip").extranjero.value_counts(dropna=False)
        for x, c in ff.items():
            if pd.isna(x):
                sin_ext += propio[pfx] * c / n
            else:
                dep[int(x)] += propio[pfx] * c / n
    tot_ext = sum(dep.values())
    por_pais = defaultdict(float)
    for a, v in dep.items():
        por_pais[pais(a)] += v
    cuotas = sorted(((a, v / total) for a, v in dep.items()), key=lambda x: -x[1])
    res["salidas_al_exterior"] = {
        "espacio_v4_24_total": total,
        "as_extranjeros_distintos_como_primera_salida": len(dep),
        "con_al_menos_1pct": sum(1 for _, s in cuotas if s >= 0.01),
        "hhi_dependencia": round(10000 * sum((v / tot_ext) ** 2 for v in dep.values()), 1) if tot_ext else None,
        "top10": [{"asn": a, "pais": pais(a), "pct_espacio_ve": round(100 * s, 2)} for a, s in cuotas[:10]],
        "pct_sin_as_extranjero_en_el_camino": round(100 * sin_ext / total, 2),
        "paises_de_primera_salida": {k: round(100 * v / total, 2) for k, v in sorted(por_pais.items(), key=lambda x: -x[1])},
    }
    # vecinos extranjeros directos (adyacencia VE → extranjero) y tránsito doméstico
    dom = Counter(pais(u) == "VE" for a in V for u in vec0.get(a, ()))
    res["vecinos_directos"] = {"adyacencias_con_extranjeros": dom[False], "adyacencias_con_venezolanos": dom[True],
                               "as_extranjeros_vecinos_directos": len({u for a in V for u in vec0.get(a, ()) if pais(u) != "VE"})}

    por_asn = {a: {"vecinos_arriba": sorted(vec0.get(a, [])), "vecinos_arriba_pais": [pais(u) for u in sorted(vec0.get(a, []))]} for a in V}
    tiene_clientes = Counter(u for a in V for u in vec0.get(a, ()) if pais(u) == "VE")
    for a in R:
        por_asn.setdefault(a, {"vecinos_arriba": [], "vecinos_arriba_pais": []})["clientes_ve_observados"] = tiene_clientes.get(a, 0)
    (DATA / "transito_asn.json").write_text(json.dumps(por_asn), encoding="utf-8")
    guardar_json("p05_transito.json", res)
    log(f"Q5: {res['primario']} · IC {res['bootstrap_pct_un_solo_vecino']['ic95']} · kappa {k}")


if __name__ == "__main__":
    main()
