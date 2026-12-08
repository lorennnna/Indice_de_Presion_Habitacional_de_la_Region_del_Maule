"""Genera las tablas LaTeX del anexo a partir de los CSV de sensibilidad.

Ejecutar después de analizar_sensibilidad_robustez.py, desde Entregables:
    python codigo/generar_anexo_robustez.py
"""

from __future__ import annotations

import csv
import statistics
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "resultados"
TARGET = ROOT / "informe_fuente/anexo_sensibilidad_robustez.tex"


def rows(filename: str) -> list[dict[str, str]]:
    with (RESULTS / filename).open(encoding="utf-8-sig", newline="") as source:
        return list(csv.DictReader(source))


def decimal(value: str | float, digits: int = 2) -> str:
    return f"{float(value):.{digits}f}".replace(".", ",")


def main() -> None:
    diagnostics = rows("diagnostico_indicadores.csv")
    correlations = rows("correlaciones_indicadores.csv")
    all_scenarios = rows("sensibilidad_escenarios.csv")
    scenarios = [r for r in all_scenarios if r["tipo"] == "exclusión de dimensión"]
    commune_out = [r for r in all_scenarios if r["tipo"] == "exclusión de comuna"]
    mc_rows = rows("robustez_monte_carlo_comunas.csv")
    communes = [r for r in mc_rows if r["escenario"] == "Conjunto"]
    sae = sorted((r for r in mc_rows if r["escenario"] == "SAE"), key=lambda r: int(r["puesto_base"]))
    with (ROOT / "datos_preparados/base_analitica.csv").open(encoding="utf-8-sig", newline="") as source:
        base = list(csv.DictReader(source, delimiter=";"))
    if (len(diagnostics), len(correlations), len(scenarios), len(commune_out), len(communes), len(sae), len(base)) != (5, 10, 5, 30, 30, 30, 30):
        raise ValueError("Resultados incompletos para el anexo")
    communes.sort(key=lambda r: int(r["puesto_base"]))
    most_negative = min(correlations, key=lambda r: float(r["pearson"]))
    poverty_out = next(r for r in scenarios if r["escenario"] == "Sin Pobreza SAE")
    chanco_requirements = next(int(r["requerimientos"]) for r in base if r["COMUNA"] == "Chanco")
    median_requirements = statistics.median(int(r["requerimientos"]) for r in base)
    chanco_joint = next(r for r in communes if r["COMUNA"] == "Chanco")

    lines = [
        r"\section*{Anexo técnico: hallazgos de sensibilidad y robustez}",
        r"\label{anexo:robustez}",
        r"Los cuadros siguientes detallan los resultados resumidos en la Sección~\ref{sec:sensibilidad}. En todos ellos, la base y el índice principal se mantienen como referencia.",
        "",
        r"\subsection*{Distribuciones antes de la normalización}",
        r"\cuadro{tab:diagnostico}{Estadísticos descriptivos de los cinco indicadores originales}",
        r"{\small\noindent\begin{tabularx}{\linewidth}{@{}Yrrrr@{}}",
        r"\toprule",
        r"Indicador & Mínimo & Mediana & Máximo & Asimetría\\",
        r"\midrule",
    ]
    names = ["Déficit por 100 hogares", r"Pobreza SAE (\%)", "Permisos por 100 hogares",
             r"Crecimiento hogares (\%)", "Jefaturas esperadas por 100"]
    for row, name in zip(diagnostics, names):
        lines.append(f"{name} & {decimal(row['min'])} & {decimal(row['median'])} & "
                     f"{decimal(row['max'])} & {decimal(row['skew'])}\\\\")
    lines += [
        r"\bottomrule",
        r"\end{tabularx}}",
        r"\nota{La oferta aparece en viviendas autorizadas por año por 100 hogares; se invierte solo al construir el índice. La asimetría positiva de permisos justifica probar la influencia de los extremos manteniendo la especificación principal como referencia.}",
        "",
        r"\cuadro{tab:correlaciones}{Correlaciones entre indicadores orientados}",
        r"{\small\noindent\begin{tabularx}{\linewidth}{@{}YYrr@{}}",
        r"\toprule",
        r"Indicador 1 & Indicador 2 & Pearson & Spearman\\",
        r"\midrule",
    ]
    for row in correlations:
        lines.append(f"{row['indicador_1']} & {row['indicador_2']} & "
                     f"{decimal(row['pearson'], 3)} & {decimal(row['spearman'], 3)}\\\\")
    lines += [
        r"\bottomrule",
        r"\end{tabularx}}",
        (r"\nota{La oferta se orienta hacia mayor presión antes de calcular las correlaciones. La correlación de Pearson más negativa es " +
         most_negative["indicador_1"] + " con " + most_negative["indicador_2"] +
         " (" + decimal(most_negative["pearson"], 3) + r").}"),
        "",
        r"\subsection*{Exclusión de una dimensión}",
        r"Cada fila elimina un indicador, recalcula sus pesos CRITIC con los cuatro restantes y compara el resultado con el ordenamiento original de cinco dimensiones.",
        r"\cuadro{tab:exclusion}{Sensibilidad al retirar una dimensión}",
        r"{\small\noindent\begin{tabularx}{\linewidth}{@{}Yrrr@{}}",
        r"\toprule",
        r"Dimensión retirada & Spearman & Top 5 común & Grupo prioritario común\\",
        r"\midrule",
    ]
    for row in scenarios:
        label = row["escenario"].removeprefix("Sin ")
        lines.append(f"{label} & {decimal(row['spearman_puestos'], 3)} & "
                     f"{int(row['coincidencia_top5'])}/5 & {int(row['coincidencia_prioridad_7'])}/7\\\\")
    lines += [
        r"\bottomrule",
        r"\end{tabularx}}",
        (r"\nota{Al excluir pobreza SAE, " + str(int(poverty_out["coincidencia_prioridad_7"])) +
         r" de las siete comunas del grupo prioritario original permanecen en él. En las 30 recalibraciones de pesos al excluir una comuna, el mínimo de coincidencias del top 5 es " +
         str(min(int(r["coincidencia_top5"]) for r in commune_out)) +
         r" y la correlación de puestos mínima es " + decimal(min(float(r["spearman_puestos"]) for r in commune_out), 3) + r".}"),
        "",
        r"\newpage",
        r"\subsection*{Bandas de puestos por comuna}",
        r"El Cuadro~\ref{tab:bandas-conjunto} muestra las 30 comunas bajo la perturbación conjunta. La columna «Grupo prioritario» indica en qué porcentaje de corridas la comuna queda por encima de las medianas del índice y de los requerimientos MINVU; es una frecuencia de pertenencia al grupo bajo el diseño de perturbación utilizado.",
        r"{\small",
        r"\begin{longtable}{@{}L{.28\linewidth}rrrr@{}}",
        r"\caption{Puestos y frecuencias simuladas: régimen conjunto}\label{tab:bandas-conjunto}\\",
        r"\toprule",
        r"Comuna & Puesto base & Banda 5--95 & Top 5 & Grupo prioritario\\",
        r"\midrule",
        r"\endfirsthead",
        r"\multicolumn{5}{l}{\small Cuadro \thetable\ (continuación)}\\",
        r"\toprule",
        r"Comuna & Puesto base & Banda 5--95 & Top 5 & Grupo prioritario\\",
        r"\midrule",
        r"\endhead",
        r"\bottomrule",
        r"\endfoot",
    ]
    for row in communes:
        lines.append(f"{row['COMUNA']} & {int(row['puesto_base'])} & "
                     f"{round(float(row['puesto_p05']))}--{round(float(row['puesto_p95']))} & "
                     f"{decimal(100 * float(row['probabilidad_top5']), 1)}\\,\\% & "
                     f"{decimal(100 * float(row['probabilidad_prioridad_mediana']), 1)}\\,\\%\\\\")
    lines += [
        r"\end{longtable}}",
        r"\nota{Bandas centrales de simulación del 5.º al 95.º percentil del puesto, redondeadas a puestos enteros. Se obtuvieron de 10.000 corridas con semilla 20261130; los requerimientos oficiales se mantuvieron fijos y la mediana del puntaje se recalculó en cada corrida. Las frecuencias dependen de las distribuciones y magnitudes de ruido supuestas.}",
        "",
        (r"Chanco conserva el primer puesto original y aparece en el top 5 del " +
         decimal(100 * float(chanco_joint["probabilidad_top5"]), 1) + r"\,\% de las corridas conjuntas. Sus " +
         str(chanco_requirements) + r" requerimientos son inferiores a la mediana regional de " +
         decimal(median_requirements, 1) +
         r"; por la regla de clasificación pertenece al grupo de presión alta y pocos requerimientos, a la vez que encabeza el ranking. El cuadro separa estas dos preguntas para evitar interpretar su 0,0\,\% en el grupo prioritario como falta de presión habitacional."),
    ]
    sd = [float(r["indice_de"]) for r in sae]
    mc_err = max(float(r["indice_error_mc"]) for r in sae)
    lines += [
        "",
        r"\needspace{16\baselineskip}",
        r"\subsection*{Esperanza del índice bajo la incertidumbre de la pobreza SAE}",
        (r"El Cuadro~\ref{tab:esperanza-sae} resume, para cada comuna, el índice obtenido en las 10.000 corridas del régimen de pobreza SAE. "
         r"La esperanza estimada es el promedio de las corridas, $\hat{E}[I_i]=\frac{1}{N}\sum_{k=1}^{N} I_i^{(k)}$, y la desviación estándar "
         r"$\mathrm{DE}_i$ mide cuánto varía el índice de la comuna bajo el escenario triangular de pobreza. El error de Monte Carlo de la esperanza, "
         r"$\mathrm{DE}_i/\sqrt{N}$, es a lo más " + decimal(mc_err, 2) + r" puntos bajo este diseño de simulación. "
         r"La desviación estándar va de " + decimal(min(sd), 1) + " a " + decimal(max(sd), 1) + r" puntos."),
        r"{\small",
        r"\begin{longtable}{@{}L{.28\linewidth}rrrr@{}}",
        r"\caption{Esperanza y variación del índice en el régimen de pobreza SAE}\label{tab:esperanza-sae}\\",
        r"\toprule",
        r"Comuna & Índice & $\hat{E}[I]$ & DE & Intervalo 2,5--97,5\\",
        r"\midrule",
        r"\endfirsthead",
        r"\multicolumn{5}{l}{\small Cuadro \thetable\ (continuación)}\\",
        r"\toprule",
        r"Comuna & Índice & $\hat{E}[I]$ & DE & Intervalo 2,5--97,5\\",
        r"\midrule",
        r"\endhead",
        r"\bottomrule",
        r"\endfoot",
    ]
    for row in sae:
        lines.append(f"{row['COMUNA']} & {decimal(row['indice_base'])} & {decimal(row['indice_media'])} & "
                     f"{decimal(row['indice_de'])} & {decimal(row['indice_p025'], 1)}--{decimal(row['indice_p975'], 1)}\\\\")
    lines += [
        r"\end{longtable}}",
        r"\nota{Índice: valor del índice principal. Régimen de pobreza SAE: en cada corrida la pobreza de cada comuna se sorteó con distribución triangular entre los límites publicados por el Ministerio de Desarrollo Social y Familia, con moda en la estimación puntual, y se recalcularon la normalización, los pesos CRITIC y el índice; los demás indicadores se mantuvieron fijos. 10.000 corridas con semilla 20261130. Como la escala y los pesos se recalculan en cada corrida, la esperanza puede diferir del índice principal. El intervalo corresponde a los percentiles de los resultados generados bajo el supuesto triangular.}",
    ]
    TARGET.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Generado: {TARGET} ({len(communes)} comunas)")


if __name__ == "__main__":
    main()
