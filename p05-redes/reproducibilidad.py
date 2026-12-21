"""P05 · Prueba de reproducibilidad (PLAN §5.2).

Se sacan de la caché 3 fotos del corte elegidas al azar (semilla 2026, después de ordenar los colectores),
se vuelven a bajar y procesar desde cero, se rehacen todos los análisis y se comprueba que los JSON de
`output/` salgan idénticos a los de antes.

Las fotos no se borran: se mueven a `data/p05/_repro/respaldo/`, por si hiciera falta volver atrás.

Uso (en orden):
    py -3.11 -P -E p05-redes/reproducibilidad.py preparar    # copia output/ y saca las 3 fotos de la caché
    py -3.11 -P -E p05-redes/02_bgp_visibilidad.py descargar --conjunto corte
    py -3.11 -P -E p05-redes/02_bgp_visibilidad.py revisar --conjunto corte
    (02 analizar, 03 analizar, 04, 05, 06, 07, 08)
    py -3.11 -P -E p05-redes/reproducibilidad.py comparar    # → output/p05_reproducibilidad.json
"""

import json
import shutil
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from comun import DATA, FECHA_CORTE, RIS, ROUTEVIEWS, guardar_json, log  # noqa: E402

AQUI = Path(__file__).resolve().parent
REPRO = DATA / "_repro"
ANTES = REPRO / "output_antes"
RESPALDO = REPRO / "respaldo"
SEMILLA = 2026


def elegidas() -> list[str]:
    cols = sorted(RIS + ROUTEVIEWS)
    rng = np.random.default_rng(SEMILLA)
    return sorted(rng.choice(cols, size=3, replace=False).tolist())


def preparar() -> None:
    shutil.rmtree(ANTES, ignore_errors=True)
    ANTES.mkdir(parents=True)
    for f in (AQUI / "output").glob("*.json"):
        if f.name != "p05_reproducibilidad.json":
            shutil.copy2(f, ANTES / f.name)
    RESPALDO.mkdir(parents=True, exist_ok=True)
    for c in elegidas():
        d = DATA / "bgp" / c / f"{FECHA_CORTE}.0000"
        destino = RESPALDO / c
        shutil.rmtree(destino, ignore_errors=True)
        shutil.move(str(d), str(destino))
        log(f"fuera de la caché: {c} {FECHA_CORTE}")


def comparar() -> None:
    iguales, distintos = [], []
    for f in sorted(ANTES.glob("*.json")):
        nuevo = AQUI / "output" / f.name
        (iguales if nuevo.exists() and nuevo.read_bytes() == f.read_bytes() else distintos).append(f.name)
    res = {"prueba": "PLAN §5.2: 3 fotos del corte fuera de la caché, bajadas y procesadas de nuevo, y todo rehecho",
           "semilla": SEMILLA, "fotos_rehechas": [f"{c} {FECHA_CORTE}.0000" for c in elegidas()],
           "json_identicos": iguales, "json_distintos": distintos,
           "veredicto": "verde" if not distintos else "rojo"}
    guardar_json("p05_reproducibilidad.json", res)
    log(f"reproducibilidad: {len(iguales)} idénticos, distintos: {distintos}")


if __name__ == "__main__":
    {"preparar": preparar, "comparar": comparar}[sys.argv[1]]()
