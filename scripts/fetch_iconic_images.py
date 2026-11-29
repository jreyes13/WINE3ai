#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
WINE³ai — Enriquecedor de Imágenes Libres (Wikimedia Commons / Wikipedia)
=========================================================================
Obtiene URLs de fotografías reales con licencia libre (châteaux, bodegas,
viñedos o botellas históricas) mediante la API pública gratuita de Wikipedia
sin consumir ningún token de IA.
"""

import os
import re
import json
import time
import urllib.request
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ICONIC_FILE = os.path.join(ROOT, "data", "generated", "iconic_producers.json")
HEADERS = {"User-Agent": "WINE3ai/1.0 (https://wine3ai.jreyes13.net; educational research)"}

def fetch_wiki_thumb(query, lang="en"):
    # 1. Search page title via opensearch / search
    search_url = (
        f"https://{lang}.wikipedia.org/w/api.php?"
        + urllib.parse.urlencode({
            "action": "query",
            "list": "search",
            "srsearch": query,
            "srlimit": 2,
            "format": "json"
        })
    )
    try:
        req = urllib.request.Request(search_url, headers=HEADERS)
        with urllib.request.urlopen(req, timeout=8) as r:
            sdata = json.loads(r.read())
        hits = sdata.get("query", {}).get("search", [])
        if not hits:
            return None
        title = hits[0]["title"]
        img_url = (
            f"https://{lang}.wikipedia.org/w/api.php?"
            + urllib.parse.urlencode({
                "action": "query",
                "prop": "pageimages",
                "piprop": "thumbnail",
                "pithumbsize": 640,
                "titles": title,
                "format": "json"
            })
        )
        req2 = urllib.request.Request(img_url, headers=HEADERS)
        with urllib.request.urlopen(req2, timeout=8) as r2:
            pdata = json.loads(r2.read())
        pages = pdata.get("query", {}).get("pages", {})
        for p in pages.values():
            src = p.get("thumbnail", {}).get("source")
            if src and not src.lower().endswith(".svg"):
                return src
    except Exception:
        pass
    return None

def clean_search_name(name):
    # Remove parenthetical additions for cleaner Wikipedia hits
    base = re.sub(r"\s*\([^)]*\)", "", name).strip()
    return base

def main():
    with open(ICONIC_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)

    total = len(data)
    found = 0
    for idx, (pid, p) in enumerate(data.items(), 1):
        if p.get("image_url"):
            found += 1
            continue
        name = clean_search_name(p.get("name", ""))
        cuvees = p.get("flagship_cuvees") or p.get("signature_cuvees") or []
        cuvee_name = cuvees[0].get("name", "") if cuvees and isinstance(cuvees[0], dict) else ""

        img = fetch_wiki_thumb(name, "en")
        if not img and cuvee_name:
            img = fetch_wiki_thumb(cuvee_name + " wine", "en")
        if not img:
            img = fetch_wiki_thumb(name, "es")
        if not img and "fran" in p.get("country", "").lower():
            img = fetch_wiki_thumb(name, "fr")
        if not img and "ital" in p.get("country", "").lower():
            img = fetch_wiki_thumb(name, "it")

        if img:
            p["image_url"] = img
            found += 1
            print(f"[{idx}/{total}] ✓ {name}")
        else:
            print(f"[{idx}/{total}] - {name} (sin foto libre)")
        time.sleep(0.08)

    with open(ICONIC_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"\nCompletado: {found}/{total} bodegas con fotografía libre de Wikimedia Commons.")

if __name__ == "__main__":
    main()
