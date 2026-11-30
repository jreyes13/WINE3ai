#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
WINE³ai — Aplicador de Geometrías Oficiales del IGN (Python Puro)
==================================================================
Lee el shapefile oficial de recintos municipales del IGN (ETRS89 EPSG:4258)
en Python puro (sin dependencias externas) y reemplaza las geometrías toscas
(rough_box / <= 12 vértices) de regiones españolas en data/wine_regions.geojson
y data/wine_regions.js usando los municipios oficiales de reports/corrected_regions.json.
"""

import os
import re
import json
import struct
import unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IGN_BASE = os.path.join(
    ROOT, "DOWNs", "DOCs", "SPAIN", "_IGN_Lineas_Limite", "SHP_ETRS89",
    "recintos_municipales_inspire_peninbal_etrs89",
    "recintos_municipales_inspire_peninbal_etrs89"
)
SHP_PATH = IGN_BASE + ".shp"
DBF_PATH = IGN_BASE + ".dbf"
CORR_FILE = os.path.join(ROOT, "reports", "corrected_regions.json")
GEOJSON_FILE = os.path.join(ROOT, "data", "wine_regions.geojson")
JS_FILE = os.path.join(ROOT, "data", "wine_regions.js")
WEB_JS_FILE = os.path.join(ROOT, "web", "data", "wine_regions.js")


def norm_name(s):
    s = unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode("ascii")
    s = s.lower().strip()
    s = re.sub(r"[^a-z0-9\s]", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def simplify_ring(ring, step=4, max_pts=80):
    if len(ring) <= 24:
        return [[round(x, 5), round(y, 5)] for x, y in ring]
    s = max(step, len(ring) // max_pts)
    out = [[round(ring[i][0], 5), round(ring[i][1], 5)] for i in range(0, len(ring), s)]
    if out[0] != out[-1]:
        out.append(out[0])
    return out if len(out) >= 4 else [[round(x, 5), round(y, 5)] for x, y in ring]


def load_ign_municipalities():
    """Lee DBF + SHP del IGN y devuelve dict norm_name -> lista de anillos exteriores."""
    with open(DBF_PATH, "rb") as fd:
        num_rec, hdr_len, rec_len = struct.unpack("<4xIHH20x", fd.read(32))
        fields = []
        while True:
            b = fd.read(32)
            if not b or b[0] == 0x0D:
                break
            fname = b[:11].split(b"\x00")[0].decode("ascii", "ignore")
            flen = b[16]
            fields.append((fname, flen))

        fd.seek(hdr_len)
        names = []
        for _ in range(num_rec):
            rec = fd.read(rec_len)
            offset = 1
            row_name = ""
            for fname, flen in fields:
                val = rec[offset:offset + flen].decode("utf-8", errors="replace").strip()
                if fname == "NAMEUNIT":
                    row_name = val
                offset += flen
            names.append(row_name)

    muni_polys = {}
    with open(SHP_PATH, "rb") as fs:
        fs.read(100)  # file header
        idx = 0
        while idx < num_rec:
            rec_hdr = fs.read(8)
            if len(rec_hdr) < 8:
                break
            _, content_len_words = struct.unpack(">2i", rec_hdr)
            content = fs.read(content_len_words * 2)
            shape_type = struct.unpack("<i", content[:4])[0]
            if shape_type in (5, 15, 25):  # Polygon types
                num_parts, num_points = struct.unpack("<2i", content[36:44])
                parts = struct.unpack(f"<{num_parts}i", content[44:44 + 4 * num_parts])
                pts_offset = 44 + 4 * num_parts
                pts = []
                for i in range(num_points):
                    x, y = struct.unpack("<2d", content[pts_offset + i * 16:pts_offset + (i + 1) * 16])
                    pts.append((x, y))
                rings = []
                for p_i in range(num_parts):
                    st = parts[p_i]
                    en = parts[p_i + 1] if p_i + 1 < num_parts else num_points
                    ring = simplify_ring(pts[st:en])
                    if len(ring) >= 4:
                        rings.append(ring)
                if rings:
                    key = norm_name(names[idx])
                    muni_polys.setdefault(key, []).append(rings)
                    # También indexar parte antes de "/" por si es bilingüe (ej. "Altsasu/Alsasua")
                    if "/" in names[idx]:
                        for part in names[idx].split("/"):
                            muni_polys.setdefault(norm_name(part), []).append(rings)
            idx += 1

    return muni_polys


def count_vertices(geom):
    if not geom:
        return 0
    gtype = geom.get("type")
    coords = geom.get("coordinates", [])
    if gtype == "Polygon":
        return sum(len(r) for r in coords)
    if gtype == "MultiPolygon":
        return sum(len(r) for poly in coords for r in poly)
    return 0


def main():
    if not os.path.exists(SHP_PATH) or not os.path.exists(CORR_FILE):
        print("Faltan archivos fuente IGN o corrected_regions.json.")
        return

    print("1. Indexando 8.132 municipios oficiales del IGN...")
    ign = load_ign_municipalities()
    print(f"   ✓ {len(ign)} nombres municipales indexados.")

    with open(CORR_FILE, "r", encoding="utf-8") as f:
        corrected = json.load(f)

    with open(GEOJSON_FILE, "r", encoding="utf-8") as f:
        gj = json.load(f)

    updated = 0
    matched_munis_total = 0
    for feat in gj.get("features", []):
        props = feat.get("properties", {})
        rid = props.get("id")
        ccode = (props.get("country_code") or "").upper()
        cname = (props.get("country") or "").lower()
        if ccode != "ES" and cname not in ("españa", "spain"):
            continue
        if rid not in corrected:
            continue
        vcount = count_vertices(feat.get("geometry"))
        # Actualizar si tenía bounding box tosco (<= 14 vértices) o si no tenía geometría precisa
        if vcount > 14:
            continue

        munis = corrected[rid].get("official_municipalities", [])
        poly_coords = []
        matched = 0
        for m in munis:
            k = norm_name(m)
            if k in ign:
                matched += 1
                for rings in ign[k]:
                    poly_coords.append(rings)
        if poly_coords:
            feat["geometry"] = {
                "type": "MultiPolygon",
                "coordinates": poly_coords
            }
            props["geometry_source"] = "IGN España (ETRS89 Municipios Oficiales)"
            updated += 1
            matched_munis_total += matched
            print(f"   ✓ {rid} ({props.get('name')}): {vcount} -> {count_vertices(feat['geometry'])} vértices ({matched}/{len(munis)} municipios)")

    if updated > 0:
        with open(GEOJSON_FILE, "w", encoding="utf-8") as f:
            json.dump(gj, f, ensure_ascii=False)
        js_txt = "window.WINE_REGIONS_GEOJSON = " + json.dumps(gj, ensure_ascii=False) + ";\n"
        with open(JS_FILE, "w", encoding="utf-8") as f:
            f.write(js_txt)
        if os.path.exists(os.path.dirname(WEB_JS_FILE)):
            with open(WEB_JS_FILE, "w", encoding="utf-8") as f:
                f.write(js_txt)
        print(f"\nCompletado: {updated} regiones españolas actualizadas con límites reales del IGN ({matched_munis_total} municipios).")
    else:
        print("\nNinguna región española con geometría tosca requirió actualización.")


if __name__ == "__main__":
    main()
