"""P05 · Utilidades compartidas: rutas, descargas con caché, registros de LACNIC/NRO, limpieza
según IANA, lectura de nuestra API v0 y procesamiento de volcados MRT (BGP).

Reglas (ver PLAN_ANALISIS.md):
- Toda descarga tiene caché por archivo, reintentos con espera creciente y retoma (Range).
- User-Agent genérico, sin correos.
- Nada de RDAP: no se guardan datos personales.
"""

import gzip
import hashlib
import json
import os
import random
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

# Con `py -3.11 -P -E`, -E ignora PYTHONIOENCODING: la consola o el log quedarían en cp1252 y
# fallarían con tildes o flechas. Se fija UTF-8 aquí.
for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

ROOT = Path(__file__).resolve().parents[1]
AQUI = Path(__file__).resolve().parent
OUT = AQUI / "output"
DATA = ROOT / "data" / "p05"
UA = "kaimind-venezuela-datos-abiertos"
SEMILLA = 2026

API_V0 = "https://geopendatos.kaimindconsulting.com/api/v0/"
API_LOCAL = ROOT / "web" / "public" / "api" / "v0"

LACNIC_STATS = "https://ftp.lacnic.net/pub/stats/lacnic/"
NRO_STATS = "https://ftp.ripe.net/pub/stats/ripencc/nro-stats/"
LACNIC_DB = "https://ftp.lacnic.net/lacnic/dbase/lacnic.db.gz"

FECHA_CORTE = "20261201"
PAISES_REGION = ["VE", "CO", "PE", "EC", "CL", "AR", "BR"]

# Colectores pre-registrados (PLAN §1; route-views.chile → route-views.peru, Cambios al plan 6)
RIS = ["rrc00", "rrc25", "rrc24", "rrc15", "rrc16"]
ROUTEVIEWS = ["route-views2", "route-views3", "route-views.saopaulo", "route-views.peru", "route-views.flix"]
VENTANA = ["rrc00", "rrc24", "route-views2", "route-views.flix"]
HISTORIA = ["rrc00", "route-views2"]

# ASN de uso especial (registro de IANA, CC0) y el bloque reservado 65552-131071 del registro
# principal de números de AS. AS112 es un ASN operativo real: no se elimina.
ASN_ESPECIALES = [(0, 0), (23456, 23456), (64496, 131071), (4200000000, 4294967295)]


def log(*a) -> None:
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def proyecto(asn: int) -> bool:
    return any(a <= asn <= b for a, b in ASN_ESPECIALES)


# ------------------------------------------------------------------ descargas
def descargar(url: str, destino: Path, intentos: int = 10, md5: str | None = None) -> Path:
    """Descarga con caché (si el archivo existe completo, no hace nada), retoma con Range y
    reintenta con espera creciente. Escribe primero en .part y renombra al terminar."""
    destino = Path(destino)
    if destino.exists() and destino.stat().st_size > 0:
        return destino
    destino.parent.mkdir(parents=True, exist_ok=True)
    parcial = destino.with_name(destino.name + ".part")
    for i in range(intentos):
        hecho = parcial.stat().st_size if parcial.exists() else 0
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        if hecho:
            req.add_header("Range", f"bytes={hecho}-")
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                if hecho and r.status != 206:      # el servidor no retoma: empezar de nuevo
                    hecho = 0
                total = None                        # tamaño completo que anuncia el servidor
                cr = r.headers.get("Content-Range") or ""
                if r.status == 206 and cr.rsplit("/", 1)[-1].isdigit():
                    total = int(cr.rsplit("/", 1)[-1])
                elif (r.headers.get("Content-Length") or "").isdigit():
                    total = hecho + int(r.headers["Content-Length"])
                with open(parcial, "ab" if hecho else "wb") as f:
                    while chunk := r.read(1 << 20):
                        f.write(chunk)
            # http.client no avisa si el servidor corta antes de tiempo: read() devuelve b"" y la
            # descarga parecería completa (así se cortaron rrc15 del corte y rrc00 del 15-jun-2026;
            # PLAN, Cambios al plan 14). Se compara con el tamaño anunciado y, si falta, se retoma.
            tam = parcial.stat().st_size
            if total is not None and tam != total:
                raise IOError(f"descarga incompleta: {tam} de {total} bytes")
            if md5:
                h = hashlib.md5(parcial.read_bytes()).hexdigest()
                if h != md5:
                    parcial.unlink()
                    raise IOError(f"md5 distinto en {url}")
            os.replace(parcial, destino)
            return destino
        except urllib.error.HTTPError as e:
            if e.code in (404, 410):
                raise
            if e.code == 416:                       # ya estaba completo
                os.replace(parcial, destino)
                return destino
            espera = min(300, 5 * 2 ** i) + random.random()
            log(f"  HTTP {e.code} en {url}; reintento {i + 1}/{intentos} en {espera:.0f} s")
            time.sleep(espera)
        except Exception as e:                      # cortes de red, resets
            espera = min(300, 5 * 2 ** i) + random.random()
            log(f"  {type(e).__name__} en {url}; reintento {i + 1}/{intentos} en {espera:.0f} s")
            time.sleep(espera)
    raise IOError(f"no se pudo descargar {url}")


def texto(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    for i in range(6):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read().decode("utf-8", "replace")
        except Exception:
            time.sleep(min(120, 5 * 2 ** i))
    raise IOError(url)


def abrir(path: Path, encoding: str = "utf-8"):
    path = Path(path)
    return gzip.open(path, "rt", encoding=encoding, errors="replace") if path.suffix == ".gz" else open(path, encoding=encoding, errors="replace")


# ------------------------------------------------------------------ registros (delegated)
def leer_delegated(path: Path, tipos=("asn", "ipv4", "ipv6")) -> list[dict]:
    """Lee un archivo delegated (formato RIR, normal o extended). Devuelve dicts con
    registry, cc, type, start, value, date, status y, si existe, opaque_id."""
    filas = []
    with abrir(path) as f:
        for linea in f:
            if not linea.strip() or linea.startswith("#"):
                continue
            p = linea.rstrip("\n").split("|")
            if len(p) < 7 or p[1] == "*" or p[-1] == "summary" or p[2] not in tipos:
                continue
            if p[0].replace(".", "").isdigit():      # línea de versión
                continue
            filas.append({"registry": p[0], "cc": p[1], "type": p[2], "start": p[3], "value": int(p[4]),
                          "date": p[5], "status": p[6], "opaque_id": p[7] if len(p) > 7 else None})
    return filas


def asn_de(filas: list[dict], estados=("allocated", "assigned")) -> dict[int, dict]:
    """ASN individuales (expande los rangos start/value) con su país, fecha y estado."""
    out = {}
    for r in filas:
        if r["type"] != "asn" or r["status"] not in estados:
            continue
        s = r["start"]
        if "." in s:                                 # notación asdot de los archivos de 2007-2009 (RFC 5396)
            alto, bajo = s.split(".")
            a0 = int(alto) * 65536 + int(bajo)
        else:
            a0 = int(s)
        for a in range(a0, a0 + r["value"]):
            out[a] = {"cc": r["cc"], "date": r["date"], "status": r["status"], "opaque_id": r["opaque_id"],
                      "registry": r["registry"]}
    return out


# ------------------------------------------------------------------ nuestra API v0
def api_v0(nombre: str) -> tuple[object, str]:
    """Lee un recurso de la API v0 publicada; si no responde, la copia del repo.
    Devuelve (datos, origen) y avisa si la publicada difiere de la del repo."""
    local = json.loads((API_LOCAL / nombre).read_text(encoding="utf-8"))
    try:
        pub = json.loads(texto(API_V0 + nombre))
        if pub != local:
            log(f"AVISO: {nombre} publicado difiere de la copia del repo; se usa el publicado")
        return pub, API_V0 + nombre
    except Exception:
        return local, f"web/public/api/v0/{nombre} (la API publicada no respondió)"


def guardar_json(nombre: str, datos: object) -> Path:
    OUT.mkdir(exist_ok=True)
    p = OUT / nombre
    p.write_text(json.dumps(datos, ensure_ascii=False, indent=1, sort_keys=False) + "\n", encoding="utf-8")
    return p


# ------------------------------------------------------------------ MRT (BGP)
def url_rib(colector: str, fecha: str, hora: str = "0000") -> str:
    """URL del volcado de tabla completa de un colector a una fecha (AAAAMMDD) y hora (HHMM)."""
    a, m = fecha[:4], fecha[4:6]
    if colector.startswith("rrc"):
        return f"https://data.ris.ripe.net/{colector}/{a}.{m}/bview.{fecha}.{hora}.gz"
    pref = "" if colector == "route-views2" else f"{colector}/"
    return f"https://archive.routeviews.org/{pref}bgpdata/{a}.{m}/RIBS/rib.{fecha}.{hora}.bz2"


def procesar_mrt(archivo: Path, destino: Path, ve: set[int], region: set[int], lotes: int = 250_000) -> dict:
    """Lee un volcado MRT en flujo y guarda, en `destino` (carpeta), tres parquet chicos:

    - pares.parquet:   peer_ip, peer_asn, afi, n         rutas válidas por par (para "tabla completa")
    - region.parquet:  peer_ip, origen, afi, n           origen en ASN de la región (VE, CO, PE, EC, CL, AR, BR)
    - ve.parquet:      peer_ip, peer_asn, prefix, as_path  rutas con origen venezolano (todas las épocas)

    Ruta válida: no es la ruta por defecto, el prefijo no es más específico que /24 (IPv4) o /48
    (IPv6), el origen no es un AS_SET ni un ASN de uso especial (IANA). Los bogons se filtran
    después, sobre ve.parquet. Al terminar escribe `destino/ok.json` con los totales.
    """
    import duckdb
    import pyarrow as pa
    import pybgpkit_parser as bgp

    destino.mkdir(parents=True, exist_ok=True)
    tmp = destino / "_trabajo.duckdb"
    # Un corte a mitad (reinicio, falta de memoria) deja la base y su WAL: se borran los dos,
    # para que DuckDB no intente reproducir un WAL viejo sobre una base nueva.
    for viejo in (tmp, tmp.with_name(tmp.name + ".wal")):
        viejo.unlink(missing_ok=True)
    con = duckdb.connect(str(tmp))
    con.execute("SET memory_limit='700MB'; SET threads=2")
    con.execute(f"SET temp_directory='{(destino / '_tmp').as_posix()}'")
    con.execute("CREATE TABLE ve_asn (a UBIGINT); CREATE TABLE reg_asn (a UBIGINT)")
    con.executemany("INSERT INTO ve_asn VALUES (?)", [(a,) for a in sorted(ve)])
    con.executemany("INSERT INTO reg_asn VALUES (?)", [(a,) for a in sorted(region)])
    esp = " OR ".join(f"(o BETWEEN {a} AND {b})" for a, b in ASN_ESPECIALES)
    con.execute("CREATE TABLE pares (peer_ip VARCHAR, peer_asn UBIGINT, afi TINYINT, n UBIGINT)")
    con.execute("CREATE TABLE reg (peer_ip VARCHAR, origen UBIGINT, afi TINYINT, n UBIGINT)")
    con.execute("CREATE TABLE ve (peer_ip VARCHAR, peer_asn UBIGINT, prefix VARCHAR, as_path VARCHAR)")
    filas = 0
    t0 = time.time()
    parser = bgp.Parser(url=str(archivo))
    for lote in parser.iter_tuple_batches(["peer_ip", "peer_asn", "prefix", "as_path"], lotes):
        if not lote:
            continue
        ip, pasn, pfx, path = zip(*lote)
        b = pa.table({"peer_ip": pa.array(ip, pa.string()), "peer_asn": pa.array(pasn, pa.uint64()),
                      "prefix": pa.array(pfx, pa.string()), "as_path": pa.array(path, pa.string())})
        con.register("b", b)
        con.execute(f"""
            CREATE OR REPLACE TEMP TABLE v AS
            WITH x AS (
              SELECT peer_ip, peer_asn, prefix, as_path,
                     CASE WHEN contains(prefix, ':') THEN 6 ELSE 4 END AS afi,
                     TRY_CAST(split_part(prefix, '/', 2) AS INTEGER) AS plen,
                     regexp_extract(trim(as_path), '(\\S+)$', 1) AS tok
              FROM b WHERE as_path IS NOT NULL AND as_path <> '')
            SELECT peer_ip, peer_asn, prefix, as_path, afi, TRY_CAST(tok AS UBIGINT) AS o
            FROM x
            WHERE plen > 0 AND ((afi = 4 AND plen <= 24) OR (afi = 6 AND plen <= 48))
              AND tok NOT LIKE '{{%' AND TRY_CAST(tok AS UBIGINT) IS NOT NULL""")
        con.execute(f"DELETE FROM v WHERE {esp}")
        con.execute("INSERT INTO pares SELECT peer_ip, peer_asn, afi, count(*) FROM v GROUP BY ALL")
        con.execute("INSERT INTO reg SELECT peer_ip, o, afi, count(*) FROM v SEMI JOIN reg_asn ON v.o = reg_asn.a GROUP BY ALL")
        con.execute("INSERT INTO ve SELECT peer_ip, peer_asn, prefix, as_path FROM v SEMI JOIN ve_asn ON v.o = ve_asn.a")
        con.unregister("b")
        filas += len(lote)
    for t, sql in [("pares", "SELECT peer_ip, peer_asn, afi, sum(n)::UBIGINT AS n FROM pares GROUP BY ALL ORDER BY ALL"),
                   ("region", "SELECT peer_ip, origen, afi, sum(n)::UBIGINT AS n FROM reg GROUP BY ALL ORDER BY ALL"),
                   ("ve", "SELECT DISTINCT * FROM ve ORDER BY ALL")]:
        con.execute(f"COPY ({sql}) TO '{(destino / (t + '.parquet')).as_posix()}' (FORMAT parquet, COMPRESSION zstd)")
    res = {"archivo": archivo.name, "elementos": filas, "segundos": round(time.time() - t0, 1),
           "pares": con.execute("SELECT count(DISTINCT peer_ip) FROM pares").fetchone()[0],
           "filas_ve": con.execute("SELECT count(*) FROM ve").fetchone()[0]}
    con.close()
    tmp.unlink(missing_ok=True)
    (destino / "ok.json").write_text(json.dumps(res), encoding="utf-8")
    return res


def carpeta_bgp(colector: str, fecha: str, hora: str = "0000") -> Path:
    return DATA / "bgp" / colector / f"{fecha}.{hora}"


def _tarea(args) -> dict:
    """Una foto: descarga (con caché), procesa y borra el crudo. Reanudable: si existe ok.json, no repite."""
    colector, fecha, hora = args
    dest = carpeta_bgp(colector, fecha, hora)
    if (dest / "ok.json").exists():
        return json.loads((dest / "ok.json").read_text(encoding="utf-8")) | {"cache": True}
    ve = {int(a) for a in json.loads((DATA / "registro" / "asn_ve.json").read_text(encoding="utf-8"))}
    region = set(json.loads((DATA / "registro" / "asn_region.json").read_text(encoding="utf-8")))
    url = url_rib(colector, fecha, hora)
    crudo = DATA / "mrt" / colector / url.rsplit("/", 1)[1]
    t0 = time.time()
    try:
        descargar(url, crudo)
    except urllib.error.HTTPError as e:
        return {"colector": colector, "fecha": fecha, "error": f"HTTP {e.code}", "url": url}
    bajada = round(time.time() - t0, 1)
    tam = crudo.stat().st_size
    try:
        res = procesar_mrt(crudo, dest, ve, region)
    except Exception as e:                       # archivo corrupto: se borra para volver a bajarlo
        crudo.unlink(missing_ok=True)
        return {"colector": colector, "fecha": fecha, "error": f"{type(e).__name__}: {e}", "url": url}
    crudo.unlink(missing_ok=True)
    res |= {"bytes": tam}
    (dest / "ok.json").write_text(json.dumps(res), encoding="utf-8")
    return res | {"colector": colector, "fecha": fecha, "bajada_s": bajada}


def maximos(con, c: str, f: str, h: str = "0000") -> tuple[int, int] | None:
    """(prefijos IPv4, prefijos IPv6) del par con más prefijos de cada familia en una foto procesada."""
    d = carpeta_bgp(c, f, h)
    if not (d / "ok.json").exists():
        return None
    r = con.execute(f"SELECT max(n) FILTER (WHERE afi = 4), max(n) FILTER (WHERE afi = 6) "
                    f"FROM '{(d / 'pares.parquet').as_posix()}'").fetchone()
    return int(r[0] or 0), int(r[1] or 0)


def rehacer(colector: str, fecha: str, hora: str = "0000") -> dict | None:
    """Vuelve a bajar y procesar una foto que salió incompleta, por si fue una descarga cortada
    (PLAN, Cambios al plan 14). La carpeta vieja se conserva como `<foto>.descarga_cortada`.
    Devuelve None si ya se rehízo antes (no se repite)."""
    d = carpeta_bgp(colector, fecha, hora)
    vieja = d.with_name(d.name + ".descarga_cortada")
    if vieja.exists():
        return None
    if d.exists():
        os.replace(d, vieja)
    return _tarea((colector, fecha, hora))


def correr(tareas: list[tuple[str, str, str]], workers: int = 2) -> list[dict]:
    """Procesa las fotos en paralelo (procesos), en orden, con un registro por línea."""
    from concurrent.futures import ProcessPoolExecutor, as_completed
    out = []
    with ProcessPoolExecutor(max_workers=workers) as ex:
        fut = {ex.submit(_tarea, t): t for t in tareas}
        for i, f in enumerate(as_completed(fut), 1):
            t = fut[f]
            try:
                r = f.result()
            except Exception as e:
                r = {"colector": t[0], "fecha": t[1], "error": f"{type(e).__name__}: {e}"}
            out.append(r)
            log(f"[{i}/{len(tareas)}] {t[0]} {t[1]}.{t[2]} → " + json.dumps(r, ensure_ascii=False))
    return out


if __name__ == "__main__":
    sys.exit("módulo de utilidades: no se ejecuta solo")
