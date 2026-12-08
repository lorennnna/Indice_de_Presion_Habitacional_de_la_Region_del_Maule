"""Descarga y verifica las fuentes públicas anotadas en datos_preparados/registro_fuentes.csv.

Uso desde Entregables:
    python codigo/descargar_fuentes.py

Los archivos con SHA-256 coincidente se guardan en la ruta ``archivo`` del
registro. Si el servidor entrega otra versión, se conserva aparte y se deja
constancia de la diferencia. El estado se actualiza después de cada descarga.
"""

from __future__ import annotations

import csv
import hashlib
import os
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
if os.name == "nt" and not str(ROOT).startswith(chr(92)*2+"?"+chr(92)):
    ROOT = Path(chr(92)*2+"?"+chr(92)+str(ROOT))
REGISTER = ROOT / "datos_preparados" / "registro_fuentes.csv"
STATUS = ROOT / "datos_preparados" / "estado_descarga_fuentes.csv"
CHUNK = 1024 * 1024
FIELDS = [
    "archivo", "url", "estado", "bytes_esperados", "bytes_obtenidos",
    "sha256_esperado", "sha256_obtenido", "ruta_guardada", "url_final",
    "tipo_contenido", "tls", "fecha_utc", "detalle",
]


def digest(path: Path) -> tuple[int, str]:
    h = hashlib.sha256()
    size = 0
    with path.open("rb") as source:
        while block := source.read(CHUNK):
            size += len(block)
            h.update(block)
    return size, h.hexdigest()


def save_status(rows: list[dict[str, str]]) -> None:
    tmp = STATUS.with_suffix(".csv.tmp")
    with tmp.open("w", encoding="utf-8-sig", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    os.replace(tmp, STATUS)


def target_for(relative: str) -> Path:
    target = (ROOT / relative).resolve()
    if not target.is_relative_to(ROOT.resolve()):
        raise ValueError(f"Ruta fuera de la entrega: {relative}")
    return target


def download(row: dict[str, str]) -> dict[str, str]:
    relative = row["archivo"]
    target = target_for(relative)
    expected_size = int(row["bytes"])
    expected_hash = row["sha256"].lower()
    record = {
        "archivo": relative,
        "url": row["url"],
        "estado": "",
        "bytes_esperados": str(expected_size),
        "bytes_obtenidos": "",
        "sha256_esperado": expected_hash,
        "sha256_obtenido": "",
        "ruta_guardada": "",
        "url_final": "",
        "tipo_contenido": "",
        "tls": "",
        "fecha_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "detalle": "",
    }
    if target.exists():
        size, sha = digest(target)
        if size == expected_size and sha == expected_hash:
            record.update(estado="verificado_existente", bytes_obtenidos=str(size),
                          sha256_obtenido=sha, ruta_guardada=relative)
            return record

    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_name(target.name + ".part")
    temporary.unlink(missing_ok=True)
    request = urllib.request.Request(
        urllib.parse.quote(row["url"], safe=":/?&=%+"),
        headers={"User-Agent": "Mozilla/5.0 (compatible; trazabilidad-academica/1.0)"},
    )
    last_error: Exception | None = None
    for context, tls_label in [(ssl.create_default_context(), "validado"),
                               (ssl._create_unverified_context(), "sin_validar")]:
        try:
            with urllib.request.urlopen(request, timeout=90, context=context) as response:
                record["url_final"] = response.geturl()
                record["tipo_contenido"] = response.headers.get("Content-Type", "")
                record["tls"] = tls_label
                h = hashlib.sha256()
                size = 0
                with temporary.open("wb") as out:
                    while block := response.read(CHUNK):
                        out.write(block)
                        h.update(block)
                        size += len(block)
            record["bytes_obtenidos"] = str(size)
            record["sha256_obtenido"] = h.hexdigest()
            if size == expected_size and h.hexdigest() == expected_hash:
                os.replace(temporary, target)
                record.update(estado="verificado_descargado", ruta_guardada=relative)
            else:
                alternate = ROOT / "fuentes_no_coincidentes" / target.parent.relative_to(ROOT)
                alternate.mkdir(parents=True, exist_ok=True)
                different = alternate / f"{target.stem}.sha-{h.hexdigest()[:12]}{target.suffix}"
                os.replace(temporary, different)
                record.update(estado="sha_o_tamano_distinto",
                              ruta_guardada=str(different.relative_to(ROOT)).replace("\\", "/"),
                              detalle="El servidor entregó bytes distintos del registro histórico")
            return record
        except urllib.error.URLError as exc:
            last_error = exc
            if "CERTIFICATE_VERIFY_FAILED" not in str(exc):
                break
        except Exception as exc:
            last_error = exc
            break
    temporary.unlink(missing_ok=True)
    record.update(estado="error_descarga", detalle=str(last_error)[:500])
    return record


def main() -> int:
    with REGISTER.open(encoding="utf-8-sig", newline="") as source:
        rows = list(csv.DictReader(source))
    results: list[dict[str, str]] = []
    for index, row in enumerate(rows, 1):
        print(f"[{index}/{len(rows)}] {row['archivo']}", flush=True)
        started = time.monotonic()
        result = download(row)
        results.append(result)
        save_status(results)
        print(f"  {result['estado']} | {result['bytes_obtenidos'] or '-'} bytes | "
              f"{time.monotonic() - started:.1f} s"
              + (f" | {result['detalle']}" if result["detalle"] else ""), flush=True)
    ok = sum(r["estado"].startswith("verificado") for r in results)
    print(f"Verificados: {ok}/{len(results)}. Estado: {STATUS}", flush=True)
    return 0 if ok == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
