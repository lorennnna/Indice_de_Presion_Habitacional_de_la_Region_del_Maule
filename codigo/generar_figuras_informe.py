"""Genera las figuras y tablas del informe técnico vigente.

Ejecutar desde la carpeta Entregables:

    python codigo/generar_figuras_informe.py

Entradas
    datos_preparados/base_analitica.csv                     indicadores comunales
    datos_preparados/cartografia_comunas_maule_minvu.json   polígonos comunales (solo para el mapa)
    resultados/robustez_monte_carlo_comunas.csv  bandas de puestos (analizar_sensibilidad_robustez.py)
    fuentes_originales/.../viviendas_censo2024.zip  (opcional; ver abajo)

Salidas
    datos_preparados/caracterizacion_viviendas_censo.csv    indicadores de vivienda del Censo 2024 por comuna
    resultados/caracterizacion_comunas.csv       variables de caracterización y grupo de cada comuna
    resultados/caracterizacion_grupos.csv        medianas por grupo
    informe_fuente/figuras/fig*.pdf              figuras del informe
    informe_fuente/tablas/*.tex                  tablas del informe

El microdato de viviendas (56 MB comprimido) solo se lee si
datos_preparados/caracterizacion_viviendas_censo.csv no existe; así el informe se
puede regenerar sin descargar el Censo.
"""
from __future__ import annotations

import csv
import io
import json
import zipfile
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.collections import PolyCollection
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.lines import Line2D

ROOT = Path(__file__).resolve().parents[1]
DATOS = ROOT / "datos_preparados"
RES = ROOT / "resultados"
FIG = ROOT / "informe_fuente" / "figuras"
TAB = ROOT / "informe_fuente" / "tablas"
VIVIENDAS_ZIP = ROOT / "fuentes_originales/demografia_presion_2026_11/viviendas_censo2024.zip"
CACHE_VIV = DATOS / "caracterizacion_viviendas_censo.csv"
for carpeta in (FIG, TAB, RES):
    carpeta.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------- estilo
VERDE, VERDE_CLARO, LIMA = "#007A63", "#52AC32", "#B9C606"
GRIS, GRIS_OSC = "#9AA5A2", "#3B4644"
COLOR_GRUPO = {
    "Presión alta y muchos requerimientos": VERDE,
    "Presión alta y pocos requerimientos": LIMA,
    "Presión baja y muchos requerimientos": "#4F7CAC",
    "Presión baja y pocos requerimientos": GRIS,
}
ORDEN_GRUPOS = list(COLOR_GRUPO)
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 9, "axes.titlesize": 10,
    "axes.labelsize": 9, "xtick.labelsize": 8, "ytick.labelsize": 8,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.edgecolor": GRIS_OSC, "axes.labelcolor": GRIS_OSC,
    "xtick.color": GRIS_OSC, "ytick.color": GRIS_OSC,
    "pdf.fonttype": 42, "savefig.bbox": "tight", "savefig.dpi": 300,
})
ANCHO = 6.3  # pulgadas, ancho de texto del informe


def coma(x: float, dec: int = 2) -> str:
    """Número con coma decimal y punto de miles, como en el informe."""
    s = f"{x:,.{dec}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return s.replace("-", "$-$") if s.startswith("-") else s


# ---------------------------------------------------------------- índice
INDICADORES = {
    "tasa_deficit": "Necesidad habitacional",
    "pobreza_ingresos": "Restricción económica",
    "permisos_por100": "Oferta residencial",
    "crecimiento_hogares": "Dinámica de hogares",
    "jefaturas_esperadas_por100": "Estructura etaria",
}


def leer_base() -> pd.DataFrame:
    base = pd.read_csv(DATOS / "base_analitica.csv", sep=";", encoding="utf-8-sig")
    for col in base.columns.drop(["COMUNA"]):
        base[col] = pd.to_numeric(base[col].astype(str).str.replace(",", "."), errors="coerce")
    assert len(base) == 30 and base["CUT"].is_unique
    return base


def calcular_indice(base: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series, pd.Series]:
    x = base[list(INDICADORES)]
    z = 100 * (x - x.min()) / (x.max() - x.min())
    z["permisos_por100"] = 100 - z["permisos_por100"]  # Orientación adoptada: menos oferta autorizada por hogar eleva el puntaje de presión.
    r = z.corr(method="spearman")  # CRITIC no paramétrico
    c = z.std(ddof=1) * (1 - r).sum()
    w = c / c.sum()
    indice = z @ w
    # PC1 sobre la matriz de correlaciones, signo alineado con el promedio
    zs = (z - z.mean()) / z.std(ddof=1)
    val, vec = np.linalg.eigh(np.corrcoef(zs.T.values))
    v = vec[:, np.argmax(val)]
    pc1 = pd.Series(zs.values @ v, index=z.index)
    if np.corrcoef(pc1, z.mean(axis=1))[0, 1] < 0:
        pc1 = -pc1
    return z, w, indice.rename("indice"), pc1.rename("pc1")


# ---------------------------------------------------------------- viviendas Censo
def caracterizacion_viviendas(cuts: set[int]) -> pd.DataFrame:
    if CACHE_VIV.exists():
        return pd.read_csv(CACHE_VIV)
    if not VIVIENDAS_ZIP.exists():
        raise FileNotFoundError(
            f"Falta {CACHE_VIV.name} y el microdato {VIVIENDAS_ZIP.name}. "
            "Ejecute codigo/descargar_fuentes.py.")
    # contadores por comuna
    k = ["viv", "rural", "ocup_pres", "hac_val", "hac", "par_val", "par_trad",
         "estado_val", "temporada", "venta_arriendo"]
    t = {cut: dict.fromkeys(k, 0) for cut in cuts}
    with zipfile.ZipFile(VIVIENDAS_ZIP) as zf, zf.open("viviendas_censo2024.csv") as fh:
        lector = csv.DictReader(io.TextIOWrapper(fh, encoding="utf-8"), delimiter=";")
        for f in lector:
            cut = int(f["comuna"])
            if cut not in t:
                continue
            c = t[cut]
            if f["p2_tipo_vivienda"] in {"", "NA"}:  # solo viviendas particulares
                continue
            c["viv"] += 1
            c["rural"] += f["area"] == "2"
            if f["p3b_estado_ocupacion"] not in {"", "NA"}:
                c["estado_val"] += 1
                c["temporada"] += f["p3b_estado_ocupacion"] == "8"
                c["venta_arriendo"] += f["p3b_estado_ocupacion"] == "7"
            if f["indice_hacinamiento"] in {"1", "2", "3"}:
                c["hac_val"] += 1
                c["hac"] += f["indice_hacinamiento"] in {"2", "3"}
            if f["p4a_mat_paredes"] in {"1", "2", "3", "4", "5", "6"}:
                c["par_val"] += 1
                c["par_trad"] += f["p4a_mat_paredes"] in {"5", "6"}
    filas = []
    for cut, c in t.items():
        filas.append({
            "CUT": cut,
            "viviendas_particulares": c["viv"],
            "rural_pct": 100 * c["rural"] / c["viv"],
            "temporada_pct": 100 * c["temporada"] / c["estado_val"],
            "venta_arriendo_pct": 100 * c["venta_arriendo"] / c["estado_val"],
            "hacinamiento_pct": 100 * c["hac"] / c["hac_val"],
            "paredes_adobe_precario_pct": 100 * c["par_trad"] / c["par_val"],
            "validas_estado": c["estado_val"], "validas_hacinamiento": c["hac_val"],
            "validas_paredes": c["par_val"],
        })
    df = pd.DataFrame(filas).sort_values("CUT")
    df.to_csv(CACHE_VIV, index=False)
    return df


# ---------------------------------------------------------------- figuras
def fig_mapa(df: pd.DataFrame) -> None:
    """Mapa con escala continua y la misma rampa de colores del explorador HTML.

    La escala va de 30 a 85 puntos (rango observado: 33,1 a 83,1) para que la rampa use todo su contraste.
    """
    from matplotlib.colors import LinearSegmentedColormap, Normalize
    from matplotlib.cm import ScalarMappable
    geo = json.loads((DATOS / "cartografia_comunas_maule_minvu.json").read_text(encoding="utf-8"))
    valor = df.set_index("CUT")["indice"]
    paradas = ["#F2F6DC", LIMA, VERDE_CLARO, VERDE, "#004639"]
    cmap = LinearSegmentedColormap.from_list("presion", paradas)
    norma = Normalize(30, 85)
    polys, cols, centros = [], [], {}
    for f in geo["features"]:
        cut = int(f["attributes"]["CUT_COM"])
        anillos = [np.asarray(a) for a in f["geometry"]["rings"]]
        mayor = max(anillos, key=lambda a: abs(np.sum(a[:-1, 0] * a[1:, 1] - a[1:, 0] * a[:-1, 1])))
        centros[cut] = mayor.mean(axis=0)
        for a in anillos:
            polys.append(a)
            cols.append(cmap(norma(valor[cut])))
    fig, (ax, axl) = plt.subplots(1, 2, figsize=(4.7, 2.75), gridspec_kw={"width_ratios": [1.9, 1]})
    fig.subplots_adjust(left=0.0, right=1.0, top=1.0, bottom=0.0, wspace=0.03)
    ax.add_collection(PolyCollection(polys, facecolors=cols, edgecolor="white", linewidth=0.5))
    ax.autoscale_view()
    ax.set_aspect(1 / np.cos(np.deg2rad(35.6)))
    ax.axis("off")
    top = df.nsmallest(10, "puesto")
    for r in top.itertuples():
        x, y = centros[int(r.CUT)]
        ax.text(x, y, str(int(r.puesto)), fontsize=7.5, ha="center", va="center", fontweight="bold",
                color=GRIS_OSC, bbox=dict(boxstyle="circle,pad=0.25", fc="white", ec=GRIS_OSC, lw=0.5))
    axl.axis("off")
    cax = axl.inset_axes([0.04, 0.60, 0.80, 0.045])
    cb = fig.colorbar(ScalarMappable(norm=norma, cmap=cmap), cax=cax, orientation="horizontal")
    cb.set_ticks([30, 50, 70, 85])
    cb.ax.tick_params(labelsize=7.5, length=2)
    cb.outline.set_linewidth(0.4)
    axl.text(0.02, 0.70, "Índice de presión\nhabitacional (puntos)", fontsize=8.5, va="bottom",
             transform=axl.transAxes)
    axl.text(0.02, 0.50, "Menor", fontsize=7.5, va="top", color=GRIS_OSC, transform=axl.transAxes)
    axl.text(0.86, 0.50, "Mayor", fontsize=7.5, va="top", ha="right", color=GRIS_OSC, transform=axl.transAxes)
    lista = "\n".join(f"{int(r.puesto):>2}. {r.COMUNA} ({coma(r.indice, 1)})" for r in top.itertuples())
    axl.text(0.02, 0.41, "Diez mayores puntajes\n" + lista, fontsize=8, va="top", transform=axl.transAxes,
             linespacing=1.45)
    fig.savefig(FIG / "fig_mapa_indice.pdf")
    plt.close(fig)


def fig_pesos(w: pd.Series) -> None:
    s = (100 * w).rename(index=INDICADORES).sort_values()
    fig, ax = plt.subplots(figsize=(ANCHO, 2.2))
    ax.barh(s.index, s.values, color=VERDE, height=0.6)
    ax.axvline(20, color=GRIS, ls="--", lw=0.8)
    ax.text(20.2, 4.45, "pesos iguales (20 %)", fontsize=7, color=GRIS_OSC, va="bottom")
    ax.set_ylim(-0.5, 5.0)
    for i, v in enumerate(s.values):
        ax.text(v + 0.3, i, coma(v) + " %", va="center", fontsize=8)
    ax.set_xlim(0, 26)
    ax.set_xlabel("Peso CRITIC (%)")
    fig.savefig(FIG / "fig_pesos_critic.pdf")
    plt.close(fig)


def fig_ranking(df: pd.DataFrame) -> None:
    d = df.sort_values("indice")
    fig, ax = plt.subplots(figsize=(ANCHO, 4.05))
    ax.barh(d.COMUNA, d.indice, color=[COLOR_GRUPO[g] for g in d.grupo], height=0.7)
    ax.axvline(df.indice.median(), color=GRIS_OSC, ls="--", lw=0.8)
    for i, v in enumerate(d.indice):
        ax.text(v + 0.6, i, coma(v, 1), va="center", fontsize=7)
    ax.set_xlim(0, 92)
    ax.set_ylim(-0.6, 29.6)
    ax.set_xlabel("Índice de presión habitacional (0–100)")
    ax.legend(handles=[Line2D([], [], marker="s", ls="", color=c, label=g, markersize=7)
                       for g, c in COLOR_GRUPO.items()]
              + [Line2D([], [], color=GRIS_OSC, ls="--", lw=0.8,
                        label=f"Mediana regional = {coma(df.indice.median())}")],
              loc="upper center", bbox_to_anchor=(0.45, -0.115), ncol=2, fontsize=7, frameon=False)
    fig.savefig(FIG / "fig_ranking_indice.pdf")
    plt.close(fig)


def fig_niveles_percentiles(df: pd.DataFrame) -> pd.DataFrame:
    """Posición percentil de cada comuna en el índice y en los requerimientos, sin umbrales.

    Percentil = 100 (rango - 1) / (n - 1): 0 es el menor valor y 100 el mayor entre las 30 comunas.
    """
    n = len(df)
    d = df.copy()
    d["p_ind"] = 100 * (d.indice.rank() - 1) / (n - 1)
    d["p_req"] = 100 * (d.requerimientos.rank() - 1) / (n - 1)
    fig, ax = plt.subplots(figsize=(5.4, 4.0))
    ax.grid(color="#E3E7E5", lw=.6, zorder=0)
    ax.set_axisbelow(True)
    ax.scatter(d.p_req, d.p_ind, s=40, color=VERDE, edgecolor="white", lw=.6, zorder=3)
    textos = [ax.text(r.p_req, r.p_ind, r.COMUNA, fontsize=8.6, color="#111", zorder=4) for r in d.itertuples()]
    ax.set_xlim(-4, 108)
    ax.set_ylim(-4, 108)
    ax.set_xticks([0, 25, 50, 75, 100])
    ax.set_yticks([0, 25, 50, 75, 100])
    try:
        from adjustText import adjust_text
        adjust_text(textos, x=d.p_req.to_numpy(), y=d.p_ind.to_numpy(), ax=ax, expand=(1.1, 1.5),
                    force_text=(0.4, 0.6), arrowprops=dict(arrowstyle="-", color=GRIS, lw=.4))
    except ImportError:
        pass
    ax.set_xlabel("Requerimientos MINVU (percentil)  →  mayor necesidad", fontsize=9.6)
    ax.set_ylabel("Índice de presión (percentil)  →  mayor prioridad", fontsize=9.6)
    ax.tick_params(labelsize=9)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    fig.savefig(FIG / "fig_niveles_percentiles.pdf")
    plt.close(fig)
    d[["CUT", "COMUNA", "indice", "requerimientos", "p_ind", "p_req"]].to_csv(
        RES / "niveles_prioridad_percentiles.csv", index=False, encoding="utf-8-sig")
    return d


def fig_critic_pc1(df: pd.DataFrame) -> None:
    fig, ax = plt.subplots(figsize=(4.6, 4.3))
    ax.plot([1, 30], [1, 30], color=GRIS, lw=0.8, ls="--")
    ax.scatter(df.puesto, df.puesto_pc1, s=26, color=VERDE, zorder=3, edgecolor="white", lw=0.5)
    for r in df.itertuples():
        if abs(r.puesto - r.puesto_pc1) >= 10 or r.puesto <= 5:
            ax.annotate(r.COMUNA, (r.puesto, r.puesto_pc1), xytext=(4, 2), textcoords="offset points",
                        fontsize=6.8)
    ax.set_xlim(0, 31)
    ax.set_ylim(0, 31)
    ax.invert_xaxis()
    ax.invert_yaxis()
    ax.set_xlabel("Puesto según CRITIC (1 = mayor presión)")
    ax.set_ylabel("Puesto según PC1")
    fig.savefig(FIG / "fig_critic_pc1.pdf")
    plt.close(fig)


def fig_bandas(df: pd.DataFrame) -> None:
    mc = pd.read_csv(RES / "robustez_monte_carlo_comunas.csv", encoding="utf-8-sig")
    mc = mc[mc.escenario.str.lower().str.startswith("conjunto")]
    if mc.empty:
        return
    mc = mc.merge(df[["CUT", "grupo"]], on="CUT").sort_values("puesto_base", ascending=False)
    fig, ax = plt.subplots(figsize=(ANCHO, 6.4))
    y = np.arange(len(mc))
    ax.hlines(y, mc.puesto_p05, mc.puesto_p95, color=[COLOR_GRUPO[g] for g in mc.grupo], lw=3.2)
    ax.scatter(mc.puesto_base, y, color="black", s=12, zorder=3, label="Puesto del índice principal")
    ax.set_yticks(y)
    ax.set_yticklabels(mc.COMUNA, fontsize=8)
    ax.set_ylim(-0.7, len(mc)-0.3)
    ax.tick_params(axis="y", length=0, pad=5)
    ax.set_xlim(0.5, 30.5)
    ax.set_xticks([1, 5, 10, 15, 20, 25, 30])
    ax.invert_xaxis()
    ax.set_xlabel("Puesto (banda del percentil 5 al 95 en 10.000 simulaciones; 1 = mayor presión)")
    ax.legend(handles=[Line2D([], [], marker="o", ls="", color="black", markersize=4,
                              label="Puesto del índice principal")]
              + [Line2D([], [], color=c, lw=3, label=g) for g, c in COLOR_GRUPO.items()],
              loc="upper center", bbox_to_anchor=(0.45, -0.09), ncol=2, fontsize=6.8, frameon=False)
    fig.savefig(FIG / "fig_bandas_puestos.pdf")
    plt.close(fig)


CARACT = {
    "segmento_30_44_pct": ("Población de 30 a 44 años", "%"),
    "contrayentes_por1000_15mas_ref2024": ("Contrayentes de matrimonio", "por 1.000 hab. de 15+"),
    "nacidos_por1000_ref2024": ("Nacidos vivos", "por 1.000 hab."),
    "separadas_pct": ("Personas separadas", "% de respuestas válidas, 15+"),
    "divorciadas_pct": ("Personas divorciadas", "% de respuestas válidas, 15+"),
    "rural_pct": ("Viviendas en área rural", "%"),
    "temporada_pct": ("Viviendas de temporada (veraneo o uso temporal)", "%"),
    "venta_arriendo_pct": ("Viviendas desocupadas en venta o arriendo", "%"),
    "hacinamiento_pct": ("Viviendas con hacinamiento", "%"),
    "paredes_adobe_precario_pct": ("Paredes de adobe, barro o material precario", "%"),
    "sin_llave_interior": ("Viviendas sin agua por llave interior", "%"),
}


def fig_caracterizacion(cg: pd.DataFrame, regional: pd.Series) -> None:
    vars_ = list(CARACT)
    n = len(vars_)
    ncol = 4
    nrow = int(np.ceil((n + 1) / ncol))
    fig, axs = plt.subplots(nrow, ncol, figsize=(ANCHO, 1.9 * nrow))
    etiquetas = ["Alta + muchos", "Alta + pocos", "Baja + muchos", "Baja + pocos"]
    for ax, v in zip(axs.flat, vars_):
        vals = cg.loc[ORDEN_GRUPOS, v].values
        ax.bar(range(4), vals, color=[COLOR_GRUPO[g] for g in ORDEN_GRUPOS], width=0.7)
        ax.axhline(regional[v], color=GRIS_OSC, ls="--", lw=0.7)
        nombre, unidad = CARACT[v]
        import textwrap
        ax.set_title(textwrap.fill(nombre, 22) + "\n" + textwrap.fill(f"({unidad})", 22), fontsize=7, loc="left")
        ax.set_xticks(range(4))
        ax.set_xticklabels(etiquetas, fontsize=5.8, rotation=30, ha="right")
        ax.tick_params(axis="y", labelsize=6.5)
        ax.set_ylim(0, max(vals.max(), regional[v]) * 1.22)
        for i, val in enumerate(vals):
            ax.text(i, val, coma(val, 1), ha="center", va="bottom", fontsize=6)
    for ax in list(axs.flat)[n:]:
        ax.axis("off")
    ax = list(axs.flat)[n]
    ax.legend(handles=[Line2D([], [], color=GRIS_OSC, ls="--", lw=0.8, label="Mediana regional (30 comunas)")]
              + [Line2D([], [], marker="s", ls="", color=c, label=g, markersize=6)
                 for g, c in COLOR_GRUPO.items()], loc="center", fontsize=6.3, frameon=False)
    fig.tight_layout(h_pad=1.1)
    fig.savefig(FIG / "fig_caracterizacion_grupos.pdf")
    plt.close(fig)


UNIDADES = {
    "tasa_deficit": "Req./100 hogares",
    "pobreza_ingresos": "% personas",
    "permisos_por100": "Viv./100 hogares",
    "crecimiento_hogares": "% anual",
    "jefaturas_esperadas_por100": "Jefes/100 resid.",
}
CORTOS = {"tasa_deficit": "Necesidad", "pobreza_ingresos": "Pobreza", "permisos_por100": "Oferta (inv.)",
          "crecimiento_hogares": "Dinámica", "jefaturas_esperadas_por100": "Edad"}


def _caja_hist(a_box, a_hist, x, nombres, etiqueta):
    a_box.boxplot(x, orientation="horizontal", widths=.5, patch_artist=True,
                  boxprops=dict(facecolor=LIMA, alpha=.6), medianprops=dict(color=GRIS_OSC, lw=1.3),
                  flierprops=dict(marker="o", mfc=VERDE, mec="white", ms=5))
    a_box.set_yticks([])
    a_box.set_ylim(.6, 1.8)
    a_box.spines["left"].set_visible(False)
    q1, q3 = x.quantile([.25, .75])
    ric = q3 - q1
    atip = x[(x < q1 - 1.5 * ric) | (x > q3 + 1.5 * ric)].sort_values()
    for j, (idx, val) in enumerate(atip.items()):
        a_box.annotate(nombres[idx], (val, 1), xytext=(0, 6 if j % 2 == 0 else 16),
                       textcoords="offset points", fontsize=5.8, ha="center", color=GRIS_OSC)
    a_hist.hist(x, bins=10, color=VERDE, edgecolor="white")
    a_hist.axvline(x.median(), color=GRIS_OSC, ls="--", lw=.8)
    a_hist.set_xlabel(etiqueta, fontsize=6.5)
    a_hist.tick_params(labelsize=6.5)


def fig_distribuciones(base: pd.DataFrame, z: pd.DataFrame) -> None:
    """Una figura por dimensión: boxplot sobre histograma del puntaje normalizado (oferta invertida),
    con el resultado de la prueba de Shapiro-Wilk en la leyenda.

    La prueba se calcula sobre el indicador original; la normalización mínimo-máximo y la
    inversión de la oferta no cambian el estadístico W.
    """
    from scipy import stats
    for k, c in enumerate(INDICADORES):
        w, p = stats.shapiro(base[c])
        fig, (a_box, a_hist) = plt.subplots(2, 1, figsize=(3.0, 2.25), sharex=True,
                                            gridspec_kw={"height_ratios": [.8, 2], "hspace": .05})
        fig.subplots_adjust(left=.14, right=.97, top=.93, bottom=.17)
        _caja_hist(a_box, a_hist, z[c], base["COMUNA"], "Puntaje normalizado (0–100)")
        a_hist.set_ylabel("Comunas", fontsize=7)
        a_hist.set_xlim(-4, 104)
        texto_p = "p < 0,001" if p < .001 else f"p = {coma(p, 3)}"
        cuenta = np.histogram(z[c], bins=10)[0].max()
        a_hist.set_ylim(0, cuenta * 1.55)
        a_hist.legend(handles=[Line2D([], [], color=GRIS_OSC, ls="--", lw=.8, label="Mediana"),
                               Line2D([], [], ls="", label=f"Shapiro–Wilk: W = {coma(w, 3)}; {texto_p}")],
                      fontsize=6.2, frameon=True, framealpha=1, edgecolor="white", ncol=1,
                      loc="upper left" if c != "permisos_por100" else "upper left", handlelength=1.4,
                      borderaxespad=0.2)
        fig.savefig(FIG / f"fig_dist_{k + 1}_{c}.pdf", bbox_inches=None)  # mismo tamaño en los cinco paneles
        plt.close(fig)


def fig_matrices_correlacion(base: pd.DataFrame) -> None:
    x = base[list(INDICADORES)].copy()
    x["permisos_por100"] = -x["permisos_por100"]
    x.columns = [CORTOS[c] for c in INDICADORES]
    cmap = LinearSegmentedColormap.from_list("d", ["#4F7CAC", "#F4F6F1", VERDE])
    fig, axs = plt.subplots(1, 2, figsize=(ANCHO, 3.4), gridspec_kw={"wspace": .35})
    for ax, (m, t) in zip(axs, [("pearson", "Pearson"), ("spearman", "Spearman")]):
        r = x.corr(m).values
        n = len(r)
        im = ax.imshow(np.ma.array(r, mask=np.triu(np.ones_like(r, bool), 1)), cmap=cmap, vmin=-1, vmax=1)
        for i in range(n):
            for j in range(i + 1):
                ax.text(j, i, coma(r[i, j]), ha="center", va="center", fontsize=7,
                        fontweight="bold" if abs(r[i, j]) >= .3 and i != j else None,
                        color="white" if abs(r[i, j]) > .6 else "#222")
        etiquetas = list(x.columns)
        ax.set_xticks(range(n))
        ax.set_xticklabels(etiquetas, fontsize=6.5, rotation=35, ha="right")
        ax.set_yticks(range(n))
        ax.set_yticklabels(etiquetas, fontsize=6.5)
        for sp in ax.spines.values():
            sp.set_visible(False)
        ax.set_title(t, fontweight="bold", loc="left", fontsize=9)
    cb = fig.colorbar(im, ax=axs, shrink=.75, pad=.02)
    cb.ax.tick_params(labelsize=6.5)
    fig.savefig(FIG / "fig_matrices_correlacion.pdf")
    plt.close(fig)


# ---------------------------------------------------------------- tablas LaTeX
def tabla_caracterizacion(cg: pd.DataFrame, regional: pd.Series, n: pd.Series) -> None:
    filas = []
    for v, (nombre, unidad) in CARACT.items():
        celdas = " & ".join(coma(cg.loc[g, v], 1) for g in ORDEN_GRUPOS)
        unidad_tex = unidad.replace("%", "\\%")
        filas.append(f"{nombre} ({unidad_tex}) & {celdas} & {coma(regional[v], 1)}\\\\")
    filas.append("\\midrule")
    filas.append("Número de comunas & " + " & ".join(str(int(n[g])) for g in ORDEN_GRUPOS) + " & 30\\\\")
    filas.append("\\bottomrule")
    (TAB / "tabla_caracterizacion.tex").write_text("\n".join(filas) + "\n", encoding="utf-8")


def tabla_decision() -> None:
    """Muestra porcentajes de presencia en el grupo original y de la alternativa con mayor frecuencia de ingreso."""
    mc = pd.read_csv(RES / "robustez_monte_carlo_comunas.csv", encoding="utf-8-sig")
    mc = mc[mc.escenario.str.lower().str.startswith("conjunto")].copy()
    n = 10_000
    alternativa = mc.loc[~mc.prioritaria_base].nlargest(1, "probabilidad_prioridad_mediana").CUT
    seleccion = mc[mc.prioritaria_base | mc.CUT.isin(alternativa)]
    filas = []
    for r in seleccion.sort_values("probabilidad_prioridad_mediana", ascending=False).itertuples():
        p = r.probabilidad_prioridad_mediana
        ee = 100 * np.sqrt(p * (1 - p) / n)
        filas.append(f"{r.COMUNA} & {int(r.puesto_base)} & {int(r.puesto_p05)}--{int(r.puesto_p95)} & "
                     f"{coma(100 * p, 1)} & {coma(ee, 2)}\\\\")
    filas.append("\\bottomrule")
    (TAB / "tabla_decision.tex").write_text("\n".join(filas) + "\n", encoding="utf-8")


def tabla_completa(df: pd.DataFrame, z: pd.DataFrame) -> None:
    """Las 30 comunas con su índice, sus cinco puntajes de dimensión y su grupo."""
    corto = {g: g.replace("Presión ", "").replace(" y ", " / ").replace(" requerimientos", "").capitalize()
             for g in ORDEN_GRUPOS}
    d = pd.concat([df, z.add_prefix("z_")], axis=1).sort_values("puesto")
    d.to_csv(RES / "indice_completo_30_comunas.csv", index=False, encoding="utf-8-sig")
    filas = []
    for r in d.itertuples():
        dims = " & ".join(coma(getattr(r, "z_" + c), 1) for c in INDICADORES)
        filas.append(f"{r.puesto} & {r.COMUNA} & {coma(r.indice)} & {dims} & {coma(r.requerimientos, 0)} & "
                     f"{coma(100 * r.requerimientos / r.hogares)} & {corto[r.grupo]}\\\\")
    (TAB / "tabla_completa.tex").write_text("\n".join(filas) + "\n", encoding="utf-8")


# ---------------------------------------------------------------- principal
def main() -> None:
    base = leer_base()
    z, w, indice, pc1 = calcular_indice(base)
    df = base[["CUT", "COMUNA", "hogares", "requerimientos"]].copy()
    df["indice"] = indice
    df["puesto"] = df.indice.rank(ascending=False, method="min").astype(int)
    df["puesto_pc1"] = pc1.rank(ascending=False, method="min").astype(int)

    # control: el índice recalculado coincide con el publicado
    pub = pd.read_csv(RES / "indice_5dimensiones_critic.csv", encoding="utf-8-sig")
    chk = df.merge(pub[["CUT", "indice_presion"]], on="CUT")
    assert np.allclose(chk.indice, chk.indice_presion, atol=1e-8), "El índice no coincide con resultados/"

    med_i, med_r = df.indice.median(), df.requerimientos.median()
    alta = df.indice > med_i
    muchos = df.requerimientos > med_r
    df["grupo"] = np.select(
        [alta & muchos, alta & ~muchos, ~alta & muchos],
        ORDEN_GRUPOS[:3], ORDEN_GRUPOS[3])

    # caracterización
    viv = caracterizacion_viviendas(set(df.CUT))
    car = df.merge(base, on=["CUT", "COMUNA", "hogares", "requerimientos"]).merge(viv, on="CUT")
    cols = list(CARACT)
    car[["CUT", "COMUNA", "grupo", "indice", "requerimientos"] + cols].to_csv(
        RES / "caracterizacion_comunas.csv", index=False, encoding="utf-8-sig")
    cg = car.groupby("grupo")[cols].median().loc[ORDEN_GRUPOS]
    cg.to_csv(RES / "caracterizacion_grupos.csv", encoding="utf-8-sig")
    regional = car[cols].median()
    n = car.grupo.value_counts()

    fig_mapa(df)
    fig_pesos(w)
    fig_ranking(df)
    fig_niveles_percentiles(df)
    fig_critic_pc1(df)
    fig_bandas(df)
    fig_caracterizacion(cg, regional)
    fig_distribuciones(base, z)
    fig_matrices_correlacion(base)
    tabla_caracterizacion(cg, regional, n)
    tabla_decision()
    tabla_completa(df, z)
    print("Figuras en", FIG.relative_to(ROOT), "y tablas en", TAB.relative_to(ROOT))


if __name__ == "__main__":
    main()
