"""Reconstruye y concilia indicadores desde las fuentes públicas originales.

Uso desde Entregables:
    python codigo/verificar_trazabilidad.py

No modifica la base analítica ni los resultados publicados. Genera dos tablas
de conciliación en datos_preparados/ y falla si una fuente cambia o algún valor no cuadra.
"""

from __future__ import annotations

import csv
import sys
import unicodedata
import zipfile
from collections import defaultdict
from pathlib import Path

import openpyxl

from descargar_fuentes import ROOT, REGISTER, digest, target_for


BASE = ROOT / "datos_preparados" / "base_analitica.csv"
AGE = ROOT / "datos_preparados" / "censo_por_edad.csv"
DETAIL = ROOT / "datos_preparados" / "conciliacion_trazabilidad.csv"
AGE_DETAIL = ROOT / "datos_preparados" / "conciliacion_censo_por_edad.csv"

MINVU = ROOT / "fuentes_originales/investigacion_2026_10_26/minvu_deficit_tablas_2024.xlsx"
SAE = ROOT / "fuentes_originales/mds_pobreza_comunal_2024/sae_ingresos_2024.xlsx"
CENSUS = ROOT / "fuentes_originales/demografia_presion_2026_11/personas_censo2024.zip"
HOUSING = ROOT / "fuentes_originales/demografia_presion_2026_11/viviendas_censo2024.zip"
PERMITS = ROOT / "fuentes_originales/ine_permisos_2020_2024"
VITALS = ROOT / "fuentes_originales/demografia_presion_2026_11"

SOURCES = {
    "hogares": "MINVU: 2024 2002 Completa, columna G",
    "requerimientos": "MINVU: 2024 2002 Completa, columna U",
    "tasa_deficit": "MINVU: U/G x 100",
    "pobreza_ingresos": "SAE ingresos: Sheet1, columna F x 100",
    "permisos_por100": "INE permisos 2022-2024: Cod_comuna, cod_permiso, cod_destino, cantidad_unidad",
    "crecimiento_hogares": "MINVU: 2024 2017 2002 Abreviada, columnas H-I",
    "jefaturas_esperadas_por100": "Censo personas 2024: comuna, edad_quinquenal, tipo_operativo, parentesco",
    "cobertura_edad_pct": "Censo personas 2024: comuna, edad_quinquenal",
    "separadas_pct": "Censo personas 2024: p23_est_civil = 5 / códigos 1-8",
    "divorciadas_pct": "Censo personas 2024: p23_est_civil = 6 / códigos 1-8",
    "cobertura_estado_pct": "Censo personas 2024: códigos p23 1-8 / edad_quinquenal >= 15",
    "segmento_30_44_pct": "Censo personas 2024: tramos 30, 35 y 40 / población total",
    "nacidos_por1000_ref2024": "INE vitales 2021-2023: 122-04, nacidos vivos; promedio / población censal 2024 x 1000",
    "contrayentes_por1000_15mas_ref2024": "INE vitales 2021-2023: 122-04, personas contrayentes; promedio / población 15+ x 1000",
    "sin_llave_interior": "Censo viviendas 2024: p7 códigos 2-3 / códigos 1-3 x 100",
    "declaradas_sin_llave_interior": "Censo viviendas 2024: p7 códigos 1-3",
    "sin_servicio_higienico": "Censo viviendas 2024: p8 código 9 / códigos 1-9 x 100",
    "declaradas_sin_servicio_higienico": "Censo viviendas 2024: p8 códigos 1-9",
}


def read_csv(path: Path, delimiter: str) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as source:
        return list(csv.DictReader(source, delimiter=delimiter))


def verify_files() -> None:
    rows = read_csv(REGISTER, ",")
    for row in rows:
        path = target_for(row["archivo"])
        if not path.exists():
            raise FileNotFoundError(path)
        size, sha = digest(path)
        if size != int(row["bytes"]) or sha != row["sha256"].lower():
            raise ValueError(f"Fuente con tamaño o SHA-256 distinto: {row['archivo']}")
    print(f"{len(rows)} fuentes: tamaño y SHA-256 verificados", flush=True)


def housing_values(cuts: set[int]) -> dict[int, dict[str, float]]:
    totals: dict[int, list[int]] = defaultdict(lambda: [0, 0, 0, 0])
    with zipfile.ZipFile(HOUSING) as archive, archive.open("viviendas_censo2024.csv") as source:
        header = source.readline().strip().split(b";")
        required = (b"comuna", b"p7_distrib_agua", b"p8_serv_hig")
        ix = {key: header.index(key) for key in required}
        for line in source:
            fields = line.strip().split(b";")
            cut = int(fields[ix[b"comuna"]])
            if cut not in cuts:
                continue
            p7, p8 = fields[ix[b"p7_distrib_agua"]], fields[ix[b"p8_serv_hig"]]
            cell = totals[cut]
            if p7 in (b"1", b"2", b"3"):
                cell[0] += 1
                cell[1] += p7 in (b"2", b"3")
            if p8 in (b"1", b"2", b"3", b"4", b"5", b"6", b"7", b"8", b"9"):
                cell[2] += 1
                cell[3] += p8 == b"9"
    if set(totals) != cuts:
        raise ValueError("Viviendas no cubre las 30 comunas")
    print(f"Censo viviendas: {sum(v[0] for v in totals.values())} respuestas de agua", flush=True)
    return {
        cut: {
            "sin_llave_interior": 100 * cell[1] / cell[0],
            "declaradas_sin_llave_interior": cell[0],
            "sin_servicio_higienico": 100 * cell[3] / cell[2],
            "declaradas_sin_servicio_higienico": cell[2],
        }
        for cut, cell in totals.items()
    }


def minvu_values(cuts: set[int]) -> dict[int, dict[str, float]]:
    book = openpyxl.load_workbook(MINVU, read_only=True, data_only=True)
    full = {int(r[2]): r for r in book.worksheets[1].values if isinstance(r[2], int) and r[2] in cuts}
    abr = {int(r[2]): r for r in book.worksheets[2].values if isinstance(r[2], int) and r[2] in cuts}
    if set(full) != cuts or set(abr) != cuts:
        raise ValueError("MINVU no cubre exactamente los 30 CUT")
    values = {}
    for cut in cuts:
        hogares, requerimientos = full[cut][6], full[cut][20]
        hogares_2017, hogares_2024 = abr[cut][7], abr[cut][8]
        if hogares != hogares_2024:
            raise ValueError(f"Hogares 2024 inconsistentes en MINVU: {cut}")
        values[cut] = {
            "hogares": hogares,
            "requerimientos": requerimientos,
            "tasa_deficit": 100 * requerimientos / hogares,
            "crecimiento_hogares": 100 * ((hogares_2024 / hogares_2017) ** (1 / 7) - 1),
        }
    book.close()
    return values


def sae_values(cuts: set[int]) -> dict[int, float]:
    book = openpyxl.load_workbook(SAE, read_only=True, data_only=True)
    rows = {int(r[0]): r for r in book.active.values if isinstance(r[0], int) and r[0] in cuts}
    if set(rows) != cuts:
        raise ValueError("SAE ingresos no cubre exactamente los 30 CUT")
    values = {cut: 100 * rows[cut][5] for cut in cuts}
    book.close()
    return values


def permit_values(cuts: set[int], households: dict[int, float]) -> tuple[dict[int, float], dict[int, dict[int, int]]]:
    by_year: dict[int, dict[int, int]] = {}
    for year in (2022, 2023, 2024):
        path = PERMITS / f"permisos_{year}.zip"
        totals: dict[int, int] = defaultdict(int)
        with zipfile.ZipFile(path) as archive:
            book = openpyxl.load_workbook(archive.open(archive.namelist()[0]), read_only=True, data_only=True)
            sheet = book.worksheets[1]
            rows = iter(sheet.values)
            header = next(rows)
            if (header[4], header[18], header[29], header[34]) != (
                "Cod_comuna", "cod_permiso", "cantidad_unidad", "cod_destino"
            ):
                raise ValueError(f"Cambió el esquema de permisos {year}")
            for r in rows:
                if r[4] in cuts and r[18] == 1 and isinstance(r[34], int) and 100 <= r[34] < 200:
                    totals[r[4]] += int(r[29] or 0)
            book.close()
        if set(totals) != cuts:
            raise ValueError(f"No hay permisos seleccionados en todas las comunas en {year}")
        by_year[year] = dict(totals)
        print(f"Permisos {year}: {sum(totals.values())} viviendas seleccionadas", flush=True)
    rates = {
        cut: 100 * sum(by_year[year][cut] for year in by_year) / 3 / households[cut]
        for cut in cuts
    }
    return rates, by_year


def census_counts(cuts: set[int]) -> tuple[dict[tuple[int, int], list[int]], dict[int, int]]:
    counts: dict[tuple[int, int], list[int]] = defaultdict(lambda: [0] * 7)
    totals: dict[int, int] = defaultdict(int)
    with zipfile.ZipFile(CENSUS) as archive, archive.open(archive.namelist()[0]) as source:
        header = source.readline().strip().split(b";")
        ix = {name: header.index(name) for name in (
            b"comuna", b"edad_quinquenal", b"tipo_operativo", b"parentesco", b"p23_est_civil"
        )}
        valid_states = {str(n).encode() for n in range(1, 9)}
        valid_ages = {str(n).encode() for n in range(0, 86, 5)}
        for line in source:
            prefix = line.split(b";", 6)
            if prefix[3] != b"7":
                continue
            cut = int(prefix[5])
            if cut not in cuts:
                continue
            totals[cut] += 1
            fields = line.strip().split(b";")
            age = fields[ix[b"edad_quinquenal"]]
            if age not in valid_ages:
                continue
            age_group = int(age)
            cell = counts[(cut, age_group)]
            cell[0] += 1
            cell[1] += fields[ix[b"tipo_operativo"]] == b"2"
            cell[2] += fields[ix[b"parentesco"]] == b"1"
            state = fields[ix[b"p23_est_civil"]]
            cell[3] += state in valid_states
            cell[4] += state == b"5"
            cell[5] += state == b"6"
            cell[6] += age_group >= 15
    if len(counts) != 30 * 18 or set(totals) != cuts:
        raise ValueError("Cobertura censal inesperada")
    print(f"Censo: {sum(totals.values())} personas del Maule, 540 grupos de edad", flush=True)
    return dict(counts), dict(totals)


def write_age_check(counts: dict[tuple[int, int], list[int]]) -> int:
    columns = ["personas", "particulares", "jefaturas", "estado_valido", "separadas", "divorciadas", "adultas15"]
    expected = {(int(r["CUT"]), int(r["edad_quinquenal"])): r for r in read_csv(AGE, ";")}
    differences = 0
    with AGE_DETAIL.open("w", encoding="utf-8-sig", newline="") as out:
        writer = csv.writer(out, delimiter=";")
        writer.writerow(["CUT", "edad_quinquenal", "diferencias"] +
                        [f"fuente_{c}" for c in columns] + [f"base_{c}" for c in columns])
        for key in sorted(counts):
            current = counts[key]
            prior = [int(expected[key][col]) for col in columns]
            n = sum(a != b for a, b in zip(current, prior))
            differences += n
            writer.writerow([*key, n, *current, *prior])
    return differences


def census_values(cuts: set[int], counts: dict[tuple[int, int], list[int]], totals: dict[int, int]) -> dict[int, dict[str, float]]:
    regional_private = {age: sum(counts[(cut, age)][1] for cut in cuts) for age in range(0, 86, 5)}
    regional_heads = {age: sum(counts[(cut, age)][2] for cut in cuts) for age in range(0, 86, 5)}
    values = {}
    for cut in cuts:
        rows = [counts[(cut, age)] for age in range(0, 86, 5)]
        people = sum(r[0] for r in rows)
        private = sum(r[1] for r in rows)
        valid = sum(r[3] for r in rows)
        adults = sum(r[6] for r in rows)
        expected = sum(
            counts[(cut, age)][1] *
            (regional_heads[age] - counts[(cut, age)][2]) /
            (regional_private[age] - counts[(cut, age)][1])
            for age in range(0, 86, 5)
        )
        values[cut] = {
            "jefaturas_esperadas_por100": 100 * expected / private,
            "cobertura_edad_pct": 100 * people / totals[cut],
            "separadas_pct": 100 * sum(r[4] for r in rows) / valid,
            "divorciadas_pct": 100 * sum(r[5] for r in rows) / valid,
            "cobertura_estado_pct": 100 * valid / adults,
            "segmento_30_44_pct": 100 * sum(counts[(cut, age)][0] for age in (30, 35, 40)) / people,
        }
    return values


def normalize_name(value: str) -> str:
    return "".join(
        c for c in unicodedata.normalize("NFKD", value.strip()).casefold()
        if not unicodedata.combining(c)
    )


def vital_values(base: dict[int, dict[str, str]], counts: dict[tuple[int, int], list[int]]) -> dict[int, dict[str, float]]:
    names = {normalize_name(row["COMUNA"]): cut for cut, row in base.items()}
    births: dict[int, int] = defaultdict(int)
    marrying: dict[int, int] = defaultdict(int)
    for year in (2021, 2022, 2023):
        birth_book = openpyxl.load_workbook(
            VITALS / f"vitales_{year}_{1 if year == 2021 else 2}.xlsx",
            read_only=True, data_only=True,
        )
        marriage_book = birth_book if year == 2021 else openpyxl.load_workbook(
            VITALS / f"vitales_{year}_1.xlsx", read_only=True, data_only=True,
        )
        annual_births: dict[int, int] = {}
        annual_marrying: dict[int, int] = {}
        for kind, book in (("births", birth_book), ("marrying", marriage_book)):
            in_maule = False
            for row in book["122-04"].values:
                label = row[0]
                if not isinstance(label, str):
                    continue
                if label == "MAULE":
                    in_maule = True
                    continue
                if not in_maule:
                    continue
                if label.isupper() and label == label.strip():
                    break
                if label != label.strip():
                    continue  # subtotal provincial
                cut = names.get(normalize_name(label))
                if cut is None:
                    continue
                if kind == "births":
                    annual_births[cut] = sum(int(v or 0) for v in row[1:4])
                else:
                    annual_marrying[cut] = sum(int(v or 0) for v in (row[4:6] if year == 2021 else row[1:3]))
        birth_book.close()
        if marriage_book is not birth_book:
            marriage_book.close()
        if set(annual_births) != set(base) or set(annual_marrying) != set(base):
            raise ValueError(f"Vitales {year} no cubre las 30 comunas")
        for cut in base:
            births[cut] += annual_births[cut]
            marrying[cut] += annual_marrying[cut]
        print(f"Vitales {year}: {sum(annual_births.values())} nacidos, "
              f"{sum(annual_marrying.values())} contrayentes", flush=True)
    values = {}
    for cut in base:
        population = sum(counts[(cut, age)][0] for age in range(0, 86, 5))
        adults = sum(counts[(cut, age)][6] for age in range(0, 86, 5))
        values[cut] = {
            "nacidos_por1000_ref2024": 1000 * births[cut] / 3 / population,
            "contrayentes_por1000_15mas_ref2024": 1000 * marrying[cut] / 3 / adults,
        }
    return values


def main() -> int:
    verify_files()
    base_rows = read_csv(BASE, ";")
    base = {int(r["CUT"]): r for r in base_rows}
    cuts = set(base)
    if len(base_rows) != 30 or len(cuts) != 30:
        raise ValueError("La base no contiene 30 CUT únicos")
    minvu = minvu_values(cuts)
    poverty = sae_values(cuts)
    permits, annual = permit_values(cuts, {cut: minvu[cut]["hogares"] for cut in cuts})
    counts, totals = census_counts(cuts)
    age_differences = write_age_check(counts)
    census = census_values(cuts, counts, totals)
    vitals = vital_values(base, counts)
    housing = housing_values(cuts)
    rows = []
    for cut in sorted(cuts):
        reconstructed = {**minvu[cut], **census[cut], **vitals[cut], **housing[cut], "pobreza_ingresos": poverty[cut],
                         "permisos_por100": permits[cut]}
        for variable, source in SOURCES.items():
            actual = float(base[cut][variable])
            derived = float(reconstructed[variable])
            tolerance = 0.0001 if variable == "pobreza_ingresos" else 0.000001
            rows.append({
                "CUT": cut, "COMUNA": base[cut]["COMUNA"], "variable": variable,
                "valor_base": format(actual, ".12g"),
                "valor_fuente": format(derived, ".12g"),
                "diferencia_absoluta": format(abs(actual - derived), ".12g"),
                "coincide": "si" if abs(actual - derived) <= tolerance else "no",
                "origen_y_regla": source,
            })
    with DETAIL.open("w", encoding="utf-8-sig", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=list(rows[0]), delimiter=";")
        writer.writeheader()
        writer.writerows(rows)
    failures = sum(r["coincide"] != "si" for r in rows)
    print(f"Indicadores y contexto: {len(rows) - failures}/{len(rows)} valores conciliados", flush=True)
    print(f"Censo por edad: {30 * 18 * 7 - age_differences}/{30 * 18 * 7} conteos conciliados", flush=True)
    print(f"Tablas: {DETAIL} | {AGE_DETAIL}", flush=True)
    return 0 if failures == 0 and age_differences == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
