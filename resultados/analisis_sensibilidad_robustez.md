# Sensibilidad y robustez del índice comunal de presión habitacional

Análisis reproducible sobre las 30 comunas del Maule. El índice principal es CRITIC no paramétrico (correlación de Spearman) y se conserva sin cambios.

## Diseño

- **Sensibilidad estructural:** 41 especificaciones alternativas: pesos iguales; CRITIC con Pearson; recorte 5–95 %; normalización por percentiles o puntajes z; agregación geométrica desplazada; exclusión sucesiva de cada una de las cinco dimensiones; y recalibración de pesos dejando fuera cada comuna. Los puntajes de escalas distintas solo se comparan por puesto.
- **Incertidumbre SAE:** 10.000 extracciones triangulares entre los límites oficiales de pobreza, con moda en la estimación publicada. La distribución triangular es un supuesto de simulación; sus frecuencias no son probabilidades inferenciales oficiales.
- **Prueba de estrés con ruido:** perturbación normal independiente, desviación estándar igual a 5 % o 10 % del rango intercuartílico observado de cada indicador, con límites físicos. Se perturban los indicadores ya calculados; no se reconstruyen sus numeradores y denominadores. Es una magnitud supuesta para examinar estabilidad, no una estimación del error de medición.
- **Conjunto:** pobreza SAE triangular, ruido de 5 % del rango intercuartílico en los demás indicadores simultáneamente; los pesos CRITIC se recalculan a partir de los datos perturbados. Semilla fija 20261130; 10.000 corridas por régimen.
- Cada corrida recalcula la normalización mínimo–máximo y los pesos CRITIC. Los rangos de puesto 5–95 % son bandas de simulación condicionales a estos supuestos, no intervalos de confianza de un parámetro poblacional.

## Resultado del índice original

| Dimensión | Peso CRITIC |
| --- | ---: |
| Déficit | 22.30 % |
| Pobreza SAE | 22.62 % |
| Oferta invertida | 18.72 % |
| Crecimiento hogares | 21.03 % |
| Jefaturas esperadas | 15.34 % |

## Escenarios estructurales destacados

| Escenario | Spearman de puestos | Coincidencia top 5 | Coincidencia de 7 prioritarias | Mayor desplazamiento |
| --- | ---: | ---: | ---: | ---: |
| Pesos iguales | 0.991 | 5/5 | 7/7 | 3 puestos |
| CRITIC con Pearson | 0.996 | 5/5 | 7/7 | 2 puestos |
| Extremos recortados 5–95 % | 0.940 | 5/5 | 6/7 | 7 puestos |
| Rangos percentiles | 0.869 | 4/5 | 6/7 | 15 puestos |
| Puntajes z | 0.984 | 5/5 | 6/7 | 3 puestos |
| Agregación geométrica +1 | 0.791 | 4/5 | 6/7 | 22 puestos |
| Sin Pobreza SAE | 0.788 | 4/5 | 4/7 | 13 puestos |
| Sin Déficit | 0.875 | 4/5 | 6/7 | 9 puestos |

Las 30 recalibraciones al excluir una comuna están en `sensibilidad_escenarios.csv`. La agregación geométrica utiliza `exp(Σ w log(1+z)) − 1` para evitar que un cero anule todas las dimensiones; su escala y sus tasas de sustitución son distintas de las del índice principal.

## Simulación y prueba de estrés

| Régimen | Spearman mediano | Spearman p05 | Frecuencia top 5 idéntico |
| --- | ---: | ---: | ---: |
| SAE | 0.936 | 0.890 | 15.3 % |
| Ruido 5 % RIC | 0.995 | 0.991 | 97.2 % |
| Ruido 10 % RIC | 0.986 | 0.975 | 68.6 % |
| Conjunto | 0.934 | 0.887 | 14.3 % |

### Comunas destacadas en el escenario conjunto

| Comuna | Puesto original | Puesto simulado p05–p95 | Frecuencia top 5 | Frecuencia grupo prioritario |
| --- | ---: | ---: | ---: | ---: |
| Chanco | 1 | 1–2 | 100.0 % | 0.0 % |
| Curepto | 2 | 1–3 | 99.9 % | 0.0 % |
| Pelluhue | 3 | 3–10 | 53.5 % | 0.0 % |
| Licantén | 4 | 3–8 | 78.0 % | 0.0 % |
| Hualañé | 5 | 3–9 | 62.1 % | 0.0 % |
| Romeral | 6 | 3–10 | 57.0 % | 99.9 % |
| Longaví | 8 | 4–11 | 23.6 % | 99.8 % |
| Cauquenes | 7 | 4–12 | 18.9 % | 99.8 % |
| Parral | 10 | 7–19 | 2.0 % | 83.4 % |
| San Clemente | 11 | 7–17 | 0.7 % | 91.4 % |
| Colbún | 12 | 8–22 | 0.5 % | 57.9 % |
| Linares | 14 | 10–23 | 0.1 % | 45.2 % |

La prioridad es la intersección de puntaje mayor que su mediana y requerimientos MINVU mayores que su mediana. Los requerimientos oficiales se mantienen fijos en las simulaciones; el umbral del puntaje se recalcula en cada corrida.

## Lectura

Los escenarios muestran cuánto depende el ordenamiento de las elecciones de método y de las perturbaciones supuestas. Un cambio de puesto no invalida por sí mismo los requerimientos oficiales MINVU ni convierte estas simulaciones en pronósticos de demanda futura. Para decisiones de inversión, se deben leer las cinco dimensiones, los requerimientos absolutos y los intervalos simulados junto con el puesto principal.

## Archivos reproducibles

- `codigo/analizar_sensibilidad_robustez.py`: programa y supuestos explícitos.
- `resultados/sensibilidad_escenarios.csv`: comparación de todas las especificaciones.
- `resultados/sensibilidad_comunas.csv`: cambios de puesto por comuna y escenario.
- `resultados/sensibilidad_pesos.csv`: pesos de los escenarios comparables.
- `resultados/robustez_monte_carlo_resumen.csv` y `robustez_monte_carlo_comunas.csv`: distribuciones simuladas.
- `resultados/diagnostico_indicadores.csv`: descriptivos de los cinco indicadores sin normalizar.
- `resultados/correlaciones_indicadores.csv`: correlaciones de Pearson y Spearman de los indicadores orientados.
