"""P05 · 07 · ¿Qué tipo de redes son? (Q7) — señales sin nombres y muestra para codificar.

Señales limpias (PLAN §3 Q7):
- estado del registro de la organización (allocated = miembro proveedor; assigned = usuario final;
  sin_bloques = la organización no tiene bloques IP propios en el archivo extended);
- rol en BGP: ¿tiene ASN venezolanos aguas abajo? (de 05_transito);
- tamaño: espacio IPv4 anunciado (de 04_concentracion).

Heurística provisional (se mide contra la codificación humana en codificacion.py):
    "presta internet a terceros" si allocated o si tiene al menos un ASN venezolano aguas abajo.

Muestra (n = 72 = 8 estratos × 9):
- Ajuste documentado: el registro trae 3 estados, no 2. Los estratos usan "allocated" frente a
  "otro" (assigned + sin_bloques) × tamaño (terciles de espacio anunciado entre los visibles, más
  "no visible").
- Si un estrato tiene menos de 9 ASN, entran todos y se informa.
- Orden por ASN, semilla 2026, un generador para todos los estratos en orden fijo.
- Dos copias idénticas de la planilla (una por codificador) para que las respuestas sean
  independientes; la clave de estratos queda aparte (los codificadores no ven las señales).

Salidas:
    output/p05_clasificacion.json
    codificacion/muestra_codificacion_roberto.csv, codificacion/muestra_codificacion_daniel.csv
    codificacion/clave_estratos.csv   (no se entrega a los codificadores)

Uso: py -3.11 -P -E p05-redes/07_clasificacion.py   (después de 02 analizar, 04 y 05)
"""

import csv
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from comun import AQUI, DATA, SEMILLA, guardar_json, log  # noqa: E402

POR_ESTRATO = 9
CARPETA = AQUI / "codificacion"
CATEGORIAS = ["internet fijo", "móvil", "inalámbrico o satelital", "hosting o nube", "empresa", "gobierno",
              "academia", "banca", "otro", "no sé"]


def heuristica(senal: str, clientes: int) -> bool:
    return senal == "allocated" or clientes > 0


def main() -> None:
    fichas = {int(k): v for k, v in json.loads((DATA / "registro" / "asn_ve.json").read_text(encoding="utf-8")).items()}
    vis = {int(k): v for k, v in json.loads((DATA / "visibilidad_corte_asn.json").read_text()).items()}
    esp = {int(k): v for k, v in json.loads((DATA / "concentracion_asn.json").read_text()).items()}
    tra = {int(k): v for k, v in json.loads((DATA / "transito_asn.json").read_text()).items()}
    R = sorted(a for a, f in fichas.items() if f["vigente"])
    V = [a for a in R if vis[a]["visible"]]

    # ---------------------------------------------------------------- tamaño: terciles entre los visibles
    # Por rango (no por valor), para que los empates en cero no vacíen un tercil.
    orden = sorted(V, key=lambda a: (esp[a]["espacio_v4_24"], esp[a]["espacio_v6_48"], a))
    tercil = {a: f"T{1 + (3 * i) // len(orden)}" for i, a in enumerate(orden)}
    cortes = {t: [min(esp[a]["espacio_v4_24"] for a in orden if tercil[a] == t),
                  max(esp[a]["espacio_v4_24"] for a in orden if tercil[a] == t)] for t in ("T1", "T2", "T3")}

    def estrato(a: int) -> str:
        reg = "allocated" if fichas[a]["senal_registro"] == "allocated" else "otro"
        return f"{reg}|{tercil.get(a, 'no_visible')}"

    clientes = {a: tra.get(a, {}).get("clientes_ve_observados", 0) for a in R}
    h = {a: heuristica(fichas[a]["senal_registro"], clientes[a]) for a in R}

    # ---------------------------------------------------------------- señales (sin nombres)
    res = {"R": len(R), "V": len(V),
           "por_senal_registro": dict(Counter(fichas[a]["senal_registro"] for a in R)),
           "por_senal_registro_V": dict(Counter(fichas[a]["senal_registro"] for a in V)),
           "con_asn_ve_aguas_abajo": sum(1 for a in R if clientes[a] > 0),
           "heuristica": {"regla": "presta internet a terceros si allocated o si tiene ASN venezolanos aguas abajo",
                          "R_positivos": sum(h.values()), "pct_R": round(100 * sum(h.values()) / len(R), 1),
                          "V_positivos": sum(h[a] for a in V), "pct_V": round(100 * sum(h[a] for a in V) / len(V), 1)},
           "cruce_senal_x_aguas_abajo": {f"{s}|{'con' if c else 'sin'}_clientes": n for (s, c), n in
                                         sorted(Counter((fichas[a]["senal_registro"], clientes[a] > 0) for a in R).items())},
           "terciles_espacio_v4_24": cortes,
           "semaforo": "amarillo (provisional hasta que vuelva la codificación de dos personas)"}

    # ---------------------------------------------------------------- muestra estratificada
    rng = np.random.default_rng(SEMILLA)
    estratos = [f"{r}|{t}" for r in ("allocated", "otro") for t in ("T1", "T2", "T3", "no_visible")]
    poblacion = {e: sorted(a for a in R if estrato(a) == e) for e in estratos}
    muestra = []
    for e in estratos:
        pob = poblacion[e]
        n = min(POR_ESTRATO, len(pob))
        elegidos = sorted(rng.choice(pob, size=n, replace=False).tolist()) if n else []
        muestra += [(e, a) for a in elegidos]
    res["muestra"] = {"n": len(muestra), "por_estrato": {e: {"N": len(poblacion[e]), "n": sum(1 for x, _ in muestra if x == e)}
                                                         for e in estratos},
                      "estratos_incompletos": [e for e in estratos if len(poblacion[e]) < POR_ESTRATO],
                      "semilla": SEMILLA}

    # Las planillas van en orden aleatorio (no por estrato) para no sugerir grupos al codificador.
    orden_planilla = rng.permutation(len(muestra))
    CARPETA.mkdir(exist_ok=True)
    for quien in ("roberto", "daniel"):
        with open(CARPETA / f"muestra_codificacion_{quien}.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["id", "asn", "categoria", "seguridad_1a3", "nota"])
            for i, j in enumerate(orden_planilla, 1):
                w.writerow([i, muestra[j][1], "", "", ""])
    with open(CARPETA / "clave_estratos.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "asn", "estrato", "N_estrato", "n_estrato", "senal_registro", "visible", "espacio_v4_24",
                    "asn_ve_aguas_abajo", "heuristica_presta_internet"])
        for i, j in enumerate(orden_planilla, 1):
            e, a = muestra[j]
            w.writerow([i, a, e, len(poblacion[e]), res["muestra"]["por_estrato"][e]["n"], fichas[a]["senal_registro"],
                        int(vis[a]["visible"]), esp[a]["espacio_v4_24"], clientes[a], int(h[a])])
    (CARPETA / "categorias.json").write_text(json.dumps(CATEGORIAS, ensure_ascii=False, indent=1), encoding="utf-8")

    # señales por ASN (para la API: sin nombres, sin categoría humana hasta que pase T-Q7)
    (DATA / "clasificacion_asn.json").write_text(json.dumps(
        {a: {"senal_registro": fichas[a]["senal_registro"], "asn_ve_aguas_abajo": clientes[a],
             "tercil_espacio": tercil.get(a)} for a in R}), encoding="utf-8")
    guardar_json("p05_clasificacion.json", res)
    log(f"Q7: heurística {res['heuristica']['pct_R']}% de R · muestra n={len(muestra)} · incompletos {res['muestra']['estratos_incompletos']}")


if __name__ == "__main__":
    main()
