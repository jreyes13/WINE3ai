#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
WINE³ai — Aplicador de Regiones Subsanadas (677 regiones)
=========================================================
Vuelca los datos técnicos subsanados por LM Studio desde
reports/corrected_regions.json hacia data/wine_regions.geojson,
data/wine_regions.js y web/data/wine_regions.js sin sobrescribir
listas municipales oficiales ya completas.
"""

import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CORR_FILE = os.path.join(ROOT, "reports", "corrected_regions.json")
GEOJSON_FILE = os.path.join(ROOT, "data", "wine_regions.geojson")
JS_FILE = os.path.join(ROOT, "data", "wine_regions.js")
WEB_JS_FILE = os.path.join(ROOT, "web", "data", "wine_regions.js")


def _join_grapes(grapes_obj, keys):
    """Deduplica y une en cadena las uvas de las claves indicadas."""
    seen = []
    if isinstance(grapes_obj, dict):
        for k in keys:
            vals = grapes_obj.get(k) or []
            if isinstance(vals, str):
                vals = [v.strip() for v in vals.split(",") if v.strip()]
            for v in vals:
                s = str(v).strip()
                if s and s not in seen:
                    seen.append(s)
    elif isinstance(grapes_obj, list):
        for v in grapes_obj:
            s = str(v).strip()
            if s and s not in seen:
                seen.append(s)
    return ", ".join(seen)


def _clean_munis(raw_munis):
    """Filtra textos genéricos como 'Otros municipios...' de la lista."""
    if not isinstance(raw_munis, list):
        return []
    out = []
    for m in raw_munis:
        s = str(m).strip()
        low = s.lower()
        if not s or "otros municipios" in low or "pliego oficial" in low:
            continue
        if s not in out:
            out.append(s)
    return out


def main():
    if not os.path.exists(CORR_FILE) or not os.path.exists(GEOJSON_FILE):
        print("Faltan reports/corrected_regions.json o data/wine_regions.geojson.")
        return

    with open(CORR_FILE, "r", encoding="utf-8") as f:
        corrected = json.load(f)

    with open(GEOJSON_FILE, "r", encoding="utf-8") as f:
        gj = json.load(f)

    enriched = 0
    munis_filled = 0
    grapes_filled = 0

    for feat in gj.get("features", []):
        props = feat.get("properties", {})
        rid = props.get("id")
        if rid not in corrected:
            continue

        rec = corrected[rid]
        enriched += 1

        # Rellenar municipios solo si el mapa no tenía lista municipal real
        existing_munis = props.get("munis")
        if not existing_munis or (isinstance(existing_munis, list) and len(existing_munis) == 0):
            new_munis = _clean_munis(rec.get("official_municipalities"))
            if new_munis:
                props["munis"] = new_munis
                props["munis_count"] = len(new_munis)
                munis_filled += 1

        # Rellenar uvas tintas/blancas si faltaban o estaban vacías
        ag = rec.get("authorized_grapes")
        if not props.get("grapes_red"):
            reds = _join_grapes(ag, ("red_principal", "red_authorized"))
            if reds:
                props["grapes_red"] = reds
                grapes_filled += 1
        if not props.get("grapes_white"):
            whites = _join_grapes(ag, ("white_principal", "white_authorized"))
            if whites:
                props["grapes_white"] = whites
                grapes_filled += 1

        # Añadir campos técnicos enriquecidos de la subsanación
        for field in (
            "terroir_and_soils",
            "climate_profile",
            "altitude_range_meters",
            "max_yield_kg_ha",
            "aging_categories",
            "remediation_notes",
        ):
            val = rec.get(field)
            if val:
                props[field] = val

    with open(GEOJSON_FILE, "w", encoding="utf-8") as f:
        json.dump(gj, f, ensure_ascii=False)

    js_txt = "window.WINE_REGIONS_GEOJSON = " + json.dumps(gj, ensure_ascii=False) + ";\n"
    with open(JS_FILE, "w", encoding="utf-8") as f:
        f.write(js_txt)
    if os.path.exists(os.path.dirname(WEB_JS_FILE)):
        with open(WEB_JS_FILE, "w", encoding="utf-8") as f:
            f.write(js_txt)

    print(
        f"✓ {enriched} regiones enriquecidas en wine_regions.geojson / .js "
        f"(+{munis_filled} listas municipales, +{grapes_filled} campos de uvas)."
    )


if __name__ == "__main__":
    main()
