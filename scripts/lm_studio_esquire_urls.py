#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
WINE³ai — Extractor de Artículos Web de Santi Rivas (Esquire) via LM Studio
===========================================================================
Descarga artículos web de Esquire (p. ej. Mejores Vinos 2025 o debates)
y usa LM Studio local (0 tokens cloud) para extraer los vinos recomendados,
deduplicarlos y guardarlos con su `source_url` en
data/generated/esquire_drinks_wines.json.

Uso:
  python3 scripts/lm_studio_esquire_urls.py
  python3 scripts/lm_studio_esquire_urls.py --url "https://www.esquire.com/es/..."
"""

import argparse
import html
import json
import os
import re
import sys
import time
import urllib.request

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        try:
            _stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT_FILE = os.path.join(BASE_DIR, "data", "generated", "esquire_drinks_wines.json")
URLS_FILE = os.path.join(BASE_DIR, "data", "raw", "esquire_urls.txt")

sys.path.insert(0, os.path.join(BASE_DIR, "scripts"))
from lm_studio import query_lm

DEFAULT_URLS = [
    "https://www.esquire.com/es/donde-comer-beber/a69835791/mejores-vinos-2025-santi-rivas/",
    "https://www.esquire.com/es/donde-comer-beber/a74436571/recomendacion-vino-santi-rivas-debate/",
]


def fetch_article_text(url):
    """Descarga una URL y devuelve (titulo, texto_limpio)."""
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept-Language": "es-ES,es;q=0.9",
        },
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        raw_html = resp.read().decode("utf-8", errors="replace")

    title_m = re.search(r"<title[^>]*>(.*?)</title>", raw_html, re.IGNORECASE | re.DOTALL)
    title = html.unescape(title_m.group(1).strip()) if title_m else url
    title = re.sub(r"\s*\|?\s*Esquire.*$", "", title).strip()

    cleaned = re.sub(r"<(script|style|nav|footer|aside|svg)[^>]*>.*?</\1>", " ", raw_html, flags=re.IGNORECASE | re.DOTALL)
    cleaned = re.sub(r"<[^>]+>", "\n", cleaned)
    cleaned = html.unescape(cleaned)
    lines = [re.sub(r"\s+", " ", ln).strip() for ln in cleaned.splitlines()]
    text = "\n".join(ln for ln in lines if len(ln) > 25)
    return title, text[:60000]


def chunk_text(text, chunk_size=1200):
    """Divide textos largos en bloques manejables para LM Studio."""
    chunks, buf, size = [], [], 0
    for ln in text.splitlines():
        if size + len(ln) > chunk_size and buf:
            chunks.append("\n".join(buf))
            buf, size = [], 0
        buf.append(ln)
        size += len(ln) + 1
    if buf:
        chunks.append("\n".join(buf))
    return chunks


def extract_wines_from_text(title, url, text):
    """Usa LM Studio local por bloques para extraer vinos sin timeouts."""
    system_prompt = (
        "Eres un sumiller experto. Extrae TODOS los vinos, espumosos, vermuts o generosos "
        "recomendados en este fragmento de artículo de Santi Rivas / Esquire. "
        "Responde EXCLUSIVAMENTE con un JSON válido: {\"wines\": [...]}."
    )
    all_wines = []
    had_success = False
    chunks = chunk_text(text)
    for idx, part in enumerate(chunks, 1):
        print(f"    -> bloque {idx}/{len(chunks)} ({len(part)} chars)...", flush=True)
        prompt = f"""ARTÍCULO: {title}
URL: {url}

FRAGMENTO:
{part}

Devuelve un JSON con esta estructura exacta (si un dato no sale, pon "No especificado"):
{{
  "wines": [
    {{
      "wine_name": "Nombre completo del vino",
      "winery": "Bodega o productor",
      "category": "Tinto | Blanco | Rosado | Espumoso | Vermut | Generoso | Otro",
      "region_do": "DO / AOC / Región",
      "country": "País",
      "grapes": ["Uva 1"],
      "price_approx": "Ej. 18 €",
      "curiosity_angle": "Por qué lo destaca Santi Rivas",
      "santi_notes": "Resumen breve de la nota o contexto del artículo"
    }}
  ]
}}"""
        raw = query_lm(prompt, system_prompt=system_prompt, max_tokens=1500, temperature=0.15)
        if not raw:
            continue
        m = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", raw, re.DOTALL)
        txt = m.group(1) if m else raw[raw.find("{"):raw.rfind("}") + 1]
        try:
            wines = json.loads(txt).get("wines", [])
            if isinstance(wines, list):
                all_wines.extend(wines)
                had_success = True
        except Exception:
            continue
    return all_wines, had_success


def main():
    parser = argparse.ArgumentParser(description="Extractor de artículos Esquire via LM Studio")
    parser.add_argument("--url", action="append", help="URL específica de Esquire a procesar")
    args = parser.parse_args()

    urls = list(args.url or [])
    if not urls and os.path.exists(URLS_FILE):
        with open(URLS_FILE, "r", encoding="utf-8") as f:
            urls = [u.strip() for u in f if u.strip() and not u.strip().startswith("#")]
    if not urls:
        urls = DEFAULT_URLS

    data = {"processed_ids": [], "wines": []}
    if os.path.exists(OUT_FILE):
        with open(OUT_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)

    processed = set(data.get("processed_ids", []))
    existing_keys = {
        (w.get("wine_name", "").lower().strip(), w.get("winery", "").lower().strip())
        for w in data.get("wines", [])
    }

    for url in urls:
        uid = f"url::{url}"
        if uid in processed:
            print(f"[=] Ya procesada: {url}")
            continue
        print(f"[*] Descargando: {url}")
        try:
            title, text = fetch_article_text(url)
        except Exception as e:
            print(f"[!] Error descargando {url}: {e}")
            continue

        t0 = time.time()
        extracted, had_success = extract_wines_from_text(title, url, text)
        added = 0
        for idx, w in enumerate(extracted):
            key = (str(w.get("wine_name", "")).lower().strip(), str(w.get("winery", "")).lower().strip())
            if not key[0] or key in existing_keys:
                continue
            existing_keys.add(key)
            w["id"] = f"esq_url_{abs(hash(url)) % 100000}_{idx}"
            w["email_id"] = uid
            w["date"] = time.strftime("%Y-%m-%d")
            w["newsletter_subject"] = title
            w["source_url"] = url
            data["wines"].append(w)
            added += 1

        if had_success:
            processed.add(uid)
            data["processed_ids"] = list(processed)
        with open(OUT_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        print(f"    ✓ {title}: +{added} vinos nuevos ({time.time() - t0:.1f}s | Total: {len(data['wines'])})")


if __name__ == "__main__":
    main()
