"""P05 · Lámina "Cómo verificamos" (1080 × 1350) para el primer comentario del post: las dos fuentes, la
rejilla, el bootstrap, el semáforo y lo descartado, en una imagen. Fondo claro (lección del playbook de P01).

Todas las cifras salen de output/ (p05_cifras.json, p05_visibilidad.json, p05_reproducibilidad.json,
p05_historia.json). Marca Kaimind: Poppins, Source Code Pro y la paleta de la marca.

Salida: output/como_verificamos.png

Uso: py -3.11 -P -E p05-redes/lamina_proceso.py
"""

import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

AQUI = Path(__file__).resolve().parent
OUT = AQUI / "output"
MARCA = Path("C:/Users/rosch/Desktop/Kaimind/BRANDING_ KAIMIND")
POP = MARCA / "06. TIPOGRAFIAS/02. SECUNDARIA/Poppins_Complete/Fonts/OTF"
SCP = MARCA / "06. TIPOGRAFIAS/03. TERCIARIA/Source_Code_Pro/static"
LOGO = MARCA / "03. VERSIONES DEL LOGO/RGB/01. PNG/LOGO KAIMIND A.png"
SYM = "C:/Windows/Fonts/seguisym.ttf"          # Poppins no trae ✓ ni ✗
W, H = 1080, 1350
FONDO, TARJETA, LINEA = (247, 248, 251), (255, 255, 255), (226, 230, 239)
NEGRO, GRIS, AZUL, AZUL2, VIOLETA, VERDE = (0, 0, 0), (75, 85, 99), (31, 42, 165), (70, 93, 169), (99, 93, 194), (76, 174, 126)
AMBAR = (146, 64, 14)                           # texto del 🟡 (nunca solo color: va con su símbolo)


def f(nombre: str, t: int, carpeta: Path = POP):
    return ImageFont.truetype(str(carpeta / nombre), t)


def es(x) -> str:
    return str(x).replace(".", ",")


def ajustar(d, texto, fuente_fn, tam, ancho):
    while d.textlength(texto, font=fuente_fn(tam)) > ancho and tam > 14:
        tam -= 1
    return fuente_fn(tam)


def main() -> None:
    c = json.loads((OUT / "p05_cifras.json").read_text(encoding="utf-8"))["cifras"]
    vis = json.loads((OUT / "p05_visibilidad.json").read_text(encoding="utf-8"))
    rep = json.loads((OUT / "p05_reproducibilidad.json").read_text(encoding="utf-8"))
    his = json.loads((OUT / "p05_historia.json").read_text(encoding="utf-8"))
    v, t1, t2, t3, ven = c["redes_visibles"], vis["T_V1_ris_vs_routeviews"], vis["T_V2_rejilla"], vis["T_V3_bootstrap"], vis["ventana"]
    desv_pct = es(round(100 * ven["ruido"]["desv"] / v["valor"], 1))
    qv = his["quiebres_visibles"]["robustos"]

    secciones = [
        ("1 · Dos redes de colectores", "Two collector networks", AZUL, "•", [
            f"RIPE RIS y RouteViews: {len(vis['colectores'])} colectores en Europa y las Américas",
            f"Cada uno por su lado ve las mismas {t1['V_ris']} redes (Jaccard {es(t1['jaccard'])})",
            f"Registro: LACNIC y el consolidado de la NRO dan las mismas {c['redes_registradas']['valor']}",
        ]),
        ("2 · Rejilla y bootstrap", "Grid and bootstrap", VIOLETA, "•", [
            f"Umbral de visibilidad 5-50% y tabla completa 80-95%: {t2['min_zona']}-{t2['max_zona']} redes",
            f"{t3['B']:,} réplicas remuestreando routers: IC 95% {int(t3['pares']['ic95'][0])}-{int(t3['pares']['ic95'][1])}".replace(",", "."),
            f"{ven['dias_con_datos']} días seguidos: varía {desv_pct}% de un día a otro",
            f"Reproducible: {len(rep['fotos_rehechas'])} fotos rehechas de cero, {len(rep['json_identicos'])} de {len(rep['json_identicos']) + len(rep['json_distintos'])} resultados idénticos",
        ]),
        ("3 · Lo que publicamos", "What we publish", VERDE, "✓", [
            f"{c['pct_redes_nacidas_desde_2019']['redondeo']} redes nacieron desde 2019 ({c['redes_nacidas_desde_2019']['rango'][0]}-{c['redes_nacidas_desde_2019']['rango'][1]} de {c['redes_registradas']['valor']})",
            f"{c['redes_registradas']['valor']} registradas; unas {v['redondeo']} se ven hoy en internet",
            f"Desde 2021, {c['pct_nacidas_2021_2026_solo_ipv4_fuera_de_ve']['redondeo']} nuevas anuncian solo IPv4 registrado en otro país",
            f"Como rango o cota: activas en el mes {c['redes_activas_30_dias']['rango'][0]}-{c['redes_activas_30_dias']['rango'][1]}; nunca vistas ≤ {c['redes_nunca_vistas']['valor']}",
        ]),
        ("4 · Lo que descartamos", "What we discarded", (180, 35, 24), "✗", [
            f"Quiebres en las redes visibles ({', '.join(map(str, qv))}): artefacto del método",
            "\"Depende de un solo proveedor\": solo vemos un vecino; los respaldos no se ven",
            "Tipos de red (proveedor, banco, gobierno): falta la codificación de dos personas",
            "Fibra, radio o satélite: no aparece en el registro ni en el ruteo",
        ]),
    ]

    img = Image.new("RGB", (W, H), FONDO)
    d = ImageDraw.Draw(img)
    d.text((56, 44), "Cómo verificamos cada cifra", font=f("Poppins-SemiBoldItalic.otf", 56), fill=NEGRO)
    sub = "How we verified every number · P05, las redes del internet venezolano"
    d.text((58, 118), sub, font=ajustar(d, sub, lambda t: f("Poppins-Regular.otf", t), 26, 960), fill=GRIS)
    y = 176
    for titulo, sub, color, marca, items in secciones:
        alto = 78 + 41 * len(items)
        d.rounded_rectangle([40, y, W - 40, y + alto], radius=22, fill=TARJETA, outline=LINEA, width=2)
        d.rounded_rectangle([40, y + 18, 48, y + alto - 18], radius=3, fill=color)
        ft = f("Poppins-SemiBold.otf", 31)
        d.text((74, y + 16), titulo, font=ft, fill=color)
        d.text((74 + d.textlength(titulo, font=ft) + 14, y + 27), sub, font=f("Poppins-Regular.otf", 20), fill=GRIS)
        iy = y + 64
        for it in items:
            d.text((78, iy - 2), marca, font=ImageFont.truetype(SYM, 26), fill=color)
            d.text((114, iy), it, font=ajustar(d, it, lambda t: f("Poppins-Regular.otf", t), 24, W - 170), fill=NEGRO)
            iy += 41
        y += alto + 14
    foot = "Datos, API y código: geopendatos.kaimindconsulting.com"
    d.text((56, H - 78), foot, font=f("SourceCodePro-Medium.ttf", 21, SCP), fill=AZUL2)
    fuentes = "RIPE NCC RIS · RouteViews (CC BY 4.0) · LACNIC · NRO"
    d.text((56, H - 48), fuentes, font=f("SourceCodePro-Regular.ttf", 17, SCP), fill=GRIS)
    logo = Image.open(LOGO).convert("RGBA")
    logo = logo.crop(logo.getbbox())
    logo = logo.resize((92, int(92 * logo.height / logo.width)), Image.LANCZOS)
    img.paste(logo, (W - 56 - logo.width, H - 30 - logo.height), logo)
    img.save(OUT / "como_verificamos.png")
    print("lámina:", OUT / "como_verificamos.png", "· alto usado:", y)


if __name__ == "__main__":
    main()
