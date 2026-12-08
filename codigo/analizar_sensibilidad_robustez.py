"""Evalúa sensibilidad estructural y perturbaciones del índice CRITIC no paramétrico.

El índice principal usa CRITIC con correlación de rangos de Spearman; la variante con
correlación de Pearson se evalúa como especificación alternativa.

Ejecutar desde Entregables: python codigo/analizar_sensibilidad_robustez.py
No reemplaza el índice principal ni modifica las fuentes.
"""

from __future__ import annotations

import csv
from pathlib import Path

import numpy as np
import openpyxl
import pandas as pd


ROOT = Path(__file__).resolve().parent.parent
BASE = ROOT / "datos_preparados/base_analitica.csv"
PUBLISHED = ROOT / "resultados/indice_5dimensiones_critic.csv"
SAE = ROOT / "fuentes_originales/mds_pobreza_comunal_2024/sae_ingresos_2024.xlsx"
OUT = ROOT / "resultados"
COLS = ["tasa_deficit", "pobreza_ingresos", "permisos_por100",
        "crecimiento_hogares", "jefaturas_esperadas_por100"]
LABELS = ["Déficit", "Pobreza SAE", "Oferta invertida", "Crecimiento hogares", "Jefaturas esperadas"]
RAW_LABELS = ["Déficit por 100 hogares", "Pobreza SAE (%)", "Permisos por 100 hogares",
              "Crecimiento hogares (%)", "Jefaturas esperadas por 100"]
SEED = 20261130
N = 10000


def ranks(scores: np.ndarray) -> np.ndarray:
    """Puesto descendente 1..30; los empates se ordenan de forma estable según el orden de entrada."""
    order = np.argsort(-scores, kind="stable")
    result = np.empty(len(scores), dtype=int)
    result[order] = np.arange(1, len(scores) + 1)
    return result


def normalize(x: np.ndarray, method: str = "minmax") -> np.ndarray:
    oriented = x.copy()
    oriented[:, 2] *= -1
    if method == "winsor_05_95":
        lo, hi = np.quantile(oriented, [0.05, 0.95], axis=0)
        oriented = np.clip(oriented, lo, hi)
    if method in ("minmax", "winsor_05_95"):
        lo, hi = oriented.min(axis=0), oriented.max(axis=0)
        if np.any(hi <= lo):
            raise ValueError("Un indicador carece de variación")
        return 100 * (oriented - lo) / (hi - lo)
    if method == "zscore":
        return (oriented - oriented.mean(axis=0)) / oriented.std(axis=0, ddof=1)
    if method == "percentiles":
        return 100 * (pd.DataFrame(oriented).rank(method="average").to_numpy() - 1) / (len(x) - 1)
    raise ValueError(method)


def _rangos(z: np.ndarray) -> np.ndarray:
    """Rangos por columna con promedio en empates (equivale a pandas rank average)."""
    return pd.DataFrame(z).rank(method="average").to_numpy()


def weights(z: np.ndarray, method: str = "spearman") -> np.ndarray:
    if method == "spearman":
        correlation = np.corrcoef(_rangos(z), rowvar=False)
    else:
        correlation = np.corrcoef(z, rowvar=False)
    contrast = z.std(axis=0, ddof=1) * (1 - correlation).sum(axis=1)
    if not np.isfinite(contrast).all() or np.any(contrast < 0) or contrast.sum() <= 0:
        raise ValueError("Pesos CRITIC inválidos")
    return contrast / contrast.sum()


def model(x: np.ndarray, normalization: str = "minmax", weight_method: str = "spearman",
          aggregation: str = "lineal",
          omit: int | None = None) -> tuple[np.ndarray, np.ndarray]:
    z = normalize(x, normalization)
    if omit is not None:
        z = np.delete(z, omit, axis=1)
    w = weights(z, weight_method)
    if aggregation == "lineal":
        score = z @ w
    elif aggregation == "geometrica":
        # Traslada la escala en 1 punto para que los ceros no anulen todo el producto.
        score = np.exp(np.log1p(z) @ w) - 1
    else:
        raise ValueError(aggregation)
    return score, w


def spearman_rank(a: np.ndarray, b: np.ndarray) -> float:
    return float(np.corrcoef(a, b)[0, 1])


def priority(score: np.ndarray, requirements: np.ndarray) -> set[int]:
    return set(np.flatnonzero((score > np.median(score)) &
                              (requirements > np.median(requirements))))


def read_sae(cuts: np.ndarray, points: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    book = openpyxl.load_workbook(SAE, read_only=True, data_only=True)
    data = {int(row[0]): row for row in book.active.values if isinstance(row[0], int)}
    book.close()
    if not set(cuts).issubset(data):
        raise ValueError("Falta al menos una comuna en SAE")
    lower = np.array([100 * data[int(c)][6] for c in cuts], float)
    upper = np.array([100 * data[int(c)][7] for c in cuts], float)
    source_points = np.array([100 * data[int(c)][5] for c in cuts], float)
    if not (np.all(lower <= points) and np.all(points <= upper) and
            np.allclose(source_points, points, atol=0.0001)):
        raise ValueError("La base y los límites SAE no concuerdan")
    return lower, upper


def csv_out(name: str, rows: list[dict]) -> None:
    pd.DataFrame(rows).to_csv(OUT / name, index=False, encoding="utf-8-sig")


def deterministic(base: pd.DataFrame, x: np.ndarray, baseline: np.ndarray,
                  base_w: np.ndarray) -> tuple[list[dict], list[dict], list[dict]]:
    base_rank = ranks(baseline)
    req = base["requerimientos"].to_numpy(float)
    top5 = set(np.flatnonzero(base_rank <= 5))
    base_priority = priority(baseline, req)
    scenarios: list[tuple[str, str, np.ndarray, np.ndarray]] = []
    scenarios.append(("Pesos iguales", "ponderación", normalize(x) @ np.full(5, 0.2), np.full(5, 0.2)))
    for title, kind, kwargs in [
        ("CRITIC con Pearson", "correlación", {"weight_method": "pearson"}),
        ("Extremos recortados 5–95 %", "normalización", {"normalization": "winsor_05_95"}),
        ("Rangos percentiles", "normalización", {"normalization": "percentiles"}),
        ("Puntajes z", "normalización", {"normalization": "zscore"}),
        ("Agregación geométrica +1", "agregación", {"aggregation": "geometrica"}),
    ]:
        score, w = model(x, **kwargs)
        scenarios.append((title, kind, score, w))
    for j, label in enumerate(LABELS):
        score, w = model(x, omit=j)
        scenarios.append((f"Sin {label}", "exclusión de dimensión", score, w))
    z = normalize(x)
    for i, row in base.iterrows():
        w = weights(np.delete(z, i, axis=0))
        scenarios.append((f"Peso recalibrado sin {row['COMUNA']}", "exclusión de comuna",
                          z @ w, w))

    summaries, details, weight_rows = [], [], []
    for title, kind, score, w in scenarios:
        rank = ranks(score)
        high = priority(score, req)
        overlap = len(top5 & set(np.flatnonzero(rank <= 5)))
        row = {
            "escenario": title, "tipo": kind,
            "spearman_puestos": spearman_rank(base_rank, rank),
            "coincidencia_top5": overlap,
            "coincidencia_prioridad_7": len(base_priority & high),
            "desplazamiento_max_puestos": int(np.max(np.abs(rank - base_rank))),
            "desplazamiento_mediano_puestos": float(np.median(np.abs(rank - base_rank))),
        }
        for name in ("Chanco", "Curepto", "Pelluhue", "Licantén", "Hualañé"):
            row["puesto_" + name] = int(rank[base.index[base["COMUNA"] == name][0]])
        summaries.append(row)
        for i, commune in base.iterrows():
            details.append({"escenario": title, "tipo": kind, "CUT": int(commune["CUT"]),
                            "COMUNA": commune["COMUNA"], "puesto_base": int(base_rank[i]),
                            "puesto_escenario": int(rank[i]), "cambio_puestos": int(rank[i] - base_rank[i]),
                            "prioritaria_base": i in base_priority, "prioritaria_escenario": i in high,
                            "puntaje_escenario": float(score[i])})
        if len(w) == 5:
            for j, label in enumerate(LABELS):
                weight_rows.append({"escenario": title, "indicador": label,
                                    "peso_base_pct": 100 * base_w[j], "peso_escenario_pct": 100 * w[j]})
    csv_out("sensibilidad_escenarios.csv", summaries)
    csv_out("sensibilidad_comunas.csv", details)
    csv_out("sensibilidad_pesos.csv", weight_rows)
    return summaries, details, weight_rows


def monte_carlo(base: pd.DataFrame, x: np.ndarray, baseline: np.ndarray,
                sae_lower: np.ndarray, sae_upper: np.ndarray) -> tuple[list[dict], list[dict]]:
    rng = np.random.default_rng(SEED)
    base_rank = ranks(baseline)
    req = base["requerimientos"].to_numpy(float)
    base_priority = priority(baseline, req)
    top5 = set(np.flatnonzero(base_rank <= 5))
    iqr = np.quantile(x, 0.75, axis=0) - np.quantile(x, 0.25, axis=0)
    specs = [
        ("SAE", True, 0.0),
        ("Ruido 5 % RIC", False, 0.05),
        ("Ruido 10 % RIC", False, 0.10),
        ("Conjunto", True, 0.05),
    ]
    detail_rows, summary_rows = [], []
    for label, use_sae, noise in specs:
        draw_ranks = np.empty((N, len(base)), dtype=np.uint8)
        draw_scores = np.empty((N, len(base)))
        draw_priority = np.empty((N, len(base)), dtype=bool)
        rho = np.empty(N)
        overlap = np.empty(N, dtype=np.uint8)
        for k in range(N):
            trial = x.copy()
            if noise:
                trial += rng.normal(0, noise * iqr, size=x.shape)
                trial[:, [0, 1, 2, 4]] = np.maximum(trial[:, [0, 1, 2, 4]], 0)
                trial[:, [1, 4]] = np.minimum(trial[:, [1, 4]], 100)
            if use_sae:
                trial[:, 1] = rng.triangular(sae_lower, x[:, 1], sae_upper)
            score, _ = model(trial)
            rank = ranks(score)
            draw_ranks[k] = rank
            draw_scores[k] = score
            high = priority(score, req)
            draw_priority[k] = [(i in high) for i in range(len(base))]
            rho[k] = spearman_rank(base_rank, rank)
            overlap[k] = len(top5 & set(np.flatnonzero(rank <= 5)))
        summary_rows.append({
            "escenario": label, "simulaciones": N, "semilla": SEED,
            "spearman_mediana": float(np.median(rho)),
            "spearman_p05": float(np.quantile(rho, 0.05)),
            "top5_coincidencias_mediana": float(np.median(overlap)),
            "top5_coincidencias_p05": float(np.quantile(overlap, 0.05)),
            "probabilidad_top5_identico": float(np.mean(overlap == 5)),
            "desplazamiento_max_p95": float(np.quantile(np.max(np.abs(draw_ranks.astype(int) - base_rank), axis=1), 0.95)),
        })
        for i, commune in base.iterrows():
            q05, q50, q95 = np.quantile(draw_ranks[:, i], [0.05, 0.5, 0.95])
            detail_rows.append({
                "escenario": label, "CUT": int(commune["CUT"]), "COMUNA": commune["COMUNA"],
                "puesto_base": int(base_rank[i]), "puesto_p05": q05, "puesto_mediana": q50,
                "puesto_p95": q95, "probabilidad_puesto_1": float(np.mean(draw_ranks[:, i] == 1)),
                "probabilidad_top5": float(np.mean(draw_ranks[:, i] <= 5)),
                "probabilidad_prioridad_mediana": float(np.mean(draw_priority[:, i])),
                "prioritaria_base": i in base_priority,
                # Esperanza del índice en las corridas, su desviación estándar (variación por la
                # incertidumbre simulada), el error de Monte Carlo de la media y el intervalo 2,5-97,5.
                "indice_base": float(baseline[i]),
                "indice_media": float(draw_scores[:, i].mean()),
                "indice_de": float(draw_scores[:, i].std(ddof=1)),
                "indice_error_mc": float(draw_scores[:, i].std(ddof=1) / np.sqrt(N)),
                "indice_p025": float(np.quantile(draw_scores[:, i], 0.025)),
                "indice_p975": float(np.quantile(draw_scores[:, i], 0.975)),
            })
        print(f"Monte Carlo {label}: {N} corridas", flush=True)
    csv_out("robustez_monte_carlo_comunas.csv", detail_rows)
    csv_out("robustez_monte_carlo_resumen.csv", summary_rows)
    return detail_rows, summary_rows


def report(base: pd.DataFrame, summaries: list[dict], mc: list[dict], details: list[dict],
           base_score: np.ndarray, base_w: np.ndarray) -> None:
    scenario = {r["escenario"]: r for r in summaries}
    regimes = {r["escenario"]: r for r in mc}
    joint = {r["COMUNA"]: r for r in details if r["escenario"] == "Conjunto"}
    rank = ranks(base_score)
    lines = [
        "# Sensibilidad y robustez del índice comunal de presión habitacional",
        "",
        "Análisis reproducible sobre las 30 comunas del Maule. El índice principal es CRITIC no paramétrico (correlación de Spearman) y se conserva sin cambios.",
        "",
        "## Diseño",
        "",
        "- **Sensibilidad estructural:** 41 especificaciones alternativas: pesos iguales; CRITIC con Pearson; recorte 5–95 %; normalización por percentiles o puntajes z; agregación geométrica desplazada; exclusión sucesiva de cada una de las cinco dimensiones; y recalibración de pesos dejando fuera cada comuna. Los puntajes de escalas distintas solo se comparan por puesto.",
        "- **Incertidumbre SAE:** 10.000 extracciones triangulares entre los límites oficiales de pobreza, con moda en la estimación publicada. La distribución triangular es un supuesto de simulación; sus frecuencias no son probabilidades inferenciales oficiales.",
        "- **Prueba de estrés con ruido:** perturbación normal independiente, desviación estándar igual a 5 % o 10 % del rango intercuartílico observado de cada indicador, con límites físicos. Se perturban los indicadores ya calculados; no se reconstruyen sus numeradores y denominadores. Es una magnitud supuesta para examinar estabilidad, no una estimación del error de medición.",
        "- **Conjunto:** pobreza SAE triangular, ruido de 5 % del rango intercuartílico en los demás indicadores simultáneamente; los pesos CRITIC se recalculan a partir de los datos perturbados. Semilla fija 20261130; 10.000 corridas por régimen.",
        "- Cada corrida recalcula la normalización mínimo–máximo y los pesos CRITIC. Los rangos de puesto 5–95 % son bandas de simulación condicionales a estos supuestos, no intervalos de confianza de un parámetro poblacional.",
        "",
        "## Resultado del índice original",
        "",
        "| Dimensión | Peso CRITIC |",
        "| --- | ---: |",
    ]
    for label, w in zip(LABELS, base_w):
        lines.append(f"| {label} | {100*w:.2f} % |")
    lines += ["", "## Escenarios estructurales destacados", "",
              "| Escenario | Spearman de puestos | Coincidencia top 5 | Coincidencia de 7 prioritarias | Mayor desplazamiento |",
              "| --- | ---: | ---: | ---: | ---: |"]
    for name in ("Pesos iguales", "CRITIC con Pearson", "Extremos recortados 5–95 %",
                 "Rangos percentiles", "Puntajes z", "Agregación geométrica +1",
                 "Sin Pobreza SAE", "Sin Déficit"):
        r = scenario[name]
        lines.append(f"| {name} | {r['spearman_puestos']:.3f} | {r['coincidencia_top5']}/5 | "
                     f"{r['coincidencia_prioridad_7']}/7 | {r['desplazamiento_max_puestos']} puestos |")
    lines += ["", "Las 30 recalibraciones al excluir una comuna están en `sensibilidad_escenarios.csv`. La agregación geométrica utiliza `exp(Σ w log(1+z)) − 1` para evitar que un cero anule todas las dimensiones; su escala y sus tasas de sustitución son distintas de las del índice principal.",
              "", "## Simulación y prueba de estrés", "",
              "| Régimen | Spearman mediano | Spearman p05 | Frecuencia top 5 idéntico |",
              "| --- | ---: | ---: | ---: |"]
    for name in regimes:
        r = regimes[name]
        lines.append(f"| {name} | {r['spearman_mediana']:.3f} | {r['spearman_p05']:.3f} | "
                     f"{100*r['probabilidad_top5_identico']:.1f} % |")
    lines += ["", "### Comunas destacadas en el escenario conjunto", "",
              "| Comuna | Puesto original | Puesto simulado p05–p95 | Frecuencia top 5 | Frecuencia grupo prioritario |",
              "| --- | ---: | ---: | ---: | ---: |"]
    for name in ("Chanco", "Curepto", "Pelluhue", "Licantén", "Hualañé", "Romeral", "Longaví", "Cauquenes", "Parral", "San Clemente", "Colbún", "Linares"):
        r = joint[name]
        lines.append(f"| {name} | {r['puesto_base']} | {r['puesto_p05']:.0f}–{r['puesto_p95']:.0f} | "
                     f"{100*r['probabilidad_top5']:.1f} % | {100*r['probabilidad_prioridad_mediana']:.1f} % |")
    lines += ["", "La prioridad es la intersección de puntaje mayor que su mediana y requerimientos MINVU mayores que su mediana. Los requerimientos oficiales se mantienen fijos en las simulaciones; el umbral del puntaje se recalcula en cada corrida.",
              "", "## Lectura", "",
              "Los escenarios muestran cuánto depende el ordenamiento de las elecciones de método y de las perturbaciones supuestas. Un cambio de puesto no invalida por sí mismo los requerimientos oficiales MINVU ni convierte estas simulaciones en pronósticos de demanda futura. Para decisiones de inversión, se deben leer las cinco dimensiones, los requerimientos absolutos y los intervalos simulados junto con el puesto principal.",
              "", "## Archivos reproducibles", "",
              "- `codigo/analizar_sensibilidad_robustez.py`: programa y supuestos explícitos.",
              "- `resultados/sensibilidad_escenarios.csv`: comparación de todas las especificaciones.",
              "- `resultados/sensibilidad_comunas.csv`: cambios de puesto por comuna y escenario.",
              "- `resultados/sensibilidad_pesos.csv`: pesos de los escenarios comparables.",
              "- `resultados/robustez_monte_carlo_resumen.csv` y `robustez_monte_carlo_comunas.csv`: distribuciones simuladas.",
              "- `resultados/diagnostico_indicadores.csv`: descriptivos de los cinco indicadores sin normalizar.",
              "- `resultados/correlaciones_indicadores.csv`: correlaciones de Pearson y Spearman de los indicadores orientados.",
              ""]
    (OUT / "analisis_sensibilidad_robustez.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    base = pd.read_csv(BASE, sep=";").sort_values("CUT").reset_index(drop=True)
    if len(base) != 30 or not base["CUT"].is_unique or base[COLS].isna().any().any():
        raise ValueError("La base debe tener 30 CUT únicos y cinco indicadores completos")
    x = base[COLS].to_numpy(float)
    score, w = model(x)
    published = pd.read_csv(PUBLISHED).set_index("CUT").loc[base["CUT"]]
    if not np.allclose(score, published["indice_presion"], rtol=0, atol=1e-9) or not np.array_equal(
        ranks(score), published["puesto"].to_numpy(int)
    ):
        raise ValueError("El índice base no reproduce los resultados publicados")
    diagnostic = base[COLS].agg(["mean", "median", "min", "max", "std", "skew"]).T
    diagnostic.insert(0, "indicador", RAW_LABELS)
    diagnostic["RIC"] = base[COLS].quantile(0.75).to_numpy() - base[COLS].quantile(0.25).to_numpy()
    diagnostic.to_csv(OUT / "diagnostico_indicadores.csv", encoding="utf-8-sig", index=False)
    oriented = pd.DataFrame(normalize(x), columns=LABELS)
    pearson, ordinal = oriented.corr(method="pearson"), oriented.corr(method="spearman")
    csv_out("correlaciones_indicadores.csv", [
        {"indicador_1": LABELS[i], "indicador_2": LABELS[j],
         "pearson": pearson.iat[i, j], "spearman": ordinal.iat[i, j]}
        for i in range(5) for j in range(i + 1, 5)
    ])
    lower, upper = read_sae(base["CUT"].to_numpy(), x[:, 1])
    scenarios, _, _ = deterministic(base, x, score, w)
    details, mc = monte_carlo(base, x, score, lower, upper)
    report(base, scenarios, mc, details, score, w)
    print(f"Índice base reproducido; {len(scenarios)} escenarios; {len(mc)*N} simulaciones.", flush=True)
    print(f"Resultados en {OUT}", flush=True)


if __name__ == "__main__":
    main()
