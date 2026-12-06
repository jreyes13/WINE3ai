#!/usr/bin/env python3
"""
WINE³ai — Verificador cruzado con Gemini + Google Search
========================================================

Flujo:  LM Studio genera (borrador)  →  Gemini verifica con búsqueda  →  procedencia
        → si hay discrepancias, el registro va a la cola de revisión humana.

Lee los checkpoints de `data/generated/*.json`, verifica cada registro que aún no
tenga `provenance.verified_at` y escribe en él:

    "provenance": {
        "generated_by": "lmstudio:qwen/qwen3.5-9b",
        "verified_by":  "gemini:gemini-…",
        "verified_at":  "2026-12-06T10:00:00",
        "verdict":      "ok" | "minor_issues" | "major_issues",
        "confidence":   0.0-1.0,
        "status":       "verified" | "needs_review",
        "sources":      [{"title": …, "uri": …}]
    }

En las fichas de estudio, el campo `citation` pasa a listar las fuentes REALES
devueltas por Google Search en lugar de una cita genérica.

Las discrepancias se acumulan en `reports/verification_queue.json` para revisión.
Después, `scripts/compile_generated_data.py` propaga la procedencia a producción.

Uso:
    export GEMINI_API_KEY=...
    python3 scripts/verify_with_gemini.py --collection study_cards --limit 50
    python3 scripts/verify_with_gemini.py --stats
    python3 scripts/verify_with_gemini.py --collection all --hours 2
"""

import argparse
import json
import os
import sys
import time
from datetime import datetime, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from scripts.llm import complete, extract_json, gemini_available  # noqa: E402
from scripts.schemas import VERIFICATION, validate  # noqa: E402

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        try:
            _stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

GEN_DIR = os.path.join(ROOT, "data", "generated")
QUEUE_FILE = os.path.join(ROOT, "reports", "verification_queue.json")
LOG_FILE = os.path.join(ROOT, "logs", "verification.log")
COLLECTIONS = ["study_cards", "winepedia_articles", "grape_profiles"]

SYSTEM = (
    "Eres un verificador de datos (fact-checker) especializado en viticultura, enología y "
    "sumillería (WSET, CMS, ASI, MW). Usa la búsqueda de Google para contrastar CADA afirmación "
    "factual: cifras, fechas, normativa de denominaciones, variedades autorizadas, cruces "
    "genéticos, procesos químicos. No penalices el estilo ni opiniones de cata razonables; sólo "
    "errores factuales verificables. Responde EXCLUSIVAMENTE con un objeto JSON."
)

PROMPT = """Verifica el siguiente registro de la base de conocimiento WINE³ai ({collection}).

REGISTRO:
{record}

Devuelve SOLO un JSON con esta forma exacta:
{{
  "verdict": "ok" | "minor_issues" | "major_issues",
  "confidence": número entre 0 y 1 (tu seguridad en el veredicto),
  "issues": [
    {{"field": "campo afectado", "claim": "afirmación dudosa", "problem": "qué está mal según las fuentes", "suggested_fix": "texto corregido"}}
  ],
  "summary": "una frase en español"
}}
Criterio: "major_issues" = algún dato factual falso que un examinador marcaría como error;
"minor_issues" = imprecisiones o matices; "ok" = sin errores factuales."""


def log(msg):
    line = f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {msg}"
    print(line, flush=True)
    os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def load(path, default):
    if not os.path.exists(path):
        return default
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_atomic(path, data):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


def record_key(collection, item):
    return item.get("grape") if collection == "grape_profiles" else item.get("id")


def compact_record(collection, item):
    """Sólo los campos factuales en español (+ EN si no hay ES) para ahorrar tokens."""
    skip = {"provenance", "badge_color", "tags", "citation"}
    out = {}
    for k, v in item.items():
        if k in skip:
            continue
        if k.endswith("_en") and k[:-3] + "_es" in item:
            continue
        out[k] = v
    return json.dumps(out, ensure_ascii=False, indent=1)


def verify_item(collection, item):
    prompt = PROMPT.format(collection=collection, record=compact_record(collection, item))
    last_err = None
    for _ in range(2):
        res = complete(prompt, system=SYSTEM, task="verify", grounding=True,
                       max_tokens=2500, temperature=0.0)
        if not res.ok:
            last_err = res.error
            continue
        data = extract_json(res.text)
        errors = validate(data, VERIFICATION) if data is not None else ["sin JSON"]
        if not errors:
            return data, res
        last_err = "; ".join(errors[:3])
        prompt += "\n\nTu respuesta no era JSON válido (" + last_err + "). Devuelve SOLO el JSON."
    raise RuntimeError(last_err or "verificación fallida")


def apply_verification(collection, item, verdict, res, min_conf):
    status = "verified"
    if verdict["verdict"] == "major_issues" or verdict["confidence"] < min_conf:
        status = "needs_review"
    elif verdict["verdict"] == "minor_issues":
        status = "verified_with_notes"
    prov = item.get("provenance") or {"generated_by": "legacy:unknown"}
    prov.update({
        "verified_by": res.model_id,
        "verified_at": datetime.now().strftime("%Y-%m-%dT%H:%M:%S"),
        "verdict": verdict["verdict"],
        "confidence": round(float(verdict["confidence"]), 2),
        "status": status,
        "issues": len(verdict["issues"]),
        "sources": res.sources[:6],
    })
    item["provenance"] = prov
    if collection == "study_cards":
        if res.sources:
            titles = [s["title"] or s["uri"] for s in res.sources[:3]]
            item["citation"] = "Verificado con Google Search: " + " · ".join(titles)
        else:
            item["citation"] = "Generado por IA local; verificación sin fuentes enlazadas"
    return status


def stats():
    print("Cobertura de verificación:")
    for c in COLLECTIONS:
        items = load(os.path.join(GEN_DIR, f"{c}.json"), [])
        counts = {}
        for it in items:
            st = (it.get("provenance") or {}).get("status", "sin verificar")
            counts[st] = counts.get(st, 0) + 1
        pct = 100.0 * (len(items) - counts.get("sin verificar", 0)) / max(1, len(items))
        print(f"  {c:20s} {len(items):5d} registros · {pct:5.1f}% verificados · {counts}")
    q = load(QUEUE_FILE, [])
    print(f"  Cola de revisión humana: {len(q)} registros ({QUEUE_FILE})")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--collection", default="all", choices=COLLECTIONS + ["all"])
    ap.add_argument("--limit", type=int, default=0, help="Máximo de registros a verificar (0 = sin límite)")
    ap.add_argument("--hours", type=float, default=0, help="Tiempo máximo de ejecución")
    ap.add_argument("--sleep", type=float, default=1.0, help="Pausa entre llamadas (segundos)")
    ap.add_argument("--min-confidence", type=float, default=0.6)
    ap.add_argument("--reverify", action="store_true", help="Vuelve a verificar registros ya verificados")
    ap.add_argument("--dry-run", action="store_true", help="Muestra qué se verificaría sin llamar a la API")
    ap.add_argument("--stats", action="store_true")
    a = ap.parse_args()

    if a.stats:
        stats()
        return 0
    if not a.dry_run and not gemini_available():
        log("✗ Falta GEMINI_API_KEY. Exporta la variable o usa --dry-run.")
        return 2

    deadline = datetime.now() + timedelta(hours=a.hours) if a.hours else None
    queue = load(QUEUE_FILE, [])
    queue_keys = {(q["collection"], q["key"]) for q in queue}
    done = 0
    totals = {"verified": 0, "verified_with_notes": 0, "needs_review": 0, "errors": 0}

    for collection in (COLLECTIONS if a.collection == "all" else [a.collection]):
        path = os.path.join(GEN_DIR, f"{collection}.json")
        items = load(path, [])
        pending = [it for it in items if a.reverify or not (it.get("provenance") or {}).get("verified_at")]
        log(f"▶ {collection}: {len(pending)} pendientes de {len(items)}")
        for item in pending:
            if (a.limit and done >= a.limit) or (deadline and datetime.now() >= deadline):
                break
            key = record_key(collection, item)
            if a.dry_run:
                log(f"  · [dry-run] {collection}/{key}")
                done += 1
                continue
            try:
                verdict, res = verify_item(collection, item)
            except Exception as e:
                totals["errors"] += 1
                log(f"  ✗ {collection}/{key}: {e}")
                time.sleep(a.sleep)
                continue
            status = apply_verification(collection, item, verdict, res, a.min_confidence)
            totals[status] += 1
            done += 1
            if status != "verified" and (collection, key) not in queue_keys:
                queue.append({
                    "collection": collection, "key": key, "status": status,
                    "verdict": verdict["verdict"], "confidence": verdict["confidence"],
                    "summary": verdict["summary"], "issues": verdict["issues"],
                    "sources": res.sources[:6], "added_at": datetime.now().strftime("%Y-%m-%dT%H:%M:%S"),
                })
                queue_keys.add((collection, key))
                save_atomic(QUEUE_FILE, queue)
            save_atomic(path, items)  # checkpoint tras cada registro
            log(f"  {'✓' if status == 'verified' else '⚠'} {collection}/{key}: {verdict['verdict']} "
                f"({verdict['confidence']:.2f}) · {len(res.sources)} fuentes · {res.usage.get('total_tokens', 0)} tok")
            time.sleep(a.sleep)

    log(f"■ Fin: {done} procesados · {totals}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
