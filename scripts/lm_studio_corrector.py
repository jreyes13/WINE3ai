#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
WINE³ai — Wine Region & Terroir Specifications Corrector (LM Studio)
===================================================================
Subsanador inteligente de denominaciones y mapas vitivinícolas con incidencias.
Toma los 1.069 hallazgos de 'reports/audit_findings.json' y consulta a LM Studio
para extraer de forma exhaustiva:
  - Lista canónica de municipios oficiales pertenecientes a la apelación.
  - Variedades principales y secundarias autorizadas (con sinonimias locales).
  - Composición de suelos de terruño (albariza, llicorella, caliza, etc.).
  - Clima, rangos de altitud (m.s.n.m.) y rendimientos máximos.

Uso:
  python3 scripts/lm_studio_corrector.py --country Spain --end 16:15
  python3 scripts/lm_studio_corrector.py --indefinite
  python3 scripts/lm_studio_corrector.py --hours 2
  python3 scripts/lm_studio_corrector.py --limit 10
"""

import os
import sys
import json
import time
import signal
import argparse
from datetime import datetime

# Rutas del proyecto
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
REPORTS_DIR = os.path.join(BASE_DIR, "reports")
FINDINGS_FILE = os.path.join(REPORTS_DIR, "audit_findings.json")
CORRECTED_FILE = os.path.join(REPORTS_DIR, "corrected_regions.json")
PID_FILE = os.path.join(REPORTS_DIR, "corrector.pid")

os.makedirs(REPORTS_DIR, exist_ok=True)

# Importar cliente LM Studio local
sys.path.insert(0, os.path.join(BASE_DIR, "scripts"))
try:
    from lm_studio import query_lm
except ImportError:
    def query_lm(prompt, system_prompt=None, **kwargs):
        raise RuntimeError("No se pudo importar scripts/lm_studio.py")

STOP_REQUESTED = False

def handle_sigint(signum, frame):
    global STOP_REQUESTED
    print("\n[!] Solicitud de interrupción detectada. Guardando estado y saliendo de forma limpia...")
    STOP_REQUESTED = True

signal.signal(signal.SIGINT, handle_sigint)
signal.signal(signal.SIGTERM, handle_sigint)

SYSTEM_PROMPT = """Eres el Auditor Experto en Geografía Vitícola, Pliegos de Condiciones DOP/IGP y Regulaciones Europeas de WINE³ai.
Tu tarea es subsanar las incidencias de una región vitivinícola proporcionando datos técnicos oficiales, rigurosos y exactos.

Debes responder ÚNICAMENTE con un objeto JSON válido, sin texto adicional y sin bloques envolventes de markdown:
{
  "id": "identificador_region",
  "name": "Nombre oficial de la DOP / IGP",
  "country": "País",
  "autonomous_community_or_province": "Comunidad Autónoma o Provincia",
  "official_category": "DOP, DOCa, DO, Vino de Pago, IGP, etc.",
  "official_municipalities": [
    "Municipio 1", "Municipio 2", "Municipio 3"
  ],
  "authorized_grapes": {
    "red_principal": ["Variedad tinta 1", "Variedad tinta 2"],
    "red_authorized": ["Variedad tinta secundaria"],
    "white_principal": ["Variedad blanca 1"],
    "white_authorized": ["Variedad blanca secundaria"]
  },
  "terroir_and_soils": "Descripción técnica de suelos predominantes (ej. albarizas calizas, pizarras llicorella, cantos rodados, margas arcillosas)",
  "climate_profile": "Clima predominante (continental, mediterráneo, atlántico, semiárido)",
  "altitude_range_meters": {"min": 300, "max": 950},
  "max_yield_kg_ha": 6500,
  "aging_categories": ["Crianza", "Reserva", "Gran Reserva"],
  "remediation_notes": "Breve explicación de las correcciones normativas efectuadas"
}"""

def load_data():
    findings = {}
    corrected = {}
    if os.path.exists(FINDINGS_FILE):
        try:
            with open(FINDINGS_FILE, "r", encoding="utf-8") as f:
                d = json.load(f)
                findings = d.get("issues_by_region", {})
        except Exception as e:
            print(f"[!] Error leyendo {FINDINGS_FILE}: {e}")

    if os.path.exists(CORRECTED_FILE):
        try:
            with open(CORRECTED_FILE, "r", encoding="utf-8") as f:
                corrected = json.load(f)
        except Exception:
            pass

    return findings, corrected

def save_corrected(corrected):
    with open(CORRECTED_FILE, "w", encoding="utf-8") as f:
        json.dump(corrected, f, indent=2, ensure_ascii=False)

def parse_end_time(time_str):
    now = datetime.now()
    parts = time_str.strip().split(":")
    target = now.replace(hour=int(parts[0]), minute=int(parts[1]), second=0, microsecond=0)
    if target <= now:
        from datetime import timedelta
        target += timedelta(days=1)
    return target

def clean_json_response(raw_text):
    if not raw_text:
        return None
    cleaned = raw_text.strip()
    try:
        return json.loads(cleaned)
    except Exception:
        pass

    import re
    m = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", cleaned, re.DOTALL)
    if m:
        try:
            return json.loads(m.group(1))
        except Exception:
            pass

    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start != -1 and end != -1 and end > start:
        try:
            return json.loads(cleaned[start:end+1])
        except Exception:
            pass
    return None

def main():
    parser = argparse.ArgumentParser(description="Subsanador de Regiones Vitícolas y Pliegos con LM Studio")
    parser.add_argument("--indefinite", action="store_true", help="Ejecutar de forma continua")
    parser.add_argument("--end", type=str, help="Hora de parada (ej: 16:15 o 06:45)")
    parser.add_argument("--hours", type=float, help="Duración en horas")
    parser.add_argument("--limit", type=int, default=0, help="Límite máximo de regiones a subsanar")
    parser.add_argument("--country", type=str, default="", help="Filtrar por país (ej: Spain o España)")
    args = parser.parse_args()

    # Guardar PID
    with open(PID_FILE, "w") as f:
        f.write(str(os.getpid()))

    end_time = None
    if args.end:
        end_time = parse_end_time(args.end)
        print(f"[*] Modo programado: La ejecución terminará a las {end_time.strftime('%Y-%m-%d %H:%M:%S')}")
    elif args.hours:
        from datetime import timedelta
        end_time = datetime.now() + timedelta(hours=args.hours)
        print(f"[*] Modo temporizado: La ejecución durará {args.hours}h (hasta {end_time.strftime('%H:%M:%S')})")
    elif args.indefinite:
        print("[*] Modo indefinido: La ejecución continuará hasta completar la cola o recibir señal de parada.")
    else:
        end_time = parse_end_time("16:15")
        print(f"[*] Modo por defecto: Hasta las {end_time.strftime('%H:%M:%S')}")

    findings, corrected = load_data()
    corrected_ids = set(corrected.keys())

    # Filtrar candidatos pendientes
    pending = []
    for reg_id, r in findings.items():
        if reg_id in corrected_ids:
            continue
        c_name = (r.get("country") or "").lower()
        if args.country:
            flt = args.country.lower()
            if flt == "spain" or flt == "españa":
                if "spain" not in c_name and "españa" not in c_name:
                    continue
            elif flt not in c_name:
                continue
        pending.append((reg_id, r))

    print(f"\n======================================================================")
    print(f"🛠️ WINE³ai — Subsanador de Mapas, Pliegos y Especificaciones de Terruño")
    print(f"======================================================================")
    print(f"  Regiones con Incidencias Totales : {len(findings)}")
    print(f"  Regiones Ya Subsanadas           : {len(corrected_ids)}")
    print(f"  Regiones Pendientes de Procesar  : {len(pending)}")
    if args.country:
        print(f"  Filtro por País Aplicado         : {args.country}")
    print(f"======================================================================\n")

    if not pending:
        print("✓ No hay regiones pendientes de subsanar con los criterios indicados.")
        if os.path.exists(PID_FILE):
            os.remove(PID_FILE)
        return

    processed_in_session = 0

    for idx, (reg_id, r) in enumerate(pending, 1):
        if STOP_REQUESTED:
            print("\n[!] Proceso detenido por el usuario.")
            break

        if end_time and datetime.now() >= end_time:
            print(f"\n[!] Límite de tiempo alcanzado ({datetime.now().strftime('%H:%M:%S')}). Finalizando sesión...")
            break

        if args.limit > 0 and processed_in_session >= args.limit:
            print(f"\n[!] Límite de {args.limit} regiones alcanzado. Finalizando sesión...")
            break

        name = r.get("name", reg_id)
        country = r.get("country", "")
        issues = r.get("issues", [])
        pliego_status = r.get("pliego_status", "unknown")

        print(f"[{idx}/{len(pending)}] Subsanando {name} ({country} / {reg_id})...", end="", flush=True)

        user_prompt = f"""Subsanar y completar la información técnica de la siguiente región vitivinícola con incidencias:
- Denominación: {name}
- ID GeoJSON: {reg_id}
- País: {country}
- Estado del pliego en disco: {pliego_status}
- Incidencias reportadas en la auditoría:
{json.dumps(issues, ensure_ascii=False, indent=2)}

Por favor, proporciona la lista oficial completa de municipios autorizados según el pliego de condiciones, las variedades autorizadas clasificadas por principales y secundarias, los tipos de suelo dominantes y los parámetros climáticos/altitudinales."""

        start_t = time.time()
        try:
            raw_resp = query_lm(user_prompt, system_prompt=SYSTEM_PROMPT, max_tokens=5000, temperature=0.1)
            duration = round(time.time() - start_t, 1)

            data = clean_json_response(raw_resp)
            if not data or not isinstance(data, dict):
                print(f" [FALLO - JSON inválido ({duration}s)]")
                continue

            data["id"] = reg_id
            data["name"] = name
            data["country"] = country
            data["subsanated_at"] = datetime.now().isoformat()
            data["original_issues"] = issues

            corrected[reg_id] = data
            save_corrected(corrected)
            processed_in_session += 1

            muni_count = len(data.get("official_municipalities", []))
            print(f" [✓ OK - {duration}s | {muni_count} municipios | suelos: {data.get('terroir_and_soils', '')[:35]}...]")

        except Exception as e:
            print(f" [ERROR: {e}]")
            time.sleep(2)

    if os.path.exists(PID_FILE):
        try:
            os.remove(PID_FILE)
        except Exception:
            pass

    print(f"\n======================================================================")
    print(f"  SESIÓN FINALIZADA. Regiones subsanadas en esta tanda: {processed_in_session}")
    print(f"  Total Regiones Subsanadas en Disco  : {len(corrected)}")
    print(f"  Archivo resultante                  : {CORRECTED_FILE}")
    print(f"======================================================================\n")

if __name__ == "__main__":
    main()
