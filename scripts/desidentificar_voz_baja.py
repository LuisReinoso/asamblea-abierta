#!/usr/bin/env python3
"""Pasa a "No identificado" los segmentos identificados por voz con similitud < 0,75.

Hasta el 19-dic-2026 los clips usaban un umbral de 0,50. En la comprobación del
28-oct-2026 (ver 04b_voiceprint_match.py) todas las coincidencias entre 0,52 y
0,68 eran de otra persona. Publicar ese nombre atribuye palabras a quien no las
dijo. Este script corrige data/sessions/*.json y recalcula speaker_stats con la
misma lógica que run_batch.py. Después hay que reconstruir el sitio:

    python scripts/desidentificar_voz_baja.py
    python scripts/pipeline/06_generate_stats.py
    python scripts/pipeline/07_build_search_index.py
    python scripts/pipeline/08_update_catalog.py
    python scripts/generate_static_sessions.py
"""

import json
import sys
from collections import defaultdict
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
UMBRAL = 0.75


def stats(segmentos: list[dict]) -> list[dict]:
    agg = defaultdict(lambda: {"duration": 0.0, "segments": 0, "word_count": 0})
    for seg in segmentos:
        spk = seg.get("speaker") or {}
        name = spk.get("name") or "No identificado"
        sid = "UNIDENTIFIED" if name == "No identificado" else (spk.get("id") or "UNIDENTIFIED")
        agg[(sid, name)]["duration"] += seg.get("end", 0) - seg.get("start", 0)
        agg[(sid, name)]["segments"] += 1
        agg[(sid, name)]["word_count"] += len(seg.get("text", "").split())
    salida = [
        {"id": sid, "name": name, "party": None, "province": None,
         "total_time": round(v["duration"], 2), "interventions": v["segments"], "word_count": v["word_count"]}
        for (sid, name), v in agg.items()
    ]
    salida.sort(key=lambda s: -s["total_time"])
    return salida


def corregir(sesion: dict) -> int:
    cambiados = 0
    for seg in sesion.get("segments", []):
        spk = seg.get("speaker") or {}
        if spk.get("source") == "voiceprint" and (spk.get("confidence") or 0) < UMBRAL:
            seg["speaker"] = {"id": spk.get("id"), "name": "No identificado", "confidence": 0.0, "source": None}
            cambiados += 1
    if cambiados:
        sesion["speaker_stats"] = stats(sesion["segments"])
    return cambiados


def main() -> int:
    total, archivos = 0, 0
    for f in sorted((RAIZ / "data" / "sessions").glob("*.json")):
        if f.name == "index.json":
            continue
        sesion = json.loads(f.read_text(encoding="utf-8"))
        n = corregir(sesion)
        if n:
            f.write_text(json.dumps(sesion, ensure_ascii=False, indent=2), encoding="utf-8")
            total += n
            archivos += 1
    print(f"{total} segmentos pasados a 'No identificado' en {archivos} sesiones")
    return 0


if __name__ == "__main__":
    sys.exit(main())
