"""P05 · 03 · Historia 2004-2026 (Q2) y supervivencia (Q3).

    py -3.11 -P -E p05-redes/03_historia.py descargar [--workers 2]   # rrc00 y route-views2, 15-jun de cada año
    py -3.11 -P -E p05-redes/03_historia.py analizar                   # → output/p05_historia.json

Q2: stock registrado y nuevas asignaciones por año (fotos de LACNIC del 15-jun, sin sesgo de
supervivencia), ASN visibles por año (fotos BGP del 15-jun), modelo de conteo (Poisson o binomial
negativa según la sobredispersión), quiebres (PELT con BIC y robustez) y comparación regional por
millón de habitantes (ONU WPP 2024 e INE).
Q3: Kaplan-Meier del tiempo hasta el primer anuncio visible y de la vida visible, por cohorte;
log-rank; ASN dormidos.
"""

import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from comun import DATA, FECHA_CORTE, HISTORIA, PAISES_REGION, carpeta_bgp, correr, guardar_json, log, texto  # noqa: E402

ANIOS = list(range(2004, 2027))


def candidatos(colector: str, anio: int) -> list[tuple[str, str, str]]:
    """Los volcados dentro de ±3 días del 15-jun 00:00 UTC, del más cercano al más lejano.
    Empate: primero el anterior al 15-jun (PLAN, Cambios al plan 13)."""
    objetivo = dt.datetime(anio, 6, 15)
    if colector.startswith("rrc"):
        html = texto(f"https://data.ris.ripe.net/{colector}/{anio}.06/")
        pat = r"bview\.(\d{8})\.(\d{4})\.gz"
    else:
        html = texto(f"https://archive.routeviews.org/bgpdata/{anio}.06/RIBS/")
        pat = r"rib\.(\d{8})\.(\d{4})\.bz2"
    orden = []
    for f, h in set(re.findall(pat, html)):
        t = dt.datetime.strptime(f + h, "%Y%m%d%H%M")
        d = abs((t - objetivo).total_seconds())
        if d <= 3 * 86400:
            orden.append((d, t, f, h))
    return [(colector, f, h) for _, _, f, h in sorted(orden)]


def resolver(colector: str, anio: int) -> tuple[str, str, str] | None:
    """El volcado más cercano al 15-jun 00:00 UTC (±3 días)."""
    c = candidatos(colector, anio)
    return c[0] if c else None


def tareas_historia() -> list[tuple[str, str, str]]:
    cache = DATA / "registro" / "tareas_historia.json"
    if cache.exists():
        return [tuple(t) for t in json.loads(cache.read_text())]
    t = [r for a in ANIOS for c in HISTORIA if (r := resolver(c, a))]
    cache.write_text(json.dumps(t))
    return t


# ====================================================================== completitud (Cambios al plan 13)
COMPLETITUD = DATA / "registro" / "completitud_historia.json"


def revisar() -> None:
    """Marca las fotos incompletas en el origen y busca su reemplazo (no mira datos venezolanos).

    IPv4: una foto es completa si su par con más prefijos IPv4 tiene ≥ θ (0,90) de los del par con más
    prefijos entre los dos colectores del año. Si no, cuenta como faltante y se usa la más cercana
    dentro de ±3 días que sí sea completa (empate: la anterior). IPv6: una foto de rrc00 sin prefijos
    IPv6 queda sin dato IPv6 (route-views2 es solo IPv4).

    Antes de buscar reemplazo, la foto incompleta se vuelve a bajar una vez (Cambios al plan 14): si
    sale completa, la primera descarga se había cortado y se usa la foto original.
    """
    import duckdb

    import visibilidad as vz
    from comun import _tarea, rehacer
    from comun import maximos as _maximos

    theta = vz.THETA_PRIMARIO
    con = duckdb.connect()
    con.execute("SET memory_limit='300MB'; SET threads=1")
    por_anio: dict[int, list] = {}
    for c, f, h in tareas_historia():
        por_anio.setdefault(int(f[:4]), []).append((c, f, h))
    fotos, reemplazos, sin_ipv6, redescargas = [], [], [], []
    for anio, ts in sorted(por_anio.items()):
        m = {(c, f, h): _maximos(con, c, f, h) for c, f, h in ts}
        ref = max((v[0] for v in m.values() if v), default=0)
        # 1) ¿descarga cortada? se vuelve a bajar una vez la foto incompleta (Cambios al plan 14)
        for (c, f, h), v in list(m.items()):
            if v is None or not ref:
                continue
            if v[0] / ref < theta or (c.startswith("rrc") and v[1] == 0):
                r = rehacer(c, f, h)
                if r is None:                   # ya se había rehecho en una corrida anterior
                    continue
                v2 = _maximos(con, c, f, h)
                redescargas.append({"colector": c, "foto": f"{f}.{h}", "antes": list(v), "despues": list(v2) if v2 else None,
                                    "error": r.get("error")})
                log(f"  {c} {f}.{h}: incompleta; se volvió a bajar → máx. por par IPv4/IPv6 {v} → {v2}")
                m[(c, f, h)] = v2
        ref = max((v[0] for v in m.values() if v), default=0)
        for (c, f, h), v in m.items():
            if v is None:
                fotos.append({"colector": c, "foto": f"{f}.{h}", "estado": "sin descargar"})
                continue
            razon = v[0] / ref if ref else None
            fila = {"colector": c, "foto": f"{f}.{h}", "max_v4_par": v[0], "max_v6_par": v[1],
                    "razon_v4": round(razon, 3) if razon is not None else None,
                    "completa_v4": bool(razon is not None and razon >= theta)}
            if c.startswith("rrc") and v[1] == 0:
                fila["sin_dato_ipv6"] = True
                sin_ipv6.append(f"{c} {f}.{h}")
            fotos.append(fila)
            if fila["completa_v4"]:
                continue
            log(f"  {c} {f}.{h}: incompleta (razón {fila['razon_v4']}); se busca reemplazo en ±3 días")
            elegido = None
            for c2, f2, h2 in candidatos(c, anio):
                if (f2, h2) == (f, h):
                    continue
                r = _tarea((c2, f2, h2))
                if "error" in r:
                    log(f"    {f2}.{h2}: {r['error']}")
                    continue
                v2 = _maximos(con, c2, f2, h2)
                ref2 = max(ref, v2[0])
                ok = v2[0] / ref2 >= theta
                log(f"    {f2}.{h2}: máx. IPv4 de un par {v2[0]} → {'completa' if ok else 'incompleta'}")
                if ok:
                    elegido = {"colector": c, "original": f"{f}.{h}", "reemplazo": f"{f2}.{h2}",
                               "max_v4_par": v2[0], "max_v6_par": v2[1], "razon_v4": round(v2[0] / ref2, 3)}
                    break
            if elegido:
                reemplazos.append(elegido)
            else:
                reemplazos.append({"colector": c, "original": f"{f}.{h}", "reemplazo": None,
                                   "nota": "sin foto completa en ±3 días: cuenta como faltante"})
    out = {"criterio": f"completa en IPv4 si el par con más prefijos IPv4 tiene ≥ {theta:.0%} del máximo del año "
                       "entre los dos colectores; incompleta = faltante → la más cercana completa en ±3 días "
                       "(empate: la anterior). PLAN, Cambios al plan 13.",
           "fotos": fotos, "reemplazos": reemplazos, "rrc00_sin_dato_ipv6": sin_ipv6,
           "redescargas_cambio_14": redescargas}
    COMPLETITUD.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    log(f"revisar: {sum(1 for x in fotos if x.get('completa_v4'))} fotos completas, "
        f"{len(reemplazos)} reemplazos, {len(sin_ipv6)} sin IPv6, {len(redescargas)} redescargas → {COMPLETITUD.name}")


def fotos_historia() -> list[tuple[str, str, str]]:
    """Las fotos que se analizan: las de `tareas_historia()` con los reemplazos de `revisar`.
    Una foto incompleta sin reemplazo se omite (faltante)."""
    if not COMPLETITUD.exists():
        sys.exit("falta correr `03_historia.py revisar` (PLAN, Cambios al plan 13)")
    rev = json.loads(COMPLETITUD.read_text(encoding="utf-8"))
    cambio = {(r["colector"], r["original"]): r["reemplazo"] for r in rev["reemplazos"]}
    out = []
    for c, f, h in tareas_historia():
        clave = (c, f"{f}.{h}")
        if clave not in cambio:
            out.append((c, f, h))
        elif cambio[clave]:
            f2, h2 = cambio[clave].split(".")
            out.append((c, f2, h2))
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("descargar")
    d.add_argument("--workers", type=int, default=2)
    sub.add_parser("revisar")
    sub.add_parser("analizar")
    a = ap.parse_args()
    if a.cmd == "descargar":
        t = tareas_historia()
        log(f"{len(t)} fotos históricas")
        res = correr(t, a.workers)
        for e in [r for r in res if "error" in r]:
            log("  ERROR", e)
    elif a.cmd == "revisar":
        revisar()
    else:
        analizar()


# ====================================================================== análisis
def analizar() -> None:
    import numpy as np
    import pandas as pd
    import ruptures as rpt
    import statsmodels.api as sm
    from lifelines import KaplanMeierFitter
    from lifelines.statistics import multivariate_logrank_test

    import visibilidad as vz

    reg = json.loads((Path(__file__).parent / "output" / "p05_registro.json").read_text(encoding="utf-8"))
    fichas = {int(k): v for k, v in json.loads((DATA / "registro" / "asn_ve.json").read_text(encoding="utf-8")).items()}
    fotos = {int(k): set(v) for k, v in json.loads((DATA / "registro" / "fotos_ve.json").read_text()).items()}
    R = sorted(a for a, f in fichas.items() if f["vigente"])
    res = {}

    # ---------------------------------------------------------------- visibles por año (15-jun)
    vis_anio, detalle = {}, {}
    vis_anio_k = {}                                  # k -> ASN visibles en alguna foto anual
    por_anio = {}
    for c, f, h in fotos_historia():                 # con los reemplazos de `revisar` (Cambios al plan 13)
        por_anio.setdefault(int(f[:4]), []).append((c, f, h))
    for anio in ANIOS:
        ps, vs_, faltan, nombres = [], [], [], []
        for c, f, h in por_anio.get(anio, []):
            p, v, fl = vz.cargar([c], f, h)
            faltan += fl
            if len(p):
                ps.append(p)
                vs_.append(v)
                nombres.append(f"{c} {f}.{h}")
        faltan += [c for c in HISTORIA if c not in {t[0] for t in por_anio.get(anio, [])}]
        if not ps:
            continue
        pares, ve = pd.concat(ps), pd.concat(vs_)
        Ra = sorted(fotos[anio])
        ft = vz.tabla_completa(pares, vz.THETA_PRIMARIO)
        mats = vz.matrices(ve, ft, sorted(set(fichas)))
        vis = {a for a, s in zip(sorted(set(fichas)), vz.visibles(mats, vz.K_PRIMARIO)) if s}
        vis_anio[anio] = vis
        for k in vz.K_GRID:                          # rejilla de k para el intervalo de los dormidos (PLAN Q3)
            vis_anio_k.setdefault(str(k), set()).update(a for a, s in zip(sorted(set(fichas)), vz.visibles(mats, k)) if s)
        detalle[anio] = {"R_anio": len(Ra), "V_anio": len(vis & set(Ra)), "visibles_no_registrados_ese_anio": sorted(vis - set(Ra)),
                         "pares_tabla_completa_v4": int((ft.afi == 4).sum()), "pares_tabla_completa_v6": int((ft.afi == 6).sum()),
                         "fotos": nombres, "faltan": faltan}
    res["visibles_por_anio"] = detalle
    rev = json.loads(COMPLETITUD.read_text(encoding="utf-8"))
    res["completitud_fotos"] = {"reemplazos": rev["reemplazos"], "rrc00_sin_dato_ipv6": rev["rrc00_sin_dato_ipv6"]}

    # ---------------------------------------------------------------- serie de nuevas asignaciones y modelo
    serie = pd.DataFrame(reg["serie_registro"]).set_index("anio")
    y = serie["nuevas_ve"].dropna().astype(int)
    X = sm.add_constant(np.arange(len(y)) + (y.index[0] - 2004))
    pois = sm.GLM(y.values, X, family=sm.families.Poisson()).fit()
    disp = float(pois.pearson_chi2 / pois.df_resid)
    # Cameron-Trivedi: regresión auxiliar ((y-mu)^2 - y)/mu sobre mu, sin constante
    mu = pois.mu
    aux = sm.OLS(((y.values - mu) ** 2 - y.values) / mu, mu).fit()
    ct_p = float(aux.pvalues[0])
    usar_nb = disp > 1.5 or (ct_p < 0.05 and aux.params[0] > 0)
    if usar_nb:
        nb = sm.NegativeBinomial(y.values, X).fit(disp=0)
        coef, ci = float(nb.params[1]), nb.conf_int()[1].tolist()
        modelo = "binomial negativa"
    else:
        coef, ci = float(pois.params[1]), pois.conf_int()[1].tolist()
        modelo = "Poisson"
    res["modelo_nuevas"] = {"anios": [int(y.index[0]), int(y.index[-1])], "modelo": modelo,
                            "sobredispersion_pearson": round(disp, 3), "cameron_trivedi_p": round(ct_p, 4),
                            "cambio_anual_pct": round(100 * (np.exp(coef) - 1), 1),
                            "ic95_pct": [round(100 * (np.exp(c) - 1), 1) for c in ci]}

    # ---------------------------------------------------------------- quiebres (PELT con BIC + robustez)
    def quiebres(serie_y: np.ndarray, anios: list[int]) -> dict:
        s = serie_y.astype(float).reshape(-1, 1)
        sigma = np.median(np.abs(np.diff(s[:, 0]) - np.median(np.diff(s[:, 0])))) * 1.4826 / np.sqrt(2) or 1.0
        pen = sigma ** 2 * np.log(len(s))
        a = rpt.Pelt(model="l2", min_size=3).fit(s).predict(pen=pen)[:-1]
        b = rpt.Binseg(model="l2", min_size=3).fit(s).predict(pen=2 * pen)[:-1]
        c = rpt.Pelt(model="rbf", min_size=3).fit(s).predict(pen=np.log(len(s)))[:-1]
        anio = lambda idx: [anios[i] for i in idx]
        robustos = [anios[i] for i in a if any(abs(anios[i] - anios[j]) <= 1 for j in b + c)]
        return {"pelt_bic": anio(a), "binseg_pen2x": anio(b), "pelt_rbf": anio(c), "robustos": robustos,
                "penalizacion": round(float(pen), 3)}

    res["quiebres_nuevas"] = quiebres(y.values, list(y.index))
    vs = pd.Series({a: d["V_anio"] for a, d in detalle.items()}).sort_index()
    if len(vs) >= 8:
        res["quiebres_visibles"] = quiebres(vs.values, list(vs.index))

    # ---------------------------------------------------------------- comparación regional (2026)
    pob = pd.read_csv(DATA / "poblacion" / "WPP2024_TotalPopulationBySex.csv.gz",
                      usecols=["ISO2_code", "Time", "Variant", "PopTotal"], low_memory=False)
    pob = pob[(pob.Variant == "Medium") & (pob.Time == 2026) & pob.ISO2_code.isin(PAISES_REGION)]
    pob = dict(zip(pob.ISO2_code, pob.PopTotal * 1000))
    ine_2025, ine_2030 = 34_446_036, 36_111_627
    ine_2026 = ine_2025 * (ine_2030 / ine_2025) ** (1 / 5)
    vis_reg = visibles_region()
    tabla = {}
    for cc in PAISES_REGION:
        r_n = reg["regional_R_nro"][cc]
        v_n = vis_reg.get(cc)
        fila = {"R_nro": r_n, "poblacion_wpp_2026": round(pob[cc]), "R_por_millon_wpp": round(r_n / pob[cc] * 1e6, 2)}
        if v_n is not None:
            fila |= {"V": v_n, "V_por_millon_wpp": round(v_n / pob[cc] * 1e6, 2)}
        if cc == "VE":
            fila |= {"poblacion_ine_2026_interpolada": round(ine_2026), "poblacion_ine_2025": ine_2025,
                     "R_por_millon_rango": sorted([round(r_n / pob[cc] * 1e6, 2), round(r_n / ine_2026 * 1e6, 2)]),
                     "R_por_millon_ine_2025": round(r_n / ine_2025 * 1e6, 2)}
            if v_n is not None:
                fila["V_por_millon_rango"] = sorted([round(v_n / pob[cc] * 1e6, 2), round(v_n / ine_2026 * 1e6, 2)])
        tabla[cc] = fila
    res["regional_2026"] = tabla

    # ---------------------------------------------------------------- Q3: supervivencia
    vis_corte = json.loads((DATA / "visibilidad_corte_asn.json").read_text())
    vis_corte = {int(k) for k, v in vis_corte.items() if v["visible"]}
    vis_anio[2027] = vis_corte                    # el corte (dic-2026) como última observación
    filas = []
    for a, f in fichas.items():
        primero_reg = min(f["anios_en_registro"]) if f["anios_en_registro"] else None
        fecha = f["fecha_asignacion"]
        anio_asig = int(fecha[:4]) if fecha and fecha[:4].isdigit() else primero_reg
        if anio_asig is None or anio_asig < 2004:
            continue
        obs = sorted(t for t, s in vis_anio.items() if a in s and t >= anio_asig)
        fin = 2027 if f["vigente"] else (max(f["anios_en_registro"]) + 1 if f["anios_en_registro"] else 2027)
        if obs:
            t_nacer, ev_nacer = obs[0] - anio_asig, 1
            vida, ev_vida = obs[-1] - obs[0] + 1, int(obs[-1] < 2027)
        else:
            t_nacer, ev_nacer, vida, ev_vida = fin - anio_asig, 0, None, None
        cohorte = "2004-2009" if anio_asig <= 2009 else "2010-2015" if anio_asig <= 2015 else "2016-2020" if anio_asig <= 2020 else "2021-2026"
        filas.append({"asn": a, "anio": anio_asig, "cohorte": cohorte, "t_nacer": max(t_nacer, 0), "ev_nacer": ev_nacer,
                      "vida": vida, "ev_vida": ev_vida, "vigente": f["vigente"]})
    df = pd.DataFrame(filas).sort_values("asn")
    km = {}
    for coh, g in df.groupby("cohorte"):
        k = KaplanMeierFitter().fit(g["t_nacer"], g["ev_nacer"])
        km[coh] = {"n": len(g), "eventos": int(g["ev_nacer"].sum()),
                   "mediana_anios_hasta_visible": None if np.isinf(k.median_survival_time_) else float(k.median_survival_time_),
                   "pct_visible_al_anio_1": round(100 * (1 - float(k.predict(1))), 1),
                   "pct_visible_al_anio_2": round(100 * (1 - float(k.predict(2))), 1)}
    lr = multivariate_logrank_test(df["t_nacer"], df["cohorte"], df["ev_nacer"])
    vida = df.dropna(subset=["vida"])
    kv = KaplanMeierFitter().fit(vida["vida"], vida["ev_vida"])
    nunca_sin_ventana = set(R) - set().union(*vis_anio.values())
    # PLAN Q3: dormido = en R al corte y nunca visto, ni en las fotos anuales ni en la ventana de 30 días.
    # (Hasta el 8-dic se calculaba sin la ventana; 02 deja la lista de lo visto en la ventana.)
    arch_ventana = DATA / "ventana_vistos_asn.json"
    vistos_k = json.loads(arch_ventana.read_text()) if arch_ventana.exists() else {}
    vistos_ventana = set(vistos_k.get(str(vz.K_PRIMARIO), []))
    nunca = nunca_sin_ventana - vistos_ventana
    # Intervalo de los dormidos (PLAN Q3): rejilla de k (fotos anuales, corte y ventana con el mismo k)
    # y bootstrap de pares del corte (02 guarda qué ASN es visible en cada réplica).
    frac_corte = {int(a): v["fraccion"] for a, v in json.loads((DATA / "visibilidad_corte_asn.json").read_text()).items()}
    dorm_k = {}
    for k in vz.K_GRID:
        corte_k = {a for a, f in frac_corte.items() if (f > 0 if k == "1par" else f >= k)}
        dorm_k[str(k)] = len(set(R) - vis_anio_k.get(str(k), set()) - corte_k - set(vistos_k.get(str(k), [])))
    dorm_boot = None
    arch_boot = DATA / "corte_bootstrap_visibles.npz"
    if arch_boot.exists():
        z = np.load(arch_boot)
        orden, mat = list(z["R"]), z["visibles"]               # réplicas × ASN de R
        resto = set().union(*[s for t, s in vis_anio.items() if t != 2027]) | vistos_ventana
        nunca_resto = np.array([a not in resto for a in orden])
        dorm_b = (~mat & nunca_resto).sum(1)
        dorm_boot = {"B": int(mat.shape[0]), "ic95": [float(np.percentile(dorm_b, 2.5)), float(np.percentile(dorm_b, 97.5))],
                     "min": int(dorm_b.min()), "max": int(dorm_b.max())}
    zona_k = [dorm_k[str(k)] for k in vz.K_GRID if k != "1par"]
    res["Q3_supervivencia"] = {"cohortes": km, "logrank_p": round(float(lr.p_value), 4), "n": len(df),
                               "vida_visible": {"n": len(vida), "dejaron_de_verse": int(vida["ev_vida"].sum()),
                                                "pct_sigue_a_5_anios": round(100 * float(kv.predict(5)), 1)},
                               "dormidos_nunca_vistos_en_fotos_anuales_ni_corte": len(nunca_sin_ventana),
                               "dormidos": len(nunca),
                               "dormidos_por_k": dorm_k, "dormidos_rango_zona_k": [min(zona_k), max(zona_k)],
                               "dormidos_bootstrap_pares_corte": dorm_boot,
                               "dormidos_vistos_solo_en_la_ventana": sorted(nunca_sin_ventana & vistos_ventana),
                               "ventana_usada": arch_ventana.exists(),
                               "nota": "resolución anual: los dormidos son una cota superior"}
    (DATA / "dormidos.json").write_text(json.dumps(sorted(nunca)))
    # Años en que cada ASN fue visible en las fotos anuales (15-jun), para las fichas (09). 2027 = el corte.
    anios_asn = {}
    for t, s in sorted(vis_anio.items()):
        if t == 2027:
            continue
        for a in s:
            anios_asn.setdefault(str(a), []).append(t)
    (DATA / "historia_asn.json").write_text(json.dumps(anios_asn))

    # ---------------------------------------------------------------- prueba hacia atrás (2015)
    d15 = detalle.get(2015, {})
    res["prueba_2015"] = {"R_2015": d15.get("R_anio"), "V_2015": d15.get("V_anio"),
                          "visibles_no_registrados_VE_en_2015": d15.get("visibles_no_registrados_ese_anio")}
    guardar_json("p05_historia.json", res)
    log("listo: output/p05_historia.json")


def visibles_region() -> dict:
    """V por país de la región al corte (θ y k primarios), con region.parquet de los 10 colectores."""
    import duckdb
    import pandas as pd

    import visibilidad as vz
    from comun import RIS, ROUTEVIEWS, carpeta_bgp

    lac = json.loads((DATA / "registro" / "asn_region.json").read_text())
    from comun import asn_de, leer_delegated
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
    if not pares:
        return {}
    pares, reg = pd.concat(pares), pd.concat(reg)
    primero = pares.groupby("peer_ip")["colector"].min()
    pares = pares[pares.colector == pares.peer_ip.map(primero)]
    reg = reg[reg.colector == reg.peer_ip.map(primero)]
    ft = vz.tabla_completa(pares, vz.THETA_PRIMARIO)
    out = {}
    origenes = sorted(pais)
    reg = reg.rename(columns={"origen": "origen"})
    reg["prefix"] = "x"
    mats = vz.matrices(reg, ft, origenes)
    vis = vz.visibles(mats, vz.K_PRIMARIO)
    for a, s in zip(origenes, vis):
        if s:
            out[pais[a]] = out.get(pais[a], 0) + 1
    return out


if __name__ == "__main__":
    main()
