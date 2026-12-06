#!/usr/bin/env python3
"""
Compile generated JSON checkpoints into production JavaScript/JSON assets.
Safely merges:
  - data/generated/winepedia_articles.json -> data/winepedia_articles.js & web/data/winepedia_articles.js
  - data/generated/study_cards.json       -> data/study_cards.js & web/data/study_cards.js
  - data/generated/grape_profiles.json    -> data/grape_varieties.json & web/data/grape_varieties.json
"""

import os
import sys
import json
import subprocess
import shutil

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        try:
            _stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GEN_DIR = os.path.join(ROOT, "data", "generated")
JSC_BIN = "/System/Library/Frameworks/JavaScriptCore.framework/Versions/Current/Helpers/jsc"

def load_js_array(rel_path, var_name):
    abs_path = os.path.join(ROOT, rel_path)
    if not os.path.exists(abs_path):
        return []

    # 1. Native macOS JavaScriptCore (jsc)
    if os.path.exists(JSC_BIN):
        cmd = [JSC_BIN, "-e", f'var window={{}}; load("{rel_path}"); print(JSON.stringify(window.{var_name}));']
        res = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if res.returncode == 0 and res.stdout.strip():
            try:
                return json.loads(res.stdout)
            except Exception:
                pass

    # 2. Cross-platform Node.js (Windows / Linux / macOS)
    node_bin = shutil.which("node")
    if node_bin:
        node_script = (
            "const fs=require('fs'), vm=require('vm');"
            "const code=fs.readFileSync(process.argv[1],'utf8');"
            "const sandbox={}; sandbox.window=sandbox; sandbox.globalThis=sandbox;"
            "vm.runInNewContext(code, sandbox);"
            "const val=sandbox[process.argv[2]];"
            "if (val !== undefined) process.stdout.write(JSON.stringify(val));"
        )
        res = subprocess.run(
            [node_bin, "-e", node_script, abs_path, var_name],
            cwd=ROOT,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if res.returncode == 0 and res.stdout.strip():
            try:
                return json.loads(res.stdout)
            except Exception:
                pass

    # 3. Pure-Python JSON array fallback (zero external dependencies)
    try:
        with open(abs_path, "r", encoding="utf-8") as f:
            txt = f.read()
        start = txt.find("[")
        end = txt.rfind("]")
        if start != -1 and end != -1 and end > start:
            return json.loads(txt[start:end + 1])
    except Exception:
        pass

    return []

# Backwards-compatible alias
load_js_via_jsc = load_js_array

def upsert_by_id(existing, new_items):
    """Añade registros nuevos y sustituye los existentes cuando el nuevo trae `provenance`
    (p. ej. tras pasar por scripts/verify_with_gemini.py). Devuelve (añadidos, actualizados)."""
    index = {item.get("id"): i for i, item in enumerate(existing)}
    added = updated = 0
    for item in new_items:
        key = item.get("id")
        if key not in index:
            index[key] = len(existing)
            existing.append(item)
            added += 1
        elif item.get("provenance") and item.get("provenance") != existing[index[key]].get("provenance"):
            existing[index[key]] = item
            updated += 1
    return added, updated

def merge_winepedia():
    gen_file = os.path.join(GEN_DIR, "winepedia_articles.json")
    if not os.path.exists(gen_file):
        print("No new winepedia articles found.")
        return 0

    with open(gen_file, "r", encoding="utf-8") as f:
        new_articles = json.load(f)

    existing_articles = load_js_array("data/winepedia_articles.js", "WINEPEDIA_ARTICLES")
    if not existing_articles:
        print("Warning: could not load existing articles from data/winepedia_articles.js; aborting to prevent overwrite.")
        return 0

    added, updated = upsert_by_id(existing_articles, new_articles)

    js_code = """// WINE³ai — WINEp3dIA: Base de Datos Enciclopédica y Artículos de Referencia
// Fuentes analíticas: WSET Nivel 3, Court of Master Sommeliers (CMS), ASI
// Canon unificado con referencias canónicas (Robinson & Johnson, VIVC, Lepeltier, Goode)

(function(root) {
  'use strict';

  var WINEPEDIA_ARTICLES = """ + json.dumps(existing_articles, ensure_ascii=False, indent=2) + """;

  if (typeof module !== 'undefined' && module.exports) {
    module.exports = WINEPEDIA_ARTICLES;
  } else {
    root.WINEPEDIA_ARTICLES = WINEPEDIA_ARTICLES;
  }
})(typeof window !== 'undefined' ? window : globalThis);
"""

    dest_file = os.path.join(ROOT, "data", "winepedia_articles.js")
    with open(dest_file, "w", encoding="utf-8") as f:
        f.write(js_code)

    web_dest = os.path.join(ROOT, "web", "data", "winepedia_articles.js")
    if os.path.exists(os.path.dirname(web_dest)):
        with open(web_dest, "w", encoding="utf-8") as f:
            f.write(js_code)

    print(f"Winepedia: Merged {added} new, updated {updated} verified articles (Total: {len(existing_articles)}).")
    return added

def merge_cards():
    gen_file = os.path.join(GEN_DIR, "study_cards.json")
    if not os.path.exists(gen_file):
        print("No new study cards found.")
        return 0

    with open(gen_file, "r", encoding="utf-8") as f:
        new_cards = json.load(f)

    existing_cards = load_js_array("data/study_cards.js", "STUDY_CARDS")
    if not existing_cards:
        print("Warning: could not load existing cards from data/study_cards.js; aborting to prevent overwrite.")
        return 0

    added, updated = upsert_by_id(existing_cards, new_cards)

    js_code = """// WINE³ai — Banco Canónico de Fichas de Examen & Cata Deductiva
// Estructurado estrictamente bajo los 3 grandes cánones internacionales:
// 1. WSET 3 (Wine & Spirit Education Trust)
// 2. CMS (Court of Master Sommeliers)
// 3. ASI (Association de la Sommellerie Internationale)
// Fuentes y Bibliografía: Jamie Goode, Pascaline Lepeltier, Hugh Johnson & Jancis Robinson, VIVC

window.STUDY_CARDS = """ + json.dumps(existing_cards, ensure_ascii=False, indent=2) + """;
"""

    dest_file = os.path.join(ROOT, "data", "study_cards.js")
    with open(dest_file, "w", encoding="utf-8") as f:
        f.write(js_code)

    web_dest = os.path.join(ROOT, "web", "data", "study_cards.js")
    if os.path.exists(os.path.dirname(web_dest)):
        with open(web_dest, "w", encoding="utf-8") as f:
            f.write(js_code)

    print(f"Study Cards: Merged {added} new, updated {updated} verified cards (Total: {len(existing_cards)}).")
    return added

def merge_grapes():
    gen_file = os.path.join(GEN_DIR, "grape_profiles.json")
    if not os.path.exists(gen_file):
        return 0

    with open(gen_file, "r", encoding="utf-8") as f:
        new_profiles = json.load(f)

    dest_file = os.path.join(ROOT, "data", "grape_varieties.json")
    if not os.path.exists(dest_file):
        return 0

    with open(dest_file, "r", encoding="utf-8") as f:
        varieties = json.load(f)

    profile_map = {p["grape"].lower(): p for p in new_profiles if "grape" in p}
    updated = 0
    for v in varieties:
        name_lower = v.get("name", "").lower()
        if name_lower in profile_map:
            p = profile_map[name_lower]
            v["organoleptic_profile"] = p.get("profile")
            if "sommelier_note_es" in p:
                v["sommelier_note_es"] = p["sommelier_note_es"]
            if "sommelier_note_en" in p:
                v["sommelier_note_en"] = p["sommelier_note_en"]
            if p.get("provenance"):
                v["provenance"] = p["provenance"]
            updated += 1

    with open(dest_file, "w", encoding="utf-8") as f:
        json.dump(varieties, f, ensure_ascii=False, indent=2)

    web_dest = os.path.join(ROOT, "web", "data", "grape_varieties.json")
    if os.path.exists(os.path.dirname(web_dest)):
        with open(web_dest, "w", encoding="utf-8") as f:
            json.dump(varieties, f, ensure_ascii=False, indent=2)

    # Also synchronize production JS bundle for zero-latency offline loading
    js_content = "window.GRAPE_VARIETIES_DATA = " + json.dumps(varieties, ensure_ascii=False) + ";\n"
    js_dest = os.path.join(ROOT, "data", "grape_varieties.js")
    with open(js_dest, "w", encoding="utf-8") as f:
        f.write(js_content)

    web_js_dest = os.path.join(ROOT, "web", "data", "grape_varieties.js")
    if os.path.exists(os.path.dirname(web_js_dest)):
        with open(web_js_dest, "w", encoding="utf-8") as f:
            f.write(js_content)

    print(f"Grape Varieties: Enriched {updated} varieties.")
    return updated

def merge_iconic():
    gen_file = os.path.join(GEN_DIR, "iconic_producers.json")
    if not os.path.exists(gen_file):
        return 0

    with open(gen_file, "r", encoding="utf-8") as f:
        producers = json.load(f)

    # Save JSON assets
    dest_json = os.path.join(ROOT, "data", "iconic_producers.json")
    with open(dest_json, "w", encoding="utf-8") as f:
        json.dump(producers, f, ensure_ascii=False, indent=2)

    web_dest_json = os.path.join(ROOT, "web", "data", "iconic_producers.json")
    if os.path.exists(os.path.dirname(web_dest_json)):
        with open(web_dest_json, "w", encoding="utf-8") as f:
            json.dump(producers, f, ensure_ascii=False, indent=2)

    # Save JS assets
    js_content = "window.ICONIC_PRODUCERS = " + json.dumps(producers, ensure_ascii=False, indent=2) + ";\n"
    js_dest = os.path.join(ROOT, "data", "iconic_producers.js")
    with open(js_dest, "w", encoding="utf-8") as f:
        f.write(js_content)

    web_js_dest = os.path.join(ROOT, "web", "data", "iconic_producers.js")
    if os.path.exists(os.path.dirname(web_js_dest)):
        with open(web_js_dest, "w", encoding="utf-8") as f:
            f.write(js_content)

    # Merge flashcards
    gen_cards_file = os.path.join(GEN_DIR, "iconic_study_cards.json")
    if os.path.exists(gen_cards_file):
        with open(gen_cards_file, "r", encoding="utf-8") as f:
            iconic_cards = json.load(f)

        existing_cards = load_js_via_jsc("data/study_cards.js", "STUDY_CARDS")
        if existing_cards:
            existing_questions = set(c.get("question", "") for c in existing_cards)
            added_cards = 0
            for idx, ic in enumerate(iconic_cards, 1):
                if ic.get("question") not in existing_questions:
                    card_obj = {
                        "id": f"card_iconic_{ic.get('producer_id', 'p')}_{idx}",
                        "category": "iconic_producers",
                        "topic": ic.get("producer_name", "Bodegas de Culto"),
                        "difficulty": ic.get("difficulty", "advanced"),
                        "question": ic.get("question"),
                        "answer": ic.get("answer"),
                        "source": "WINE³ai Hall of Fame Canon"
                    }
                    existing_cards.append(card_obj)
                    existing_questions.add(ic.get("question"))
                    added_cards += 1

            if added_cards > 0:
                js_cards = "window.STUDY_CARDS = " + json.dumps(existing_cards, ensure_ascii=False, indent=2) + ";\n"
                with open(os.path.join(ROOT, "data", "study_cards.js"), "w", encoding="utf-8") as f:
                    f.write(js_cards)
                web_cards = os.path.join(ROOT, "web", "data", "study_cards.js")
                if os.path.exists(os.path.dirname(web_cards)):
                    with open(web_cards, "w", encoding="utf-8") as f:
                        f.write(js_cards)
                print(f"Iconic Flashcards: Added {added_cards} new reverse cards.")

    print(f"Iconic Producers: Compiled {len(producers)} producers.")
    return len(producers)

def merge_esquire():
    gen_file = os.path.join(GEN_DIR, "esquire_drinks_wines.json")
    if not os.path.exists(gen_file):
        return 0

    with open(gen_file, "r", encoding="utf-8") as f:
        data = json.load(f)

    wines = data.get("wines", []) if isinstance(data, dict) else []
    js_content = "window.ESQUIRE_DRINKS_WINES = " + json.dumps(wines, ensure_ascii=False, indent=2) + ";\n"

    with open(os.path.join(ROOT, "data", "esquire_drinks_wines.js"), "w", encoding="utf-8") as f:
        f.write(js_content)

    web_js_dest = os.path.join(ROOT, "web", "data", "esquire_drinks_wines.js")
    if os.path.exists(os.path.dirname(web_js_dest)):
        with open(web_js_dest, "w", encoding="utf-8") as f:
            f.write(js_content)

    print(f"Esquire Drinks (Santi Rivas): Compiled {len(wines)} curious wines.")
    return len(wines)

def merge_exam_questions():
    gen_file = os.path.join(GEN_DIR, "exam_questions.json")
    if not os.path.exists(gen_file):
        return 0

    with open(gen_file, "r", encoding="utf-8") as f:
        questions = json.load(f)

    js_content = "window.EXAM_QUESTIONS = " + json.dumps(questions, ensure_ascii=False, indent=2) + ";\n"

    with open(os.path.join(ROOT, "data", "exam_questions.js"), "w", encoding="utf-8") as f:
        f.write(js_content)

    web_js_dest = os.path.join(ROOT, "web", "data", "exam_questions.js")
    if os.path.exists(os.path.dirname(web_js_dest)):
        with open(web_js_dest, "w", encoding="utf-8") as f:
            f.write(js_content)

    print(f"Exam Questions (WSET/CMS/ASI): Compiled {len(questions)} multiple-choice questions.")
    return len(questions)

def main():
    print("Compiling overnight generated content into production files safely...")
    merge_winepedia()
    merge_cards()
    merge_grapes()
    merge_iconic()
    merge_esquire()
    merge_exam_questions()
    print("Done!")

if __name__ == "__main__":
    main()
