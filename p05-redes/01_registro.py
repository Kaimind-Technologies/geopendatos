"""P05 · 01 · Registro: el nivel R del embudo y la historia de las asignaciones.

- R al corte (1-dic-2026): ASN con país VE y estado allocated/assigned en
  delegated-lacnic-extended-20261201. Contraste: nro-delegated-stats del mismo día (prueba de
  consistencia: la NRO se arma con los archivos de los registros).
- Historia 2004-2026: la foto del 15 de junio de cada año (archivo diario de LACNIC), para
  reconstruir el stock real de cada año, incluidos los ASN que después se devolvieron.
- Señal de Q7 sin nombres: el estado (allocated/assigned) de los bloques IP de cada
  organización, enlazados por el identificador opaco del archivo extended.
- Ciudad de cada ASN (Q8): lacnic.db (política LAC-2018-3).

Salidas:
    data/p05/registro/asn_ve.json        ficha mínima de cada ASN venezolano (sin nombres)
    data/p05/registro/asn_region.json    ASN de la región (VE, CO, PE, EC, CL, AR, BR) de cualquier año
    output/p05_registro.json             cifras de R, T-R, series y comparación regional

Uso:  py -3.11 -P -E p05-redes/01_registro.py
"""

import datetime as dt
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from comun import (DATA, FECHA_CORTE, LACNIC_DB, LACNIC_STATS, NRO_STATS, PAISES_REGION, abrir, asn_de,
                   descargar, guardar_json, leer_delegated, log, texto)

REG = DATA / "registro"
ANIOS = range(2004, 2027)


def md5_de(url: str) -> str | None:
    try:
        t = texto(url).split()
        return next((x for x in t if len(x) == 32 and all(c in "0123456789abcdef" for c in x.lower())), None)
    except Exception:
        return None


def archivo_historico(anio: int):
    """La foto de delegated-lacnic más cercana al 15 de junio (±3 días)."""
    base = dt.date(anio, 6, 15)
    for d in [0, -1, 1, -2, 2, -3, 3]:
        f = (base + dt.timedelta(days=d)).strftime("%Y%m%d")
        nombre = f"delegated-lacnic-{f}"
        url = f"{LACNIC_STATS}archive/{anio}/{nombre}" if anio < 2026 or f < "20260101" else f"{LACNIC_STATS}archive/{anio}/{nombre}"
        try:
            return descargar(url, REG / "historico" / nombre, md5=md5_de(url + ".md5")), f
        except Exception:
            continue
    raise IOError(f"sin foto cerca del 15-jun-{anio}")


def ciudades_lacnic_db(path) -> dict[int, dict]:
    """aut-num → ciudad y país, de lacnic.db. Se guardan solo esos campos."""
    out, reg = {}, {}
    remarks = Counter()
    with abrir(path, encoding="latin-1") as f:      # lacnic.db viene en Latin-1 (São Paulo, Mérida)
        for linea in f:
            linea = linea.rstrip("\n")
            if not linea.strip():
                if "aut-num" in reg:
                    out[int(reg["aut-num"])] = {"ciudad": reg.get("city", "").strip(), "pais": reg.get("country", "").strip()}
                reg = {}
                continue
            if ":" in linea:
                k, v = linea.split(":", 1)
                if k == "remarks":
                    remarks[v.strip()[:40]] += 1       # solo para revisar su contenido (privacidad)
                else:
                    reg[k] = v.strip()
    if "aut-num" in reg:
        out[int(reg["aut-num"])] = {"ciudad": reg.get("city", "").strip(), "pais": reg.get("country", "").strip()}
    return out, remarks


def main() -> None:
    # ---------------------------------------------------------------- descargas del corte
    ext_url = f"{LACNIC_STATS}delegated-lacnic-extended-{FECHA_CORTE}"
    ext = descargar(ext_url, REG / f"delegated-lacnic-extended-{FECHA_CORTE}", md5=md5_de(ext_url + ".md5"))
    nro_url = f"{NRO_STATS}{FECHA_CORTE}/nro-delegated-stats"
    nro = descargar(nro_url, REG / f"nro-delegated-stats-{FECHA_CORTE}", md5=md5_de(nro_url + ".md5"))
    ldb = descargar(LACNIC_DB, REG / f"lacnic.db-{dt.date.today():%Y%m%d}.gz")
    log("descargas del corte listas")

    filas_ext = leer_delegated(ext)
    lac = asn_de(filas_ext)
    filas_nro = leer_delegated(nro, tipos=("asn",))
    nro_asn = asn_de(filas_nro)
    r_lac = {a for a, d in lac.items() if d["cc"] == "VE"}
    r_nro = {a for a, d in nro_asn.items() if d["cc"] == "VE"}

    # ---------------------------------------------------------------- T-R: LACNIC frente a NRO
    solo_lac, solo_nro = sorted(r_lac - r_nro), sorted(r_nro - r_lac)
    explica = {}
    for a in solo_lac:
        explica[a] = {"en": "solo LACNIC", "nro": nro_asn.get(a)}
    for a in solo_nro:
        explica[a] = {"en": "solo NRO", "lacnic": lac.get(a), "nro": nro_asn[a]}
    tolerancia = max(3, round(0.005 * len(r_lac)))
    t_r = {"lacnic": len(r_lac), "nro": len(r_nro), "en_ambos": len(r_lac & r_nro),
           "solo_lacnic": solo_lac, "solo_nro": solo_nro, "diferencia": len(r_lac ^ r_nro),
           "tolerancia_asn": tolerancia, "dentro_de_tolerancia": len(r_lac ^ r_nro) <= tolerancia,
           "detalle_diferencias": {str(k): v for k, v in explica.items()}}
    log(f"R LACNIC={len(r_lac)} NRO={len(r_nro)} dif={len(r_lac ^ r_nro)}")

    # ---------------------------------------------------------------- organizaciones y estado del registro (Q7)
    orgs_bloques = defaultdict(Counter)
    for r in filas_ext:
        if r["type"] in ("ipv4", "ipv6") and r["status"] in ("allocated", "assigned") and r["opaque_id"]:
            orgs_bloques[r["opaque_id"]][f"{r['type']}_{r['status']}"] += 1
    orgs = {lac[a]["opaque_id"] for a in r_lac}

    def senal_registro(op):
        c = orgs_bloques.get(op, Counter())
        al = c["ipv4_allocated"] + c["ipv6_allocated"]
        asg = c["ipv4_assigned"] + c["ipv6_assigned"]
        if al and not asg:
            return "allocated"
        if asg and not al:
            return "assigned"
        return "mixto" if al and asg else "sin_bloques"

    # ---------------------------------------------------------------- historia (15 de junio de cada año)
    fotos, ve_ever, region_ever = {}, set(r_lac), {a for a, d in lac.items() if d["cc"] in PAISES_REGION}
    region_ever |= {a for a, d in nro_asn.items() if d["cc"] in PAISES_REGION}
    serie = []
    previo = None
    for anio in ANIOS:
        path, fecha = archivo_historico(anio)
        h = asn_de(leer_delegated(path, tipos=("asn",)))
        ve = {a for a, d in h.items() if d["cc"] == "VE"}
        ve_ever |= ve
        region_ever |= {a for a, d in h.items() if d["cc"] in PAISES_REGION}
        por_pais = Counter(d["cc"] for d in h.values() if d["cc"] in PAISES_REGION)
        fila = {"anio": anio, "foto": fecha, "stock_ve": len(ve), "por_pais": dict(sorted(por_pais.items()))}
        if previo is not None:
            fila["nuevas_ve"] = len(ve - previo)
            fila["salieron_ve"] = len(previo - ve)
        serie.append(fila)
        fotos[anio] = sorted(ve)
        previo = ve
        log(f"  {anio} ({fecha}): VE {len(ve)}")

    # ---------------------------------------------------------------- sesgo de supervivencia
    # Asignaciones por año según las fechas del archivo de hoy (solo los vigentes)…
    por_fecha_hoy = Counter(int(lac[a]["date"][:4]) for a in r_lac if lac[a]["date"][:4].isdigit())
    # …frente a las reconstruidas con las fotos (todo ASN visto alguna vez, con su primer año)
    primer_anio = {}
    for anio in ANIOS:
        for a in fotos[anio]:
            primer_anio.setdefault(a, anio)
    devueltos = sorted(set(primer_anio) - r_lac)
    sesgo = {"asn_vistos_alguna_vez_2004_2026": len(primer_anio | {a: None for a in r_lac}),
             "vigentes_al_corte": len(r_lac), "ya_no_figuran": len(devueltos),
             "asignaciones_por_anio_segun_archivo_de_hoy": {str(k): v for k, v in sorted(por_fecha_hoy.items())}}

    # ---------------------------------------------------------------- comparación regional (NRO al corte)
    regional = Counter(d["cc"] for d in nro_asn.values() if d["cc"] in PAISES_REGION)

    # ---------------------------------------------------------------- ciudad (lacnic.db)
    ciudades, remarks = ciudades_lacnic_db(ldb)
    ve_con_ciudad = sum(1 for a in r_lac if ciudades.get(a, {}).get("ciudad"))

    # ---------------------------------------------------------------- fichas mínimas (sin nombres)
    fichas = {}
    for a in sorted(ve_ever):
        d = lac.get(a)
        fichas[a] = {"asn": a, "vigente": a in r_lac, "fecha_asignacion": d["date"] if d else None,
                     "estado_asn": d["status"] if d else None, "org": d["opaque_id"] if d else None,
                     "senal_registro": senal_registro(d["opaque_id"]) if d else None,
                     "ciudad": ciudades.get(a, {}).get("ciudad") or None,
                     "anios_en_registro": [y for y in ANIOS if a in set(fotos[y])]}
    REG.mkdir(parents=True, exist_ok=True)
    (REG / "asn_ve.json").write_text(json.dumps(fichas, ensure_ascii=False), encoding="utf-8")
    (REG / "asn_region.json").write_text(json.dumps(sorted(region_ever)), encoding="utf-8")
    (REG / "fotos_ve.json").write_text(json.dumps({str(k): v for k, v in fotos.items()}), encoding="utf-8")
    (REG / "remarks_revision.json").write_text(json.dumps(remarks.most_common(30), ensure_ascii=False), encoding="utf-8")

    res = {
        "corte": FECHA_CORTE,
        "fuentes": {"lacnic": ext_url, "nro": nro_url, "lacnic_db": LACNIC_DB},
        "R": {"asn": len(r_lac), "organizaciones": len(orgs),
              "por_estado_asn": dict(Counter(lac[a]["status"] for a in r_lac)),
              "por_senal_registro": dict(Counter(senal_registro(lac[a]["opaque_id"]) for a in r_lac))},
        "T_R_lacnic_vs_nro": t_r,
        "serie_registro": serie,
        "sesgo_supervivencia": sesgo,
        "regional_R_nro": dict(sorted(regional.items())),
        "ciudad_lacnic_db": {"asn_ve_con_ciudad": ve_con_ciudad, "asn_ve": len(r_lac),
                             "pct_sin_ciudad": round(100 * (1 - ve_con_ciudad / len(r_lac)), 1)},
        "remarks_lacnic_db": {"lineas": sum(remarks.values()), "usados": False,
                              "nota": "se revisan en data/p05/registro/remarks_revision.json; no se usan"},
        "asn_ve_alguna_vez": len(ve_ever), "asn_region_alguna_vez": len(region_ever),
    }
    guardar_json("p05_registro.json", res)
    log("listo: output/p05_registro.json")


if __name__ == "__main__":
    main()
