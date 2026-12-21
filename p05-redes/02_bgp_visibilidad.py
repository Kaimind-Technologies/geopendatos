"""P05 · 02 · Visibilidad en BGP: los niveles V y A del embudo (Q1).

Dos pasos:

    py -3.11 -P -E p05-redes/02_bgp_visibilidad.py descargar --conjunto corte    # 10 colectores, 1-dic-2026
    py -3.11 -P -E p05-redes/02_bgp_visibilidad.py descargar --conjunto ventana  # 4 colectores × 30 días
    py -3.11 -P -E p05-redes/02_bgp_visibilidad.py revisar --conjunto corte      # fotos cortadas (Cambios al plan 14)
    py -3.11 -P -E p05-redes/02_bgp_visibilidad.py revisar --conjunto ventana
    py -3.11 -P -E p05-redes/02_bgp_visibilidad.py analizar                      # → output/p05_visibilidad.json

`descargar` baja cada volcado MRT (con caché y reintentos), lo procesa en flujo (comun.procesar_mrt)
y borra el crudo. Es reanudable: lo ya procesado no se repite. Corre en segundo plano con un log en
data/p05/logs/.
"""

import argparse
import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from comun import FECHA_CORTE, RIS, ROUTEVIEWS, VENTANA, correr, log  # noqa: E402


def tareas(conjunto: str) -> list[tuple[str, str, str]]:
    if conjunto == "corte":
        # primero los chicos, para tener resultados parciales pronto
        orden = ["route-views.peru", "rrc16", "route-views.saopaulo", "route-views.flix", "route-views2",
                 "rrc24", "route-views3", "rrc15", "rrc00", "rrc25"]
        assert sorted(orden) == sorted(RIS + ROUTEVIEWS)
        return [(c, FECHA_CORTE, "0000") for c in orden]
    if conjunto == "ventana":
        fin = dt.date(2026, 12, 1)
        dias = [(fin - dt.timedelta(days=i)).strftime("%Y%m%d") for i in range(30)]
        return [(c, d, "0000") for d in dias for c in VENTANA]
    raise ValueError(conjunto)


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("descargar")
    d.add_argument("--conjunto", choices=["corte", "ventana"], required=True)
    d.add_argument("--workers", type=int, default=2)
    rv = sub.add_parser("revisar")
    rv.add_argument("--conjunto", choices=["corte", "ventana"], required=True)
    sub.add_parser("analizar")
    a = ap.parse_args()
    if a.cmd == "descargar":
        t = tareas(a.conjunto)
        log(f"{len(t)} fotos ({a.conjunto}), {a.workers} procesos")
        res = correr(t, a.workers)
        errores = [r for r in res if "error" in r]
        log(f"terminado: {len(res) - len(errores)} ok, {len(errores)} con error")
        for e in errores:
            log("  ERROR", e)
    elif a.cmd == "revisar":
        revisar(a.conjunto)
    else:
        analizar()


SOLO_IPV4 = {"route-views2"}        # colectores solo IPv4 por diseño


def revisar(conjunto: str) -> None:
    """Fotos incompletas del corte o de la ventana (PLAN, Cambios al plan 14). No mira datos venezolanos.

    Por día: una foto es completa si su par con más prefijos IPv4 tiene ≥ θ (0,90) del máximo de ese día
    entre los colectores, y lo mismo en IPv6 entre los colectores que llevan IPv6. Una foto incompleta se
    vuelve a bajar una vez (por si la descarga se cortó). Si sigue incompleta, viene cortada de origen y
    `visibilidad.cargar` la trata como faltante (en la ventana, el día no cuenta: Cambios al plan 9).
    """
    import json

    import duckdb

    import visibilidad as vz
    from comun import DATA, maximos, rehacer

    theta = vz.THETA_PRIMARIO
    con = duckdb.connect()
    con.execute("SET memory_limit='300MB'; SET threads=1")
    por_dia: dict[str, list] = {}
    for c, f, h in tareas(conjunto):
        por_dia.setdefault(f, []).append((c, f, h))

    def estado(m: dict) -> dict:
        r4 = max((v[0] for v in m.values() if v), default=0)
        r6 = max((v[1] for t, v in m.items() if v and t[0] not in SOLO_IPV4), default=0)
        return {t: (bool(r4 and v[0] >= theta * r4), t[0] in SOLO_IPV4 or bool(r6 and v[1] >= theta * r6), r4, r6)
                for t, v in m.items() if v}

    fotos, redescargas = [], []
    for dia, ts in sorted(por_dia.items()):
        m = {t: maximos(con, *t) for t in ts}
        for t, (ok4, ok6, _, _) in estado(m).items():
            if ok4 and ok6:
                continue
            r = rehacer(*t)
            if r is None:                       # ya se rehízo antes
                continue
            v2 = maximos(con, *t)
            redescargas.append({"colector": t[0], "foto": f"{t[1]}.{t[2]}", "antes": list(m[t]),
                                "despues": list(v2) if v2 else None, "error": r.get("error")})
            log(f"  {t[0]} {t[1]}.{t[2]}: incompleta; se volvió a bajar → máx. por par IPv4/IPv6 {m[t]} → {v2}")
            m[t] = v2
        for t, (ok4, ok6, r4, r6) in estado(m).items():
            v = m[t]
            fotos.append({"colector": t[0], "foto": f"{t[1]}.{t[2]}", "max_v4_par": v[0], "max_v6_par": v[1],
                          "razon_v4": round(v[0] / r4, 3) if r4 else None,
                          "razon_v6": None if t[0] in SOLO_IPV4 else (round(v[1] / r6, 3) if r6 else None),
                          "completa": ok4 and ok6})
        fotos += [{"colector": t[0], "foto": f"{t[1]}.{t[2]}", "estado": "sin descargar"} for t, v in m.items() if not v]
    arch = DATA / "registro" / f"completitud_{conjunto}.json"
    out = {"criterio": f"completa si el par con más prefijos tiene ≥ {theta:.0%} del máximo del día entre los colectores, "
                       "en IPv4 y en IPv6 (salvo los colectores solo IPv4); incompleta → se vuelve a bajar una vez; "
                       "si sigue incompleta, cuenta como faltante. PLAN, Cambios al plan 14.",
           "solo_ipv4": sorted(SOLO_IPV4), "fotos": fotos, "redescargas": redescargas,
           "incompletas": [f"{x['colector']} {x['foto']}" for x in fotos if x.get("completa") is False]}
    arch.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    log(f"revisar {conjunto}: {sum(1 for x in fotos if x.get('completa'))} completas, {len(redescargas)} redescargas, "
        f"incompletas: {out['incompletas']} → {arch.name}")


# ====================================================================== análisis (Q1)
def jaccard(a: set, b: set) -> float:
    return len(a & b) / len(a | b) if a | b else 1.0


def analizar() -> None:
    import json

    import numpy as np

    import visibilidad as vz
    from comun import DATA, api_v0, guardar_json

    fichas = {int(k): v for k, v in json.loads((DATA / "registro" / "asn_ve.json").read_text(encoding="utf-8")).items()}
    R = sorted(a for a, f in fichas.items() if f["vigente"])
    historicos = sorted(a for a, f in fichas.items() if not f["vigente"])
    todos = R + historicos
    pares, ve, faltan = vz.cargar(RIS + ROUTEVIEWS, FECHA_CORTE)
    log(f"corte: {pares['peer_ip'].nunique()} routers, {len(ve)} rutas venezolanas; faltan {faltan}")
    res = {"corte": FECHA_CORTE, "colectores": sorted(set(pares["colector"])), "colectores_faltantes": faltan,
           "routers_corte": int(pares["peer_ip"].nunique())}

    # ---------------------------------------------------------------- pares con tabla completa
    mx_global = pares.groupby("afi")["n"].max()
    res["pares_tabla_completa"] = {}
    for th in vz.THETA_GRID:
        ft = vz.tabla_completa(pares, th)
        res["pares_tabla_completa"][str(th)] = {
            "ipv4": int((ft["afi"] == 4).sum()), "ipv6": int((ft["afi"] == 6).sum()),
            "por_colector": {c: {"ipv4": int(((g["afi"] == 4)).sum()), "ipv6": int((g["afi"] == 6).sum())}
                             for c, g in ft.groupby("colector")}}
    res["colectores_con_maximo_bajo"] = [  # su mejor par tiene < 90% del máximo global: revisar
        c for c, g in pares.groupby("colector") if g[g.afi == 4]["n"].max() < 0.9 * mx_global[4]]

    # ---------------------------------------------------------------- rejilla k × θ, por proyecto
    def V_de(ft, origenes, k, proyecto=None):
        f = ft if proyecto is None else ft[ft["colector"].map(vz.proyecto_de) == proyecto]
        mats = vz.matrices(ve, f, origenes)
        return vz.visibles(mats, k), mats

    rejilla = {}
    conjuntos = {}
    for th in vz.THETA_GRID:
        ft = vz.tabla_completa(pares, th)
        for k in vz.K_GRID:
            for pr in (None, "RIS", "RouteViews"):
                vis, _ = V_de(ft, R, k, pr)
                clave = f"theta={th}|k={k}|{pr or 'ambos'}"
                rejilla[clave] = int(vis.sum())
                conjuntos[clave] = {a for a, s in zip(R, vis) if s}
    res["rejilla_V"] = rejilla
    prim = f"theta={vz.THETA_PRIMARIO}|k={vz.K_PRIMARIO}|"
    V = conjuntos[prim + "ambos"]
    V_ris, V_rv = conjuntos[prim + "RIS"], conjuntos[prim + "RouteViews"]

    # ---------------------------------------------------------------- T-V1: RIS frente a RouteViews
    ft0 = vz.tabla_completa(pares, vz.THETA_PRIMARIO)
    vis0, mats0 = V_de(ft0, R, vz.K_PRIMARIO)
    frac0 = dict(zip(R, vz.fraccion(mats0)))
    _, m_ris = V_de(ft0, R, vz.K_PRIMARIO, "RIS")
    _, m_rv = V_de(ft0, R, vz.K_PRIMARIO, "RouteViews")
    fr_ris, fr_rv = dict(zip(R, vz.fraccion(m_ris))), dict(zip(R, vz.fraccion(m_rv)))
    vistos_ft = ve[ve["peer_ip"].isin(set(ft0["peer_ip"]))]
    pref_por_asn = vistos_ft.groupby("origen")["prefix"].unique().to_dict()
    esp4 = {a: vz.espacio_v4(list(pref_por_asn.get(a, []))) for a in R}
    solo = []
    for a in sorted(V_ris ^ V_rv):
        solo.append({"asn": a, "lo_ve": "RIS" if a in V_ris else "RouteViews", "fraccion_ris": round(float(fr_ris[a]), 3),
                     "fraccion_routeviews": round(float(fr_rv[a]), 3), "espacio_v4_24": esp4[a],
                     "requiere_explicacion": esp4[a] >= 4})
    dif_rel = abs(len(V_ris) - len(V_rv)) / max(len(V_ris), len(V_rv))
    j = jaccard(V_ris, V_rv)
    res["T_V1_ris_vs_routeviews"] = {"V_ris": len(V_ris), "V_routeviews": len(V_rv), "jaccard": round(j, 4),
                                     "diferencia_relativa": round(dif_rel, 4),
                                     "veredicto": "verde" if j >= 0.90 and dif_rel <= 0.05 else
                                     ("amarillo" if j >= 0.80 and dif_rel <= 0.10 else "rojo"),
                                     "solo_en_uno": solo}

    # ---------------------------------------------------------------- T-V2: estabilidad en la rejilla
    zona = [rejilla[f"theta={th}|k={k}|ambos"] for th in vz.THETA_GRID for k in (0.05, 0.10, 0.25, 0.50)]
    vp = len(V)
    res["T_V2_rejilla"] = {"V_primario": vp, "min_zona": min(zona), "max_zona": max(zona),
                           "amplitud_relativa": round((max(zona) - min(zona)) / vp, 4),
                           "veredicto": "verde" if (max(zona) - min(zona)) <= 0.05 * vp else "amarillo",
                           "un_par": rejilla[f"theta={vz.THETA_PRIMARIO}|k=1par|ambos"]}

    # ---------------------------------------------------------------- sensibilidad no pre-registrada: máximo global
    # Un colector con pocas rutas en su mejor par (rrc15 solo tiene IPv4 y su máximo es ~75% del
    # global) admite como "tabla completa" pares con tablas parciales. Contraste: θ sobre el máximo
    # GLOBAL de la familia, no el del colector.
    mx_fam = pares["afi"].map(mx_global)
    ft_g = pares[pares["n"] >= vz.THETA_PRIMARIO * mx_fam][["colector", "peer_ip", "peer_asn", "afi", "n"]]
    vis_g, _ = V_de(ft_g, R, vz.K_PRIMARIO)
    res["sensibilidad_maximo_global"] = {
        "nota": "No pre-registrada; se agrega por colectores_con_maximo_bajo. El primario no cambia.",
        "pares_ipv4": int((ft_g.afi == 4).sum()), "pares_ipv6": int((ft_g.afi == 6).sum()),
        "V": int(vis_g.sum()), "diferencia_con_primario": sorted({a for a, s in zip(R, vis_g) if s} ^ V)}

    # ---------------------------------------------------------------- T-V3: bootstrap
    bp_mat = vz.bootstrap_pares_matriz(mats0, vz.K_PRIMARIO)      # mismas réplicas que bootstrap_pares
    bp = bp_mat.sum(1)
    np.savez_compressed(DATA / "corte_bootstrap_visibles.npz", R=np.array(R), visibles=bp_mat)   # 03: dormidos
    bc = vz.bootstrap_colectores(mats0, vz.K_PRIMARIO)
    ic_p = vz.ic(bp)
    res["T_V3_bootstrap"] = {"B": 2000, "semilla": 2026,
                             "pares": {"ic95": ic_p, "media": float(bp.mean()),
                                       "ancho_relativo": round((ic_p[1] - ic_p[0]) / vp, 4)},
                             "colectores": {"ic95": vz.ic(bc), "media": float(bc.mean())},
                             "veredicto": "verde" if (ic_p[1] - ic_p[0]) <= 0.04 * vp else "amarillo"}

    # ---------------------------------------------------------------- dormidos al corte, organizaciones, históricos
    hist_vis, _ = V_de(ft0, historicos, vz.K_PRIMARIO)
    res["embudo_corte"] = {
        "R": len(R), "V": vp, "V_sobre_R": round(vp / len(R), 4), "no_visibles_al_corte": len(R) - vp,
        "organizaciones_R": len({fichas[a]["org"] for a in R}), "organizaciones_V": len({fichas[a]["org"] for a in V}),
        "asn_ya_no_registrados_pero_visibles": [a for a, s in zip(historicos, hist_vis) if s]}

    # ---------------------------------------------------------------- pruebas de cordura
    top = sorted(R, key=lambda a: -esp4[a])[:10]
    res["cordura"] = {"AS8048_en_R": 8048 in R, "AS8048_visible_ris": 8048 in V_ris, "AS8048_visible_routeviews": 8048 in V_rv,
                      "top10_espacio_visibles_en_ambos": all(a in V_ris and a in V_rv for a in top), "top10_asn": top}

    # ---------------------------------------------------------------- N1 con nuestra API (P01)
    ind, origen_api = api_v0("indicadores.json")
    lista = ind if isinstance(ind, list) else ind.get("indicadores", [])
    construcciones = next(i["valor"] for i in lista if i["id"] == "construcciones_total")
    res["N1_por_100k_construcciones"] = {"construcciones_P01": construcciones, "fuente": origen_api,
                                         "V_por_100k": round(vp / construcciones * 1e5, 2),
                                         "rango_zona": [round(min(zona) / construcciones * 1e5, 2), round(max(zona) / construcciones * 1e5, 2)]}

    # ---------------------------------------------------------------- ventana de 30 días (A)
    res["ventana"] = analizar_ventana(R)

    # ---------------------------------------------------------------- por ASN (insumo de 04-08 y de la API)
    por_asn = {a: {"visible": a in V, "visible_ris": a in V_ris, "visible_routeviews": a in V_rv,
                   "fraccion": round(float(frac0[a]), 3), "espacio_v4_24": esp4[a],
                   "prefijos_v4": int(sum(1 for p in pref_por_asn.get(a, []) if ":" not in p)),
                   "prefijos_v6": int(sum(1 for p in pref_por_asn.get(a, []) if ":" in p))} for a in R}
    (DATA / "visibilidad_corte_asn.json").write_text(json.dumps(por_asn), encoding="utf-8")
    guardar_json("p05_visibilidad.json", res)
    log(f"V={vp} de R={len(R)} · RIS {len(V_ris)} · RV {len(V_rv)} · Jaccard {j:.3f} · IC {ic_p}")


def bootstrap_A(mats_por_dia: dict, n_dias: int, B: int = 2000, d: float = 0.9) -> dict:
    """IC de A (PLAN Q1): se remuestrean con reposición los pares (routers) de la ventana, los mismos en
    todos los días de una réplica, y se recalcula A con k y θ primarios. Un par que un día no tiene tabla
    completa simplemente no vota ese día."""
    import numpy as np

    import visibilidad as vz

    rng = np.random.default_rng(vz.SEMILLA)
    universo = {a: sorted(set().union(*[set(m[a]["peers"]["peer_ip"]) for m in mats_por_dia.values()])) for a in (4, 6)}
    pos = {a: {p: j for j, p in enumerate(universo[a])} for a in (4, 6)}
    pesos = {}
    for a in (4, 6):
        P = len(universo[a])
        w = np.zeros((B, P))
        if P:
            idx = rng.integers(0, P, (B, P))
            np.add.at(w, (np.repeat(np.arange(B), P), idx.ravel()), 1)
        pesos[a] = w
    n_orig = next(iter(mats_por_dia.values()))[4]["m"].shape[0]
    dias_visible = np.zeros((n_orig, B))
    for mats in mats_por_dia.values():
        fmax = np.zeros((n_orig, B))
        for a in (4, 6):
            peers = mats[a]["peers"]["peer_ip"].tolist()
            if not peers:
                continue
            w = pesos[a][:, [pos[a][p] for p in peers]]           # B × pares de ese día
            den = w.sum(1)
            num = mats[a]["m"].astype(float) @ w.T                 # orígenes × B
            fmax = np.maximum(fmax, np.divide(num, den, out=np.zeros_like(num), where=den > 0))
        dias_visible += fmax >= vz.K_PRIMARIO
    A_b = (dias_visible >= d * n_dias - 1e-9).sum(0)
    return {"B": B, "semilla": vz.SEMILLA, "d": d, "ic95": vz.ic(A_b), "media": float(A_b.mean()),
            "pares_universo": {"ipv4": len(universo[4]), "ipv6": len(universo[6])}}


def analizar_ventana(R: list[int]) -> dict:
    """A: visible (k primario, θ primario) en ≥ d% de los días, con los 4 colectores de la ventana."""
    import json

    import numpy as np

    import visibilidad as vz
    from comun import DATA, VENTANA

    dias = [t[1] for t in tareas("ventana") if t[0] == VENTANA[0]]
    por_dia, faltantes, por_proy = {}, {}, {"RIS": {}, "RouteViews": {}}
    # Rejilla de A (PLAN §2: k × d × θ; Q1: RIS frente a RouteViews dentro de la ventana). Agregado el 8-dic,
    # antes del CHECKPOINT 2: estaba pre-registrado y faltaba en el código. El primario no cambia.
    sets = {}                       # (θ, k, proyecto) -> {día: set de ASN visibles}
    mats_prim = {}                  # día -> matrices con θ primario y los 4 colectores (bootstrap de A)
    for d in sorted(dias):
        pares, ve, faltan = vz.cargar(VENTANA, d)
        if faltan:                  # un día incompleto bajaría A: solo cuentan los días con los 4 colectores
            faltantes[d] = faltan
            continue
        for th in vz.THETA_GRID:
            ft_th = vz.tabla_completa(pares, th)
            for pr in ("ambos", "RIS", "RouteViews"):
                f = ft_th if pr == "ambos" else ft_th[ft_th["colector"].map(vz.proyecto_de) == pr]
                mats = vz.matrices(ve, f, R)
                if th == vz.THETA_PRIMARIO and pr == "ambos":
                    mats_prim[d] = mats
                for k in vz.K_GRID:
                    sets.setdefault((th, k, pr), {})[d] = {a for a, s in zip(R, vz.visibles(mats, k)) if s}
        por_dia[d] = sets[(vz.THETA_PRIMARIO, vz.K_PRIMARIO, "ambos")][d]
        for pr in por_proy:
            por_proy[pr][d] = len(sets[(vz.THETA_PRIMARIO, vz.K_PRIMARIO, pr)][d])
    if not por_dia:
        return {"estado": "sin datos de la ventana todavía"}
    n = len(por_dia)

    def activos(dia_sets: dict, d: float) -> set:
        c = {a: sum(a in s for s in dia_sets.values()) for a in R}
        return {a for a in R if c[a] >= d * n - 1e-9}

    rejilla_A = {f"theta={th}|k={'1par' if k == '1par' else k}|{pr}|d={d}": len(activos(s, d))
                 for (th, k, pr), s in sets.items() for d in (0.5, 0.9, 1.0)}
    zona = [v for key, v in rejilla_A.items() if "|ambos|" in key and "k=1par" not in key]
    a_ris = activos(sets[(vz.THETA_PRIMARIO, vz.K_PRIMARIO, "RIS")], 0.9)
    a_rv = activos(sets[(vz.THETA_PRIMARIO, vz.K_PRIMARIO, "RouteViews")], 0.9)
    conteo = {a: sum(a in s for s in por_dia.values()) for a in R}
    A = {str(d): sum(1 for a in R if conteo[a] >= d * n - 1e-9) for d in (0.5, 0.9, 1.0)}
    serie = [len(s) for _, s in sorted(por_dia.items())]
    vistos = {str(k): sorted(set().union(*sets[(vz.THETA_PRIMARIO, k, "ambos")].values())) for k in vz.K_GRID}
    (DATA / "ventana_vistos_asn.json").write_text(json.dumps(vistos))   # 03 lo usa para los dormidos (PLAN Q3)
    (DATA / "ventana_dias_asn.json").write_text(json.dumps({str(a): conteo[a] for a in R if conteo[a]}))  # fichas (09)
    boot = bootstrap_A(mats_prim, n)
    return {"rejilla_A": rejilla_A,
            "T_A_bootstrap_pares": boot,
            "A_rango_zona_k_theta_d": [min(zona), max(zona)],
            "T_A_ris_vs_routeviews": {"A_ris": len(a_ris), "A_routeviews": len(a_rv),
                                      "jaccard": round(jaccard(a_ris, a_rv), 4),
                                      "solo_ris": sorted(a_ris - a_rv), "solo_routeviews": sorted(a_rv - a_ris)},
            "dias_con_datos": n, "dias_esperados": len(dias), "faltantes": faltantes,
            "A_por_d": A, "A_primario_d90": A["0.9"],
            "V_diaria": {d: len(s) for d, s in sorted(por_dia.items())},
            "V_diaria_por_proyecto": por_proy,
            "ruido": {"media": float(np.mean(serie)), "desv": float(np.std(serie, ddof=1)) if n > 1 else 0.0,
                      "min": min(serie), "max": max(serie)},
            "T_A_amplitud_relativa": round((max(A.values()) - min(A.values())) / A["0.9"], 4) if A["0.9"] else None,
            "visibles_alguna_vez_en_ventana": sum(1 for a in R if conteo[a] > 0)}


if __name__ == "__main__":
    main()
