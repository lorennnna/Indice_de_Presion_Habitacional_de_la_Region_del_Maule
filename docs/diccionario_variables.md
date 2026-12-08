# Diccionario de variables

Todas las variables se miden por comuna (30 comunas de la Región del Maule) y se identifican con el Código Único Territorial (`CUT`). Son datos públicos y agregados: no contienen información de personas ni viviendas individuales.

## `datos_preparados/base_analitica.csv` y `datos_preparados/caracterizacion_viviendas_censo.csv`

| Variable y unidad | Definición y regla de cálculo | Fuente y período | Uso |
|---|---|---|---|
| `CUT`, `COMUNA` | Código Único Territorial y nombre de la comuna. | SUBDERE | Clave |
| `hogares` (número) | Hogares de la comuna. | MINVU, base Censo 2024 | Denominador |
| `requerimientos` (número) | Requerimientos cuantitativos de vivienda. | MINVU, base Censo 2024 | Cruce |
| `tasa_deficit` (por 100 hogares) | 100 × requerimientos / hogares. | MINVU, 2024 | Índice |
| `pobreza_ingresos` (% de personas) | Pobreza por ingresos estimada para áreas pequeñas (SAE). | MDSF, 2024 | Índice |
| `permisos_por100` (por 100 hogares) | 100 × promedio anual de viviendas autorizadas en obra nueva habitacional (permiso de obra nueva, destino 100–199) / hogares 2024. | INE, permisos 2022–2024 | Índice (invertido) |
| `crecimiento_hogares` (% anual) | 100[(H2024/H2017)^(1/7)-1]. | MINVU, 2017 y 2024 | Índice |
| `jefaturas_esperadas_por100` (por 100 residentes) | Jefes de hogar esperados al aplicar las tasas de jefatura por tramo quinquenal de las otras 29 comunas, por 100 residentes en viviendas particulares con edad conocida. | INE, Censo 2024 de personas | Índice |
| `cobertura_edad_pct`, `cobertura_estado_pct` (%) | Personas con edad conocida / personas censadas; respuestas válidas de estado conyugal / personas de 15 años o más. | INE, Censo 2024 | Control de calidad |
| `segmento_30_44_pct` (%) | Personas de 30 a 44 años / personas con edad conocida. | INE, Censo 2024 | Caracterización |
| `separadas_pct`, `divorciadas_pct` (% de respuestas válidas) | Estado conyugal separado (código 5) o divorciado (código 6) / respuestas válidas (códigos 1–8), personas de 15 años o más. | INE, Censo 2024 | Caracterización |
| `contrayentes_por1000_15mas_ref2024` (por 1.000) | Promedio anual de personas contrayentes / población de 15 años o más del Censo 2024. | INE, estadísticas vitales 2021–2023 | Caracterización |
| `nacidos_por1000_ref2024` (por 1.000) | Promedio anual de nacidos vivos / población del Censo 2024. | INE, estadísticas vitales 2021–2023 | Caracterización |
| `sin_llave_interior` (%) | Viviendas con agua fuera de la vivienda o acarreada (códigos 2–3) / respuestas válidas (códigos 1–3). | INE, Censo 2024 de viviendas | Caracterización |
| `sin_servicio_higienico` (%) | Viviendas sin servicio higiénico (código 9) / respuestas válidas (códigos 1–9). | INE, Censo 2024 de viviendas | Contexto (EDA) |
| `rural_pct` (%) | Viviendas particulares en área rural / viviendas particulares. | INE, Censo 2024 de viviendas | Caracterización |
| `temporada_pct` (%) | Viviendas de temporada (veraneo o uso temporal) / viviendas particulares con estado de ocupación registrado. | INE, Censo 2024 de viviendas | Caracterización |
| `venta_arriendo_pct` (%) | Viviendas desocupadas en venta o arriendo / viviendas particulares con estado de ocupación registrado. | INE, Censo 2024 de viviendas | Caracterización |
| `hacinamiento_pct` (%) | Viviendas con hacinamiento medio o crítico / viviendas ocupadas con moradores presentes y respuesta válida. | INE, Censo 2024 de viviendas | Caracterización |
| `paredes_adobe_precario_pct` (%) | Paredes de adobe, barro, quincha, pirca o materiales precarios (códigos 5–6) / respuestas válidas (códigos 1–6). | INE, Censo 2024 de viviendas | Caracterización |


## `datos_preparados/censo_por_edad.csv`

Conteos del Censo 2024 por comuna (`CUT`) y tramo quinquenal de edad (`edad_quinquenal`): `personas` (personas censadas), `particulares` (residentes en viviendas particulares), `jefaturas` (jefes de hogar), `estado_valido` (respuestas válidas de estado conyugal, 15 años o más), `separadas`, `divorciadas` y `adultas15` (personas de 15 años o más). Se usa para calcular `jefaturas_esperadas_por100` y las proporciones de estado conyugal.

## `resultados/indice_5dimensiones_critic.csv`

| Variable | Descripción |
|---|---|
| `CUT`, `COMUNA` | Código y nombre de la comuna |
| `hogares`, `requerimientos` | Hogares y requerimientos cuantitativos MINVU 2024 |
| `indice_presion` | Índice de presión habitacional CRITIC no paramétrico (0–100) |
| `puesto` | Puesto en el ordenamiento (1 = mayor presión) |
| `dim_*` | Puntaje normalizado mínimo–máximo (0–100) de cada dimensión, orientado para que un valor alto signifique más presión (la oferta está invertida) |

## Otros archivos de `datos_preparados/`

| Archivo | Contenido |
|---|---|
| `cartografia_comunas_maule_minvu.json` | Límites comunales (MINVU) usados en los mapas |
| `permisos_por_anio.csv` | Viviendas autorizadas por comuna y año, 2020–2024 (INE) |
| `registro_fuentes.csv` | URL, ruta local y huella SHA-256 de cada fuente original |
| `estado_descarga_fuentes.csv` | Resultado de la última descarga y verificación de las fuentes |
| `conciliacion_trazabilidad.csv`, `conciliacion_censo_por_edad.csv` | Comparación de cada valor de las bases con su fuente original |
