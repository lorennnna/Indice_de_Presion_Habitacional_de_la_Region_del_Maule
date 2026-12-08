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
├── fuentes_originales/       Límites SAE de pobreza (incluidos); el resto se extrae de los ZIP y Releases
├── datos_preparados/         Bases tratadas, cartografía y registros de trazabilidad
├── codigo/                   Notebook, programas y plantilla del explorador
├── resultados/               Resultados de índice, sensibilidad y simulaciones
├── informe_fuente/           R Markdown editable, formato, figuras y tablas del informe
├── presentacion/             LaTeX Beamer editable, figuras y capturas
└── docs/                     Diccionario y registros de procedencia y conversión
```

`fuentes_originales/` se crea localmente al extraer las bases comprimidas incluidas en la raíz y en Releases, siguiendo las instrucciones del final de este documento. Conserva los archivos descargados de las instituciones sin modificarlos. `datos_preparados/` contiene sus resúmenes y transformaciones para el análisis. El registro `datos_preparados/registro_fuentes.csv` relaciona cada original con su URL, tamaño y SHA-256.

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

- Sin opciones: reproduce el índice, diagnósticos, sensibilidad, figuras, tablas y explorador a partir de `datos_preparados/` y de los límites SAE incluidos en `fuentes_originales/mds_pobreza_comunal_2024/`.
- `--pdf`: compila el informe desde R Markdown con `codigo/compilar_informe.R`, actualiza las figuras de la presentación y compila Beamer con `latexmk`. Informa un error si falta alguno de los programas requeridos.
- `--verificar`: comprueba/recupera los originales registrados, concilia las bases y después reproduce los análisis. Los archivos originales ya extraídos y coincidentes no se descargan de nuevo.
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

**Importante:** compilar no actualiza automáticamente todas las frases, cifras escritas directamente en las fuentes del informe y la presentación ni capturas. Los cambios de datos requieren revisar también la interpretación, los límites y las recomendaciones. El script trabaja dentro del repositorio: las copias de PDF y HTML de la carpeta superior de distribución deben sincronizarse después.

## Originales y confidencialidad

Las 20 fuentes públicas originales registradas se distribuyen en cuatro ZIP incluidos en la raíz y dos archivos adjuntos en Releases, aproximadamente 486 MB antes del empaquetado adicional. Las instrucciones del final de este documento permiten reunirlas en `fuentes_originales/`. Entre ellas están los microdatos anonimizados publicados por INE; el análisis utiliza resúmenes comunales. No se incluyen datos internos de la empresa.

Las fuentes de contexto del EDA se conservan aunque no todas entren al índice. Sus URLs, tamaños y huellas SHA-256 están en `datos_preparados/registro_fuentes.csv`. Las bases grandes se descargan desde Releases; esta forma de distribución no requiere Git LFS.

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

## Recuperar las fuentes originales

Las bases pequeñas están en cuatro ZIP en la raíz del repositorio. Las bases de demografía y permisos se distribuyen como adjuntos en Releases para facilitar su descarga.

| Ubicación | Archivo | Contenido |
|---|---|---|
| Raíz del repositorio | `investigacion_2026_10_26.zip` | Requerimientos habitacionales MINVU |
| Raíz del repositorio | `mds_pobreza_comunal_2024.zip` | Estimaciones SAE de pobreza por ingresos y multidimensional |
| Raíz del repositorio | `minvu_factibilidad_suelo_predios.zip` | Catastros prediales MINVU |
| Raíz del repositorio | `minvu_subsidios_comuna.zip` | Subsidios DS01 y DS49 |
| [Release Datos-1](https://github.com/lorennnna/Indice_de_Presion_Habitacional_de_la_Region_del_Maule/releases/tag/Datos-1) | `demografia_presion__2026_11.7z` | Microdatos de personas y viviendas del Censo 2024, diccionario y estadísticas vitales 2021–2023 |
| [Release Datos-2](https://github.com/lorennnna/Indice_de_Presion_Habitacional_de_la_Region_del_Maule/releases/tag/Datos-2) | `ine_permisos_2020_2024.zip` | Bases anuales de permisos de edificación 2020–2024 |

### Cómo usarlas

1. Descargue los dos adjuntos desde **Datos-1** y **Datos-2**.
2. Cree la carpeta `fuentes_originales/` en la raíz del repositorio y extraiga allí los cuatro ZIP de la raíz y los dos adjuntos. Para el `.7z`, utilice 7-Zip u otro programa compatible. La carpeta `fuentes_originales/` ya existe en el repositorio con el archivo SAE; si al extraer `mds_pobreza_comunal_2024.zip` se pide reemplazarlo, puede aceptar, porque es el mismo archivo.
3. Compruebe la estructura siguiente. El archivo demográfico publicado tiene dos guiones bajos en su nombre; la carpeta utilizada por los códigos lleva uno. Si la extracción crea una carpeta adicional, coloque su contenido en la ruta indicada, conservando los ZIP originales de personas, viviendas y permisos sin descomprimirlos.

```text
fuentes_originales/
├── investigacion_2026_10_26/
│   └── minvu_deficit_tablas_2024.xlsx
├── demografia_presion_2026_11/
│   ├── personas_censo2024.zip
│   ├── viviendas_censo2024.zip
│   ├── diccionario_variables_censo2024.xlsx
│   └── vitales_*.xlsx
├── ine_permisos_2020_2024/
│   └── permisos_2020.zip … permisos_2024.zip
├── mds_pobreza_comunal_2024/
├── minvu_factibilidad_suelo_predios/
└── minvu_subsidios_comuna/
```

4. Con el entorno preparado, ejecute `python ejecutar_todo.py --verificar`. Comprueba los archivos con los tamaños y huellas SHA-256 de `datos_preparados/registro_fuentes.csv`, reconstruye la conciliación y reproduce los análisis. Si falta un original, intenta recuperarlo desde la URL oficial registrada.

Para reproducir el índice, las figuras y el explorador no es necesario descargar ni extraer nada: basta con `python ejecutar_todo.py`, que utiliza `datos_preparados/` y el archivo de límites SAE ya incluido en `fuentes_originales/mds_pobreza_comunal_2024/`. Los demás originales solo se necesitan para `--verificar`. Para consultar el informe, la presentación y el explorador entregados basta con abrir sus archivos.

Son datos públicos. Los microdatos censales están anonimizados por el INE y en este proyecto se usan para obtener resúmenes comunales.
