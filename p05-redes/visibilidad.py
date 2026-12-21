"""P05 · Funciones de visibilidad en BGP, compartidas por 02 (corte y ventana), 03 (historia),
04 (concentración), 05 (tránsito) y 06 (IPv6).

Definiciones (PLAN_ANALISIS.md §1-§2):
- Par con tabla completa: anuncia ≥ θ del máximo de prefijos de su colector (θ = 0,9; 0,8 y 0,95 de
  sensibilidad), por familia (IPv4 e IPv6 por separado).
- Un mismo router (peer_ip) que conversa con dos colectores cuenta una sola vez (se queda en el primero
  en orden alfabético del colector).
- Fracción de visibilidad de un ASN de origen: por familia, la fracción de pares con tabla completa de
  esa familia que ven al menos un prefijo válido suyo. Se toma la mayor de las dos familias.
- Visible con umbral k: fracción ≥ k ("1par": al menos un par con tabla completa).
- Prefijo válido: ≤ /24 (IPv4) o ≤ /48 (IPv6), no es la ruta por defecto, no es bogon (bloques de uso
  especial de IANA no alcanzables globalmente, e IPv6 fuera de 2000::/3), origen no es AS_SET ni ASN
  de uso especial (ya filtrado en comun.procesar_mrt).
"""

import csv
import io
import ipaddress
import json
import re
from functools import lru_cache
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

from comun import ASN_ESPECIALES, DATA, RIS, SEMILLA, carpeta_bgp, descargar

K_GRID = ["1par", 0.05, 0.10, 0.25, 0.50]
K_PRIMARIO = 0.10
THETA_GRID = [0.80, 0.90, 0.95]
THETA_PRIMARIO = 0.90


def proyecto_de(colector: str) -> str:
    return "RIS" if colector.startswith("rrc") else "RouteViews"


@lru_cache(maxsize=1)
def bogons() -> tuple:
    redes = []
    for fam, url in [("4", "https://www.iana.org/assignments/iana-ipv4-special-registry/iana-ipv4-special-registry-1.csv"),
                     ("6", "https://www.iana.org/assignments/iana-ipv6-special-registry/iana-ipv6-special-registry-1.csv")]:
        p = descargar(url, DATA / "iana" / f"special-ipv{fam}.csv")
        for fila in csv.DictReader(io.StringIO(p.read_text(encoding="utf-8"))):
            # la celda puede traer notas ("192.0.0.0/24 [2]") o varios bloques separados por coma
            bloques = re.findall(r"[0-9A-Fa-f:.]+/\d+", fila["Address Block"])
            if fila.get("Globally Reachable", "").startswith("False"):
                for b in bloques:
                    if b == "2001::/23":              # contiene asignaciones alcanzables (TEREDO, AMT...)
                        continue
                    redes.append(ipaddress.ip_network(b, strict=False))
    return tuple(redes)


def es_bogon(prefijo: str) -> bool:
    n = ipaddress.ip_network(prefijo, strict=False)
    if n.version == 6 and not n.subnet_of(ipaddress.ip_network("2000::/3")):
        return True
    return any(n.version == b.version and n.subnet_of(b) for b in bogons())


def limpiar_camino(path: str) -> list[int] | None:
    """Camino de AS sin prepending ni ASN de uso especial. None si tiene AS_SET."""
    if "{" in path:
        return None
    out = []
    for t in path.split():
        a = int(t)
        if any(x <= a <= y for x, y in ASN_ESPECIALES):
            continue
        if not out or out[-1] != a:
            out.append(a)
    return out


def _incompletas() -> set[str]:
    """Fotos del corte y de la ventana que siguen incompletas después de volver a bajarlas
    (`02_bgp_visibilidad.py revisar`, Cambios al plan 14): cuentan como faltantes."""
    import json
    from comun import DATA
    out = set()
    for conj in ("corte", "ventana"):
        f = DATA / "registro" / f"completitud_{conj}.json"
        if f.exists():
            out |= set(json.loads(f.read_text(encoding="utf-8"))["incompletas"])
    return out


def cargar(colectores: list[str], fecha: str, hora: str = "0000") -> tuple[pd.DataFrame, pd.DataFrame, list[str]]:
    """Pares y rutas venezolanas de una foto. Devuelve (pares, ve, colectores_faltantes)."""
    pares, ve, faltan = [], [], []
    incompletas = _incompletas()
    con = duckdb.connect()
    for c in sorted(colectores):
        d = carpeta_bgp(c, fecha, hora)
        if not (d / "ok.json").exists() or f"{c} {fecha}.{hora}" in incompletas:
            faltan.append(c)            # sin descargar, o cortada de origen (Cambios al plan 14)
            continue
        p = con.execute(f"SELECT * FROM '{(d / 'pares.parquet').as_posix()}'").df()
        v = con.execute(f"SELECT * FROM '{(d / 've.parquet').as_posix()}'").df()
        p["colector"], v["colector"] = c, c
        pares.append(p)
        ve.append(v)
    con.close()
    if not pares:
        return pd.DataFrame(), pd.DataFrame(), faltan
    pares, ve = pd.concat(pares, ignore_index=True), pd.concat(ve, ignore_index=True)
    # un router en dos colectores cuenta una vez: se queda con el primer colector (orden alfabético)
    primero = pares.groupby("peer_ip")["colector"].min()
    pares = pares[pares["colector"] == pares["peer_ip"].map(primero)]
    ve = ve[ve["colector"] == ve["peer_ip"].map(primero)]
    # rutas válidas
    ve = ve.copy()
    ve["afi"] = np.where(ve["prefix"].str.contains(":"), 6, 4)
    ve["origen"] = ve["as_path"].str.split().str[-1].astype("int64")
    bog = {p: es_bogon(p) for p in ve["prefix"].unique()}
    ve = ve[~ve["prefix"].map(bog)]
    return pares, ve, faltan


def tabla_completa(pares: pd.DataFrame, theta: float) -> pd.DataFrame:
    """Pares con tabla completa, por familia: n ≥ θ × máximo de su colector."""
    mx = pares.groupby(["colector", "afi"])["n"].transform("max")
    ft = pares[pares["n"] >= theta * mx][["colector", "peer_ip", "peer_asn", "afi", "n"]]
    return ft.sort_values(["afi", "colector", "peer_ip"]).reset_index(drop=True)


def matrices(ve: pd.DataFrame, ft: pd.DataFrame, origenes: list[int]) -> dict:
    """Por familia: matriz booleana origen × par con tabla completa (ve al menos un prefijo)."""
    out = {}
    idx_o = {o: i for i, o in enumerate(origenes)}
    for afi in (4, 6):
        peers = ft[ft["afi"] == afi][["colector", "peer_ip"]].drop_duplicates()
        peers = peers.sort_values(["colector", "peer_ip"]).reset_index(drop=True)
        idx_p = {p: j for j, p in enumerate(peers["peer_ip"])}
        m = np.zeros((len(origenes), len(peers)), dtype=bool)
        sub = ve[(ve["afi"] == afi) & ve["peer_ip"].isin(idx_p) & ve["origen"].isin(idx_o)][["origen", "peer_ip"]].drop_duplicates()
        # dtype explícito: si `sub` está vacío (p. ej. 2006 sin pares IPv6), pandas devuelve float y numpy
        # no acepta índices float
        m[sub["origen"].map(idx_o).to_numpy(dtype=np.int64), sub["peer_ip"].map(idx_p).to_numpy(dtype=np.int64)] = True
        out[afi] = {"m": m, "peers": peers}
    return out


def visibles(mats: dict, k, columnas: dict | None = None) -> np.ndarray:
    """Vector booleano por origen: visible con el umbral k (fracción o '1par')."""
    frac = []
    for afi in (4, 6):
        m = mats[afi]["m"]
        if columnas is not None:
            m = m[:, columnas[afi]]
        if m.shape[1] == 0:
            frac.append(np.zeros(m.shape[0]))
            continue
        frac.append(m.sum(1) / m.shape[1] if k != "1par" else m.any(1).astype(float))
    f = np.maximum(frac[0], frac[1])
    return f > 0 if k == "1par" else f >= k


def fraccion(mats: dict) -> np.ndarray:
    fr = [mats[a]["m"].mean(1) if mats[a]["m"].shape[1] else np.zeros(mats[a]["m"].shape[0]) for a in (4, 6)]
    return np.maximum(fr[0], fr[1])


def bootstrap_pares(mats: dict, k, B: int = 2000, semilla: int = SEMILLA) -> np.ndarray:
    """V con los pares remuestreados con reposición (cada familia por separado)."""
    rng = np.random.default_rng(semilla)
    n = {a: mats[a]["m"].shape[1] for a in (4, 6)}
    return np.array([visibles(mats, k, {a: rng.integers(0, n[a], n[a]) for a in (4, 6)}).sum() for _ in range(B)])


def bootstrap_pares_matriz(mats: dict, k, B: int = 2000, semilla: int = SEMILLA) -> np.ndarray:
    """Igual que bootstrap_pares (mismas réplicas, misma semilla), pero devuelve qué origen es visible
    en cada réplica (B × orígenes). Sirve para el intervalo de los dormidos."""
    rng = np.random.default_rng(semilla)
    n = {a: mats[a]["m"].shape[1] for a in (4, 6)}
    return np.array([visibles(mats, k, {a: rng.integers(0, n[a], n[a]) for a in (4, 6)}) for _ in range(B)])


def bootstrap_colectores(mats: dict, k, B: int = 2000, semilla: int = SEMILLA) -> np.ndarray:
    """V remuestreando colectores enteros (conglomerados)."""
    rng = np.random.default_rng(semilla)
    cols = sorted(set(mats[4]["peers"]["colector"]) | set(mats[6]["peers"]["colector"]))
    pos = {a: {c: np.flatnonzero(mats[a]["peers"]["colector"].to_numpy() == c) for c in cols} for a in (4, 6)}
    out = []
    for _ in range(B):
        elegidos = rng.choice(cols, size=len(cols), replace=True)
        colsel = {a: np.concatenate([pos[a][c] for c in elegidos]).astype(int) for a in (4, 6)}
        out.append(visibles(mats, k, colsel).sum())
    return np.array(out)


def espacio_v4(prefijos: list[str]) -> int:
    """Equivalentes /24 del espacio IPv4 (unión, sin doble conteo)."""
    redes = [ipaddress.ip_network(p) for p in prefijos if ":" not in p]
    return int(sum(2 ** (24 - n.prefixlen) for n in ipaddress.collapse_addresses(redes)))


def espacio_v6(prefijos: list[str]) -> int:
    """Equivalentes /48 del espacio IPv6 (unión)."""
    redes = [ipaddress.ip_network(p) for p in prefijos if ":" in p]
    return int(sum(2 ** (48 - n.prefixlen) for n in ipaddress.collapse_addresses(redes)))


def propio(prefijos, familia: int, intervalos: list[tuple[int, int]] | None = None) -> dict[str, int]:
    """Espacio PROPIO de cada prefijo (regla del más específico): sus unidades (/24 en IPv4, /48 en
    IPv6) que no cubre otro prefijo más específico del conjunto. Exacto y sin enumerar unidades:
    como los CIDR solo se anidan o son disjuntos, propio(p) = tamaño(p) − Σ tamaño(hijos directos).
    `intervalos`: opcional, [ini, fin) en unidades; solo se cuenta lo que cae adentro (sensibilidad)."""
    unidad, bits = (24, 32) if familia == 4 else (48, 128)
    if intervalos:
        ivs = sorted(intervalos)
        fus = [list(ivs[0])]
        for a, b in ivs[1:]:                       # fusionar solapados
            if a <= fus[-1][1]:
                fus[-1][1] = max(fus[-1][1], b)
            else:
                fus.append([a, b])
        ini_i = np.array([a for a, _ in fus], dtype=np.int64)
        fin_i = [b for _, b in fus]
        acum = np.concatenate([[0], np.cumsum([b - a for a, b in fus])]).astype(np.int64)

        def medida(a: int, b: int) -> int:        # unidades de [a, b) dentro de los intervalos
            def hasta(x):
                i = int(np.searchsorted(ini_i, x, side="right")) - 1
                return 0 if i < 0 else int(acum[i]) + min(x, fin_i[i]) - int(ini_i[i])
            return int(hasta(b) - hasta(a))
    else:
        def medida(a: int, b: int) -> int:
            return b - a
    redes = []
    for p in prefijos:
        n = ipaddress.ip_network(p)
        if n.prefixlen > unidad:
            continue
        ini = int(n.network_address) >> (bits - unidad)
        redes.append((ini, -(ini + (1 << (unidad - n.prefixlen))), p))
    redes.sort()                                    # por inicio; a igual inicio, el más grande primero
    own, pila = {}, []
    for ini, menos_fin, p in redes:
        fin = -menos_fin
        while pila and pila[-1][1] <= ini:
            pila.pop()
        m = medida(ini, fin)
        if pila:
            own[pila[-1][2]] -= m                   # el tope de la pila es el padre directo
        own[p] = m
        pila.append((ini, fin, p))
    return own


def ic(x: np.ndarray, nivel: float = 0.95) -> list[float]:
    a = (1 - nivel) / 2
    return [float(np.quantile(x, a)), float(np.quantile(x, 1 - a))]
