"""P05 · Figuras para el README y la web (marca Kaimind, fondo claro).

  output/fig_historia.png   arriba: redes registradas y visibles al 15 de junio, 2004-2026 (un solo eje);
                            abajo: redes registradas hoy, según el año en que se asignó su ASN (2019+ en verde)

Las cifras salen de output/p05_series.json y p05_cifras.json. Colores validados con el validador de la guía
de visualización (azul #1F2AA5 y verde #4CAE7E; separación CVD y visión normal en verde).

Uso: py -3.11 -P -E p05-redes/figuras.py
"""

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager  # noqa: E402

AQUI = Path(__file__).resolve().parent
OUT = AQUI / "output"
POP = Path("C:/Users/rosch/Desktop/Kaimind/BRANDING_ KAIMIND/06. TIPOGRAFIAS/02. SECUNDARIA/Poppins_Complete/Fonts/OTF")
AZUL, VERDE, GRIS, TINTA, LINEA = "#1F2AA5", "#4CAE7E", "#6B7280", "#111827", "#E5E7EB"


def main() -> None:
    for nombre in ("Poppins-Regular.otf", "Poppins-Medium.otf", "Poppins-SemiBold.otf", "Poppins-SemiBoldItalic.otf"):
        font_manager.fontManager.addfont(str(POP / nombre))
    plt.rcParams.update({"font.family": "Poppins", "axes.edgecolor": LINEA, "axes.labelcolor": GRIS, "xtick.color": GRIS,
                         "ytick.color": GRIS, "axes.spines.top": False, "axes.spines.right": False, "font.size": 12})
    s = json.loads((OUT / "p05_series.json").read_text(encoding="utf-8"))
    c = json.loads((OUT / "p05_cifras.json").read_text(encoding="utf-8"))["cifras"]
    anual = s["anual"]["valores"]
    anios = [v["anio"] for v in anual]
    reg = [v["registradas"] for v in anual]
    vis = [v["visibles"] for v in anual]
    asig = {int(a): n for a, n in s["asignaciones_por_anio_redes_vigentes"].items()}
    xs = list(range(min(asig), max(asig) + 1))

    fig, (a1, a2) = plt.subplots(2, 1, figsize=(10.8, 10.8), dpi=100, gridspec_kw={"height_ratios": [1.15, 1], "hspace": 0.42, "top": 0.84})
    fig.patch.set_facecolor("white")
    titulo = f"{c['pct_redes_nacidas_desde_2019']['redondeo']} redes propias del internet venezolano" + chr(10) + "nacieron desde 2019"
    fig.text(0.07, 0.948, titulo,
             fontsize=21, fontweight="semibold", fontstyle="italic", color=TINTA, va="center", linespacing=1.15)
    fig.text(0.07, 0.902, "7 in 10 of Venezuela's own internet networks were born in 2019 or later", fontsize=13, color=GRIS)

    a1.plot(anios, reg, color=AZUL, lw=2, solid_capstyle="round")
    a1.plot(anios, vis, color=VERDE, lw=2, solid_capstyle="round")
    a1.annotate(f"Registradas · {reg[-1]}", (anios[-1], reg[-1]), xytext=(6, 0), textcoords="offset points", va="center", color=TINTA, fontsize=12)
    a1.annotate(f"Visibles · {vis[-1]}", (anios[-1], vis[-1]), xytext=(6, 0), textcoords="offset points", va="center", color=TINTA, fontsize=12)
    a1.set_title("Redes al 15 de junio de cada año (visibles: rrc00 + route-views2)", loc="left", fontsize=13, color=TINTA, pad=10)
    a1.grid(axis="y", color=LINEA, lw=0.8)
    a1.set_xlim(anios[0] - 0.5, anios[-1] + 4.5)
    a1.set_xticks(range(2005, anios[-1] + 1, 5))
    a1.set_ylim(0, max(reg) * 1.1)
    a1.axvline(2020, color=GRIS, lw=0.8, ls=(0, (3, 3)))
    a1.text(2020 - 0.3, max(reg) * 1.02, f"quiebre {c['quiebre_asignaciones']['valor'][0]}", ha="right", color=GRIS, fontsize=11)

    colores = [VERDE if x >= 2019 else AZUL for x in xs]
    a2.bar(xs, [asig.get(x, 0) for x in xs], color=colores, width=0.78, edgecolor="white", linewidth=2)
    a2.set_title("Redes registradas hoy, según el año en que se asignó su ASN", loc="left", fontsize=13, color=TINTA, pad=10)
    a2.grid(axis="y", color=LINEA, lw=0.8)
    a2.set_axisbelow(True)
    antes = sum(n for a, n in asig.items() if a < 2019)
    desde = sum(n for a, n in asig.items() if a >= 2019)
    a2.text(2006, max(asig.values()) * 0.85, f"Antes de 2019: {antes}", color=AZUL, fontsize=13, fontweight="medium")
    a2.text(2006, max(asig.values()) * 0.68, f"Desde 2019: {desde}", color="#2F7D57", fontsize=13, fontweight="medium")
    fig.text(0.07, 0.025, "Fuentes: LACNIC (archivos delegated 2004-2026 y del 1-dic-2026), RIPE NCC RIS, RouteViews (CC BY 4.0). "
             "Kaimind · Venezuela en datos abiertos", fontsize=10, color=GRIS)
    fig.savefig(OUT / "fig_historia.png", facecolor="white")
    print("figura:", OUT / "fig_historia.png")


if __name__ == "__main__":
    main()
