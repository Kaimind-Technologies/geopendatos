"""P05 · Cada cifra de los textos contra output/ (regla 2 del prompt: ninguna cifra se escribe a mano).

Dos pruebas:

1. **Afirmaciones exactas.** Las frases del post con cifra se buscan con un patrón, y el número debe ser
   el del JSON (por ejemplo, "Hay 310 redes registradas" contra p05_cifras.json → redes_registradas).
2. **Barrido.** Cualquier número que aparezca en post/*.md, README.md o VALIDACION.md tiene que estar en
   algún JSON de output/ (como número o dentro de un texto), con el redondeo que corresponde. Se ignoran
   los años sueltos (1990-2030), las fechas, los números pegados a letras (IPv4, AS8048, rrc00, P05) y los
   enlaces.

Sale con código 1 si algo no cuadra, y dice qué.

Uso: py -3.11 -P -E p05-redes/verify_claims.py
"""

import json
import re
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
OUT = AQUI / "output"
TEXTOS = [AQUI / "post" / f for f in ("post.md", "primer_comentario.md", "comentario_coautor.md", "texto_kaimind_compartir.md")] + \
         [AQUI / "README.md", AQUI / "VALIDACION.md"]


def leer(n: str):
    return json.loads((OUT / n).read_text(encoding="utf-8"))


def es(x, d=1) -> str:
    return f"{x:.{d}f}".replace(".", ",")


def miles(n: int) -> str:
    return f"{n:,}".replace(",", ".")


# ---------------------------------------------------------------- 1. afirmaciones exactas
def afirmaciones() -> list[tuple[str, str, str]]:
    """(archivo, patrón con un grupo por cifra, cifras esperadas separadas por |)."""
    c = leer("p05_cifras.json")["cifras"]
    q = leer("p05_concentracion.json")["Q4bis_registro_del_espacio"]["por_cohorte_de_asignacion"]
    his = leer("p05_historia.json")
    vis = leer("p05_visibilidad.json")
    R, V = c["redes_registradas"]["valor"], c["redes_visibles"]
    nac, cre, act = c["redes_nacidas_desde_2019"], c["crecimiento_anual_asignaciones_pct"], c["redes_activas_30_dias"]
    qv = his["quiebres_visibles"]["robustos"]
    post = "post/post.md"
    return [
        (post, r"🇻🇪 (\d+ de cada \d+) redes propias", c["pct_redes_nacidas_desde_2019"]["redondeo"]),
        (post, r"Hay (\d+) redes registradas", str(R)),
        (post, r"En junio de 2018 había (\d+)", str(c["redes_registradas_2018"]["valor"])),
        (post, r"entre (\d+) y (\d+) nacieron desde 2019", f"{nac['rango'][0]}|{nac['rango'][1]}"),
        (post, r"crecen ([\d,]+)% al año \(IC ([\d,]+)-([\d,]+)\)", f"{es(cre['valor'])}|{es(cre['ic95'][0])}|{es(cre['ic95'][1])}"),
        (post, r"quiebre en (\d{4})", str(c["quiebre_asignaciones"]["valor"][0])),
        (post, r"Desde 2021, (\d+ de cada \d+) redes nuevas", c["pct_nacidas_2021_2026_solo_ipv4_fuera_de_ve"]["redondeo"]),
        (post, r"registradas en otro país: (\d+) de (\d+)", f"{q['2021_2026']['solo_fuera']}|{q['2021_2026']['redes']}"),
        (post, r"\((\d+) de (\d+)\)\.", f"{q['2016_2020']['solo_fuera']}|{q['2016_2020']['redes']}"),
        (post, r"Unas (\d+) se ven hoy", str(V["redondeo"])),
        (post, r"ven exactamente las mismas (\d+)", str(vis["T_V1_ris_vs_routeviews"]["V_ris"])),
        (post, r"siempre da (\d+)-(\d+) redes visibles", f"{V['rango'][0]}|{V['rango'][1]}"),
        (post, r"Repetimos el conteo ([\d.]+) veces", miles(vis["T_V3_bootstrap"]["B"])),
        (post, r"el intervalo es (\d+)-(\d+)", f"{int(V['ic95'][0])}|{int(V['ic95'][1])}"),
        (post, r"activas en el mes son (\d+)-(\d+)", f"{act['rango'][0]}|{act['rango'][1]}"),
        (post, r"\"El ([\d,]+)% depende", es(c["pct_un_solo_vecino_aguas_arriba"]["valor"])),
        (post, r"Saltos en (\d{4}), (\d{4}), (\d{4}) y (\d{4})", "|".join(map(str, qv))),
        (post, r"has (\d+) registered networks", str(R)),
        (post, r"(\d+)-(\d+) were born", f"{nac['rango'][0]}|{nac['rango'][1]}"),
        (post, r"About (\d+) are visible", str(V["redondeo"])),
        ("post/comentario_coautor.md", r"siempre da (\d+) o (\d+) redes", f"{V['rango'][0]}|{V['rango'][1]}"),
        ("post/comentario_coautor.md", r"la mitad de los días del mes, son (\d+); si exiges todos, (\d+)",
         f"{act['rango'][1]}|{act['rango'][0]}"),
        ("post/comentario_coautor.md", r"hay (\d+) redes registradas que ningún router", str(c["redes_nunca_vistas"]["valor"])),
        ("README.md", r"\*\*Registradas\*\* \| \*\*(\d+)\*\* ASN \((\d+) organizaciones\)",
         f"{R}|{leer('p05_registro.json')['R']['organizaciones']}"),
    ]


# ---------------------------------------------------------------- 2. barrido
def numeros_json() -> set[str]:
    """Todas las representaciones aceptables de los números que aparecen en output/*.json."""
    vals = []

    def recorrer(x):
        if isinstance(x, bool):
            return
        if isinstance(x, (int, float)):
            vals.append(float(x))
        elif isinstance(x, str):
            for m in re.findall(r"\d+(?:[.,]\d+)?", x):
                vals.append(float(m.replace(",", ".")))
        elif isinstance(x, dict):
            for k, v in x.items():
                recorrer(k)
                recorrer(v)
        elif isinstance(x, list):
            for v in x:
                recorrer(v)

    for f in OUT.glob("*.json"):
        recorrer(json.loads(f.read_text(encoding="utf-8")))
    ok = set()
    for v in vals:
        cands = [v] + ([v * 100] if 0 < abs(v) < 1 else [])
        for x in cands:
            for d in (0, 1, 2, 3):
                r = round(x, d)
                ok.add(es(r, d) if d else str(int(round(x))))
                ok.add(f"{r:.{d}f}")
            if abs(x) >= 1000:
                ok.add(miles(int(round(x))))
    return ok


TOKEN = re.compile(r"(?<![\w/.:#%-])(\d{1,3}(?:\.\d{3})+|\d+(?:,\d+)?)(?![\w%]*[A-Za-z])")


def barrer(texto: str, ok: set[str]) -> list[str]:
    texto = re.sub(r"https?://\S+", " ", texto)                      # enlaces
    texto = re.sub(r"10\.\d{4,}/\S+", " ", texto)                  # DOI
    texto = re.sub(r"`[^`]*`", " ", texto)                            # código en línea
    texto = re.sub(r"```.*?```", " ", texto, flags=re.S)              # bloques de código
    texto = re.sub(r"<!--.*?-->", " ", texto, flags=re.S)
    texto = re.sub(r"\b\d{1,2}-(?:ene|feb|mar|abr|may|jun|jul|ago|sep|oct|nov|dic)(?:-\d{4})?\b", " ", texto)
    texto = re.sub(r"\b\d{1,2} de (?:enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|octubre|noviembre|diciembre)\b", " ", texto)
    texto = re.sub(r"\b\d{1,2}:\d{2}\b", " ", texto)                  # horas
    texto = re.sub(r"\b(?:19[89]\d|20[0-3]\d)(?:-(?:19[89]\d|20[0-3]\d|\d{2}))?\b", " ", texto)  # años y períodos
    malos = []
    for m in TOKEN.finditer(texto):
        t = m.group(1)
        if t not in ok:
            malos.append(t)
    return malos


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")       # con -E, Python ignora PYTHONIOENCODING
    errores = 0
    for rel, patron, esperado in afirmaciones():
        texto = (AQUI / rel).read_text(encoding="utf-8")
        m = re.search(patron, texto)
        if not m:
            print(f"✗ {rel}: no aparece la afirmación /{patron}/")
            errores += 1
            continue
        hallado = "|".join(m.groups())
        if hallado != esperado:
            print(f"✗ {rel}: /{patron}/ dice {hallado}, el JSON dice {esperado}")
            errores += 1
    print(f"afirmaciones exactas: {len(afirmaciones()) - errores} de {len(afirmaciones())} coinciden")
    ok = numeros_json()
    for f in TEXTOS:
        malos = sorted(set(barrer(f.read_text(encoding="utf-8"), ok)))
        if malos:
            print(f"✗ {f.relative_to(AQUI)}: números que no están en output/: {malos}")
            errores += 1
        else:
            print(f"✓ {f.relative_to(AQUI)}: todos los números están en output/")
    print("verify_claims:", "OK" if not errores else f"{errores} problemas")
    return 1 if errores else 0


if __name__ == "__main__":
    sys.exit(main())
