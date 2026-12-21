"""P05 · 04 · ¿Qué tan concentrado está el espacio de direcciones anunciado? (Q4)

- Métrica: espacio IPv4 ANUNCIADO por cada ASN venezolano visible, en equivalentes /24, sin doble
  conteo: cada /24 se atribuye al origen del prefijo más específico que lo cubre (como el ruteo).
  Un prefijo cuenta si lo ve ≥ k de los pares con tabla completa (k primario = 10%). Si el mismo
  prefijo tiene dos orígenes (MOAS), se queda con el que más pares ven (empate: el ASN menor).
  IPv6 aparte, en /48.
- Indicadores: HHI (0-10.000), Gini, CR1, CR4, curva de Lorenz. Sin etiquetas antimonopolio.
- Incertidumbre: rejilla k × θ y bootstrap de pares (B = 2.000).
- Sensibilidad: solo los /24 dentro de bloques registrados en Venezuela (LACNIC).
- Tendencia: fotos anuales del 15 de junio (rrc00 + route-views2).

**Direcciones IP ≠ clientes** (CGNAT): esto es espacio de direcciones anunciado, no participación.

Uso: py -3.11 -P -E p05-redes/04_concentracion.py   (después de 01, 02 y 03 descargar)
"""

import ipaddress
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import visibilidad as vz  # noqa: E402
from comun import DATA, FECHA_CORTE, RIS, ROUTEVIEWS, SEMILLA, guardar_json, leer_delegated, log  # noqa: E402


def indicadores(espacio: dict[int, int]) -> dict:
    v = np.array(sorted([x for x in espacio.values() if x > 0]), dtype=float)
    if v.size == 0:
        return {}
    s = v / v.sum()
    n = v.size
    gini = float((2 * np.arange(1, n + 1) - n - 1).dot(v) / (n * v.sum()))
    desc = np.sort(s)[::-1]
    return {"redes": int(n), "total": int(v.sum()), "hhi": round(float(10000 * (s ** 2).sum()), 1), "gini": round(gini, 4),
            "cr1_pct": round(100 * float(desc[:1].sum()), 2), "cr4_pct": round(100 * float(desc[:4].sum()), 2)}


def lorenz(espacio: dict[int, int], puntos: int = 50) -> list[list[float]]:
    v = np.sort(np.array([x for x in espacio.values() if x > 0], dtype=float))
    c = np.concatenate([[0], np.cumsum(v) / v.sum()])
    x = np.linspace(0, 1, len(c))
    xs = np.linspace(0, 1, puntos + 1)
    return [[round(float(a), 4), round(float(b), 4)] for a, b in zip(xs, np.interp(xs, x, c))]


def atribuir(pref_origen: dict[str, int], familia: int, dentro: list[tuple[int, int]] | None = None) -> dict[int, int]:
    """Espacio por origen con la regla del prefijo más específico. IPv4 en /24, IPv6 en /48.
    `dentro`: intervalos [ini, fin) en /24 (sensibilidad: solo espacio registrado en VE)."""
    out = defaultdict(int)
    for p, m in vz.propio(pref_origen, familia, dentro).items():
        if m > 0:
            out[pref_origen[p]] += m
    return dict(out)


def prefijos_visibles(ve, ft, k) -> tuple[dict, dict]:
    """Prefijos (por familia) vistos por ≥ k de los pares con tabla completa, con su origen."""
    out = {4: {}, 6: {}}
    for afi in (4, 6):
        peers = set(ft[ft.afi == afi].peer_ip)
        if not peers:
            continue
        sub = ve[(ve.afi == afi) & ve.peer_ip.isin(peers)]
        cnt = sub.groupby(["prefix", "origen"]).peer_ip.nunique().reset_index()
        cnt = cnt[cnt.peer_ip >= (1 if k == "1par" else k * len(peers))]
        cnt = cnt.sort_values(["prefix", "peer_ip", "origen"], ascending=[True, False, True]).drop_duplicates("prefix")
        out[afi] = dict(zip(cnt.prefix, cnt.origen))
    return out[4], out[6]


def bloques_ve_v4() -> list[tuple[int, int]]:
    filas = leer_delegated(DATA / "registro" / f"delegated-lacnic-extended-{FECHA_CORTE}", tipos=("ipv4",))
    out = []
    for r in filas:
        if r["cc"] == "VE" and r["status"] in ("allocated", "assigned"):
            a = int(ipaddress.IPv4Address(r["start"])) >> 8
            out.append((a, a + max(1, r["value"] // 256)))
    return sorted(out)


def bloques_por_pais_v4() -> dict[str, list[tuple[int, int]]]:
    """Bloques IPv4 asignados o delegados por país, del archivo combinado de la NRO (5 registros), en /24."""
    out = defaultdict(list)
    for r in leer_delegated(DATA / "registro" / f"nro-delegated-stats-{FECHA_CORTE}", tipos=("ipv4",)):
        if r["status"] in ("allocated", "assigned") and r["cc"]:
            a = int(ipaddress.IPv4Address(r["start"])) >> 8
            out[r["cc"]].append((a, a + max(1, -(-r["value"] // 256))))
    return dict(out)


def cohorte(fecha: str | None) -> str:
    if not fecha or not fecha[:4].isdigit():
        return "sin_fecha"
    y = int(fecha[:4])
    return "hasta_2015" if y <= 2015 else ("2016_2020" if y <= 2020 else "2021_2026")


def registro_del_espacio(p4: dict[str, int], ve_nro, ve_lacnic, paises=None, fichas=None) -> dict:
    """Q4-bis (PLAN, cambio 12): país de registro del espacio IPv4 propio que anuncia cada red."""
    tot = atribuir(p4, 4)
    en_ve = atribuir(p4, 4, dentro=ve_nro)
    solo_fuera = sorted(o for o in tot if tot[o] > 0 and en_ve.get(o, 0) == 0)
    T = sum(tot.values())
    out = {"redes_con_espacio_v4": sum(1 for v in tot.values() if v > 0), "espacio_total_24": T,
           "pct_espacio_registrado_VE_nro": round(100 * sum(en_ve.values()) / T, 2),
           "pct_espacio_registrado_VE_lacnic": round(100 * sum(atribuir(p4, 4, dentro=ve_lacnic).values()) / T, 2),
           "redes_solo_espacio_fuera_de_VE": len(solo_fuera),
           "pct_redes_solo_fuera": round(100 * len(solo_fuera) / max(1, sum(1 for v in tot.values() if v > 0)), 1)}
    if fichas is not None:
        coh = defaultdict(lambda: [0, 0])
        for o, v in tot.items():
            if v > 0:
                c = cohorte(fichas.get(o, {}).get("fecha_asignacion"))
                coh[c][0] += 1
                coh[c][1] += o in solo_fuera
        out["por_cohorte_de_asignacion"] = {c: {"redes": n, "solo_fuera": f, "pct": round(100 * f / n, 1)}
                                            for c, (n, f) in sorted(coh.items())}
    if paises is None:
        return out
    por_pais = defaultdict(int)
    for cc, ivs in paises.items():
        for o, m in atribuir(p4, 4, dentro=ivs).items():
            por_pais[cc] += m
    out["pct_espacio_por_pais_de_registro"] = {cc: round(100 * m / T, 2) for cc, m in
                                               sorted(por_pais.items(), key=lambda x: -x[1]) if m > 0}
    out["pct_espacio_sin_registro"] = round(100 * (T - sum(por_pais.values())) / T, 2)
    out["solo_fuera_asn"] = solo_fuera
    return out


def main() -> None:
    fichas = {int(k): v for k, v in json.loads((DATA / "registro" / "asn_ve.json").read_text(encoding="utf-8")).items()}
    R = sorted(a for a, f in fichas.items() if f["vigente"])
    pares, ve, faltan = vz.cargar(RIS + ROUTEVIEWS, FECHA_CORTE)
    ve = ve[ve.origen.isin(R)]
    bloques = bloques_ve_v4()

    res = {"advertencia": "Direcciones IP no son clientes: con CGNAT una red puede atender a muchos clientes con pocas IPv4. "
                          "Esto es espacio de direcciones anunciado, no participación.",
           "colectores_faltantes": faltan}
    ft0 = vz.tabla_completa(pares, vz.THETA_PRIMARIO)
    p4, p6 = prefijos_visibles(ve, ft0, vz.K_PRIMARIO)
    e4, e6 = atribuir(p4, 4), atribuir(p6, 6)
    e4_ve = atribuir(p4, 4, dentro=bloques)
    res["primario"] = {"ipv4_24": indicadores(e4), "ipv6_48": indicadores(e6), "ipv4_solo_espacio_registrado_VE": indicadores(e4_ve)}
    res["lorenz_ipv4"] = lorenz(e4)
    res["anuncian_solo_espacio_no_VE"] = sorted(o for o in e4 if e4[o] > 0 and e4_ve.get(o, 0) == 0)
    paises = bloques_por_pais_v4()
    ve_nro = paises.get("VE", [])
    res["Q4bis_registro_del_espacio"] = registro_del_espacio(p4, ve_nro, bloques, paises, fichas)

    # ---------------------------------------------------------------- rejilla k × θ
    rej = {}
    for th in vz.THETA_GRID:
        ft = vz.tabla_completa(pares, th)
        for k in vz.K_GRID:
            a, b = prefijos_visibles(ve, ft, k)
            rej[f"theta={th}|k={k}"] = {"ipv4": indicadores(atribuir(a, 4)), "ipv6_hhi": indicadores(atribuir(b, 6)).get("hhi"),
                                        "Q4bis": registro_del_espacio(a, ve_nro, bloques, fichas=fichas)}
    res["rejilla"] = rej
    zona = [v["ipv4"]["hhi"] for kk, v in rej.items() if "k=1par" not in kk]
    res["hhi_ipv4_rango_zona"] = [min(zona), max(zona)]
    cr1 = [v["ipv4"]["cr1_pct"] for kk, v in rej.items() if "k=1par" not in kk]
    cr4 = [v["ipv4"]["cr4_pct"] for kk, v in rej.items() if "k=1par" not in kk]
    res["cr1_rango_zona"], res["cr4_rango_zona"] = [min(cr1), max(cr1)], [min(cr4), max(cr4)]
    sf = [v["Q4bis"]["pct_redes_solo_fuera"] for kk, v in rej.items() if "k=1par" not in kk]
    q = res["Q4bis_registro_del_espacio"]
    dif_fuentes = abs(q["pct_espacio_registrado_VE_nro"] - q["pct_espacio_registrado_VE_lacnic"])
    sf21 = [v["Q4bis"]["por_cohorte_de_asignacion"]["2021_2026"]["pct"] for kk, v in rej.items() if "k=1par" not in kk]
    q["tolerancia"] = {"pct_redes_solo_fuera_rango_zona": [min(sf), max(sf)], "amplitud_puntos": round(max(sf) - min(sf), 1),
                       "cohorte_2021_2026_pct_rango_zona": [min(sf21), max(sf21)],
                       "cohorte_2021_2026_un_par": rej[f"theta={vz.THETA_PRIMARIO}|k=1par"]["Q4bis"]["por_cohorte_de_asignacion"]["2021_2026"],
                       "dif_lacnic_vs_nro_pct_espacio_VE": round(dif_fuentes, 2),
                       "veredicto": "verde" if dif_fuentes <= 2 and max(sf) - min(sf) <= 5 else
                       ("amarillo" if max(sf) - min(sf) <= 10 else "rojo")}

    # ---------------------------------------------------------------- bootstrap de pares (IPv4)
    peers = sorted(set(ft0[ft0.afi == 4].peer_ip))
    sub = ve[(ve.afi == 4) & ve.peer_ip.isin(peers)][["prefix", "origen", "peer_ip"]].drop_duplicates()
    po = sub[["prefix", "origen"]].drop_duplicates().sort_values(["prefix", "origen"]).reset_index(drop=True)
    idx_po = {(p, o): i for i, (p, o) in enumerate(zip(po.prefix, po.origen))}
    idx_p = {p: j for j, p in enumerate(peers)}
    M = np.zeros((len(po), len(peers)), dtype=bool)
    M[[idx_po[(p, o)] for p, o in zip(sub.prefix, sub.origen)], [idx_p[x] for x in sub.peer_ip]] = True
    # Los MOAS (un prefijo con dos orígenes) se resuelven con los conteos de la muestra completa;
    # el bootstrap solo cambia qué prefijos pasan el umbral. Así la caché por máscara es exacta.
    cnt0 = M.sum(1)
    rng = np.random.default_rng(SEMILLA)
    cache, hhis, cr1s = {}, [], []
    for _ in range(2000):
        cols = rng.integers(0, len(peers), len(peers))
        ok = M[:, cols].sum(1) >= vz.K_PRIMARIO * len(peers)
        clave = ok.tobytes()
        if clave not in cache:
            d = po[ok].assign(c=cnt0[ok]).sort_values(["prefix", "c", "origen"], ascending=[True, False, True]).drop_duplicates("prefix")
            cache[clave] = indicadores(atribuir(dict(zip(d.prefix, d.origen)), 4))
        hhis.append(cache[clave]["hhi"])
        cr1s.append(cache[clave]["cr1_pct"])
    res["bootstrap_pares_ipv4"] = {"B": 2000, "hhi_ic95": vz.ic(np.array(hhis)), "cr1_ic95": vz.ic(np.array(cr1s)),
                                   "configuraciones_distintas": len(cache)}

    # ---------------------------------------------------------------- tendencia anual (15-jun)
    from importlib import import_module
    hist = import_module("03_historia")
    tend = {}
    for c, f, h in hist.fotos_historia():  # con reemplazos (Cambios al plan 13)
        tend.setdefault(int(f[:4]), []).append((c, f, h))
    serie = {}
    for anio, fotos in sorted(tend.items()):
        import pandas as pd
        ps, vs_ = [], []
        for c, f, h in fotos:
            p, v, _ = vz.cargar([c], f, h)
            if len(p):
                ps.append(p)
                vs_.append(v)
        if not ps:
            continue
        p, v = pd.concat(ps), pd.concat(vs_)
        reg_anio = set(json.loads((DATA / "registro" / "fotos_ve.json").read_text())[str(anio)])
        v = v[v.origen.isin(reg_anio)]
        a, _ = prefijos_visibles(v, vz.tabla_completa(p, vz.THETA_PRIMARIO), vz.K_PRIMARIO)
        e = atribuir(a, 4)
        serie[anio] = indicadores(e)
        # las dos redes con más espacio ese año (explica saltos del CR1; VALIDACION.md)
        serie[anio]["top2_espacio_24"] = [{"asn": k, "espacio_24": v} for k, v in sorted(e.items(), key=lambda x: (-x[1], x[0]))[:2]]
    res["serie_anual_ipv4"] = serie

    por_asn = {a: {"espacio_v4_24": e4.get(a, 0), "espacio_v6_48": e6.get(a, 0)} for a in R}
    (DATA / "concentracion_asn.json").write_text(json.dumps(por_asn), encoding="utf-8")
    guardar_json("p05_concentracion.json", res)
    log(f"Q4: HHI {res['primario']['ipv4_24'].get('hhi')} · CR1 {res['primario']['ipv4_24'].get('cr1_pct')}% · zona {res['hhi_ipv4_rango_zona']}")


if __name__ == "__main__":
    main()
