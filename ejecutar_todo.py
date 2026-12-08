"""Script maestro: reproduce todos los resultados, figuras y tablas del informe.

Uso (desde la carpeta raíz del repositorio):

    python ejecutar_todo.py                # índice, sensibilidad, figuras, tablas y explorador
    python ejecutar_todo.py --verificar    # además descarga las fuentes originales y concilia la base
    python ejecutar_todo.py --pdf          # además compila el informe R Markdown y la presentación (requiere R, Pandoc y LaTeX)

Todas las rutas son relativas a esta carpeta. Las simulaciones usan la semilla fija 20261130.
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
CODIGO = RAIZ / "codigo"

# Orden de ejecución: cada paso usa lo que generan los anteriores.
PASOS = [
    ("Índice CRITIC Spearman y contraste Pearson (notebook)", "notebook", "construccion_indice_presion_maule.ipynb"),
    ("Distribuciones, Pearson/Spearman y bootstrap conjunto de pesos y ranking", "py", "validez_pesos_edad.py"),
    ("Sensibilidad (41 especificaciones) y Monte Carlo (40.000 corridas)", "py", "analizar_sensibilidad_robustez.py"),
    ("Sensibilidad al corte de los grupos y al período de los permisos", "py", "sensibilidad_corte_permisos.py"),
    ("Revisión de las cinco exclusiones y detalle de 30 comunas", "py", "revisar_exclusiones_dimensiones.py"),
    ("Figuras y tablas del informe", "py", "generar_figuras_informe.py"),
    ("Anexo de sensibilidad y robustez", "py", "generar_anexo_robustez.py"),
    ("Explorador interactivo", "py", "generar_explorador.py"),
]

VERIFICACION = [
    ("Descarga de fuentes originales y control SHA-256", "py", "descargar_fuentes.py"),
    ("Conciliación de la base analítica con las fuentes", "py", "verificar_trazabilidad.py"),
]


def ejecutar(nombre: str, tipo: str, archivo: str) -> None:
    print(f"\n==> {nombre} ({archivo})", flush=True)
    inicio = time.time()
    if tipo == "notebook":
        orden = [sys.executable, "-m", "jupyter", "nbconvert", "--to", "notebook", "--execute",
                 "--output", "construccion_indice_ejecutado.ipynb", "--output-dir", str(RAIZ / "resultados"),
                 archivo]
    else:
        orden = [sys.executable, archivo]
    subprocess.run(orden, cwd=CODIGO, check=True)
    print(f"    listo en {time.time() - inicio:.1f} s", flush=True)


def compilar_pdf() -> None:
    rscript = shutil.which("Rscript")
    if rscript is None and sys.platform == "win32":
        import os
        candidates = sorted((Path(os.environ.get("ProgramFiles", "C:/Program Files")) / "R").glob("R-*/bin/Rscript.exe"))
        rscript = str(candidates[-1]) if candidates else None
    if rscript is None:
        raise RuntimeError("Se requiere Rscript para compilar el informe R Markdown.")
    subprocess.run([rscript, str(CODIGO / "compilar_informe.R")], cwd=RAIZ, check=True)
    if shutil.which("latexmk") is None:
        raise RuntimeError("Se requiere latexmk para compilar la presentación Beamer.")
    # La presentación usa copias de algunas figuras del informe.
    figs_pres = RAIZ / "presentacion" / "figuras"
    for fig in figs_pres.glob("fig_*.pdf"):
        origen = RAIZ / "informe_fuente" / "figuras" / fig.name
        if origen.exists():
            shutil.copy2(origen, fig)
    for carpeta, tex in (("presentacion", "presentacion_indice_maule.tex"),):
        print(f"\n==> Compilando {tex}", flush=True)
        subprocess.run(["latexmk", "-pdf", "-interaction=nonstopmode", "-quiet", tex],
                       cwd=RAIZ / carpeta, check=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--verificar", action="store_true",
                        help="descarga las fuentes públicas (~500 MB) y concilia la base analítica")
    parser.add_argument("--pdf", action="store_true", help="compila el informe con R Markdown y la presentación con latexmk")
    args = parser.parse_args()

    pasos = (VERIFICACION if args.verificar else []) + PASOS
    for paso in pasos:
        ejecutar(*paso)
    if args.pdf:
        compilar_pdf()
    print("\nReproducción completa. Resultados en 'resultados/', figuras y tablas en 'informe_fuente/'.")


if __name__ == "__main__":
    main()
