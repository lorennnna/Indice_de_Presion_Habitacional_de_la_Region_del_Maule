# Índice comunal de presión habitacional — Región del Maule

Consultoría Estadística II (IES-423), Universidad Católica del Maule.
Autoras: Jenny Álvarez Moraga y Lorena González Rojas. Diciembre de 2026.
Contraparte: Constructora e Inmobiliaria Independencia.

## Objetivo y alcance

Construir un índice de presión habitacional (*housing pressure index*) para las 30 comunas del Maule que complemente los requerimientos MINVU y oriente dónde iniciar estudios de vivienda. No estima ventas, rentabilidad, tamaño viable de proyectos ni demanda futura.

El índice combina necesidad habitacional, restricción económica, oferta residencial, dinámica de hogares y estructura etaria. Utiliza CRITIC con Spearman y contrasta el resultado con Pearson, pesos iguales y PC1. Se evalúan 41 alternativas estructurales, 5.000 vectores bootstrap conjuntos y 40.000 corridas de pruebas de estrés. La sensibilidad interna no demuestra validación externa.

## Archivos para consultar

- [Informe técnico](informe_fuente/informe_indice_final_maule.pdf): 23 páginas de cuerpo, una de resumen y 1 de referencias; anexos aparte (42 páginas totales).
- [Presentación Beamer](presentacion/presentacion_indice_maule.pdf): 24 diapositivas.
- [Explorador interactivo](explorador_indice_presion_maule.html): funciona sin conexión y sin instalar Python para consultarlo.
- [Diccionario de variables](docs/diccionario_variables.md).
- [Trazabilidad](TRAZABILIDAD.md): fuentes y reglas de conciliación.

## Carpetas

```text
.
├── README.md
├── ejecutar_todo.py          Orden de reproducción de los análisis
├── requirements.txt          Dependencias de Python
├── actualizar_explorador.bat Lanzador para Windows
├── actualizar_explorador.sh  Lanzador para macOS/Linux
├── explorador_indice_presion_maule.html
├── fuentes_originales/       20 archivos públicos originales y sus diccionarios
├── datos_preparados/         Bases tratadas, cartografía y registros de trazabilidad
├── codigo/                   Notebook, programas y plantilla del explorador
├── resultados/               Resultados de índice, sensibilidad y simulaciones
├── informe_fuente/           LaTeX editable, figuras y tablas del informe
├── presentacion/             LaTeX Beamer editable, figuras y capturas
└── docs/                     Diccionario y registros de depuración
```

`fuentes_originales/` conserva los archivos descargados de las instituciones sin modificarlos. `datos_preparados/` contiene sus resúmenes y transformaciones para el análisis. El registro `datos_preparados/registro_fuentes.csv` relaciona cada original con su URL, tamaño y SHA-256.

## Preparar el entorno

La reproducción se comprobó con **Python 3.13**. Las versiones de las bibliotecas de cálculo están fijadas en `requirements.txt`; Jupyter y nbconvert están declarados sin versión fija. Para compilar el informe se necesita R con `rmarkdown` y `knitr`, Pandoc (incluido en RStudio) y una distribución LaTeX. La presentación mantiene su fuente Beamer y utiliza `latexmk`. Para abrir los PDF y HTML entregados no se necesita este entorno.

Ejecutar desde la raíz de este repositorio, donde está `ejecutar_todo.py`.

**Windows (PowerShell):**

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe ejecutar_todo.py
```

**macOS/Linux:**

```bash
python3.13 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python ejecutar_todo.py
```

Se invoca directamente el Python del entorno para evitar depender de su activación o del Python global.

## Reproducción y comprobaciones

En los ejemplos siguientes, `python` representa el intérprete del entorno creado arriba; en Windows puede sustituirse por `.\.venv\Scripts\python.exe` y en macOS/Linux por `.venv/bin/python`.

```bash
python ejecutar_todo.py
python ejecutar_todo.py --pdf
python ejecutar_todo.py --verificar
python codigo/verificar_trazabilidad.py
```

- Sin opciones: reproduce el índice, diagnósticos, sensibilidad, figuras, tablas y explorador.
- `--pdf`: compila el informe desde R Markdown con `codigo/compilar_informe.R`, actualiza las figuras de la presentación y compila Beamer con `latexmk`. Informa un error si falta alguno de los programas requeridos.
- `--verificar`: comprueba/recupera los originales registrados, concilia las bases y después reproduce los análisis. Los archivos originales ya incluidos y coincidentes no se descargan de nuevo.
- `codigo/verificar_trazabilidad.py`: solo verifica originales y reconstruye la conciliación, sin ejecutar las simulaciones.

La duración depende del equipo. Las simulaciones principales usan semilla 20261130. El notebook ejecutado se guarda en `resultados/construccion_indice_ejecutado.ipynb`; es un archivo generado y no es necesario distribuirlo junto al notebook fuente.

## Orden de ejecución y resultados

| Paso | Programa en `codigo/` | Resultado o función |
|---|---|---|
| 1 | `construccion_indice_presion_maule.ipynb` | Normalización, CRITIC Spearman, pesos y puntajes; contraste CRITIC Pearson |
| 2 | `validez_pesos_edad.py` | Diagnóstico de distribuciones, Pearson/Spearman y 5.000 réplicas bootstrap; llama a `bootstrap_ranking.py` para guardar vectores y evaluar el ranking |
| 3 | `analizar_sensibilidad_robustez.py` | 41 alternativas estructurales y cuatro regímenes de 10.000 corridas |
| 4 | `sensibilidad_corte_permisos.py` | Cortes P40–P60 y períodos alternativos de permisos |
| 5 | `revisar_exclusiones_dimensiones.py` | Conciliación y tablas de las cinco exclusiones para las 30 comunas |
| 6 | `generar_figuras_informe.py` | Calcula también PC1; genera figuras, tablas y caracterización |
| 7 | `generar_anexo_robustez.py` | Anexo LaTeX de sensibilidad y robustez |
| 8 | `generar_explorador.py` | Calcula CRITIC y PC1 y crea el HTML usando `plantilla_explorador.html` |

`descargar_fuentes.py` y `verificar_trazabilidad.py` son los programas de recuperación y conciliación de originales. `bootstrap_ranking.py` es un módulo llamado por el paso 2, no un paso independiente.

## Correspondencia con el informe

Las numeraciones se asignan al compilar. Aquí se identifican los resultados por título y ruta, para evitar referencias desactualizadas.

| Resultado | Archivos principales | Programa |
|---|---|---|
| Índice y pesos CRITIC | `resultados/indice_5dimensiones_critic.csv`, `resultados/pesos_critic_5dimensiones.csv` | Notebook |
| Diagnóstico y contraste Pearson | `informe_fuente/tablas/tabla_normalidad.tex`, `informe_fuente/tablas/tabla_pearson_spearman.tex` | `validez_pesos_edad.py` |
| Bootstrap de pesos | `resultados/bootstrap_pesos_critic.csv`, `resultados/bootstrap_vectores_pesos.csv` | `validez_pesos_edad.py`, `bootstrap_ranking.py` |
| Bootstrap del ranking | `resultados/bootstrap_ranking_comunas.csv`, `resultados/bootstrap_ranking_replicas.npz`, `informe_fuente/tablas/tabla_bootstrap_ranking.tex` | `bootstrap_ranking.py` |
| Exclusiones por dimensión | `resultados/revision_exclusiones_resumen.csv`, `resultados/revision_exclusiones_30_comunas.csv`, `informe_fuente/tablas/tabla_exclusiones_30_comunas.tex` | `revisar_exclusiones_dimensiones.py` |
| Alternativas y pruebas de estrés | `resultados/sensibilidad_escenarios.csv`, `resultados/robustez_monte_carlo_resumen.csv`, `resultados/robustez_monte_carlo_comunas.csv` | `analizar_sensibilidad_robustez.py` |
| Cortes y períodos de permisos | `informe_fuente/tablas/tabla_sens_corte.tex`, `informe_fuente/tablas/tabla_sens_permisos.tex` | `sensibilidad_corte_permisos.py` |
| Mapas, pesos y ranking | `informe_fuente/figuras/fig_mapa_indice.pdf`, `informe_fuente/figuras/fig_pesos_critic.pdf`, `informe_fuente/figuras/fig_ranking_indice.pdf` | `generar_figuras_informe.py` |
| Índice frente a requerimientos y PC1 | `informe_fuente/figuras/fig_niveles_percentiles.pdf`, `informe_fuente/figuras/fig_critic_pc1.pdf` | `generar_figuras_informe.py` |
| Bandas, distribuciones y correlaciones | `informe_fuente/figuras/fig_bandas_puestos.pdf`, `informe_fuente/figuras/fig_dist_1_tasa_deficit.pdf`, `informe_fuente/figuras/fig_matrices_correlacion.pdf` | `generar_figuras_informe.py` |
| Caracterización y decisión | `informe_fuente/tablas/tabla_caracterizacion.tex`, `informe_fuente/tablas/tabla_decision.tex`, `informe_fuente/figuras/fig_caracterizacion_grupos.pdf` | `generar_figuras_informe.py` |
| Índice completo | `informe_fuente/tablas/tabla_completa.tex`, `resultados/indice_completo_30_comunas.csv` | `generar_figuras_informe.py` |
| Anexo de robustez | `informe_fuente/anexo_sensibilidad_robustez.tex` | `generar_anexo_robustez.py` |
| Capturas y explicaciones matemáticas | Fuente R Markdown, fuente Beamer, `informe_fuente/figuras/fig_explorador_tarjetas.png` y `presentacion/capturas/` | Elaboración y capturas manuales; requieren revisión si cambia el producto |

El detalle comunal del bootstrap, las exclusiones, el cuadro de comprobaciones y el gráfico de ranking se conservan en anexos.

## Explorador y actualización

El HTML incluye cuatro pestañas: Índice CRITIC, Ficha comunal, comparación CRITIC–PCA y comparación de escenarios. Permite consultar fichas comunales y probar otros pesos; los escenarios propios se guardan en el navegador.

Para regenerarlo con el entorno preparado:

```bash
python codigo/generar_explorador.py
```

También hay lanzadores `.bat` y `.sh`; utilizan el Python disponible para el lanzador, que debe tener las dependencias instaladas. El comando directo con el intérprete de `.venv` evita ambigüedades de entorno.

Si se actualizan los datos, deben conservarse los formatos y denominadores y revisarse las fuentes, edades y variables complementarias correspondientes. Después se ejecuta el script maestro y se revisa el producto.

**Importante:** compilar no actualiza automáticamente todas las frases, cifras escritas directamente en LaTeX ni capturas. Los cambios de datos requieren revisar también la interpretación, los límites y las recomendaciones. El script trabaja dentro del repositorio: las copias de PDF y HTML de la carpeta superior de distribución deben sincronizarse después.

## Originales y confidencialidad

Se incluyen las 20 fuentes públicas originales registradas, aproximadamente 486 MB, además de las bases preparadas. Entre ellas están los microdatos anonimizados publicados por INE; el análisis utiliza resúmenes comunales. No se incluyen datos internos de la empresa.

Las fuentes de contexto del EDA se conservan aunque no todas entren al índice. Sus URLs y huellas están en `datos_preparados/registro_fuentes.csv`. Los ZIP tienen configuración de Git LFS en `.gitattributes`; se debe instalar Git LFS antes de incorporarlos a Git. Esta carpeta es el paquete local; su presencia no acredita por sí sola publicación ni historial de contribuciones en GitHub.

## Resultados de referencia

- Pesos: necesidad 22,30 %, pobreza 22,62 %, oferta 18,72 %, dinámica 21,03 % y estructura etaria 15,34 %.
- Chanco lidera con 83,07 puntos, seguida de Curepto, Pelluhue, Licantén y Hualañé.
- Cauquenes y Longaví permanecen prioritarias en las cinco exclusiones; San Clemente sale sin necesidad y Parral sin pobreza. Romeral permanece en las cinco, pero depende del corte de requerimientos.
- Bootstrap: Spearman mediano 0,989; top 5 idéntico 81,1 % y grupo prioritario idéntico 61,3 %.
- PC1 explica 34,08 % y tiene Spearman 0,382 con CRITIC. Su coeficiente de crecimiento de hogares es negativo, por lo que no se eligió como índice principal.

### Recursos de las fichas comunales

El diseño y los textos se editan en `codigo/plantilla_explorador.html`. Los predios, subsidios y fotografías incorporados desde el HTML aportado por la compañera se guardan en `datos_preparados/complementos_explorador_companera.json`; su procedencia se registra en `docs/procedencia_complementos_explorador.json`. El generador incorpora esos recursos y lee las simulaciones vigentes desde `resultados/robustez_monte_carlo_comunas.csv`. Las imágenes y sus créditos quedan embebidos para consulta sin conexión.

## Fuente editable del informe: R Markdown

El informe se edita en `informe_fuente/informe_indice_final_maule.Rmd`. Puede abrirse en RStudio y compilarse con **Knit**, o desde la raíz del repositorio:

```bash
Rscript codigo/compilar_informe.R
```

El comando utiliza `rmarkdown::render()` y genera `informe_fuente/informe_indice_final_maule.pdf`. El texto y los encabezados están en Markdown; las tablas y fórmulas conservan composición LaTeX para reproducir el formato verificado. `formato_informe.latex` contiene la configuración de página y portada, y `encabezados_informe.lua` conserva las referencias y los espacios de los encabezados. Los fragmentos `.tex` de tablas y anexos son insumos generados por los análisis. El `.tex` principal es un intermedio temporal de R Markdown y se elimina al compilar. La presentación conserva su fuente Beamer.

La conversión se verificó contra la referencia LaTeX en las 42 páginas, con igualdad de texto e imagen. Son 25 páginas computables: resumen, cuerpo y referencias; se excluyen portada, índice y anexos. El respaldo previo está fuera de la entrega.

## Fuentes originales pesadas

Los microdatos del Censo 2024 y los permisos de edificación del INE superan el límite de
100 MB por archivo de GitHub, por lo que no están en el historial del repositorio. Se publican
como archivos adjuntos en la sección
[Releases → datos-1](../../releases/tag/datos-1). y datos-2

| Archivo | Contenido | Fuente | Se usa en |
|---|---|---|---|
| `demografia_presion__2026_11.7z` | Microdatos del Censo 2024 de personas y de viviendas, diccionario de variables y anuarios de estadísticas vitales 2021–2023 | INE | Edad de jefes de hogar, estado conyugal, caracterización de viviendas, natalidad y matrimonios |
| `ine_permisos_2020_2024.7z` | Bases anuales de permisos de edificación 2020–2024 | INE | Oferta residencial (viviendas autorizadas 2022–2024) y sensibilidad al período de los permisos |

### Cómo usarlas

1. Descargue ambos archivos desde el Release `datos-v1`.
2. Descomprímalos con 7-Zip dentro de `fuentes_originales/`, de modo que queden las carpetas
   `fuentes_originales/demografia_presion_2026_11/` y `fuentes_originales/ine_permisos_2020_2024/`.
3. Ejecute `python ejecutar_todo.py --verificar` para comprobar que los archivos coinciden
   con las huellas SHA-256 de `datos/registro_fuentes.csv` y reconstruir la base analítica.

Estas bases solo son necesarias para verificar la trazabilidad desde los datos originales.
Para reproducir el índice, las figuras y el explorador basta con `python ejecutar_todo.py`,
que usa las bases procesadas de `datos/`.

Son datos públicos del INE. Los microdatos censales están anonimizados por el INE y en este
proyecto solo se usan para obtener totales comunales.
