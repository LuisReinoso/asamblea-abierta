#!/usr/bin/env python3
"""
enmascarar_cedulas.py

En el pleno se leen cédulas en voz alta y whisper las transcribe junto al
nombre. Este módulo tapa esos dígitos (0912345678 -> 09******78) en el JSON de
la sesión. Las etapas 04 y 04b lo llaman antes de hacer nada más, así que
ninguna transcripción llega a data/ publicada con la cédula completa.

Tapa dos cosas:
  - cualquier número de 10 dígitos seguidos que sea una cédula válida;
  - el número de 8 a 10 dígitos que sigue a la palabra "cédula", aunque
    whisper lo haya partido ("20.123456", "09123-45678", "09-12-34 y 5-6-78") o le falten dígitos.

Uso:
    python scripts/utils/enmascarar_cedulas.py data/sessions/<id>.json [...]
"""

import json
import re
import sys
from pathlib import Path

DIEZ_DIGITOS = re.compile(r"(?<!\d)\d{10}(?!\d)")
TRAS_CEDULA = re.compile(
    r"c[ée]dulas?\b(?!\s+catastral)[^\d*]{0,60}(\d(?:(?:[\s.,-]{0,3}|\s+y\s+)\d){7,9})", re.IGNORECASE)


def cedula_valida(numero: str) -> bool:
    """Provincia, tercer dígito y dígito verificador (módulo 10)."""
    if not (1 <= int(numero[:2]) <= 24 or numero[:2] == "30") or int(numero[2]) > 5:
        return False
    total = 0
    for i, c in enumerate(numero[:9]):
        v = int(c) * (2 if i % 2 == 0 else 1)
        total += v - 9 if v > 9 else v
    return (10 - total % 10) % 10 == int(numero[9])


def enmascarar(texto: str) -> str:
    """Cambia cada dígito tapado por '*'. El texto conserva su longitud."""
    tramos = [m.span() for m in DIEZ_DIGITOS.finditer(texto) if cedula_valida(m[0])]
    tramos += [m.span(1) for m in TRAS_CEDULA.finditer(texto)]
    letras = list(texto)
    for ini, fin in tramos:
        digitos = [i for i in range(ini, fin) if texto[i].isdigit()]
        for i in digitos[2:-2]:
            letras[i] = "*"
    return "".join(letras)


def enmascarar_sesion(session: dict) -> bool:
    """Tapa las cédulas de una sesión. Devuelve si cambió algo."""
    cambio = False
    if isinstance(session.get("text"), str):
        nuevo = enmascarar(session["text"])
        cambio = nuevo != session["text"]
        session["text"] = nuevo

    # Los segmentos se revisan unidos: "cédula número" puede cerrar uno y el
    # número abrir el siguiente. Como la longitud no cambia, se recortan igual.
    segmentos = [s for s in session.get("segments", []) if isinstance(s.get("text"), str)]
    unido = enmascarar(" ".join(s["text"] for s in segmentos))
    pos = 0
    for s in segmentos:
        nuevo = unido[pos:pos + len(s["text"])]
        pos += len(s["text"]) + 1
        if nuevo != s["text"]:
            s["text"] = nuevo
            cambio = True
    return cambio


def enmascarar_archivo(path: Path) -> bool:
    session = json.loads(path.read_text(encoding="utf-8"))
    if not enmascarar_sesion(session):
        return False
    path.write_text(json.dumps(session, ensure_ascii=False, indent=2), encoding="utf-8")
    return True


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    for arg in sys.argv[1:]:
        print(f"{arg}: {'cédulas tapadas' if enmascarar_archivo(Path(arg)) else 'sin cambios'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
