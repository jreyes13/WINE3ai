#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
WINE³ai — Generador de Preguntas de Examen Tipo Test (WSET 3 / CMS / ASI)
==========================================================================
Genera preguntas de opción múltiple (4 opciones A/B/C/D + explicación razonada)
a partir de los artículos enciclopédicos de WINEp3dIA usando exclusivamente
inferencia local en LM Studio (0 €).

Incremental y reanudable: guarda tras cada artículo en
data/generated/exam_questions.json.

Uso:
  python3 scripts/generate_exam_questions.py --indefinite
  python3 scripts/generate_exam_questions.py --end 16:15
  python3 scripts/generate_exam_questions.py --hours 2
  python3 scripts/generate_exam_questions.py --limit 10
"""

import os
import sys
import re
import json
import time
import signal
import argparse
from datetime import datetime

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        try:
            _stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
GEN_DIR = os.path.join(BASE_DIR, "data", "generated")
LOG_DIR = os.path.join(BASE_DIR, "logs")
OUT_FILE = os.path.join(GEN_DIR, "exam_questions.json")
PID_FILE = os.path.join(LOG_DIR, "exam.pid")

os.makedirs(GEN_DIR, exist_ok=True)
os.makedirs(LOG_DIR, exist_ok=True)

sys.path.insert(0, os.path.join(BASE_DIR, "scripts"))
from lm_studio import query_lm
from compile_generated_data import load_js_array

STOP_REQUESTED = False

def handle_sigint(signum, frame):
    global STOP_REQUESTED
    print("\n[!] Solicitud de interrupción detectada. Guardando estado y saliendo...")
    STOP_REQUESTED = True

signal.signal(signal.SIGINT, handle_sigint)
signal.signal(signal.SIGTERM, handle_sigint)


def clean_json_response(raw_text):
    if not raw_text:
        return None
    text = raw_text.strip()
    m = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
    if m:
        text = m.group(1)
    else:
        start = text.find("{")
        end = text.rfind("}")
        if start != -1 and end != -1 and end > start:
            text = text[start:end + 1]
    try:
        return json.loads(text)
    except Exception:
        return None


def parse_end_time(end_str):
    if not end_str:
        return None
    now = datetime.now()
    try:
        hh, mm = map(int, end_str.split(":"))
        target = now.replace(hour=hh, minute=mm, second=0, microsecond=0)
        if target <= now:
            target = target.replace(day=now.day + 1)
        return target.timestamp()
    except Exception:
        return None


def generate_question_for_article(art):
    title_es = art.get("title_es") or art.get("title_en") or ""
    summary_es = art.get("summary_es") or art.get("summary_en") or ""
    content_es = (art.get("content_es") or art.get("content_en") or "")[:3000]
    std = art.get("standard") or "WSET3"
    theme = art.get("category") or art.get("theme") or "Enología"

    system_prompt = (
        "Eres examinador oficial de sumillería (WSET Nivel 3, Court of Master Sommeliers y ASI). "
        "Redacta una pregunta tipo test de examen rigurosa, sin ambigüedades, con 4 opciones plausibles "
        "y una sola respuesta correcta indiscutible. Responde EXCLUSIVAMENTE con un objeto JSON válido."
    )

    prompt = f"""Basándote en este artículo técnico de WINEp3dIA ({std} · {theme}), crea 1 pregunta de examen bilingüe (ES y EN):

TÍTULO: {title_es}
RESUMEN: {summary_es}
CONTENIDO: {content_es}

Devuelve exactamente este JSON:
{{
  "question_es": "Enunciado preciso de la pregunta en español",
  "options_es": ["Opción A", "Opción B", "Opción C", "Opción D"],
  "correct_index": 0,
  "explanation_es": "Explicación técnica breve de por qué esa opción es la correcta",
  "question_en": "Precise exam question in English",
  "options_en": ["Option A", "Option B", "Option C", "Option D"],
  "explanation_en": "Concise technical explanation in English"
}}
"""
    raw = query_lm(prompt, system_prompt=system_prompt, max_tokens=2000, temperature=0.25)
    parsed = clean_json_response(raw)
    if not parsed:
        return None
    opts_es = parsed.get("options_es")
    idx = parsed.get("correct_index")
    if not isinstance(opts_es, list) or len(opts_es) != 4 or not isinstance(idx, int) or not (0 <= idx <= 3):
        return None

    return {
        "id": f"exam_{art.get('id')}",
        "article_id": art.get("id"),
        "standard": std,
        "topic": title_es,
        "difficulty": "advanced" if std in ("CMS", "ASI") else "intermediate",
        "question_es": parsed.get("question_es", ""),
        "options_es": opts_es,
        "correct_index": idx,
        "explanation_es": parsed.get("explanation_es", ""),
        "question_en": parsed.get("question_en") or parsed.get("question_es", ""),
        "options_en": parsed.get("options_en") if isinstance(parsed.get("options_en"), list) and len(parsed.get("options_en")) == 4 else opts_es,
        "explanation_en": parsed.get("explanation_en") or parsed.get("explanation_es", "")
    }


def main():
    parser = argparse.ArgumentParser(description="Generador de Preguntas de Examen Tipo Test (LM Studio)")
    parser.add_argument("--end", type=str, help="Hora límite HH:MM")
    parser.add_argument("--hours", type=float, help="Duración máxima en horas")
    parser.add_argument("--limit", type=int, default=0, help="Máximo de preguntas a intentar")
    parser.add_argument("--indefinite", action="store_true", help="Ejecutar hasta completar todos los artículos")
    args = parser.parse_args()

    with open(PID_FILE, "w") as f:
        f.write(str(os.getpid()))

    try:
        articles = load_js_array("data/winepedia_articles.js", "WINEPEDIA_ARTICLES")
        questions = []
        if os.path.exists(OUT_FILE):
            try:
                with open(OUT_FILE, "r", encoding="utf-8") as f:
                    questions = json.load(f)
            except Exception:
                questions = []

        done_ids = set(q.get("article_id") for q in questions)
        pending = [a for a in articles if a.get("id") not in done_ids]

        print("=================================================================")
        print("📝 WINE³ai — Generador de Preguntas de Examen (WSET 3 / CMS / ASI)")
        print(f"   Artículos base: {len(articles)} | Generadas: {len(questions)} | Pendientes: {len(pending)}")
        print("=================================================================")

        if not pending:
            print("✓ Banco completo de preguntas de examen generado.")
            return

        end_ts = parse_end_time(args.end) if args.end else (time.time() + args.hours * 3600 if args.hours else None)

        attempts = 0
        generated_now = 0
        for idx, art in enumerate(pending, 1):
            if STOP_REQUESTED:
                break
            if end_ts and time.time() >= end_ts:
                print("\n[!] Tiempo límite alcanzado. Deteniendo limpiamente.")
                break
            if args.limit and attempts >= args.limit:
                print(f"\n[!] Límite de {args.limit} intentos alcanzado.")
                break

            attempts += 1
            title = art.get("title_es") or art.get("id")
            print(f"[{idx}/{len(pending)}] Generando test para: {title}...", end=" ", flush=True)
            t0 = time.time()
            q_obj = generate_question_for_article(art)
            dt = time.time() - t0
            if not q_obj:
                print(f"⚠️ Error JSON ({dt:.1f}s)")
                continue

            questions.append(q_obj)
            done_ids.add(art.get("id"))
            generated_now += 1
            with open(OUT_FILE, "w", encoding="utf-8") as f:
                json.dump(questions, f, ensure_ascii=False, indent=2)
            print(f"✓ OK ({dt:.1f}s | Total: {len(questions)})")

        print(f"\n🏁 Sesión finalizada. Generadas hoy: {generated_now} | Total banco: {len(questions)}")

    finally:
        if os.path.exists(PID_FILE):
            try:
                os.remove(PID_FILE)
            except Exception:
                pass


if __name__ == "__main__":
    main()
