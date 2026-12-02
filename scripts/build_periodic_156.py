#!/usr/bin/env python3
"""
Builds the 156-element (13x9 + 3 bottom rows) Periodic Table of Wine & Terroir
using existing curated elements, grape_varieties.json (718 varieties),
aromas_nez_du_vin.js (54 aromas), and local LM Studio for classification & enrichment.
"""

import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from lm_studio import query_lm, get_active_model

JSC = "/System/Library/Frameworks/JavaScriptCore.framework/Versions/Current/Helpers/jsc"

def load_js_var(rel_path, var_name):
    full_path = os.path.join(ROOT, rel_path)
    code = f"var window = {{}}; load({json.dumps(full_path)}); print(JSON.stringify(window.{var_name}));"
    out = subprocess.check_output([JSC, "-e", code], text=True)
    return json.loads(out)

GROUPS_13 = [
    {
        "group": 1, "macro": "W1", "code": "CRISP_SALINE_WHITES",
        "title_es": "Blancos Crujientes & Salinas", "title_en": "Crisp & Saline Whites",
        "subtitle_es": "Alta acidez, perfil cítrico, salinidad y tensión atlántica/alpina",
        "subtitle_en": "High acid, citrus profile, salinity & oceanic/alpine tension",
        "color": "#0284c7"
    },
    {
        "group": 2, "macro": "W1", "code": "AROMATIC_FLORAL_WHITES",
        "title_es": "Blancos Aromáticos & Florales", "title_en": "Aromatic & Floral Whites",
        "subtitle_es": "Terpenos, flores blancas, fruta de hueso y perfume varietal",
        "subtitle_en": "Terpene-driven, white blossoms, stone fruit & perfume",
        "color": "#eab308"
    },
    {
        "group": 3, "macro": "W1", "code": "HERBACEOUS_THIOL_WHITES",
        "title_es": "Blancos Herbáceos & Tioles", "title_en": "Herbaceous & Thiol Whites",
        "subtitle_es": "Pirazinas, pomelo, hoja de higuera, boj y frescura vegetal",
        "subtitle_en": "Pyrazines, grapefruit, boxwood, cut grass & zesty energy",
        "color": "#06b6d4"
    },
    {
        "group": 4, "macro": "W1", "code": "RICH_FULL_WHITES",
        "title_es": "Blancos Estructurados & Untuosos", "title_en": "Rich & Full-Bodied Whites",
        "subtitle_es": "Volumen en boca, lías, roble noble, fruta madura y guarda",
        "subtitle_en": "Mouthfeel, lees/oak aging, ripe orchard fruit & longevity",
        "color": "#f59e0b"
    },
    {
        "group": 5, "macro": "W2", "code": "LIGHT_VIBRANT_REDS",
        "title_es": "Tintos Ligeros & Vibrantes", "title_en": "Light & Vibrant Reds",
        "subtitle_es": "Tanino sedoso, fruta roja viva, trago fluido y gran acidez",
        "subtitle_en": "Silky tannins, bright red berries, high drinkability & acidity",
        "color": "#ef4444"
    },
    {
        "group": 6, "macro": "W2", "code": "SPICY_AROMATIC_REDS",
        "title_es": "Tintos Especiados & Florales", "title_en": "Spicy & Aromatic Reds",
        "subtitle_es": "Pimienta negra, violeta, rotundona, hierbas y frescura",
        "subtitle_en": "Black pepper, violet, rotundone, herbal lift & elegance",
        "color": "#e11d48"
    },
    {
        "group": 7, "macro": "W2", "code": "MEDIUM_SAVORY_REDS",
        "title_es": "Tintos Medios & Terrosos", "title_en": "Medium & Savory Reds",
        "subtitle_es": "Equilibrio gastronómico, arcilla, cuero, especias y crianza",
        "subtitle_en": "Savory balance, clay, leather, spice & classic food pairing",
        "color": "#b91c1c"
    },
    {
        "group": 8, "macro": "W2", "code": "BOLD_TANNIC_REDS",
        "title_es": "Tintos Potentes & Tánicos", "title_en": "Bold & Tannic Reds",
        "subtitle_es": "Alta extracción, taninos firmes, fruta negra y gran guarda",
        "subtitle_en": "High extraction, firm tannins, black fruit & long aging",
        "color": "#7f1d1d"
    },
    {
        "group": 9, "macro": "W2", "code": "SOLAR_MEDITERRANEAN_REDS",
        "title_es": "Tintos Solares & Madurez", "title_en": "Solar & Ripe Reds",
        "subtitle_es": "Fruta compotada, monte bajo, calidez, concentración y cuerpo",
        "subtitle_en": "Ripe dark fruit, garrigue, warmth, concentration & power",
        "color": "#991b1b"
    },
    {
        "group": 10, "macro": "W3", "code": "SPARKLING_BASE",
        "title_es": "Base Espumosos & Método", "title_en": "Sparkling & Method Base",
        "subtitle_es": "Burbujas nobles (Cava, Champagne, Franciacorta) y autólisis",
        "subtitle_en": "Fine bubbles, high tension, autolysis & traditional method",
        "color": "#10b981"
    },
    {
        "group": 11, "macro": "W3", "code": "ROSE_SKIN_CONTACT",
        "title_es": "Rosados, Gris & Pieles", "title_en": "Rosé, Gris & Skin-Contact",
        "subtitle_es": "Maceración con pieles, vinos naranja, gris y claretes",
        "subtitle_en": "Skin-contact orange wines, gris tints, carbonic & rosés",
        "color": "#ec4899"
    },
    {
        "group": 12, "macro": "W3", "code": "FORTIFIED_SOLERAS",
        "title_es": "Generosos & Fortificados", "title_en": "Fortified & Soleras",
        "subtitle_es": "Crianza biológica/oxidativa, velo de flor, Oporto y Madeira",
        "subtitle_en": "Biological/oxidative flor, soleras, Port & Madeira styles",
        "color": "#8b5cf6"
    },
    {
        "group": 13, "macro": "W3", "code": "BOTRYTIS_LATE_HARVEST",
        "title_es": "Botrytis & Pasificados", "title_en": "Botrytis & Late Harvest",
        "subtitle_es": "Podredumbre noble, vendimia tardía, hielo y appassimento",
        "subtitle_en": "Noble rot, late harvest, icewine & dried-grape nectars",
        "color": "#a855f7"
    }
]

MACRO_CATEGORIES = [
    {"id": "W1", "code": "BLANCOS", "title_es": "W¹ · BLANCOS & MINERALIDAD", "title_en": "W¹ · WHITES & MINERALITY", "groups": [1, 2, 3, 4]},
    {"id": "W2", "code": "TINTOS", "title_es": "W² · TINTOS & ESTRUCTURA", "title_en": "W² · REDS & STRUCTURE", "groups": [5, 6, 7, 8, 9]},
    {"id": "W3", "code": "METODO", "title_es": "W³ · MÉTODO & TERRUÑO SINGULAR", "title_en": "W³ · METHOD & HERITAGE TERROIR", "groups": [10, 11, 12, 13]}
]

PERIODS_12 = [
    {"period": 1, "macro": "C1", "climate_es": "Atlántico Extremo", "climate_en": "Extreme Atlantic", "icon": "❄️", "badge_es": "Tensión Ácida", "badge_en": "High Acid Tension"},
    {"period": 2, "macro": "C1", "climate_es": "Continental Sept.", "climate_en": "North Continental", "icon": "🏔️", "badge_es": "Valles Frescos", "badge_en": "Cool Valleys"},
    {"period": 3, "macro": "C1", "climate_es": "Altitud & Montaña", "climate_en": "High Altitude", "icon": "⛰️", "badge_es": "Suelos de Pizarra", "badge_en": "Schist & Elevation"},
    {"period": 4, "macro": "C2", "climate_es": "Riberas & Valles", "climate_en": "River Valleys", "icon": "🌊", "badge_es": "Valles Fluviales", "badge_en": "River Basins"},
    {"period": 5, "macro": "C2", "climate_es": "Meseta Templada", "climate_en": "Temperate Plateau", "icon": "🌾", "badge_es": "Equilibrio Central", "badge_en": "Classic Balance"},
    {"period": 6, "macro": "C2", "climate_es": "Oscilación Térmica", "climate_en": "Diurnal Shift", "icon": "🌗", "badge_es": "Contraste Día/Noche", "badge_en": "High Diurnal Shift"},
    {"period": 7, "macro": "C3", "climate_es": "Costa Solar & Mar", "climate_en": "Coastal Solar", "icon": "☀️", "badge_es": "Brisa Marina", "badge_en": "Maritime Sun"},
    {"period": 8, "macro": "C3", "climate_es": "Volcánico & Secano", "climate_en": "Volcanic & Arid", "icon": "🌋", "badge_es": "Lava & Pizarra", "badge_en": "Volcanic & Dry"},
    {"period": 9, "macro": "C3", "climate_es": "Pasas & Soleras", "climate_en": "Raisined & Soleras", "icon": "🍯", "badge_es": "Asoleo & Flor", "badge_en": "Late Harvest & Flor"},
    {"period": 10, "macro": "S1", "climate_es": "Serie α · Ancestrales", "climate_en": "α-Series · Ancestral", "icon": "🏺", "badge_es": "Pre-Filoxera & Criollas", "badge_en": "Pre-Phylloxera & Heritage"},
    {"period": 11, "macro": "S2", "climate_es": "Serie β · Volcánicas", "climate_en": "β-Series · Volcanic", "icon": "🏝️", "badge_es": "Islas & Terruños Extremos", "badge_en": "Islands & Extreme Terroir"},
    {"period": 12, "macro": "S3", "climate_es": "Serie γ · Cruces & PIWI", "climate_en": "γ-Series · Crosses & PIWI", "icon": "🧬", "badge_es": "Genética & Mutaciones", "badge_en": "Genetics & Mutations"}
]

def normalize_key(name):
    return re.sub(r'[^a-z0-9]', '', name.lower()
                  .replace('á','a').replace('é','e').replace('í','i')
                  .replace('ó','o').replace('ú','u').replace('ñ','n')
                  .replace('ü','u').replace('ç','c').replace('ä','a')
                  .replace('ö','o').replace('è','e').replace('ê','e')
                  .replace('à','a').replace('î','i').replace('ô','o')
                  .replace('û','u').replace('·',''))

def extract_json_block(text):
    if not text:
        return None
    m = re.search(r'(\[[\s\S]*\]|\{[\s\S]*\})', text)
    if not m:
        return None
    try:
        return json.loads(m.group(1))
    except Exception:
        return None

def make_unique_symbol(name, used_symbols):
    clean = re.sub(r'[^A-Za-z]', '', name
                   .replace('á','a').replace('é','e').replace('í','i')
                   .replace('ó','o').replace('ú','u').replace('ñ','n')
                   .replace('ü','u').replace('ç','c').replace('ä','a')
                   .replace('ö','o').replace('è','e').replace('ê','e')
                   .replace('à','a').replace('î','i').replace('ô','o')
                   .replace('û','u').replace('·',''))
    if len(clean) < 2:
        clean = (clean + "Xx")[:2]
    # Try 2-letter combos: first + second, first + third, etc.
    first = clean[0].upper()
    for ch in clean[1:]:
        cand = first + ch.lower()
        if cand not in used_symbols:
            used_symbols.add(cand)
            return cand
    # Try 3-letter combos
    for i in range(1, len(clean)):
        for j in range(i+1, len(clean)):
            cand = first + clean[i].lower() + clean[j].lower()
            if cand not in used_symbols:
                used_symbols.add(cand)
                return cand
    # Fallback
    for ch in "abcdefghijklmnopqrstuvwxyz":
        cand = first + ch
        if cand not in used_symbols:
            used_symbols.add(cand)
            return cand
    return first + "x"

def main():
    print("Active LM Studio model:", get_active_model())
    old_pt = load_js_var("data/periodic_table_grapes.js", "PERIODIC_TABLE_DATA")
    aromas = load_js_var("data/aromas_nez_du_vin.js", "AROMAS_NEZ_DU_VIN")
    with open(os.path.join(ROOT, "data/grape_varieties.json"), encoding="utf-8") as f:
        all_grapes = json.load(f)

    old_elements = old_pt["elements"]
    print(f"Loaded {len(old_elements)} old elements, {len(all_grapes)} total grapes, {len(aromas)} aromas.")

    # Map normalized name -> grape_varieties entry
    gv_by_norm = {}
    for g in sorted(all_grapes, key=lambda x: -x.get("total_regions", 0)):
        nk = normalize_key(g["name"])
        if nk not in gv_by_norm:
            gv_by_norm[nk] = g

    # Step 1: Remap existing 81 elements into the 13x9 (or S1/S2/S3) slots using old group -> new group
    # Old groups: 1->1, 2->2, 3->4, 4->5, 5->7, 6->8, 7->10, 8->11, 9->12
    OLD_TO_NEW_GROUP = {1: 1, 2: 2, 3: 4, 4: 5, 5: 7, 6: 8, 7: 10, 8: 11, 9: 12}
    # Specific refinements for known varieties among the 81 to populate G3 (Herbaceous), G6 (Spicy), G9 (Solar), G13 (Botrytis)
    SPECIFIC_REMAP = {
        "sauvignon-blanc": 3, "verdejo": 3, "gruner-veltliner": 3, "colombard": 3, "vermentino": 3,
        "syrah": 6, "mencia": 6, "carmenere": 6, "cabernet-franc": 6, "blaufrankisch": 6, "schioppettino": 6,
        "monastrell": 9, "zinfandel": 9, "nero-davola": 9, "bobal": 9, "carignan": 9, "primitivo": 9, "cannonau": 9,
        "furmint": 13, "semillon": 13, "brachetto": 13, "petit-manseng": 13, "vidal-blanc": 13, "corvina": 13,
        "malvasia-volcanica": 1, "listan-negro": 6
    }

    grid_slots = {}  # (group, period) -> element
    used_norms = set()
    used_symbols = set()

    for el in old_elements:
        new_g = SPECIFIC_REMAP.get(el["id"], OLD_TO_NEW_GROUP.get(el["group"], el["group"]))
        p = el["period"]
        # If slot taken, we'll place in nearest free period in same group later
        el_copy = dict(el)
        el_copy["group"] = new_g
        if (new_g, p) not in grid_slots:
            grid_slots[(new_g, p)] = el_copy
            used_norms.add(normalize_key(el["name"]))
            used_symbols.add(el["symbol"])
        else:
            # Find free period 1..9 in same group
            placed = False
            for fp in range(1, 10):
                if (new_g, fp) not in grid_slots:
                    el_copy["period"] = fp
                    el_copy["climate"] = "C1" if fp <= 3 else ("C2" if fp <= 6 else "C3")
                    grid_slots[(new_g, fp)] = el_copy
                    used_norms.add(normalize_key(el["name"]))
                    used_symbols.add(el["symbol"])
                    placed = True
                    break
            if not placed:
                print("Overflow for old element:", el["name"], new_g)

    empty_main = [(g, p) for p in range(1, 10) for g in range(1, 14) if (g, p) not in grid_slots]
    empty_special = [(g, p) for p in range(10, 13) for g in range(1, 14)]
    print(f"Placed {len(grid_slots)} old elements. Empty main slots: {len(empty_main)}, special slots: {len(empty_special)}")

    # Build candidate pool from all_grapes (excluding used_norms and obvious duplicates)
    candidates = []
    seen_cand = set(used_norms)
    # Also exclude synonyms of used grapes
    for g in sorted(all_grapes, key=lambda x: -x.get("total_regions", 0)):
        nk = normalize_key(g["name"])
        if nk in seen_cand:
            continue
        # Skip overly generic or duplicate entries like "Sauvignon" if Sauvignon Blanc is used
        if nk in ("sauvignon", "sauvignonblanc", "cheninblanc", "cot", "grenache", "syrah", "garnacha", "monastrell", "mourvedre"):
            continue
        seen_cand.add(nk)
        org = g.get("organoleptic_profile") or {}
        candidates.append({
            "id": g["id"],
            "name": g["name"],
            "color": g.get("color", "white"),
            "origin": g.get("origin", ""),
            "total_regions": g.get("total_regions", 0),
            "acidity": org.get("acidity", ""),
            "tannin": org.get("tannin", ""),
            "body": org.get("body", ""),
            "aromas_primary": org.get("aromas_primary", [])[:3],
            "styles": g.get("styles_breakdown", {})
        })

    # Take top 160 candidates by DO count + ensure iconic volcanic/ancestral/crosses are included
    iconic_keywords = ["pinotage", "marselan", "muller", "alicante bouschet", "dornfelder", "solaris", "scheurebe",
                       "saperavi", "rkatsiteli", "listan", "nerello", "carricante", "xinomavro", "vidiano",
                       "prieto picudo", "sumoll", "mtsvane", "savagnin", "poulsard", "trousseau", "jacquere",
                       "altesse", "chasselas", "marmajuelo", "negramoll", "cinsaut", "carignan", "pinot gris",
                       "blaufrankisch", "zweigelt", "welschriesling", "muscadelle", "clairette", "vermentino",
                       "montepulciano", "dolcetto", "aglianico", "fiano", "greco", "falanghina", "pecorino",
                       "torrontes", "pais", "criolla", "regent", "cabernet blanc", "chambourcin", "hybrid",
                       "teroldego", "lagrein", "schiava", "gaglioppo", "tinta barroca", "tinta roriz",
                       "arinto", "loureiro", "trincadeira", "baga", "encruzado", "castelao", "fernão pires",
                       "moscatel", "airen", "bobal", "tinto fino", "hondarrabi", "treixadura", "caiño"]
    top_pool = candidates[:110]
    top_ids = {c["id"] for c in top_pool}
    for c in candidates[110:]:
        if any(kw in c["name"].lower() for kw in iconic_keywords):
            if c["id"] not in top_ids:
                top_pool.append(c)
                top_ids.add(c["id"])

    print(f"Candidate pool size: {len(top_pool)}")

    # Helper to ask LM Studio with a compact, fast prompt (using already-loaded google/gemma-4-e4b)
    def fill_slots_with_lm(slots_to_fill, pool_subset, batch_label):
        slots_str = ", ".join([f"(G{g},P{p})" for g, p in slots_to_fill])
        pool_str = "\n".join([
            f"- {c['id']} | {c['name']} | {c['color']} | {c['origin']}"
            for c in pool_subset
        ])

        prompt = f"""Asigna 1 uva distinta de la lista a cada casilla (G=estilo 1-13, P=clima/serie 1-12).
Grupos: G1 Blancos Salinas, G2 Blancos Florales, G3 Blancos Herbáceos, G4 Blancos Untuosos, G5 Tintos Ligeros, G6 Tintos Especiados, G7 Tintos Medios, G8 Tintos Tánicos, G9 Tintos Solares, G10 Espumosos, G11 Rosados/Pieles, G12 Generosos, G13 Botrytis/Pasificados.
Periodos: P1-P3 Fresco/Atlántico/Montaña, P4-P6 Templado/Continental, P7-P9 Cálido/Volcánico/Solar, P10 Ancestrales, P11 Volcánicas/Extremas, P12 Cruces/PIWI.
Casillas: {slots_str}
Uvas:
{pool_str}
Responde SOLO un JSON array: [{{"group":1,"period":1,"id":"...","name":"...","country":"..."}}]"""

        print(f"Querying LM Studio for {batch_label} ({len(slots_to_fill)} slots)...", flush=True)
        resp = query_lm(prompt, system_prompt="Responde solo JSON válido.", max_tokens=1500, temperature=0.1)
        parsed = extract_json_block(resp)
        return parsed or []

    # Process in 3 fast batches of 25 slots using compact prompts, then fill any remaining deterministically
    all_needed = empty_main + empty_special
    batch_size = 25
    remaining_pool = list(top_pool)

    for i in range(0, len(all_needed), batch_size):
        batch_slots = all_needed[i:i+batch_size]
        pool_slice = remaining_pool[:40]
        assigned = fill_slots_with_lm(batch_slots, pool_slice, f"Batch {i//batch_size + 1}")
        assigned_ids = set()
        for item in assigned:
            try:
                g_num = int(item["group"])
                p_num = int(item["period"])
                name = str(item["name"]).strip()
                nk = normalize_key(name)
                if (g_num, p_num) in batch_slots and (g_num, p_num) not in grid_slots and nk not in used_norms:
                    sym = make_unique_symbol(name, used_symbols)
                    p_obj = next((p for p in PERIODS_12 if p["period"] == p_num), PERIODS_12[0])
                    el_obj = {
                        "id": item.get("id") or re.sub(r'[^a-z0-9]+', '-', nk),
                        "name": name,
                        "symbol": sym,
                        "atomicNumber": 0,
                        "atomicMass": round(float(item.get("atomicMass", 3.0)), 1),
                        "group": g_num,
                        "period": p_num,
                        "climate": p_obj["macro"],
                        "color": item.get("color", "white"),
                        "body": int(item.get("body", 3)),
                        "acidity": int(item.get("acidity", 3)),
                        "tannin": int(item.get("tannin", 0 if item.get("color") == "white" else 3)),
                        "sweetness": int(item.get("sweetness", 1)),
                        "aroma_ids": [int(x) for x in item.get("aroma_ids", [1, 10, 25])[:4]],
                        "key_compounds": str(item.get("key_compounds", "Terroir & Varietal Character"))[:65],
                        "country": str(item.get("country", "Francia"))
                    }
                    grid_slots[(g_num, p_num)] = el_obj
                    used_norms.add(nk)
                    assigned_ids.add(item.get("id"))
            except Exception as e:
                continue
        remaining_pool = [c for c in remaining_pool if c["id"] not in assigned_ids and normalize_key(c["name"]) not in used_norms]

    # Deterministic fallback for any leftover empty slots so we are guaranteed 156/156
    still_empty = [(g, p) for p in range(1, 13) for g in range(1, 14) if (g, p) not in grid_slots]
    print(f"After LM Studio, {len(still_empty)} slots remaining; filling deterministically from remaining pool...")
    for g_num, p_num in still_empty:
        want_color = "white" if g_num in (1, 2, 3, 4) else ("red" if g_num in (5, 6, 7, 8, 9) else None)
        pick = None
        for idx, c in enumerate(remaining_pool):
            if normalize_key(c["name"]) not in used_norms:
                if want_color is None or c["color"] == want_color:
                    pick = remaining_pool.pop(idx)
                    break
        if not pick and remaining_pool:
            pick = remaining_pool.pop(0)
        if not pick:
            # pull from candidates
            for c in candidates:
                if normalize_key(c["name"]) not in used_norms:
                    pick = c
                    break
        name = pick["name"]
        used_norms.add(normalize_key(name))
        sym = make_unique_symbol(name, used_symbols)
        p_obj = next((p for p in PERIODS_12 if p["period"] == p_num), PERIODS_12[0])
        is_red = pick["color"] == "red"
        grid_slots[(g_num, p_num)] = {
            "id": pick["id"],
            "name": name,
            "symbol": sym,
            "atomicNumber": 0,
            "atomicMass": 3.5 if is_red else 2.6,
            "group": g_num,
            "period": p_num,
            "climate": p_obj["macro"],
            "color": pick["color"],
            "body": 4 if is_red else 3,
            "acidity": 3 if is_red else 4,
            "tannin": 3 if is_red else 0,
            "sweetness": 1 if g_num != 13 else 4,
            "aroma_ids": [12, 13, 39] if is_red else [1, 10, 25],
            "key_compounds": f"{pick.get('origin', 'Terroir')} · {', '.join(pick.get('aromas_primary', [])[:2])}"[:65],
            "country": pick.get("origin", "Francia").split("(")[0].split("/")[0].strip()
        }

    # Sort by period (1..12), then group (1..13) and assign atomicNumber 1..156
    final_elements = []
    z = 1
    for p_num in range(1, 13):
        for g_num in range(1, 14):
            el = grid_slots[(g_num, p_num)]
            el["atomicNumber"] = z
            final_elements.append(el)
            z += 1

    assert len(final_elements) == 156, f"Expected 156 elements, got {len(final_elements)}"

    output_obj = {
        "macroCategories": MACRO_CATEGORIES,
        "macroClimates": old_pt["macroClimates"] + [
            {
                "id": "S1", "code": "ANCESTRAL_HERITAGE",
                "title_es": "α · UVAS ANCESTRALES & CRIOLLAS",
                "title_en": "α · ANCESTRAL & HERITAGE GRAPES",
                "subtitle_es": "Variedades pre-filoxéricas, patrimonio histórico y cepas criollas",
                "periods": [10]
            },
            {
                "id": "S2", "code": "VOLCANIC_EXTREME",
                "title_es": "β · TERRUÑOS VOLCÁNICOS & EXTREMOS",
                "title_en": "β · VOLCANIC & EXTREME TERROIRS",
                "subtitle_es": "Suelos de lava, ceniza, islas oceánicas y viticultura heroica",
                "periods": [11]
            },
            {
                "id": "S3", "code": "GENETICS_PIWI",
                "title_es": "γ · CRUCES NOBLES, MUTACIONES & PIWI",
                "title_en": "γ · NOBLE CROSSES, MUTATIONS & PIWI",
                "subtitle_es": "Cruces ampelográficos documentados, mutaciones y variedades resistentes",
                "periods": [12]
            }
        ],
        "periods": PERIODS_12,
        "groups": GROUPS_13,
        "elements": final_elements
    }

    header = (
        "// WINE³ai — Tabla Periódica del Vino y Terruño\n"
        "// Matriz Atómica 13x9 + 3 Series Especiales (156 Elementos): 3 Macro-Estilos x 3 Macro-Climas + Series α/β/γ\n"
        "// Calibrada con los 54 Aromas de \"Le Nez du Vin\" (Jean Lenoir) y Cartografía GIS Mundial\n\n"
        "window.PERIODIC_TABLE_DATA = "
    )
    js_content = header + json.dumps(output_obj, indent=2, ensure_ascii=False) + ";\n"

    for dest in ["data/periodic_table_grapes.js", "web/data/periodic_table_grapes.js"]:
        with open(os.path.join(ROOT, dest), "w", encoding="utf-8") as f:
            f.write(js_content)
    print(f"Successfully wrote 156 elements to data/periodic_table_grapes.js and web/data/periodic_table_grapes.js!")

if __name__ == "__main__":
    main()
