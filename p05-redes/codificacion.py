"""P05 · Codificación humana de la muestra de Q7 (cuando vuelvan las planillas).

Entradas (carpeta codificacion/):
    muestra_codificacion_roberto.csv, muestra_codificacion_daniel.csv   llenadas por separado
    clave_estratos.csv                                                   de 07_clasificacion.py
    consenso.csv (opcional)            id,categoria: los desacuerdos resueltos después de conversar

Agrupación declarada antes de ver las respuestas:
    presta internet a terceros = internet fijo, móvil, inalámbrico o satelital, hosting o nube
    acceso a internet (estricto) = internet fijo, móvil, inalámbrico o satelital
    usuario final = empresa, gobierno, academia, banca
    "otro" y "no sé" quedan fuera de las proporciones (se cuentan aparte).

Salidas: output/p05_codificacion.json con
- kappa de Cohen (10 categorías y binaria); T-Q7: verde ≥ 0,60, rojo < 0,40;
- precisión y sensibilidad de la heurística de 07 contra el consenso;
- % de R que presta internet a terceros: estimador estratificado (pesos N_h/N, corrección por
  población finita), IC de Wilson con n efectivo (Kish) y bootstrap estratificado como contraste.

Uso: py -3.11 -P -E p05-redes/codificacion.py
"""

import csv
import json
import math
import sys
from collections import Counter
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from comun import AQUI, SEMILLA, guardar_json, log  # noqa: E402

C = AQUI / "codificacion"
PRESTA = {"internet fijo", "móvil", "inalámbrico o satelital", "hosting o nube"}
ACCESO = {"internet fijo", "móvil", "inalámbrico o satelital"}
USUARIO = {"empresa", "gobierno", "academia", "banca"}
FUERA = {"otro", "no sé"}


def leer(nombre: str) -> dict[int, dict]:
    p = C / nombre
    if not p.exists():
        return {}
    with open(p, encoding="utf-8-sig") as f:
        return {int(r["id"]): r for r in csv.DictReader(f)}


def norm(c: str | None) -> str:
    return " ".join((c or "").strip().lower().split())


def kappa(a: list[str], b: list[str]) -> float | None:
    if not a:
        return None
    cats = sorted(set(a) | set(b))
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    ca, cb = Counter(a), Counter(b)
    pe = sum(ca[c] * cb[c] for c in cats) / n ** 2
    return None if pe == 1 else round((po - pe) / (1 - pe), 3)


def wilson(p: float, n: float, z: float = 1.96) -> list[float]:
    if n <= 0:
        return [float("nan"), float("nan")]
    d = 1 + z ** 2 / n
    c = (p + z ** 2 / (2 * n)) / d
    m = z * math.sqrt(p * (1 - p) / n + z ** 2 / (4 * n ** 2)) / d
    return [round(100 * (c - m), 1), round(100 * (c + m), 1)]


def estratificado(filas: list[dict], grupo: set) -> dict:
    """filas: dict con estrato, N_estrato y categoria (consenso). Excluye 'otro' y 'no sé'."""
    por = {}
    for f in filas:
        e = por.setdefault(f["estrato"], {"N": int(f["N_estrato"]), "y": []})
        if f["categoria"] not in FUERA:
            e["y"].append(f["categoria"] in grupo)
    N = sum(e["N"] for e in por.values())
    sin_datos = [k for k, e in por.items() if not e["y"]]
    p, var = 0.0, 0.0
    for e in por.values():
        if not e["y"]:
            continue
        w, n = e["N"] / N, len(e["y"])
        ph = float(np.mean(e["y"]))
        p += w * ph
        var += w ** 2 * (1 - n / e["N"]) * ph * (1 - ph) / max(n - 1, 1)
    n_ef = p * (1 - p) / var if var > 0 else sum(len(e["y"]) for e in por.values())
    rng = np.random.default_rng(SEMILLA)
    bs = []
    for _ in range(2000):
        q = 0.0
        for e in por.values():
            if e["y"]:
                y = np.array(e["y"])
                q += e["N"] / N * y[rng.integers(0, len(y), len(y))].mean()
        bs.append(100 * q)
    return {"pct": round(100 * p, 1), "ic95_wilson_n_efectivo": wilson(p, n_ef), "n_efectivo": round(n_ef, 1),
            "ic95_bootstrap": [round(float(np.quantile(bs, q)), 1) for q in (0.025, 0.975)],
            "estratos_sin_datos": sin_datos,
            "nota": "Los estratos sin datos no entran: la estimación cubre solo los estratos con codificación." if sin_datos else ""}


def main() -> None:
    clave = leer("clave_estratos.csv")
    rob, dan = leer("muestra_codificacion_roberto.csv"), leer("muestra_codificacion_daniel.csv")
    llenas = [i for i in clave if norm(rob.get(i, {}).get("categoria")) and norm(dan.get(i, {}).get("categoria"))]
    if not llenas:
        guardar_json("p05_codificacion.json", {"estado": "esperando las dos planillas", "semaforo": "amarillo (provisional)"})
        log("codificación: todavía no hay planillas llenas")
        return
    validas = set(PRESTA | USUARIO | FUERA)
    raras = sorted({norm(x[i]["categoria"]) for x in (rob, dan) for i in llenas} - validas)
    if raras:
        raise SystemExit(f"categorías fuera de la lista (ver codificacion/categorias.json): {raras}")

    a = [norm(rob[i]["categoria"]) for i in llenas]
    b = [norm(dan[i]["categoria"]) for i in llenas]
    binar = lambda c: "presta" if c in PRESTA else ("usuario" if c in USUARIO else "fuera")
    k10, k2 = kappa(a, b), kappa([binar(x) for x in a], [binar(x) for x in b])
    res = {"filas_con_las_dos_codificaciones": len(llenas), "muestra": len(clave),
           "kappa_10_categorias": k10, "kappa_binaria_presta_vs_usuario": k2,
           "acuerdo_bruto_pct": round(100 * sum(x == y for x, y in zip(a, b)) / len(a), 1),
           "T_Q7": "verde" if k10 is not None and k10 >= 0.6 else ("rojo" if k10 is None or k10 < 0.4 else "amarillo")}

    # ---------------------------------------------------------------- consenso
    cons_extra = {i: norm(r["categoria"]) for i, r in leer("consenso.csv").items()}
    filas, pendientes = [], []
    for i, x, y in zip(llenas, a, b):
        c = x if x == y else cons_extra.get(i)
        if c is None:
            pendientes.append(i)
            continue
        filas.append({"id": i, "estrato": clave[i]["estrato"], "N_estrato": clave[i]["N_estrato"], "categoria": c,
                      "heuristica": clave[i]["heuristica_presta_internet"] == "1"})
    res["desacuerdos_sin_resolver"] = pendientes
    res["consenso_por_categoria"] = dict(Counter(f["categoria"] for f in filas))

    # ---------------------------------------------------------------- heurística frente al consenso
    ev = [f for f in filas if f["categoria"] not in FUERA]
    vp = sum(f["heuristica"] and f["categoria"] in PRESTA for f in ev)
    fp = sum(f["heuristica"] and f["categoria"] not in PRESTA for f in ev)
    fn = sum(not f["heuristica"] and f["categoria"] in PRESTA for f in ev)
    vn = len(ev) - vp - fp - fn
    res["heuristica_vs_consenso"] = {"vp": vp, "fp": fp, "fn": fn, "vn": vn,
                                     "precision": round(vp / (vp + fp), 3) if vp + fp else None,
                                     "sensibilidad": round(vp / (vp + fn), 3) if vp + fn else None,
                                     "especificidad": round(vn / (vn + fp), 3) if vn + fp else None}
    res["estimacion_R"] = {"presta_internet_a_terceros": estratificado(filas, PRESTA),
                           "acceso_a_internet_estricto": estratificado(filas, ACCESO)}
    guardar_json("p05_codificacion.json", res)
    log(f"codificación: kappa {k10} (binaria {k2}) · {res['T_Q7']} · presta {res['estimacion_R']['presta_internet_a_terceros']['pct']}%")


if __name__ == "__main__":
    main()
