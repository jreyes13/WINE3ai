#!/usr/bin/env python3
"""
WINE³ai — Genera las versiones ligeras de las capas GIS para la web.

Fuente maestra (precisión completa, NO se toca):
    data/wine_regions.geojson
    data/world_climate_zones.geojson
Salidas para el navegador:
    data/wine_regions.min.geojson   + data/wine_regions.min.js
    data/world_climate_zones.js     (opcional con --climate)

Técnicas (sólo biblioteca estándar):
  1. Simplificación Douglas–Peucker por anillo (tolerancia en grados; 0.0003° ≈ 30 m),
     preservando siempre un mínimo de 4 vértices por anillo.
  2. Redondeo de coordenadas a 5 decimales (≈ 1,1 m), suficiente para zoom de parcela.
  3. Eliminación de vértices duplicados consecutivos y de huecos degenerados.

Los .js definen las mismas variables globales que esperan app.js y grapes.js, para
seguir funcionando con doble clic (file://) sin servidor.

Uso:
    python3 scripts/build_web_regions.py                 # tolerancia por defecto
    python3 scripts/build_web_regions.py --tolerance 0.0001
"""

import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")


def _perp_dist_sq(p, a, b):
    ax, ay = a
    dx, dy = b[0] - ax, b[1] - ay
    if dx == 0 and dy == 0:
        return (p[0] - ax) ** 2 + (p[1] - ay) ** 2
    t = ((p[0] - ax) * dx + (p[1] - ay) * dy) / (dx * dx + dy * dy)
    t = max(0.0, min(1.0, t))
    px, py = ax + t * dx, ay + t * dy
    return (p[0] - px) ** 2 + (p[1] - py) ** 2


def douglas_peucker(points, tol):
    n = len(points)
    if n < 3:
        return points
    tol_sq = tol * tol
    keep = [False] * n
    keep[0] = keep[-1] = True
    stack = [(0, n - 1)]
    while stack:
        s, e = stack.pop()
        max_d, idx = -1.0, -1
        a, b = points[s], points[e]
        for i in range(s + 1, e):
            d = _perp_dist_sq(points[i], a, b)
            if d > max_d:
                max_d, idx = d, i
        if idx != -1 and max_d > tol_sq:
            keep[idx] = True
            stack.append((s, idx))
            stack.append((idx, e))
    return [p for p, k in zip(points, keep) if k]


def simplify_ring(ring, tol, decimals):
    ring = [(round(x, decimals), round(y, decimals)) for x, y, *_ in ring]
    dedup = [ring[0]]
    for p in ring[1:]:
        if p != dedup[-1]:
            dedup.append(p)
    if len(dedup) < 4:
        return None
    # Anillo cerrado: se simplifica dividiéndolo en dos mitades para no colapsarlo.
    mid = len(dedup) // 2
    out = douglas_peucker(dedup[: mid + 1], tol)[:-1] + douglas_peucker(dedup[mid:], tol)
    if len(out) < 4:
        out = dedup if len(dedup) < 8 else douglas_peucker(dedup, tol / 4)
    if out[0] != out[-1]:
        out.append(out[0])
    return [list(p) for p in out] if len(out) >= 4 else None


def simplify_polygon(rings, tol, decimals):
    outer = simplify_ring(rings[0], tol, decimals)
    if outer is None:
        return None
    holes = [h for h in (simplify_ring(r, tol, decimals) for r in rings[1:]) if h]
    return [outer] + holes


def simplify_geometry(geom, tol, decimals):
    if not geom:
        return geom
    t = geom["type"]
    if t == "Polygon":
        poly = simplify_polygon(geom["coordinates"], tol, decimals)
        return {"type": "Polygon", "coordinates": poly or geom["coordinates"]}
    if t == "MultiPolygon":
        polys = [p for p in (simplify_polygon(r, tol, decimals) for r in geom["coordinates"]) if p]
        if not polys:  # nunca dejamos una denominación sin geometría
            return geom
        return {"type": "MultiPolygon", "coordinates": polys}
    return geom


def count_points(geom):
    def rec(c):
        return 1 if isinstance(c[0], (int, float)) else sum(rec(x) for x in c)
    return rec(geom["coordinates"]) if geom else 0


def build(src, dst_geojson, dst_js, js_vars, tol, decimals):
    with open(src, "r", encoding="utf-8") as f:
        gj = json.load(f)
    before = sum(count_points(ft.get("geometry")) for ft in gj["features"])
    for ft in gj["features"]:
        ft["geometry"] = simplify_geometry(ft.get("geometry"), tol, decimals)
    after = sum(count_points(ft.get("geometry")) for ft in gj["features"])
    payload = json.dumps(gj, ensure_ascii=False, separators=(",", ":"))
    if dst_geojson:
        with open(dst_geojson, "w", encoding="utf-8") as f:
            f.write(payload)
    with open(dst_js, "w", encoding="utf-8") as f:
        f.write("// Generado por scripts/build_web_regions.py — NO editar a mano.\n")
        f.write(f"window.{js_vars[0]} = {payload};\n")
        for alias in js_vars[1:]:
            f.write(f"window.{alias} = window.{js_vars[0]};\n")
    size_src = os.path.getsize(src) / 1e6
    size_dst = os.path.getsize(dst_js) / 1e6
    print(f"✓ {os.path.relpath(src, ROOT)}: {len(gj['features'])} features · vértices {before:,} → {after:,} "
          f"· {size_src:.1f} MB → {size_dst:.1f} MB ({os.path.relpath(dst_js, ROOT)})")


def main():
    ap = argparse.ArgumentParser(description="Genera capas GIS ligeras para la web")
    ap.add_argument("--tolerance", type=float, default=0.0003, help="Tolerancia Douglas-Peucker en grados")
    ap.add_argument("--decimals", type=int, default=5)
    ap.add_argument("--climate", action="store_true", help="Regenera también world_climate_zones.js")
    a = ap.parse_args()

    build(os.path.join(DATA, "wine_regions.geojson"),
          os.path.join(DATA, "wine_regions.min.geojson"),
          os.path.join(DATA, "wine_regions.min.js"),
          ["WINE_REGIONS_DATA", "WINE_REGIONS_GEOJSON"], a.tolerance, a.decimals)

    climate_src = os.path.join(DATA, "world_climate_zones.geojson")
    if a.climate and os.path.exists(climate_src):
        build(climate_src, None, os.path.join(DATA, "world_climate_zones.js"),
              ["WORLD_CLIMATE_ZONES"], a.tolerance * 3, 4)
    return 0


if __name__ == "__main__":
    sys.exit(main())
