"""Diagnóstico y sensibilidad de la ponderación CRITIC no paramétrica.

Ejecutar desde la carpeta Entregables:

    python codigo/validez_pesos_edad.py

1. Normalidad: prueba de Shapiro–Wilk y conteo de atípicos (regla de 1,5 RIC) de cada
   indicador. Describe distribuciones; no determina por sí sola la elección de correlación.
2. CRITIC con Pearson frente a CRITIC con Spearman: pesos y comparación de rankings.
3. Bootstrap de los pesos CRITIC (Spearman): se remuestrean las 30 comunas con
   reemplazo (5.000 réplicas, semilla 20261130) y en cada réplica se recalculan la
   normalización y los pesos. Los vectores completos se aplican a la matriz
   normalizada original fija para evaluar puestos, top 5 y prioridades.
4. Correlaciones descriptivas del indicador de estructura etaria y de oferta con dinámica.

Entradas: datos_preparados/base_analitica.csv y datos_preparados/censo_por_edad.csv.
Salidas: resultados/normalidad_indicadores.csv, resultados/critic_pearson_vs_spearman.csv,
resultados/comparacion_rankings_pearson_spearman.csv, resultados/bootstrap_pesos_critic.csv
e informe_fuente/tablas/tabla_{normalidad,pearson_spearman,bootstrap_pesos}.tex.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

from sensibilidad_corte_permisos import COLS, coma, leer_base

ROOT = Path(__file__).resolve().parents[1]
DATOS, RES, TAB = ROOT / "datos_preparados", ROOT / "resultados", ROOT / "informe_fuente" / "tablas"
NOMBRES = ["Necesidad habitacional", "Restricción económica", "Oferta residencial",
           "Dinámica de hogares", "Estructura etaria"]
B, SEMILLA = 5_000, 20261130


def normalizar(x: pd.DataFrame) -> pd.DataFrame:
    if not (x.max() > x.min()).all():
        raise ValueError("Cada indicador debe tener variación para aplicar min–max")
    z = 100 * (x - x.min()) / (x.max() - x.min())
    z["permisos_por100"] = 100 - z["permisos_por100"]
    return z


def pesos(x: pd.DataFrame, metodo: str = "spearman") -> np.ndarray:
    z = normalizar(x)
    c = z.std(ddof=1) * (1 - z.corr(method=metodo)).sum()
    if not np.isfinite(c).all() or (c < 0).any() or c.sum() <= 0:
        raise ValueError("Los contrastes deben ser no negativos y su suma positiva")
    return (100 * c / c.sum()).values


def main() -> None:
    base = leer_base().set_index("COMUNA")
    x = base[COLS]

    # 1. normalidad y atípicos
    filas = []
    for c, nombre in zip(COLS, NOMBRES):
        w, p = stats.shapiro(x[c])
        q1, q3 = x[c].quantile([.25, .75])
        ric = q3 - q1
        atip = int(((x[c] < q1 - 1.5 * ric) | (x[c] > q3 + 1.5 * ric)).sum())
        filas.append({"dimension": nombre, "W": w, "p_valor": p, "asimetria": x[c].skew(), "atipicos": atip})
    norm = pd.DataFrame(filas)
    norm.to_csv(RES / "normalidad_indicadores.csv", index=False, encoding="utf-8-sig")
    lin = [f"{r.dimension} & {coma(r.W, 3)} & {'$<0{,}001$' if r.p_valor < .001 else coma(r.p_valor, 3)} & "
           f"{coma(r.asimetria)} & {r.atipicos} & {'Se rechaza' if r.p_valor < .05 else 'No se rechaza'}\\\\"
           for r in norm.itertuples()]
    (TAB / "tabla_normalidad.tex").write_text("\n".join(lin + ["\\bottomrule"]) + "\n", encoding="utf-8")
    print(norm.round(4).to_string(index=False))

    # 2. Pearson frente a Spearman
    wp, ws = pesos(x, "pearson"), pesos(x, "spearman")
    zp = normalizar(x)
    ip, is_ = zp @ (wp / 100), zp @ (ws / 100)
    rp, rs = ip.rank(ascending=False, method="min"), is_.rank(ascending=False, method="min")
    rho = ip.rank().corr(is_.rank())
    tau = stats.kendalltau(ip, is_)[0]
    req = base["requerimientos"]
    gp = set(ip.index[(ip > ip.median()) & (req > req.median())])
    gs = set(is_.index[(is_ > is_.median()) & (req > req.median())])
    comp = pd.DataFrame({"dimension": NOMBRES, "peso_pearson": wp, "peso_spearman": ws})
    comp.to_csv(RES / "critic_pearson_vs_spearman.csv", index=False, encoding="utf-8-sig")
    lin = [f"{r.dimension} & {coma(r.peso_pearson)} & {coma(r.peso_spearman)} & "
           f"{coma(r.peso_spearman - r.peso_pearson)}\\\\" for r in comp.itertuples()]
    (TAB / "tabla_pearson_spearman.tex").write_text("\n".join(lin + ["\\bottomrule"]) + "\n", encoding="utf-8")
    pd.DataFrame({"indice_spearman": is_, "puesto_spearman": rs, "indice_pearson": ip, "puesto_pearson": rp}
                 ).to_csv(RES / "comparacion_rankings_pearson_spearman.csv", encoding="utf-8-sig")
    print(f"Rankings Pearson vs Spearman: rho = {rho:.4f}, tau = {tau:.3f}, "
          f"máx. cambio = {int((rp - rs).abs().max())} puestos, top 5 común = "
          f"{len(set(ip.nlargest(5).index) & set(is_.nlargest(5).index))}, "
          f"grupo prioritario común = {len(gp & gs)}/{len(gs)}")

    # 3. Bootstrap conjunto de pesos y sensibilidad del ranking sobre matriz original fija
    rng = np.random.default_rng(SEMILLA)
    reps = np.array([pesos(x.iloc[rng.integers(0, len(x), len(x))]) for _ in range(B)])
    from bootstrap_ranking import evaluar
    evaluar(ROOT, base, zp, reps, COLS, SEMILLA)
    lo, hi = np.percentile(reps, [2.5, 97.5], axis=0)
    ee = reps.std(axis=0, ddof=1)
    # ee_bootstrap e ic95_* se conservan como nombres de archivo/columnas:
    # describen dispersión y bandas percentiles de sensibilidad al remuestreo.
    tabla = pd.DataFrame({"dimension": NOMBRES, "peso": ws, "ee_bootstrap": ee,
                          "ic95_inf": lo, "ic95_sup": hi, "incluye_20": (lo <= 20) & (hi >= 20)})
    tabla.to_csv(RES / "bootstrap_pesos_critic.csv", index=False, encoding="utf-8-sig")
    lineas = [f"{r.dimension} & {coma(r.peso)} & {coma(r.ee_bootstrap)} & "
              f"{coma(r.ic95_inf, 1)}--{coma(r.ic95_sup, 1)} & {'Sí' if r.incluye_20 else 'No'}\\\\"
              for r in tabla.itertuples()]
    (TAB / "tabla_bootstrap_pesos.tex").write_text("\n".join(lineas + ["\\bottomrule"]) + "\n", encoding="utf-8")
    print(tabla.round(2).to_string(index=False))
    sin_pencahue = pesos(x.drop(index="Pencahue"))
    print("Peso de la oferta sin Pencahue:", round(sin_pencahue[2], 2))

    # 4. correlaciones descriptivas
    edad = pd.read_csv(DATOS / "censo_por_edad.csv", sep=";", encoding="utf-8-sig")
    tot = edad.groupby("CUT").personas.sum()
    p65 = 100 * edad[edad.edad_quinquenal >= 65].groupby("CUT").personas.sum() / tot
    jef = base["jefaturas_esperadas_por100"]
    print("r(jefes esperados, % 65+) =", round(np.corrcoef(jef, p65.reindex(base["CUT"]))[0, 1], 3))
    print("r(jefes esperados, crecimiento) =", round(np.corrcoef(jef, base.crecimiento_hogares)[0, 1], 3))
    print("Oferta vs crecimiento: Pearson", round(np.corrcoef(x.permisos_por100, x.crecimiento_hogares)[0, 1], 3),
          "Spearman", round(x.permisos_por100.rank().corr(x.crecimiento_hogares.rank()), 3))


if __name__ == "__main__":
    main()
