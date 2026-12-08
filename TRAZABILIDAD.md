# Trazabilidad de las bases públicas

Verificación realizada el 29 de noviembre de 2026 desde la carpeta `Entregables`.

## Resultado

- **20 de 20 archivos originales** del [registro de fuentes](datos_preparados/registro_fuentes.csv) coincidieron en tamaño y SHA-256 en la verificación local. En GitHub se distribuyen mediante los cuatro ZIP de la raíz y los adjuntos de Releases; deben extraerse en `fuentes_originales/` conforme al README para repetir esa comprobación.
- **540 de 540 valores** de las 18 columnas numéricas de `datos_preparados/base_analitica.csv` se reconstruyeron desde esas fuentes para las 30 comunas del Maule. La comparación por comuna, variable, valor y regla está en [conciliacion_trazabilidad.csv](datos_preparados/conciliacion_trazabilidad.csv).
- **3.780 de 3.780 conteos** de `datos_preparados/censo_por_edad.csv` coinciden con el microdato de personas del Censo 2024: 30 comunas × 18 tramos quinquenales × 7 conteos. El detalle está en [conciliacion_censo_por_edad.csv](datos_preparados/conciliacion_censo_por_edad.csv).
- El [estado de descarga](datos_preparados/estado_descarga_fuentes.csv) guarda la comprobación de cada archivo.

La ruta es: **URL oficial → archivo original → filtro y fórmula del verificador → valor de la base analítica → notebook del índice**. Los originales se conservan sin modificar y el verificador no cambia la base analítica ni el índice.

## Reproducir

Desde esta carpeta, con Python 3 y `openpyxl`:

```powershell
python codigo/descargar_fuentes.py
python codigo/verificar_trazabilidad.py
```

El primer programa descarga los archivos ausentes, verifica tamaño y SHA-256 y escribe `datos_preparados/estado_descarga_fuentes.csv`. Si una URL entrega una versión distinta de la anotada, guarda esa descarga aparte en `fuentes_no_coincidentes/` y la marca como discrepante. El segundo verifica de nuevo los originales, reconstruye los indicadores y escribe las dos tablas de conciliación. Termina con código de error si hay una diferencia.

Las 19 entradas que ya estaban en el registro tenían huellas históricas. Se agregó la base pública de viviendas del Censo 2024 como fuente 20 para poder verificar los cuatro indicadores de agua y servicio higiénico; su SHA-256 quedó registrado **después** de la descarga de esta sesión. Por ello, esa huella acredita la integridad de la copia conservada y futuras descargas, pero no constituye una comprobación contra una huella previa independiente. El archivo provino de `https://storage.googleapis.com/bktdescargascenso2024/viviendas_censo2024.zip`, enlazado desde el portal de resultados del INE.

## Reglas de reconstrucción

| Columnas de `base_analitica.csv` | Fuente y regla |
| --- | --- |
| `hogares`, `requerimientos`, `tasa_deficit` | MINVU, hoja `2024 2002 Completa`: columnas G y U por CUT; tasa = 100 × U/G. |
| `crecimiento_hogares` | MINVU, hoja `2024 2017 2002 Abreviada`: 100 × [(hogares 2024 / hogares 2017)^(1/7) − 1]. |
| `pobreza_ingresos` | Estimación comunal SAE de pobreza por ingresos 2024: valor de `Sheet1`, columna F, × 100. La base analítica lo redondea a cuatro decimales; la conciliación admite 0,0001 puntos porcentuales. |
| `permisos_por100` | INE, permisos 2022–2024: se suman `cantidad_unidad` cuando `cod_permiso = 1` y `100 ≤ cod_destino < 200`, por `Cod_comuna`. Tasa = 100 × promedio anual de unidades / hogares 2024. |
| `jefaturas_esperadas_por100` | Censo de personas 2024: por tramo quinquenal se aplica a las personas de viviendas particulares de cada comuna la tasa de jefatura de las otras 29 comunas. La suma esperada se divide por sus residentes particulares con edad conocida y se multiplica por 100. |
| `segmento_30_44_pct`, `cobertura_edad_pct` | Censo de personas: tramos 30, 35 y 40 / población con tramo conocido × 100; población con tramo conocido / población censada × 100. |
| `separadas_pct`, `divorciadas_pct`, `cobertura_estado_pct` | Censo de personas: estado civil 5 o 6 / respuestas válidas 1–8 × 100; respuestas válidas / población de 15 años o más según tramo quinquenal × 100. |
| `nacidos_por1000_ref2024`, `contrayentes_por1000_15mas_ref2024` | Anuarios de estadísticas vitales INE 2021–2023, cuadro `122-04`: promedio anual de nacidos vivos / población censal 2024 × 1.000; promedio anual de personas contrayentes / población censal de 15 años o más × 1.000. |
| `sin_llave_interior`, `declaradas_sin_llave_interior` | Censo de viviendas 2024, `p7_distrib_agua`: respuestas 2 o 3 / respuestas declaradas 1–3 × 100; la columna `declaradas_` guarda el denominador. |
| `sin_servicio_higienico`, `declaradas_sin_servicio_higienico` | Censo de viviendas 2024, `p8_serv_hig`: respuesta 9 / respuestas declaradas 1–9 × 100; la columna `declaradas_` guarda el denominador. |

Los valores numéricos se comparan con tolerancia de 0,000001, salvo la pobreza redondeada indicada arriba. Los conteos censales deben coincidir exactamente. La conciliación cubre las 18 columnas numéricas de la base; `CUT` y `COMUNA` son claves y nombres de las 30 filas.

## Alcance de las demás fuentes

El registro también conserva permisos 2020–2021, pobreza multidimensional, subsidios DS01 y DS49 y catastros prediales. Sus archivos fueron descargados y verificados por SHA-256, pero no aportan columnas a `base_analitica.csv`; sirven como contexto del análisis exploratorio. Esta comprobación no recalcula cada tabla o gráfico del EDA.

El mapa `datos_preparados/cartografia_comunas_maule_minvu.json` contiene 30 polígonos comunales y su SHA-256 local es `139e1f9a6a0a7bc7da47d2ac3848d139e60bc345b7913797885fe814c3f0a3ee`. Sus campos corresponden al servicio de déficit habitacional 2024 del MINVU, pero la consulta actual al servicio redirige a inicio de sesión. No se pudo verificar la igualdad de los polígonos con la respuesta oficial ni recuperar la URL exacta usada para generar este archivo. Esta cartografía solo dibuja el mapa del explorador; no entra al cálculo del índice.
