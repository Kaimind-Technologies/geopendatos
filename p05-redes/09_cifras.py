"""P05 · 09 · Cifras consolidadas para el README, el post, la web y la API.

No calcula nada nuevo sobre BGP: reúne las salidas de 01-08 (output/p05_*.json) y los archivos por ASN
de data/p05/ en cuatro JSON chicos, que son lo único que lee api/build_api.py:

  output/p05_cifras.json      las cifras publicables, cada una con su valor o rango, su prueba,
                              su semáforo y el JSON de origen
  output/p05_series.json      las series anuales (2004-2026) y la serie diaria de la ventana
  output/p05_validacion.json  las pruebas del pre-registro con su veredicto
  output/p05_asn.json         una ficha por ASN de R (sin nombres de organizaciones ni de personas)

Única cuenta propia: los ASN con fecha de asignación desde 2019 en el consolidado de la NRO
(prueba de consistencia del titular, que no es una fuente independiente de LACNIC).

Uso: py -3.11 -P -E p05-redes/09_cifras.py   (después de 01-08)
"""

import csv
import json
import sys
from importlib import import_module
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from comun import AQUI, DATA, FECHA_CORTE, guardar_json, log  # noqa: E402

OUT = AQUI / "output"
CORTE_ISO = f"{FECHA_CORTE[:4]}-{FECHA_CORTE[4:6]}-{FECHA_CORTE[6:]}"
DESDE = 2019                     # titular: redes nacidas desde 2019 (Cambios al plan 15)


def leer(nombre: str):
    return json.loads((OUT / nombre).read_text(encoding="utf-8"))


def leer_data(nombre: str):
    return json.loads((DATA / nombre).read_text(encoding="utf-8"))


def cifra(valor, unidad, semaforo, prueba, origen, *, rango=None, ic95=None, nota=None, redondeo=None):
    return {"valor": valor, "rango": rango, "ic95": ic95, "unidad": unidad, "semaforo": semaforo,
            "prueba": prueba, "nota": nota, "redondeo": redondeo, "origen": origen}


def redondear_decena(x: int) -> int:
    return int(round(x / 10.0) * 10)


def nro_desde(anio: int) -> dict:
    """ASN VE en el consolidado de la NRO del corte, y cuántos tienen fecha desde `anio`."""
    n = m = 0
    with open(DATA / "registro" / f"nro-delegated-stats-{FECHA_CORTE}", encoding="utf-8") as f:
        for linea in f:
            c = linea.rstrip("\n").split("|")
            if len(c) >= 7 and c[1] == "VE" and c[2] == "asn" and c[6] in ("allocated", "assigned"):
                n += 1
                m += c[5] >= f"{anio}0101"
    return {"asn_ve": n, "desde": m}


def ciudades_canonicas(normalizar) -> dict:
    """Texto de ciudad del registro → ciudad corregida (solo tipeos evidentes, anotados en la tabla)."""
    out = {}
    with open(AQUI / "datos" / "ciudades_estados.csv", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            nota = r["nota"] or ""
            out[r["ciudad_normalizada"]] = (normalizar(nota[len("tipeo de "):].split(" (")[0]) if nota.startswith("tipeo de ")
                                            else r["ciudad_normalizada"])
    return out


def main() -> None:
    reg, vis, his = leer("p05_registro.json"), leer("p05_visibilidad.json"), leer("p05_historia.json")
    con, tra, v6 = leer("p05_concentracion.json"), leer("p05_transito.json"), leer("p05_ipv6.json")
    cla, ter = leer("p05_clasificacion.json"), leer("p05_territorio.json")
    repro = leer("p05_reproducibilidad.json") if (OUT / "p05_reproducibilidad.json").exists() else None
    fichas = {int(k): v for k, v in leer_data("registro/asn_ve.json").items()}
    R = sorted(a for a, f in fichas.items() if f["vigente"])
    emb, ven, q3 = vis["embudo_corte"], vis["ventana"], his["Q3_supervivencia"]
    q4b, prim4 = con["Q4bis_registro_del_espacio"], con["primario"]["ipv4_24"]

    # ---------------------------------------------------------------- titular: nacidas desde 2019
    por_fecha = [a for a in R if (fichas[a]["fecha_asignacion"] or "0")[:4] >= str(DESDE)]
    por_fotos = [a for a in R if not any(y < DESDE for y in (fichas[a]["anios_en_registro"] or []))]
    nro = nro_desde(DESDE)
    concuerdan = sum(1 for a in R if (a in por_fecha) == (a in por_fotos))
    nacidas = sorted({len(por_fecha), len(por_fotos), nro["desde"]})
    pct = [round(100 * x / len(R), 1) for x in nacidas]
    serie_reg = {s["anio"]: s for s in reg["serie_registro"]}

    cifras = {
        "redes_registradas": cifra(reg["R"]["asn"], "ASN", "verde",
                                   f"LACNIC ({reg['T_R_lacnic_vs_nro']['lacnic']}) = NRO ({reg['T_R_lacnic_vs_nro']['nro']}); "
                                   "la NRO se arma con los archivos de los registros: es consistencia, no independencia",
                                   ["p05_registro.json#R", "p05_registro.json#T_R_lacnic_vs_nro"],
                                   nota=f"{reg['R']['organizaciones']} organizaciones (sin nombres)"),
        "redes_visibles": cifra(emb["V"], "ASN", vis["T_V3_bootstrap"]["veredicto"],
                                f"RIS {vis['T_V1_ris_vs_routeviews']['V_ris']} y RouteViews {vis['T_V1_ris_vs_routeviews']['V_routeviews']} "
                                f"(Jaccard {vis['T_V1_ris_vs_routeviews']['jaccard']}); rejilla k × θ; bootstrap de pares (B = 2.000)",
                                ["p05_visibilidad.json#embudo_corte", "p05_visibilidad.json#T_V1_ris_vs_routeviews",
                                 "p05_visibilidad.json#T_V2_rejilla", "p05_visibilidad.json#T_V3_bootstrap"],
                                rango=[vis["T_V2_rejilla"]["min_zona"], vis["T_V2_rejilla"]["max_zona"]],
                                ic95=vis["T_V3_bootstrap"]["pares"]["ic95"], redondeo=redondear_decena(emb["V"])),
        "redes_activas_30_dias": cifra(ven["A_primario_d90"], "ASN", "amarillo",
                                       f"Visibles en ≥ 90% de {ven['dias_con_datos']} días; RIS {ven['T_A_ris_vs_routeviews']['A_ris']} "
                                       f"y RouteViews {ven['T_A_ris_vs_routeviews']['A_routeviews']}; depende de cuántos días se exige",
                                       ["p05_visibilidad.json#ventana"],
                                       rango=[min(ven["A_por_d"].values()), max(ven["A_por_d"].values())],
                                       ic95=ven["T_A_bootstrap_pares"]["ic95"],
                                       nota="El rango va de exigir el 100% de los días al 50%; se publica como rango"),
        "redes_nunca_vistas": cifra(q3["dormidos"], "ASN", "amarillo",
                                    f"Ni en las {len(his['visibles_por_anio'])} fotos anuales, ni en el corte, ni en los "
                                    f"{ven['dias_con_datos']} días; igual con todo k y en las "
                                    f"{q3['dormidos_bootstrap_pares_corte']['B']:,} réplicas".replace(",", "."),
                                    ["p05_historia.json#Q3_supervivencia"],
                                    rango=q3["dormidos_rango_zona_k"], ic95=q3["dormidos_bootstrap_pares_corte"]["ic95"],
                                    nota="Cota superior: con fotos anuales, una red que vivió menos de un año puede no aparecer"),
        "redes_nacidas_desde_2019": cifra(len(por_fecha), "ASN", "verde",
                                          f"Fecha de asignación en LACNIC ({len(por_fecha)}), consolidado de la NRO ({nro['desde']}) "
                                          f"y primera aparición en las fotos anuales del registro ({len(por_fotos)})",
                                          ["p05_registro.json", f"data/p05/registro/nro-delegated-stats-{FECHA_CORTE}"],
                                          rango=[nacidas[0], nacidas[-1]],
                                          nota=f"De {len(R)} redes registradas hoy: {pct[0]}-{pct[-1]}%. La fecha de LACNIC y la "
                                               f"primera foto anual clasifican igual {concuerdan} de {len(R)}"),
        "pct_redes_nacidas_desde_2019": cifra(pct[0], "% de las redes registradas", "verde",
                                              "Mismo cálculo que redes_nacidas_desde_2019", ["p05_registro.json"],
                                              rango=[pct[0], pct[-1]], redondeo="7 de cada 10"),
        "redes_registradas_2018": cifra(serie_reg[2018]["stock_ve"], "ASN", "verde",
                                        "Foto del registro de LACNIC del 15-jun-2018", ["p05_registro.json#serie_registro"]),
        "crecimiento_anual_asignaciones_pct": cifra(his["modelo_nuevas"]["cambio_anual_pct"], "% por año", "verde",
                                                    f"Modelo {his['modelo_nuevas']['modelo']} sobre las nuevas asignaciones "
                                                    f"{his['modelo_nuevas']['anios'][0]}-{his['modelo_nuevas']['anios'][1]}",
                                                    ["p05_historia.json#modelo_nuevas"], ic95=his["modelo_nuevas"]["ic95_pct"]),
        "quiebre_asignaciones": cifra(his["quiebres_nuevas"]["robustos"], "año", "verde",
                                      "PELT (BIC), segmentación binaria (penalización ×2) y PELT rbf coinciden",
                                      ["p05_historia.json#quiebres_nuevas"],
                                      nota="Se dice 'coincide con' el agotamiento de IPv4 en LACNIC (19-ago-2020), no 'se debe a'"),
        "pct_redes_solo_ipv4_fuera_de_ve": cifra(q4b["pct_redes_solo_fuera"], "% de las redes visibles con IPv4", q4b["tolerancia"]["veredicto"],
                                                 "LACNIC y NRO coinciden en el espacio VE; la rejilla mueve "
                                                 f"{q4b['tolerancia']['amplitud_puntos']} puntos", ["p05_concentracion.json#Q4bis_registro_del_espacio"],
                                                 rango=q4b["tolerancia"]["pct_redes_solo_fuera_rango_zona"],
                                                 nota=f"{q4b['redes_solo_espacio_fuera_de_VE']} de {q4b['redes_con_espacio_v4']}. "
                                                      "'Registrado en otro país' describe el registro, no la propiedad ni el uso"),
        "pct_nacidas_2021_2026_solo_ipv4_fuera_de_ve": cifra(q4b["por_cohorte_de_asignacion"]["2021_2026"]["pct"], "% de la cohorte",
                                                             q4b["tolerancia"]["veredicto"], "Rejilla k × θ y 1 par",
                                                             ["p05_concentracion.json#Q4bis_registro_del_espacio"],
                                                             rango=[q4b["tolerancia"]["cohorte_2021_2026_pct_rango_zona"][0],
                                                                    max(q4b["tolerancia"]["cohorte_2021_2026_pct_rango_zona"][1],
                                                                        q4b["tolerancia"]["cohorte_2021_2026_un_par"]["pct"])],
                                                             redondeo="8 de cada 10",
                                                             nota=f"{q4b['por_cohorte_de_asignacion']['2021_2026']['solo_fuera']} de "
                                                                  f"{q4b['por_cohorte_de_asignacion']['2021_2026']['redes']}; en 2016-2020: "
                                                                  f"{q4b['por_cohorte_de_asignacion']['2016_2020']['solo_fuera']} de "
                                                                  f"{q4b['por_cohorte_de_asignacion']['2016_2020']['redes']}"),
        "pct_espacio_ipv4_registrado_en_ve": cifra(q4b["pct_espacio_registrado_VE_nro"], "% del espacio IPv4 anunciado", q4b["tolerancia"]["veredicto"],
                                                   "LACNIC = NRO", ["p05_concentracion.json#Q4bis_registro_del_espacio"]),
        "pct_un_solo_vecino_aguas_arriba": cifra(tra["primario"]["pct_un_solo_vecino"], "% de las redes visibles", tra["T_Q5_ris_vs_routeviews"]["veredicto"],
                                                 f"RIS {tra['T_Q5_ris_vs_routeviews']['pct_un_solo_vecino_ris']}% y RouteViews "
                                                 f"{tra['T_Q5_ris_vs_routeviews']['pct_un_solo_vecino_routeviews']}% (kappa {tra['T_Q5_ris_vs_routeviews']['kappa']})",
                                                 ["p05_transito.json"], ic95=tra["bootstrap_pct_un_solo_vecino"]["ic95"],
                                                 rango=[min(v["pct_un_solo_vecino"] for v in tra["por_umbral"].values()),
                                                        max(v["pct_un_solo_vecino"] for v in tra["por_umbral"].values())],
                                                 nota="Cota superior de 'un solo proveedor': los colectores no ven los enlaces de respaldo"),
        "pct_espacio_primera_salida_ee_uu": cifra(tra["salidas_al_exterior"]["paises_de_primera_salida"]["US"], "% del espacio IPv4 anunciado",
                                                  "verde", "Primer AS extranjero (país de registro, NRO) en los caminos de los pares con tabla completa",
                                                  ["p05_transito.json#salidas_al_exterior"],
                                                  nota="País de registro del AS, no la ubicación física de sus enlaces"),
        "pct_redes_con_ipv6": cifra(v6["primario"]["pct"], "% de las redes visibles", "amarillo",
                                    f"RIS frente a RouteViews: {v6['ris_vs_routeviews']['diferencia_puntos']} puntos; sin fuente del lado del usuario",
                                    ["p05_ipv6.json"], rango=v6["pct_rango_zona"],
                                    nota="Anunciar IPv6 no dice cuántos usuarios navegan por IPv6"),
        "espacio_ipv4_cr1_pct": cifra(prim4["cr1_pct"], "% del espacio IPv4 anunciado", "verde",
                                      "Rejilla k × θ y bootstrap de pares", ["p05_concentracion.json"],
                                      rango=con["cr1_rango_zona"], ic95=con["bootstrap_pares_ipv4"]["cr1_ic95"],
                                      nota="Direcciones IP no son clientes (CGNAT). Espacio anunciado, no participación"),
        "espacio_ipv4_cr4_pct": cifra(prim4["cr4_pct"], "% del espacio IPv4 anunciado", "verde", "Rejilla k × θ",
                                      ["p05_concentracion.json"], rango=con["cr4_rango_zona"]),
        "pct_sedes_gran_caracas": cifra(ter["concentracion_sede"]["pct_V_en_esa_unidad"], "% de las redes visibles", "verde",
                                        f"Ciudad vacía o ambigua: {ter['cobertura']['pct_dudoso_R']}% de R (límite 20%)",
                                        ["p05_territorio.json"], nota="Sede declarada en el registro, no cobertura"),
        "redes_por_millon_hab": cifra(None, "ASN registrados por millón de habitantes", "verde",
                                      "NRO para todos los países; Venezuela con dos denominadores (ONU e INE)", ["p05_historia.json#regional_2026"],
                                      rango=his["regional_2026"]["VE"]["R_por_millon_rango"]),
        "redes_visibles_por_100k_construcciones": cifra(vis["N1_por_100k_construcciones"]["V_por_100k"], "ASN por 100 mil construcciones",
                                                        "verde", "V con las construcciones de P01 (leídas de nuestra API)",
                                                        ["p05_visibilidad.json#N1_por_100k_construcciones"],
                                                        rango=vis["N1_por_100k_construcciones"]["rango_zona"]),
    }

    # ---------------------------------------------------------------- series
    anios = sorted(int(a) for a in his["visibles_por_anio"])
    serie = []
    for a in anios:
        s, h = serie_reg.get(a, {}), his["visibles_por_anio"][str(a)]
        i6, c4 = v6["serie_anual"].get(str(a), {}), con["serie_anual_ipv4"].get(str(a), {})
        serie.append({"anio": a, "registradas": s.get("stock_ve"), "nuevas": s.get("nuevas_ve"), "salieron": s.get("salieron_ve"),
                      "visibles": h["V_anio"], "pct_visibles_con_ipv6": i6.get("pct"),
                      "espacio_ipv4_cr1_pct": c4.get("cr1_pct"), "espacio_ipv4_cr4_pct": c4.get("cr4_pct")})
    series = {
        "corte": CORTE_ISO,
        "anual": {"nota": "Foto del 15 de junio de cada año. 'visibles' usa solo rrc00 y route-views2 (los únicos con datos desde 2004), "
                          "así que es menor que V al corte (10 colectores).", "valores": serie},
        "asignaciones_por_anio_redes_vigentes": reg["sesgo_supervivencia"]["asignaciones_por_anio_segun_archivo_de_hoy"],
        "nacidas_desde_2019_lista_vigentes": len(por_fecha),
        "ventana_diaria": {"dias": ven["V_diaria"], "faltantes": ven["faltantes"], "nota": "4 colectores; el 3-nov falta route-views.flix (hueco de origen)"},
        "region_2026": his["regional_2026"],
        "ipv6_region_2026": v6["region"],
    }

    # ---------------------------------------------------------------- validación
    tol = q4b["tolerancia"]
    val = {"corte": CORTE_ISO, "pruebas": [
        {"id": "T-R", "que": "LACNIC frente a la NRO (R)", "resultado": f"diferencia {reg['T_R_lacnic_vs_nro']['diferencia']}",
         "veredicto": "verde" if reg["T_R_lacnic_vs_nro"]["dentro_de_tolerancia"] else "amarillo"},
        {"id": "T-V1", "que": "RIS frente a RouteViews (V)", "resultado": f"Jaccard {vis['T_V1_ris_vs_routeviews']['jaccard']}, "
         f"diferencia {vis['T_V1_ris_vs_routeviews']['diferencia_relativa']}", "veredicto": vis["T_V1_ris_vs_routeviews"]["veredicto"]},
        {"id": "T-V2", "que": "Rejilla de k y θ (V)", "resultado": f"{vis['T_V2_rejilla']['min_zona']}-{vis['T_V2_rejilla']['max_zona']}",
         "veredicto": vis["T_V2_rejilla"]["veredicto"]},
        {"id": "T-V3", "que": "Bootstrap de pares (V)", "resultado": f"IC95 {vis['T_V3_bootstrap']['pares']['ic95']}",
         "veredicto": vis["T_V3_bootstrap"]["veredicto"]},
        {"id": "T-V4", "que": "Ruido diario (30 días)", "resultado": f"desvío {round(ven['ruido']['desv'], 2)} ({round(100 * ven['ruido']['desv'] / emb['V'], 1)}% de V)",
         "veredicto": "verde" if ven["ruido"]["desv"] <= 0.02 * emb["V"] else "amarillo"},
        {"id": "T-A", "que": "Rejilla de d (A)", "resultado": f"{min(ven['A_por_d'].values())}-{max(ven['A_por_d'].values())} "
         f"({round(100 * ven['T_A_amplitud_relativa'], 1)}% del primario)", "veredicto": "verde" if ven["T_A_amplitud_relativa"] <= 0.05 else "amarillo"},
        {"id": "T-Q5", "que": "Un solo vecino: RIS frente a RouteViews", "resultado": f"kappa {tra['T_Q5_ris_vs_routeviews']['kappa']}, "
         f"{tra['T_Q5_ris_vs_routeviews']['diferencia_puntos']} puntos", "veredicto": tra["T_Q5_ris_vs_routeviews"]["veredicto"]},
        {"id": "Q4-bis", "que": "País de registro del espacio IPv4", "resultado": f"LACNIC − NRO: {tol['dif_lacnic_vs_nro_pct_espacio_VE']} puntos; "
         f"rejilla: {tol['amplitud_puntos']} puntos", "veredicto": tol["veredicto"]},
        {"id": "Q6", "que": "IPv6", "resultado": v6["semaforo"], "veredicto": "amarillo"},
        {"id": "T-Q7", "que": "Dos codificadores", "resultado": cla["semaforo"], "veredicto": "amarillo"},
        {"id": "T-Q8", "que": "Ciudad del registro", "resultado": f"{ter['cobertura']['pct_dudoso_R']}% vacía o ambigua",
         "veredicto": "rojo" if ter["cobertura"]["se_descarta"] else "verde"},
        {"id": "C1", "que": "Los grandes aparecen", "resultado": "AS8048 y las 10 redes con más espacio, visibles en los dos proyectos",
         "veredicto": "verde" if all([vis["cordura"]["AS8048_visible_ris"], vis["cordura"]["AS8048_visible_routeviews"],
                                      vis["cordura"]["top10_espacio_visibles_en_ambos"]]) else "rojo"},
        {"id": "C2", "que": "Reproducibilidad (3 fotos del corte rehechas de cero)",
         "resultado": None if repro is None else f"{len(repro['json_identicos'])} JSON idénticos; distintos: {repro['json_distintos']}",
         "veredicto": None if repro is None else repro["veredicto"]},
        {"id": "C3", "que": "Prueba hacia atrás (15-jun-2015)", "resultado": f"R {his['prueba_2015']['R_2015']}, V {his['prueba_2015']['V_2015']}; "
         f"visibles no registrados en VE: {his['prueba_2015']['visibles_no_registrados_VE_en_2015']} (cambio de país de registro)", "veredicto": "verde"},
    ]}

    # ---------------------------------------------------------------- fichas por ASN
    vc, ca = leer_data("visibilidad_corte_asn.json"), leer_data("concentracion_asn.json")
    ta, te, cl = leer_data("transito_asn.json"), leer_data("territorio_asn.json"), leer_data("clasificacion_asn.json")
    dias = leer_data("ventana_dias_asn.json")
    anios_vis = leer_data("historia_asn.json")
    dormidos, fuera = set(leer_data("dormidos.json")), set(q4b["solo_fuera_asn"])
    normalizar = import_module("08_territorio").normalizar      # la misma normalización que Q8
    canon = ciudades_canonicas(normalizar)
    reg_txt = {"allocated": "allocated", "assigned": "assigned", "sin_bloques": "sin_bloques"}
    asn = []
    for a in R:
        f, k = fichas[a], str(a)
        ys = anios_vis.get(k, [])
        ciudad = f["ciudad"]
        asn.append({
            "asn": a,
            "fecha_asignacion": f"{f['fecha_asignacion'][:4]}-{f['fecha_asignacion'][4:6]}-{f['fecha_asignacion'][6:]}" if f["fecha_asignacion"] else None,
            "senal_registro": reg_txt[cl[k]["senal_registro"]],
            "sede": {"ciudad": canon.get(normalizar(ciudad), normalizar(ciudad)).title() if ciudad else None, "unidad": te.get(k)},
            "visible_hoy": vc[k]["visible"], "visible_ris": vc[k]["visible_ris"], "visible_routeviews": vc[k]["visible_routeviews"],
            "fraccion_pares": vc[k]["fraccion"],
            "dias_visible_ventana": dias.get(k, 0), "dias_ventana": ven["dias_con_datos"],
            "primera_visibilidad": min(ys) if ys else None, "ultima_visibilidad": max(ys) if ys else None,
            "nunca_vista": a in dormidos,
            "prefijos": {"ipv4": vc[k]["prefijos_v4"], "ipv6": vc[k]["prefijos_v6"]},
            "espacio_ipv4_24": ca[k]["espacio_v4_24"], "anuncia_ipv6": ca[k]["espacio_v6_48"] > 0,
            "ipv4_solo_registrado_fuera_de_ve": a in fuera,
            "vecinos_aguas_arriba": [{"asn": v, "pais": p} for v, p in zip(ta[k]["vecinos_arriba"], ta[k]["vecinos_arriba_pais"])],
            "redes_ve_aguas_abajo": ta[k]["clientes_ve_observados"],
            "tipo_provisional": "presta conectividad a terceros" if (cl[k]["senal_registro"] == "allocated" or cl[k]["asn_ve_aguas_abajo"] > 0)
                                else "sin señal de que preste conectividad a terceros",
        })

    guardar_json("p05_cifras.json", {"corte": CORTE_ISO, "titular": {
        "es": "7 de cada 10 redes propias del internet venezolano nacieron desde 2019",
        "en": "7 in 10 of Venezuela's own internet networks were born in 2019 or later",
        "cifra": "redes_nacidas_desde_2019"}, "cifras": cifras})
    guardar_json("p05_series.json", series)
    guardar_json("p05_validacion.json", val)
    guardar_json("p05_asn.json", {"corte": CORTE_ISO, "nota": "Sin nombres de organizaciones ni de personas (Cambios al plan 2). "
                                  "La sede es la ciudad declarada en el registro, no la cobertura. 'tipo_provisional' es una "
                                  "heurística del registro y de BGP, pendiente de la codificación de dos personas (Q7).",
                                  "redes": asn})
    log(f"09: {len(cifras)} cifras, {len(serie)} años, {len(val['pruebas'])} pruebas, {len(asn)} fichas · "
        f"nacidas desde {DESDE}: {nacidas} de {len(R)}")


if __name__ == "__main__":
    main()
