#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
WINE³ai — Galería Libre de Bodegas y Botellas (Wikimedia Commons)
=================================================================
Consulta directamente Wikimedia Commons (namespace=6) por el nombre real
de cada bodega mítica (hasta 13 fotografías por bodega: edificios, viñedos,
etiquetas y botellas históricas) sin consumir tokens de IA.
"""

import os
import re
import json
import time
import unicodedata
import urllib.request
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ICONIC_FILE = os.path.join(ROOT, "data", "generated", "iconic_producers.json")
HEADERS = {"User-Agent": "WINE3ai/1.0 (https://wine3ai.jreyes13.net; educational research)"}
MAX_PHOTOS = 13

STOPWORDS = {
    "chateau", "domaine", "bodegas", "bodega", "weingut", "tenuta", "vina",
    "maison", "champagne", "del", "de", "la", "las", "los", "the", "and",
    "wine", "wines", "cellars", "winery", "estate", "family", "reserve",
    "company", "marchesi", "herederos", "comte", "des", "du", "dell", "delle"
}


def norm(s):
    s = unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z0-9\s]", " ", s.lower()).strip()


def clean_search_name(name):
    return re.sub(r"\s*\([^)]*\)", "", name).strip()


def get_keywords(name):
    tokens = [w for w in norm(clean_search_name(name)).split() if len(w) >= 4 and w not in STOPWORDS]
    return tokens


def search_commons_images(query, keywords, max_items=MAX_PHOTOS):
    url = (
        "https://commons.wikimedia.org/w/api.php?"
        + urllib.parse.urlencode({
            "action": "query",
            "generator": "search",
            "gsrsearch": query,
            "gsrnamespace": 6,
            "gsrlimit": 24,
            "prop": "imageinfo",
            "iiprop": "url|mime",
            "iiurlwidth": 800,
            "format": "json"
        })
    )
    results = []
    try:
        req = urllib.request.Request(url, headers=HEADERS)
        with urllib.request.urlopen(req, timeout=10) as r:
            data = json.loads(r.read())
        pages = data.get("query", {}).get("pages", {})
        for p in sorted(pages.values(), key=lambda x: x.get("index", 999)):
            title = p.get("title", "")
            norm_t = norm(title)
            # Exigir que al menos una palabra clave distintiva aparezca en el nombre del archivo
            if keywords and not any(kw in norm_t for kw in keywords):
                continue
            ii = (p.get("imageinfo") or [{}])[0]
            mime = ii.get("mime", "")
            if not mime.startswith("image/") or "svg" in mime or "tiff" in mime:
                continue
            thumb = ii.get("thumburl") or ii.get("url")
            if not thumb:
                continue
            clean_caption = title.replace("File:", "")
            clean_caption = re.sub(r"\.[^.]+$", "", clean_caption).replace("_", " ")
            results.append({"url": thumb, "caption": clean_caption})
            if len(results) >= max_items:
                break
    except Exception:
        pass
    return results


def main():
    with open(ICONIC_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)

    total = len(data)
    with_gallery = 0
    total_photos = 0

    for idx, (pid, p) in enumerate(data.items(), 1):
        name = clean_search_name(p.get("name", ""))
        kws = get_keywords(name)
        if not kws:
            continue

        imgs = search_commons_images(f'"{name}"', kws, MAX_PHOTOS)
        if len(imgs) < 3:
            more = search_commons_images(name, kws, MAX_PHOTOS)
            seen = {x["url"] for x in imgs}
            for item in more:
                if item["url"] not in seen:
                    imgs.append(item)
                    seen.add(item["url"])
                if len(imgs) >= MAX_PHOTOS:
                    break

        if imgs:
            p["images"] = imgs[:MAX_PHOTOS]
            p["image_url"] = imgs[0]["url"]
            with_gallery += 1
            total_photos += len(p["images"])
            print(f"[{idx}/{total}] ✓ {name}: {len(p['images'])} fotos")
        else:
            p["images"] = []
            p.pop("image_url", None)
            print(f"[{idx}/{total}] - {name}: 0 fotos específicas")
        time.sleep(0.08)

    with open(ICONIC_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"\nCompletado: {with_gallery}/{total} bodegas con galería ({total_photos} fotos reales en total).")


if __name__ == "__main__":
    main()
