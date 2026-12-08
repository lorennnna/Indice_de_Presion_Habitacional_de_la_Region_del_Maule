"""
Genera el explorador HTML del índice comunal de presión habitacional del Maule.

Uso (desde la carpeta Entregables):
    python codigo/generar_explorador.py
o con doble clic en actualizar_explorador.bat.

Lee:
    datos_preparados/base_analitica.csv                    (indicadores por comuna)
    datos_preparados/complementos_explorador_companera.json (predios, subsidios y fotografías)
    datos_preparados/censo_por_edad.csv                    (población y jefaturas por edad)
    datos_preparados/cartografia_comunas_maule_minvu.json  (límites comunales)
    codigo/plantilla_explorador.html            (diseño del explorador)
    datos_preparados/caracterizacion_viviendas_censo.csv, datos_preparados/permisos_por_anio.csv,
    fuentes_originales/.../sae_ingresos_2024.xlsx y resultados/ (simulación y cortes)
                                                (pestaña «Ficha comunal»; opcionales)

Escribe en Entregables:
    explorador_indice_presion_maule.html

Calcula a partir de los datos: los pesos CRITIC no paramétricos (Spearman), los coeficientes de PC1,
el % de varianza de PC1, la correlación de Spearman entre ambos rankings y
cuántas comunas coinciden entre las cinco primeras. Los textos, colores y
logos vienen de las plantillas: para cambiarlos, edite las plantillas.

Requiere Python 3 con numpy, pandas y openpyxl (lectura de límites SAE).
"""

import json
import sys
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
import math
from pathlib import Path

import numpy as np
import pandas as pd

AQUI = Path(__file__).resolve().parent
ENTREGABLES = AQUI.parent
DATOS = ENTREGABLES / "datos_preparados"

BASE = DATOS / "base_analitica.csv"
EDADES = DATOS / "censo_por_edad.csv"
CARTOGRAFIA = DATOS / "cartografia_comunas_maule_minvu.json"
# Insumos de la pestaña «Ficha comunal». Si alguno falta, la ficha omite esa sección.
VIVIENDAS = DATOS / "caracterizacion_viviendas_censo.csv"
PERMISOS_ANIO = DATOS / "permisos_por_anio.csv"
SAE_XLSX = ENTREGABLES / "fuentes_originales/mds_pobreza_comunal_2024/sae_ingresos_2024.xlsx"
RESULTADOS = ENTREGABLES / "resultados"

SALIDAS = {
    AQUI / "plantilla_explorador.html": ENTREGABLES / "explorador_indice_presion_maule.html",
}

# Dimensiones en el orden del índice. "clave" es el nombre que usa el HTML;
# "columna" es la columna de base_analitica.csv; "invertir" orienta la oferta.
DIMENSIONES = [
    {"clave": "tasa_deficit", "columna": "tasa_deficit", "invertir": False},
    {"clave": "pobreza_ingresos", "columna": "pobreza_ingresos", "invertir": False},
    {"clave": "permisos_por100", "columna": "permisos_por100", "invertir": True},
    {"clave": "crecimiento_hogares", "columna": "crecimiento_hogares", "invertir": False},
    {"clave": "edad", "columna": "jefaturas_esperadas_por100", "invertir": False},
]

# Tolerancia (en grados) para simplificar los límites comunales del mapa.
TOLERANCIA_MAPA = 0.0012

PALABRAS = {0: "ninguna", 1: "una", 2: "dos", 3: "tres", 4: "cuatro", 5: "cinco"}


# ---------------------------------------------------------------- cálculos

def normalizar(base):
    """Mínimo-máximo de 0 a 100, con la oferta invertida."""
    cols = {}
    for d in DIMENSIONES:
        x = base[d["columna"]].astype(float)
        z = (x - x.min()) / (x.max() - x.min()) * 100
        cols[d["clave"]] = 100 - z if d["invertir"] else z
    return pd.DataFrame(cols)


def pesos_critic(Z):
    """CRITIC no paramétrico: correlación de rangos de Spearman entre indicadores."""
    R = Z.corr(method="spearman")
    s = Z.std(ddof=1)
    C = s * (1 - R).sum(axis=1)
    return C / C.sum()


def pca_pc1(Z):
    """Primer componente sobre la matriz de correlaciones de los indicadores orientados."""
    S = (Z - Z.mean()) / Z.std(ddof=1)
    R = np.corrcoef(S.T.values)
    valores, vectores = np.linalg.eigh(R)
    i = int(np.argmax(valores))
    v = vectores[:, i]
    puntaje = S.values @ v
    # Signo global: que PC1 se correlacione positivamente con el promedio de los indicadores.
    if np.corrcoef(puntaje, Z.mean(axis=1))[0, 1] < 0:
        v, puntaje = -v, -puntaje
    varianza = valores[i] / valores.sum() * 100
    return pd.Series(v, index=Z.columns), puntaje, varianza


def relacion_spearman(rho):
    """Descripción convencional del valor absoluto de una correlación; no es una prueba de hipótesis."""
    r = abs(rho)
    for corte, nombre in [(0.8, "muy fuerte"), (0.6, "fuerte"), (0.4, "moderada"), (0.2, "débil")]:
        if r >= corte:
            return nombre
    return "muy débil"


def spearman(a, b):
    ra = pd.Series(a).rank()
    rb = pd.Series(b).rank()
    return float(np.corrcoef(ra, rb)[0, 1])


# ---------------------------------------------------------------- mapa

def simplificar(puntos, eps):
    """Douglas-Peucker sin dependencias externas."""
    if len(puntos) < 3:
        return puntos
    conservar = [False] * len(puntos)
    conservar[0] = conservar[-1] = True
    pila = [(0, len(puntos) - 1)]
    while pila:
        a, b = pila.pop()
        ax, ay = puntos[a]
        bx, by = puntos[b]
        dx, dy = bx - ax, by - ay
        largo = math.hypot(dx, dy)
        dmax, imax = -1.0, None
        for i in range(a + 1, b):
            px, py = puntos[i]
            d = (abs(dy * px - dx * py + bx * ay - by * ax) / largo) if largo else math.hypot(px - ax, py - ay)
            if d > dmax:
                dmax, imax = d, i
        if imax is not None and dmax > eps:
            conservar[imax] = True
            pila += [(a, imax), (imax, b)]
    return [p for p, c in zip(puntos, conservar) if c]


def geometrias(cuts_validos):
    carto = json.loads(CARTOGRAFIA.read_text(encoding="utf-8"))
    salida = []
    for f in carto["features"]:
        attr = f["attributes"]
        cut = int(attr["CUT_COM"])
        if cut not in cuts_validos:
            continue
        anillos = []
        for anillo in f["geometry"]["rings"]:
            s = simplificar(anillo, TOLERANCIA_MAPA)
            if len(s) >= 4:
                anillos.append([[round(x, 4), round(y, 4)] for x, y in s])
        salida.append({"cut": cut, "comuna": attr["Comuna"], "rings": anillos})
    return salida


# ---------------------------------------------------------------- utilidades

def registros(df):
    """DataFrame a lista de diccionarios con tipos nativos de Python."""
    filas = []
    for fila in df.to_dict(orient="records"):
        limpia = {}
        for k, v in fila.items():
            if isinstance(v, (np.integer,)):
                v = int(v)
            elif isinstance(v, (np.floating, float)):
                v = None if math.isnan(v) else (int(v) if float(v).is_integer() else round(float(v), 7))
            limpia[k] = v
        filas.append(limpia)
    return filas


def coma(x, dec):
    return f"{x:.{dec}f}".replace(".", ",")


def con_signo(x):
    return ("+" if x >= 0 else "−") + coma(abs(x), 3)


# ---------------------------------------------------------------- ficha comunal

def datos_ficha(base):
    """Información adicional por comuna para la pestaña «Ficha comunal».

    Los bloques de vivienda, permisos, SAE y sensibilidad se incorporan cuando sus archivos están disponibles.
Los complementos de predios, subsidios y fotografías forman parte de los insumos requeridos.
    Los resultados de simulación y de cortes provienen de la última ejecución de los scripts de
    sensibilidad (python ejecutar_todo.py).
    """
    cuts = set(base["CUT"].astype(int))
    ficha = {}
    if VIVIENDAS.exists():
        v = pd.read_csv(VIVIENDAS)
        cols = ["CUT", "viviendas_particulares", "rural_pct", "temporada_pct", "venta_arriendo_pct",
                "hacinamiento_pct", "paredes_adobe_precario_pct"]
        ficha["viviendas"] = registros(v[v["CUT"].isin(cuts)][cols])
    if PERMISOS_ANIO.exists():
        p = pd.read_csv(PERMISOS_ANIO)
        ficha["permisos"] = registros(p[p["CUT"].isin(cuts)])
    if SAE_XLSX.exists():
        try:
            import openpyxl
            libro = openpyxl.load_workbook(SAE_XLSX, read_only=True, data_only=True)
            filas = {int(r[0]): r for r in libro.active.values if isinstance(r[0], int)}
            libro.close()
            ficha["sae"] = [{"CUT": c, "li": round(100 * filas[c][6], 4), "ls": round(100 * filas[c][7], 4)}
                            for c in sorted(cuts) if c in filas]
        except Exception as error:  # la ficha funciona sin los límites SAE
            print(f"Aviso: no se leyeron los límites SAE ({error}).")
    mc = RESULTADOS / "robustez_monte_carlo_comunas.csv"
    if mc.exists():
        m = pd.read_csv(mc, encoding="utf-8-sig")
        m = m[(m["escenario"] == "Conjunto") & m["CUT"].isin(cuts)]
        if len(m) == len(cuts):
            ficha["mc"] = registros(m[["CUT", "puesto_p05", "puesto_p95", "probabilidad_puesto_1",
                                       "probabilidad_top5", "probabilidad_prioridad_mediana"]])
    corte = RESULTADOS / "sensibilidad_corte.csv"
    periodos = RESULTADOS / "sensibilidad_permisos.csv"
    if corte.exists() and periodos.exists():
        nombres = dict(zip(base["COMUNA"], base["CUT"].astype(int)))
        def contar(df):
            conteo = {c: 0 for c in cuts}
            for lista in df["comunas" if "comunas" in df else "prioritarias"].fillna(""):
                for nombre in [x.strip() for x in str(lista).split(",") if x.strip()]:
                    if nombre in nombres:
                        conteo[nombres[nombre]] += 1
            return conteo, len(df)
        c1, n1 = contar(pd.read_csv(corte, encoding="utf-8-sig"))
        c2, n2 = contar(pd.read_csv(periodos, encoding="utf-8-sig"))
        ficha["estabilidad"] = {"n_cortes": n1, "n_periodos": n2,
                                "comunas": [{"CUT": c, "cortes": c1[c], "periodos": c2[c]} for c in sorted(cuts)]}
    # Insumos de las fichas aportados en el HTML de la compañera.
    # Se mantienen separados de los resultados de simulación calculados por el proyecto.
    complemento = DATOS / "complementos_explorador_companera.json"
    with complemento.open(encoding="utf-8") as archivo:
        recursos = json.load(archivo)
    for clave in ("predios", "subsidios", "fotos"):
        registros_extra = recursos[clave]
        if any(int(registro["CUT"]) not in cuts for registro in registros_extra):
            raise ValueError(f"CUT fuera del Maule en {clave}")
        ficha[clave] = registros_extra
    return ficha


# ---------------------------------------------------------------- principal

def main():
    base = pd.read_csv(BASE, sep=";")
    edades = pd.read_csv(EDADES, sep=";")
    assert len(base) == 30 and base["CUT"].is_unique, "La base debe tener 30 comunas únicas"
    cols = [d["columna"] for d in DIMENSIONES]
    assert base[cols].notna().all().all(), "Hay indicadores vacíos en base_analitica.csv"

    Z = normalizar(base)
    w = pesos_critic(Z)
    v1, pc1, varianza = pca_pc1(Z)
    critic = Z.mul(w, axis=1).sum(axis=1)

    rho = spearman(critic, pc1)
    top_critic = set(base.loc[critic.nlargest(5).index, "CUT"])
    top_pc1 = set(base.loc[pd.Series(pc1).nlargest(5).index, "CUT"])
    coinciden = len(top_critic & top_pc1)

    data = {
        "base": registros(base),
        "ages": registros(edades),
        "geometries": geometrias(set(base["CUT"].astype(int))),
        "ficha": datos_ficha(base),
    }
    reemplazos = {
        "{{DATA}}": json.dumps(data, ensure_ascii=False, separators=(",", ":")),
        "{{PC1_VAR}}": coma(varianza, 2),
        "{{SPEARMAN}}": coma(rho, 3),
        "{{TOP5}}": PALABRAS[coinciden],
        "{{SPEARMAN_TXT}}": relacion_spearman(rho),
    }
    for d in DIMENSIONES:
        k = d["clave"]
        reemplazos["{{W_" + k + "}}"] = f"{w[k] * 100:.6f}"
        reemplazos["{{C_" + k + "}}"] = f"{v1[k]:.12f}"
        reemplazos["{{CF_" + k + "}}"] = con_signo(v1[k])

    for plantilla, destino in SALIDAS.items():
        html = plantilla.read_text(encoding="utf-8")
        for marca, valor in reemplazos.items():
            html = html.replace(marca, valor)
        assert "{{" not in html, f"Quedó una marca sin reemplazar en {plantilla.name}"
        destino.write_text(html, encoding="utf-8")
        print(f"Creado: {destino.name}")

    print("\nPesos CRITIC:")
    for d in DIMENSIONES:
        print(f"  {d['clave']:<22} {w[d['clave']] * 100:6.2f} %   PC1 {con_signo(v1[d['clave']])}")
    print(f"PC1 explica {coma(varianza, 2)} % de la varianza; Spearman CRITIC-PC1 = {coma(rho, 3)}; "
          f"coinciden {coinciden} de las primeras cinco comunas.")
    if (v1 < 0).any():
        negativos = ", ".join(k for k in v1.index if v1[k] < 0)
        print(f"Aviso: coeficientes PC1 negativos en: {negativos}. "
              "Revise que los textos de la comparación CRITIC–PCA sigan siendo correctos.")


if __name__ == "__main__":
    main()
