"""Edición del video de P05: textos bilingües (español arriba, inglés debajo), contador anual, leyenda,
hallazgos y cierre, dibujados cuadro a cuadro con Pillow sobre las imágenes de GeoLibre (record_video.py).

Playbook de P01: en los primeros 2 segundos, el país completo sobre un mapa claro con el mar azul y una sola
cifra gigante (el titular). Después, las redes aparecen año por año en la ciudad de su sede registrada.

Ninguna cifra se escribe a mano: todas salen de output/p05_cifras.json, p05_series.json, p05_capas.json
y p05_concentracion.json.

Marca Kaimind: Poppins (SemiBold Italic en los títulos), Source Code Pro en lo técnico, colores #000000,
#1F2AA5, #465DA9, #635DC2, #4CAE7E y #7FD7C3.

Salida: video/p05_geolibre_bilingue.mp4 (1080 × 1350, 30 cuadros por segundo, ~21 s)

Uso:
    py -3.11 -P -E video/edit_video.py
"""

import json
import shutil
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

VIDEO = Path(__file__).resolve().parent
AQUI = VIDEO.parent
OUT = AQUI / "output"
CUADROS = VIDEO / "cuadros"
EDIT = VIDEO / "cuadros_edit"
SALIDA = VIDEO / "p05_geolibre_bilingue.mp4"
MARCA = Path("C:/Users/rosch/Desktop/Kaimind/BRANDING_ KAIMIND")
POP = MARCA / "06. TIPOGRAFIAS/02. SECUNDARIA/Poppins_Complete/Fonts/OTF"
SCP = MARCA / "06. TIPOGRAFIAS/03. TERCIARIA/Source_Code_Pro/static"
LOGO = MARCA / "03. VERSIONES DEL LOGO/RGB/01. PNG/LOGO KAIMIND A.png"
W, H, FPS = 1080, 1350, 30
NEGRO, AZUL, AZUL2, VIOLETA, VERDE, TURQ = (0, 0, 0), (31, 42, 165), (70, 93, 169), (99, 93, 194), (76, 174, 126), (127, 215, 195)
GRIS = (75, 85, 99)
COLOR_GRUPO = {0: AZUL, 1: VERDE, 2: VIOLETA}   # paleta validada (CVD y visión normal)
ANIO_0, ANIO_1 = 1994, 2026


def fuente(nombre: str, tam: int, carpeta: Path = POP) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(carpeta / nombre), tam)


F = {
    "titulo": lambda t: fuente("Poppins-SemiBoldItalic.otf", t),
    "semi": lambda t: fuente("Poppins-SemiBold.otf", t),
    "medio": lambda t: fuente("Poppins-Medium.otf", t),
    "normal": lambda t: fuente("Poppins-Regular.otf", t),
    "codigo": lambda t: fuente("SourceCodePro-Medium.ttf", t, SCP),
}


def es(x) -> str:
    return str(x).replace(".", ",")


def envolver(d: ImageDraw.ImageDraw, texto: str, f, ancho: int) -> list[str]:
    lineas, actual = [], ""
    for p in texto.split():
        prueba = f"{actual} {p}".strip()
        if d.textlength(prueba, font=f) <= ancho or not actual:
            actual = prueba
        else:
            lineas.append(actual)
            actual = p
    return lineas + [actual] if actual else lineas


def bloque(d, x, y, texto, f, color, ancho, interlinea=1.18, alfa=255) -> int:
    """Escribe un párrafo envuelto; devuelve la y siguiente."""
    for linea in envolver(d, texto, f, ancho):
        d.text((x, y), linea, font=f, fill=color + (alfa,))
        y += int(f.size * interlinea)
    return y


def caja(capa: Image.Image, xy, radio=26, fondo=(255, 255, 255), alfa=236, sombra=True) -> None:
    if sombra:
        s = Image.new("RGBA", capa.size, (0, 0, 0, 0))
        ImageDraw.Draw(s).rounded_rectangle([xy[0], xy[1] + 6, xy[2], xy[3] + 6], radio, fill=(15, 23, 42, int(alfa * 0.18)))
        capa.alpha_composite(s.filter(ImageFilter.GaussianBlur(10)))
    ImageDraw.Draw(capa).rounded_rectangle(xy, radio, fill=fondo + (alfa,))


def datos() -> dict:
    c = json.loads((OUT / "p05_cifras.json").read_text(encoding="utf-8"))
    s = json.loads((OUT / "p05_series.json").read_text(encoding="utf-8"))
    k = json.loads((OUT / "p05_capas.json").read_text(encoding="utf-8"))
    q = json.loads((OUT / "p05_concentracion.json").read_text(encoding="utf-8"))["Q4bis_registro_del_espacio"]["por_cohorte_de_asignacion"]
    por_anio = {int(a): n for a, n in s["asignaciones_por_anio_redes_vigentes"].items()}
    acum, total = {}, 0
    for a in range(min(por_anio), ANIO_1 + 1):
        total += por_anio.get(a, 0)
        acum[a] = total
    cf = c["cifras"]
    assert acum[ANIO_1] == cf["redes_registradas"]["valor"], "el contador no termina en R"
    return {"c": cf, "titular": c["titular"], "acum": acum, "capas": k, "q": q}


# ---------------------------------------------------------------- capas de texto
def leyenda(D: dict, alfa: float) -> Image.Image:
    capa = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if alfa <= 0:
        return capa
    a = int(255 * alfa)
    x0, y0, x1, y1 = 40, 1158, W - 40, 1318
    caja(capa, (x0, y0, x1, y1), alfa=int(232 * alfa))
    d = ImageDraw.Draw(capa)
    items = [(0, "Nacida antes de 2019", "Born before 2019"),
             (1, "Nacida desde 2019", "Born in 2019 or later"),
             (2, "Desde 2019, con IPv4 registrado solo en otro país", "Since 2019, IPv4 registered only abroad")]
    y = y0 + 18
    for g, t_es, t_en in items:
        cx, cy = x0 + 34, y + 13
        d.ellipse([cx - 9, cy - 9, cx + 9, cy + 9], fill=COLOR_GRUPO[g] + (a,),
                  outline=(255, 255, 255, a), width=2)
        d.text((x0 + 58, y), t_es, font=F["medio"](21), fill=NEGRO + (a,))
        d.text((x0 + 58 + d.textlength(t_es, font=F["medio"](21)) + 12, y + 3), t_en, font=F["normal"](17), fill=GRIS + (a,))
        y += 33
    k = D["capas"]
    nota = (f"1 punto = 1 red, en la ciudad de su sede registrada (no su cobertura) · {k['dibujadas']} de "
            f"{k['redes_registradas']} tienen ciudad en el registro")
    d.text((x0 + 26, y + 4), nota, font=F["normal"](15), fill=GRIS + (a,))
    return capa


def marca_fuentes(alfa: float) -> Image.Image:
    capa = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(capa)
    t = "LACNIC · NRO · RIPE NCC RIS · RouteViews · GeoNames · geoBoundaries · grabado en GeoLibre"
    d.text((W - 40 - d.textlength(t, font=F["codigo"](14)), H - 26), t, font=F["codigo"](14), fill=GRIS + (int(220 * alfa),))
    return capa


def portada(D: dict, alfa: float) -> Image.Image:
    capa = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    a = int(255 * alfa)
    d = ImageDraw.Draw(capa)
    cifra = D["c"]["pct_redes_nacidas_desde_2019"]["redondeo"]           # "7 de cada 10"
    sub_es = D["titular"]["es"].replace(cifra, "").strip()
    f = F["titulo"](122)
    d.text((48, 18), cifra, font=f, fill=AZUL + (a,))
    y = bloque(d, 54, 166, sub_es, F["semi"](37), NEGRO, W - 110, interlinea=1.14, alfa=a)
    nac = D["c"]["redes_nacidas_desde_2019"]
    y = bloque(d, 54, y + 2, D["titular"]["en"], F["normal"](24), GRIS, W - 110, alfa=a)
    d.text((56, y + 4), f"{nac['rango'][0]}-{nac['rango'][1]} de {D['c']['redes_registradas']['valor']} · corte 1-dic-2026",
           font=F["codigo"](18), fill=AZUL2 + (a,))
    return capa


def contador(D: dict, anio: int, alfa: float) -> Image.Image:
    capa = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    a = int(255 * alfa)
    d = ImageDraw.Draw(capa)
    d.text((48, 36), str(anio), font=F["titulo"](120), fill=(AZUL if anio < 2019 else VERDE) + (a,))
    n = D["acum"][anio]
    fn = F["semi"](84)
    tn = f"{n}"
    x = W - 52 - d.textlength(tn, font=fn)
    d.text((x, 44), tn, font=fn, fill=NEGRO + (a,))
    for i, (t, f, col) in enumerate([("redes de hoy ya nacidas", F["medio"](22), NEGRO),
                                     ("of today's networks already born", F["normal"](18), GRIS)]):
        d.text((W - 52 - d.textlength(t, font=f), 150 + i * 28), t, font=f, fill=col + (a,))
    return capa


def tarjeta(titulo_es: str, titulo_en: str, sub_es: str, sub_en: str, alfa: float, punto=None) -> Image.Image:
    capa = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if alfa <= 0:
        return capa
    a = int(255 * alfa)
    tmp = ImageDraw.Draw(Image.new("RGBA", (W, H)))
    ancho = W - 2 * 48 - 2 * 40 - (40 if punto else 0)
    alto = (len(envolver(tmp, titulo_es, F["titulo"](40), ancho)) * 47 + len(envolver(tmp, titulo_en, F["normal"](22), ancho)) * 27
            + len(envolver(tmp, sub_es, F["medio"](20), ancho)) * 25 + len(envolver(tmp, sub_en, F["normal"](17), ancho)) * 21 + 62)
    x0, y0 = 48, 24
    caja(capa, (x0, y0, W - 48, y0 + alto), alfa=int(240 * alfa))
    d = ImageDraw.Draw(capa)
    tx = x0 + 40 + (40 if punto else 0)
    if punto is not None:
        d.ellipse([x0 + 34, y0 + 36, x0 + 58, y0 + 60], fill=COLOR_GRUPO[punto] + (a,),
                  outline=(255, 255, 255, a), width=2)
    y = bloque(d, tx, y0 + 22, titulo_es, F["titulo"](40), NEGRO, ancho, interlinea=1.17, alfa=a)
    y = bloque(d, tx, y + 2, titulo_en, F["normal"](22), GRIS, ancho, interlinea=1.22, alfa=a)
    y = bloque(d, tx, y + 10, sub_es, F["medio"](20), AZUL, ancho, interlinea=1.25, alfa=a)
    bloque(d, tx, y, sub_en, F["normal"](17), AZUL2, ancho, interlinea=1.24, alfa=a)
    return capa


def cierre(D: dict, alfa: float) -> Image.Image:
    capa = Image.new("RGBA", (W, H), (255, 255, 255, int(246 * alfa)))
    a = int(255 * alfa)
    d = ImageDraw.Draw(capa)
    logo = Image.open(LOGO).convert("RGBA")
    logo = logo.crop(logo.getbbox())
    logo = logo.resize((260, int(260 * logo.height / logo.width)), Image.LANCZOS)
    if alfa < 1:
        logo.putalpha(logo.getchannel("A").point(lambda v: int(v * alfa)))
    capa.alpha_composite(logo, ((W - logo.width) // 2, 250))
    y = 250 + logo.height + 70
    for t, f, col in [("Busca tu proveedor por su ASN", F["titulo"](50), NEGRO),
                      ("Find your provider by its ASN", F["normal"](28), GRIS)]:
        for linea in envolver(d, t, f, W - 120):
            d.text(((W - d.textlength(linea, font=f)) / 2, y), linea, font=f, fill=col + (a,))
            y += int(f.size * 1.25)
    y += 40
    url = "geopendatos.kaimindconsulting.com"
    f = F["semi"](42)
    caja(capa, ((W - d.textlength(url, font=f)) / 2 - 34, y - 18, (W + d.textlength(url, font=f)) / 2 + 34, y + 70),
         radio=36, fondo=VERDE, alfa=a, sombra=False)
    d.text(((W - d.textlength(url, font=f)) / 2, y), url, font=f, fill=(255, 255, 255, a))
    y += 130
    for t, f, col in [("Datos, API y código abiertos · cada cifra con su margen de error", F["medio"](24), NEGRO),
                      ("Open data, API and code · every figure with its margin of error", F["normal"](20), GRIS),
                      ("Transformamos datos en progreso.", F["titulo"](30), AZUL)]:
        d.text(((W - d.textlength(t, font=f)) / 2, y), t, font=f, fill=col + (a,))
        y += int(f.size * 1.6)
    return capa


# ---------------------------------------------------------------- cronograma
def rampa(i: int, ini: int, fin: int, fundido: int = 8) -> float:
    """1 dentro de [ini, fin), con fundido de entrada y salida."""
    if i < ini or i >= fin:
        return 0.0
    return min(1.0, (i - ini + 1) / fundido, (fin - i) / fundido)


def zoom(img: Image.Image, s: float, centro=(540, 640)) -> Image.Image:
    if s <= 1.0001:
        return img
    w, h = W / s, H / s
    x0 = min(max(centro[0] - w / 2, 0), W - w)
    y0 = min(max(centro[1] - h / 2, 0), H - h)
    return img.crop((x0, y0, x0 + w, y0 + h)).resize((W, H), Image.LANCZOS)


def main() -> None:
    D = datos()
    c, q = D["c"], D["q"]
    final = Image.open(CUADROS / f"final_{ANIO_1}.png").convert("RGBA")
    anios = {a: Image.open(CUADROS / f"anio_{a}.png").convert("RGBA") for a in range(ANIO_0, ANIO_1 + 1)}
    for im in [final, *anios.values()]:
        assert im.size == (W, H), im.size

    # Tramos (en cuadros)
    PORTADA = 84                       # 2,8 s: país completo + cifra gigante
    TRANS = 10
    paso = {a: (5 if a < 2019 else 12) for a in range(ANIO_0, ANIO_1 + 1)}
    t_anios = sum(paso.values())
    TARJ = 78                          # cada hallazgo, 2,6 s
    CIERRE = 90
    i_anios = PORTADA + TRANS
    i_tarj = i_anios + t_anios
    i_cierre = i_tarj + 3 * TARJ
    total = i_cierre + CIERRE

    v, nac = c["redes_visibles"], c["redes_nacidas_desde_2019"]
    tarjetas = [
        (f"En 2018 había {c['redes_registradas_2018']['valor']} redes. Hoy hay {c['redes_registradas']['valor']}.",
         f"In 2018 there were {c['redes_registradas_2018']['valor']} networks. Today there are {c['redes_registradas']['valor']}.",
         f"Las nuevas asignaciones crecen {es(c['crecimiento_anual_asignaciones_pct']['valor'])}% al año "
         f"(IC {es(c['crecimiento_anual_asignaciones_pct']['ic95'][0])}-{es(c['crecimiento_anual_asignaciones_pct']['ic95'][1])}) · quiebre en {c['quiebre_asignaciones']['valor'][0]}",
         f"New assignments grow {c['crecimiento_anual_asignaciones_pct']['valor']}% a year "
         f"(CI {c['crecimiento_anual_asignaciones_pct']['ic95'][0]}-{c['crecimiento_anual_asignaciones_pct']['ic95'][1]}) · break in {c['quiebre_asignaciones']['valor'][0]}",
         1),
        (f"Unas {v['redondeo']} se ven hoy en internet",
         f"About {v['redondeo']} are visible online today",
         f"RIPE RIS y RouteViews ven las mismas {v['valor']} · margen {int(v['ic95'][0])}-{int(v['ic95'][1])} · "
         f"{c['redes_nunca_vistas']['valor']} registradas nunca se vieron",
         f"RIPE RIS and RouteViews see the same {v['valor']} · margin {int(v['ic95'][0])}-{int(v['ic95'][1])} · "
         f"{c['redes_nunca_vistas']['valor']} registered were never seen",
         None),
        ("Desde 2021, 8 de cada 10 redes nuevas anuncian solo IPv4 registrado en otro país",
         "Since 2021, 8 in 10 new networks announce only IPv4 registered abroad",
         f"{q['2021_2026']['solo_fuera']} de {q['2021_2026']['redes']} (2016-2020: {q['2016_2020']['solo_fuera']} de {q['2016_2020']['redes']}) · "
         "coincide con el agotamiento de IPv4 en LACNIC (2020)",
         f"{q['2021_2026']['solo_fuera']} of {q['2021_2026']['redes']} (2016-2020: {q['2016_2020']['solo_fuera']} of {q['2016_2020']['redes']}) · "
         "coincides with IPv4 exhaustion at LACNIC (2020)",
         2),
    ]

    shutil.rmtree(EDIT, ignore_errors=True)
    EDIT.mkdir()
    cache_leyenda = leyenda(D, 1.0)
    cache_fuentes = marca_fuentes(1.0)
    for i in range(total):
        # base: mapa (con un acercamiento lento desde que empiezan los años)
        if i < PORTADA:
            base = final.copy()
        elif i < i_anios:
            base = Image.blend(final, anios[ANIO_0], (i - PORTADA + 1) / TRANS)
        else:
            j, acc, anio = i - i_anios, 0, ANIO_1
            for a in range(ANIO_0, ANIO_1 + 1):
                if j < acc + paso[a]:
                    anio = a
                    break
                acc += paso[a]
            base = anios[anio].copy()
            avance = min(1.0, (i - i_anios) / (i_cierre - i_anios))
            base = zoom(base, 1.0 + 0.03 * avance, centro=(540, 700))
        # textos
        if i < PORTADA + TRANS:
            base.alpha_composite(portada(D, 1.0 if i < PORTADA else 1 - (i - PORTADA) / TRANS))
        elif i < i_tarj:
            j, acc, anio = i - i_anios, 0, ANIO_1
            for a in range(ANIO_0, ANIO_1 + 1):
                if j < acc + paso[a]:
                    anio = a
                    break
                acc += paso[a]
            base.alpha_composite(contador(D, anio, min(1.0, (i - i_anios + 1) / 8)))
        elif i < i_cierre:
            k = (i - i_tarj) // TARJ
            base.alpha_composite(tarjeta(*tarjetas[k][:4], rampa(i, i_tarj + k * TARJ, i_tarj + (k + 1) * TARJ), tarjetas[k][4]))
        if i < i_cierre:
            base.alpha_composite(cache_leyenda)
            base.alpha_composite(cache_fuentes)
        else:
            base.alpha_composite(cierre(D, min(1.0, (i - i_cierre + 1) / 10)))
        base.convert("RGB").save(EDIT / f"{i:06d}.jpg", quality=93)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", str(EDIT / "%06d.jpg"),
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-preset", "slow", "-movflags", "+faststart",
                    str(SALIDA)], check=True)
    print(f"{total} cuadros ({total / FPS:.1f} s) -> {SALIDA}")


if __name__ == "__main__":
    main()
