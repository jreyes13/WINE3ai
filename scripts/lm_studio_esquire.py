#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
WINE³ai — Radar Santi Rivas (Club Esquire Drinks) Extractor
===========================================================
Motor acumulativo que procesa las newsletters semanales de Club Esquire Drinks
(Santi Rivas) utilizando exclusivamente inferencia local en LM Studio (0 €).

Características:
  - Totalmente incremental: recuerda los email_id ya procesados en
    data/generated/esquire_drinks_wines.json para no repetir trabajo.
  - Sincronización opcional vía `gmail` CLI (--sync-gmail) para traer nuevas entregas.
  - Tolerante a interrupciones (guarda tras cada correo procesado).

Uso:
  python3 scripts/lm_studio_esquire.py --indefinite
  python3 scripts/lm_studio_esquire.py --end 16:15
  python3 scripts/lm_studio_esquire.py --hours 2 --sync-gmail
  python3 scripts/lm_studio_esquire.py --limit 5
"""

import os
import sys
import re
import json
import time
import signal
import shutil
import argparse
import subprocess
from datetime import datetime
from html.parser import HTMLParser

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        try:
            _stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
RAW_DIR = os.path.join(BASE_DIR, "data", "raw")
GEN_DIR = os.path.join(BASE_DIR, "data", "generated")
LOG_DIR = os.path.join(BASE_DIR, "logs")

RAW_EMAILS_FILE = os.path.join(RAW_DIR, "esquire_drinks_emails.json")
OUT_WINES_FILE = os.path.join(GEN_DIR, "esquire_drinks_wines.json")
PID_FILE = os.path.join(LOG_DIR, "esquire.pid")

os.makedirs(RAW_DIR, exist_ok=True)
os.makedirs(GEN_DIR, exist_ok=True)
os.makedirs(LOG_DIR, exist_ok=True)

sys.path.insert(0, os.path.join(BASE_DIR, "scripts"))
try:
    from lm_studio import query_lm
except ImportError:
    def query_lm(prompt, system_prompt=None, **kwargs):
        raise RuntimeError("No se pudo importar scripts/lm_studio.py")

STOP_REQUESTED = False

def handle_sigint(signum, frame):
    global STOP_REQUESTED
    print("\n[!] Solicitud de interrupción detectada. Guardando estado y saliendo...")
    STOP_REQUESTED = True

signal.signal(signal.SIGINT, handle_sigint)
signal.signal(signal.SIGTERM, handle_sigint)


class _TextExtractor(HTMLParser):
    def __init__(self):
        super().__init__()
        self.text = []
        self.skip = False

    def handle_starttag(self, tag, attrs):
        if tag in ("style", "script", "head"):
            self.skip = True

    def handle_endtag(self, tag):
        if tag in ("style", "script", "head"):
            self.skip = False
        if tag in ("p", "div", "h1", "h2", "h3", "h4", "li", "tr", "br"):
            self.text.append("\n")

    def handle_data(self, data):
        if not self.skip and data.strip():
            self.text.append(data.strip())


def clean_html_body(raw_msg):
    lines = raw_msg.splitlines()
    date_val, subj_val, from_val = "", "", ""
    for l in lines[:25]:
        if l.startswith("Date:"):
            date_val = l[5:].strip()
        elif l.startswith("Subject:"):
            subj_val = l[8:].strip()
        elif l.startswith("From:"):
            from_val = l[5:].strip()
    idx = raw_msg.find("<!DOCTYPE")
    if idx == -1:
        idx = raw_msg.find("<html")
    body = raw_msg[idx:] if idx != -1 else raw_msg
    p = _TextExtractor()
    p.feed(body)
    text = " ".join(p.text)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n\s*\n+", "\n\n", text).strip()
    for marker in ["¿Problemas para ver esta página?", "Hearst España S.L, editora"]:
        m_idx = text.find(marker)
        if m_idx != -1:
            text = text[:m_idx].strip()
    return date_val, from_val, subj_val, text


def sync_gmail_emails():
    """Intenta descargar nuevos correos de Club Esquire Drinks si `gmail` CLI está disponible."""
    gmail_bin = shutil.which("gmail")
    if not gmail_bin:
        print("[Sync] CLI `gmail` no disponible en PATH; usando archivo local existente.")
        return 0

    existing = {}
    if os.path.exists(RAW_EMAILS_FILE):
        try:
            with open(RAW_EMAILS_FILE, "r", encoding="utf-8") as f:
                for item in json.load(f):
                    existing[item["id"]] = item
        except Exception:
            pass

    env = os.environ.copy()
    env.setdefault("AGY_ACCOUNT", "jreyes13@gmail.com")
    print("[Sync] Consultando Gmail para detectar nuevas entregas de Club Esquire Drinks...")
    res = subprocess.run(
        [gmail_bin, "readonly", "search", '"Club Esquire Drinks" from:news@esquire.hearst.es', "--max", "60"],
        capture_output=True, text=True, encoding="utf-8", errors="replace", env=env
    )
    if res.returncode != 0:
        print(f"[Sync] Aviso al consultar Gmail: {res.stderr.strip()[:200]}")
        return 0

    new_ids = []
    for line in res.stdout.splitlines():
        if "Club Esquire Drinks" in line and "Ya formas parte" not in line:
            mid = line.split()[0].strip()
            if mid and mid not in existing:
                new_ids.append(mid)

    if not new_ids:
        print("[Sync] No hay correos nuevos desde la última sincronización.")
        return 0

    added = 0
    for mid in new_ids:
        g_res = subprocess.run(
            [gmail_bin, "readonly", "get", mid],
            capture_output=True, text=True, encoding="utf-8", errors="replace", env=env
        )
        if g_res.returncode == 0 and g_res.stdout.strip():
            d, fr, subj, txt = clean_html_body(g_res.stdout)
            existing[mid] = {
                "id": mid,
                "date": d,
                "from": fr,
                "subject": subj,
                "text": txt
            }
            added += 1

    if added > 0:
        records = list(existing.values())
        with open(RAW_EMAILS_FILE, "w", encoding="utf-8") as f:
            json.dump(records, f, ensure_ascii=False, indent=2)
        print(f"[Sync] Descargados {added} correos nuevos en {RAW_EMAILS_FILE}.")
    return added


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


def extract_wines_from_email(email_obj):
    system_prompt = (
        "Eres un sumiller experto y editor gastronómico que cataloga las recomendaciones "
        "de Santi Rivas en la newsletter 'Club Esquire Drinks'. "
        "Tu tarea es leer el texto completo de la newsletter y extraer TODAS las bebidas "
        "(vinos, vermuts, champanes, sidras, generosos, etc.) recomendadas específicamente en ella. "
        "Responde EXCLUSIVAMENTE con un objeto JSON válido, sin explicaciones fuera del JSON."
    )

    body_text = email_obj.get("text", "")[:9000]
    prompt = f"""Analiza esta entrega de Club Esquire Drinks y extrae todas las botellas/vinos recomendados:

FECHA: {email_obj.get('date', '')}
ASUNTO: {email_obj.get('subject', '')}

TEXTO DE LA NEWSLETTER:
{body_text}

Devuelve un JSON con exactamente esta estructura:
{{
  "wines": [
    {{
      "wine_name": "Nombre completo del vino o bebida",
      "winery": "Bodega o productor",
      "category": "Tinto | Blanco | Espumoso / Champagne | Vermut | Generoso / Jerez | Sidra | Rosado | Otro",
      "region_do": "Denominación de origen o zona geográfica (ej. Montilla-Moriles, Priorat, Jura, Champagne)",
      "country": "País (ej. España, Francia, Grecia, Italia)",
      "grapes": ["Variedad 1", "Variedad 2"],
      "price_approx": "Precio aproximado si aparece (ej. '15 €' o 'No especificado')",
      "curiosity_angle": "Por qué es curioso o diferente según el enfoque de Santi Rivas (1 frase directa)",
      "santi_notes": "Resumen de la nota de cata, historia o por qué recomienda beberlo (2-3 frases)"
    }}
  ]
}}
Si la entrega fuera puramente teórica y no recomendara ninguna botella concreta, devuelve {{"wines": []}}.
"""

    raw = query_lm(prompt, system_prompt=system_prompt, max_tokens=5000, temperature=0.2)
    parsed = clean_json_response(raw)
    if parsed and isinstance(parsed.get("wines"), list):
        return parsed["wines"]
    return None


def main():
    parser = argparse.ArgumentParser(description="Extractor acumulativo Club Esquire Drinks (LM Studio)")
    parser.add_argument("--end", type=str, help="Hora límite HH:MM")
    parser.add_argument("--hours", type=float, help="Duración máxima en horas")
    parser.add_argument("--limit", type=int, default=0, help="Máximo de correos a procesar en esta ejecución")
    parser.add_argument("--indefinite", action="store_true", help="Ejecutar hasta completar todos los correos")
    parser.add_argument("--sync-gmail", action="store_true", help="Sincronizar primero correos nuevos desde Gmail CLI")
    args = parser.parse_args()

    with open(PID_FILE, "w") as f:
        f.write(str(os.getpid()))

    try:
        if args.sync_gmail:
            sync_gmail_emails()

        if not os.path.exists(RAW_EMAILS_FILE):
            print(f"[Error] No existe {RAW_EMAILS_FILE}. Ejecuta con --sync-gmail o genera el raw primero.")
            return

        with open(RAW_EMAILS_FILE, "r", encoding="utf-8") as f:
            emails = json.load(f)

        state = {"processed_ids": [], "wines": []}
        if os.path.exists(OUT_WINES_FILE):
            try:
                with open(OUT_WINES_FILE, "r", encoding="utf-8") as f:
                    loaded = json.load(f)
                    if isinstance(loaded, dict):
                        state["processed_ids"] = loaded.get("processed_ids", [])
                        state["wines"] = loaded.get("wines", [])
            except Exception:
                pass

        processed_set = set(state["processed_ids"])
        pending = [e for e in emails if e.get("id") not in processed_set]

        print("=================================================================")
        print("🍷 WINE³ai — Radar Santi Rivas (Club Esquire Drinks)")
        print(f"   Correos totales: {len(emails)} | Procesados: {len(processed_set)} | Pendientes: {len(pending)}")
        print(f"   Vinos acumulados hasta ahora: {len(state['wines'])}")
        print("=================================================================")

        if not pending:
            print("✓ Todas las entregas de Club Esquire Drinks ya están procesadas.")
            return

        end_ts = None
        if args.end:
            end_ts = parse_end_time(args.end)
        elif args.hours:
            end_ts = time.time() + args.hours * 3600

        count = 0
        attempts = 0
        for idx, em in enumerate(pending, 1):
            if STOP_REQUESTED:
                break
            if end_ts and time.time() >= end_ts:
                print("\n[!] Tiempo límite alcanzado. Deteniendo limpiamente.")
                break
            if args.limit and attempts >= args.limit:
                print(f"\n[!] Límite de {args.limit} correos alcanzado.")
                break

            attempts += 1
            mid = em.get("id")
            subj = em.get("subject", "Sin asunto")
            date_str = em.get("date", "")
            print(f"\n[{idx}/{len(pending)}] Procesando: {subj} ({date_str[:16]})...")

            t0 = time.time()
            wines_found = extract_wines_from_email(em)
            dt = time.time() - t0

            if wines_found is None:
                print(f"  ⚠️ Error parseando JSON del modelo en {dt:.1f}s. Se reintentará en la próxima ejecución.")
                continue

            for w_idx, w in enumerate(wines_found, 1):
                w["id"] = f"esq_{mid[:8]}_{w_idx}"
                w["email_id"] = mid
                w["date"] = date_str
                w["newsletter_subject"] = subj
                state["wines"].append(w)

            state["processed_ids"].append(mid)
            processed_set.add(mid)
            count += 1

            with open(OUT_WINES_FILE, "w", encoding="utf-8") as f:
                json.dump(state, f, ensure_ascii=False, indent=2)

            print(f"  ✓ Extraídos {len(wines_found)} vinos en {dt:.1f}s (Total acumulado: {len(state['wines'])}).")

        print("\n=================================================================")
        print(f"🏁 Sesión finalizada. Correos procesados hoy: {count} | Total vinos: {len(state['wines'])}")
        print("=================================================================")

    finally:
        if os.path.exists(PID_FILE):
            try:
                os.remove(PID_FILE)
            except Exception:
                pass


if __name__ == "__main__":
    main()
