#!/usr/bin/env bash
# Regenera el explorador interactivo a partir de datos_preparados/base_analitica.csv
set -e
cd "$(dirname "$0")"
python3 codigo/generar_explorador.py
echo "Listo: explorador_indice_presion_maule.html"
