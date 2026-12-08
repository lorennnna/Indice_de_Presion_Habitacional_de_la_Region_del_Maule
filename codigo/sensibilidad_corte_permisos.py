"""Sensibilidad adicional: corte de los grupos y período de los permisos.

Ejecutar desde la carpeta Entregables:

    python codigo/sensibilidad_corte_permisos.py

1. Corte de los grupos. El grupo prioritario (presión alta y muchos
   requerimientos) se define con la mediana. Aquí se repite la clasificación
   con cortes en los percentiles 40, 50 y 60 de cada variable (9 combinaciones)
   y se cuenta en cuántas combinaciones cada comuna es prioritaria.
2. Período de los permisos. La oferta usa el promedio 2022-2024. Aquí se
   recalcula el índice completo (normalización y pesos CRITIC) con los
   promedios 2020-2024, 2020-2022 y 2021-2023.

Ambas pruebas comparan conjuntos de comunas con el índice de Jaccard:
J(A, B) = |A ∩ B| / |A ∪ B|, que vale 1 si los conjuntos son iguales y 0 si
no comparten ninguna comuna.

Entradas: datos_preparados/base_analitica.csv y los permisos INE 2020-2024 en
fuentes_originales/ine_permisos_2020_2024/ (solo si no existe
datos_preparados/permisos_por_anio.csv).
Salidas: datos_preparados/permisos_por_anio.csv, resultados/sensibilidad_corte.csv,
resultados/sensibilidad_permisos.csv e informe_fuente/tablas/tabla_sens_*.tex.
"""
from __future__ import annotations

import zipfile
from itertools import product
from pathlib import Path

import numpy as np
import openpyxl
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATOS, RES, TAB = ROOT / "datos_preparados", ROOT / "resultados", ROOT / "informe_fuente" / "tablas"
PERMISOS = ROOT / "fuentes_originales/ine_permisos_2020_2024"
CACHE = DATOS / "permisos_por_anio.csv"
COLS = ["tasa_deficit", "pobreza_ingresos", "permisos_por100", "crecimiento_hogares",
        "jefaturas_esperadas_por100"]
ANIOS = range(2020, 2025)


def coma(x: float, dec: int = 2) -> str:
    s = f"{x:,.{dec}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return s.replace("-", "$-$") if s.startswith("-") else s


def jaccard(a: set, b: set) -> float:
    return len(a & b) / len(a | b) if a | b else 1.0


def leer_base() -> pd.DataFrame:
    b = pd.read_csv(DATOS / "base_analitica.csv", sep=";", encoding="utf-8-sig")
    for c in b.columns.drop("COMUNA"):
        b[c] = pd.to_numeric(b[c].astype(str).str.replace(",", "."), errors="coerce")
    return b


def permisos_por_anio(cuts: set[int]) -> pd.DataFrame:
    """Viviendas autorizadas en obra nueva habitacional por comuna y año.

    Misma regla que codigo/verificar_trazabilidad.py: cod_permiso = 1 y
    100 <= cod_destino < 200; se suma cantidad_unidad por Cod_comuna.
    """
    if CACHE.exists():
        return pd.read_csv(CACHE)
    filas = []
    for anio in ANIOS:
        tot = dict.fromkeys(cuts, 0)
        with zipfile.ZipFile(PERMISOS / f"permisos_{anio}.zip") as zf:
            libro = openpyxl.load_workbook(zf.open(zf.namelist()[0]), read_only=True, data_only=True)
            filas_hoja = iter(libro.worksheets[1].values)
            h = next(filas_hoja)
            assert (h[4], h[18], h[29], h[34]) == ("Cod_comuna", "cod_permiso", "cantidad_unidad",
                                                   "cod_destino"), f"Esquema distinto en {anio}"
            for r in filas_hoja:
                if r[4] in tot and r[18] == 1 and isinstance(r[34], int) and 100 <= r[34] < 200:
                    tot[r[4]] += int(r[29] or 0)
            libro.close()
        filas += [{"CUT": c, "anio": anio, "viviendas": v} for c, v in tot.items()]
        print(f"Permisos {anio}: {sum(tot.values())} viviendas")
    df = pd.DataFrame(filas)
    df.to_csv(CACHE, index=False)
    return df


def indice(x: pd.DataFrame) -> pd.Series:
    z = 100 * (x - x.min()) / (x.max() - x.min())
    z["permisos_por100"] = 100 - z["permisos_por100"]
    c = z.std(ddof=1) * (1 - z.corr(method="spearman")).sum()  # CRITIC no paramétrico
    return z @ (c / c.sum())


def prioritarias(ind: pd.Series, req: pd.Series, qi: float = .5, qr: float = .5) -> set:
    return set(ind.index[(ind > ind.quantile(qi)) & (req > req.quantile(qr))])


def main() -> None:
    base = leer_base().set_index("COMUNA")
    req = base["requerimientos"]
    ind0 = indice(base[COLS])
    pri0 = prioritarias(ind0, req)
    top0 = set(ind0.nlargest(5).index)
    assert len(pri0) == 7

    # ---------------------------------------------------------- 1. corte
    pct = [.4, .5, .6]
    filas, cuenta = [], pd.Series(0, index=base.index)
    for qi, qr in product(pct, pct):
        g = prioritarias(ind0, req, qi, qr)
        cuenta[list(g)] += 1
        filas.append({"percentil_indice": int(qi * 100), "percentil_requerimientos": int(qr * 100),
                      "corte_indice": ind0.quantile(qi), "corte_requerimientos": req.quantile(qr),
                      "n_prioritarias": len(g), "jaccard_vs_mediana": jaccard(g, pri0),
                      "comunas": ", ".join(sorted(g))})
    corte = pd.DataFrame(filas)
    corte.to_csv(RES / "sensibilidad_corte.csv", index=False, encoding="utf-8-sig")

    lineas = []
    for r in corte.itertuples():
        nuevas = sorted(set(r.comunas.split(", ")) - pri0) if r.comunas else []
        fuera = sorted(pri0 - set(r.comunas.split(", ")))
        lineas.append(
            f"P{r.percentil_indice} ({coma(r.corte_indice)}) & P{r.percentil_requerimientos} "
            f"({coma(r.corte_requerimientos, 1)}) & {r.n_prioritarias} & {coma(r.jaccard_vs_mediana)} & "
            f"{', '.join(fuera) or '---'} & {', '.join(nuevas) or '---'}\\\\")
    lineas.append("\\bottomrule")
    (TAB / "tabla_sens_corte.tex").write_text("\n".join(lineas) + "\n", encoding="utf-8")

    frec = cuenta[cuenta > 0].sort_values(ascending=False)
    frec.rename("combinaciones_prioritaria").to_csv(RES / "sensibilidad_corte_frecuencia.csv",
                                                   encoding="utf-8-sig")
    print("Frecuencia de prioridad en 9 cortes:\n", frec.to_string())

    # ---------------------------------------------------------- 2. permisos
    perm = permisos_por_anio(set(base["CUT"].astype(int)))
    tabla = perm.pivot(index="CUT", columns="anio", values="viviendas")
    hog = base.set_index("CUT")["hogares"]
    ventanas = {"2022--2024 (principal)": [2022, 2023, 2024], "2020--2024": list(ANIOS),
                "2020--2022": [2020, 2021, 2022], "2021--2023": [2021, 2022, 2023]}
    filas, lineas = [], []
    for nombre, anios in ventanas.items():
        tasa = 100 * tabla[anios].mean(axis=1) / hog
        x = base[COLS].copy()
        x["permisos_por100"] = tasa.reindex(base["CUT"]).values
        if "principal" in nombre:  # control: reproduce la base analítica
            assert np.allclose(x["permisos_por100"], base["permisos_por100"], atol=1e-6)
        ind = indice(x)
        z = 100 * (x - x.min()) / (x.max() - x.min())
        z["permisos_por100"] = 100 - z["permisos_por100"]
        c = z.std(ddof=1) * (1 - z.corr(method="spearman")).sum()
        w_of = 100 * c["permisos_por100"] / c.sum()
        rho = ind.rank().corr(ind0.rank())
        top = set(ind.nlargest(5).index)
        pri = prioritarias(ind, req)
        desp = (ind.rank(ascending=False) - ind0.rank(ascending=False)).abs()
        filas.append({"periodo": nombre, "peso_oferta_pct": w_of, "spearman": rho,
                      "top5_comun": len(top & top0), "jaccard_top5": jaccard(top, top0),
                      "jaccard_prioritarias": jaccard(pri, pri0), "max_desplazamiento": desp.max(),
                      "comuna_max_desplazamiento": desp.idxmax(),
                      "prioritarias": ", ".join(sorted(pri))})
        f = filas[-1]
        cambios = ", ".join(sorted(pri ^ pri0)) or "---"
        lineas.append(f"{nombre} & {coma(w_of)}\\,\\% & {coma(rho, 3)} & {len(top & top0)}/5 & "
                      f"{coma(f['jaccard_prioritarias'])} & {int(f['max_desplazamiento'])} "
                      f"({f['comuna_max_desplazamiento']}) & {cambios}\\\\")
    lineas.append("\\bottomrule")
    pd.DataFrame(filas).to_csv(RES / "sensibilidad_permisos.csv", index=False, encoding="utf-8-sig")
    (TAB / "tabla_sens_permisos.tex").write_text("\n".join(lineas) + "\n", encoding="utf-8")
    print(pd.DataFrame(filas).drop(columns="prioritarias").round(3).to_string())
    print(tabla.sum().to_string())


if __name__ == "__main__":
    main()
