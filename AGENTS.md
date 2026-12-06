# AGENTS.md — Contexto compartido para agentes de IA en WINE³ai

Este fichero lo leen **Claude Code** (vía `CLAUDE.md`), **Gemini CLI** (vía `GEMINI.md`) y
cualquier otro agente. Es la única fuente de verdad sobre cómo trabajar en el repositorio.

## Qué es el proyecto
Plataforma estática (HTML + JS vanilla, sin build) de conocimiento vitivinícola:
mapas GIS de denominaciones (`map.html` + `app.js`, MapLibre), ampelografía (`grapes.*`),
enciclopedia WINEp3dIA, flashcards/examen y el sumiller SebastIAn (`sebastian.html`).
El contenido se genera con LLMs desde `scripts/` y se compila a `data/*.js`.

## Reparto de trabajo entre modelos

| Rol | Quién | Herramienta |
|---|---|---|
| Generación masiva nocturna (artículos, fichas, perfiles de uva, traducciones) | LM Studio (local) | `scripts/overnight_worker.py` |
| Verificación factual con fuentes reales (Google Search) | Gemini | `scripts/verify_with_gemini.py` |
| Visión: etiquetas y cartas (SebastIAn Vision) | Gemini (prod.) / LM Studio VL (local) | `api/sebastian.php`, `scripts/sebastian_dev_server.py` |
| Extracción de PDFs normativos (pliegos, cahiers des charges) | Gemini (contexto largo) | `scripts/llm.py`, tarea `extract` |
| Cambios de código, refactors, revisión | Claude Code / Gemini CLI | este repo |

La asignación tarea → proveedor vive en `config/llm.json` (sobrescribible con
`WINE3AI_TASK_<TAREA>=lmstudio|gemini`). **Todo acceso a modelos pasa por `scripts/llm.py`**;
no crees clientes HTTP nuevos.

## Reglas
1. **Nada de claves en el repo ni en el navegador.** `GEMINI_API_KEY` sólo en entorno o en
   `private/` del servidor. `.env` está en `.gitignore`.
2. **Salida estructurada siempre**: define el esquema en `scripts/schemas.py` y usa
   `generate_json(...)`, que valida y reintenta. No parsees JSON a mano.
3. **Procedencia obligatoria**: todo registro generado lleva `provenance`
   (`generated_by`, `generated_at`, y tras verificar `verified_by`, `status`, `sources`).
   Nunca inventes citas bibliográficas: las fuentes salen del grounding de Gemini.
4. **Flujo de datos**: `data/generated/*.json` (checkpoints) → verificación →
   `scripts/compile_generated_data.py` → `data/*.js` (producción). No edites `data/*.js` a mano.
5. **GIS**: la geometría maestra es `data/wine_regions.geojson`; la web carga
   `data/wine_regions.min.js` generado con `scripts/build_web_regions.py`. Regenera tras cualquier cambio.
6. **La raíz del repo es la web.** No existe ya la copia `web/`. Los datos brutos (`DOWNs/`),
   `logs/` y `scratch/` no se versionan.
7. Python 3.9, sólo biblioteca estándar en `scripts/`. Antes de publicar:
   `python3 scripts/validate_syntax.py`.
8. Interfaz y contenido bilingües (ES/EN). Respuestas y commits del equipo en español.
9. Texto que devuelve un modelo se pinta con `textContent`, nunca con `innerHTML`.

## Comandos útiles
```bash
python3 scripts/llm.py --status                       # ¿LM Studio y Gemini disponibles?
python3 scripts/overnight_worker.py --hours 3         # generar con LM Studio
python3 scripts/verify_with_gemini.py --stats         # cobertura de verificación
python3 scripts/verify_with_gemini.py --collection study_cards --limit 50
python3 scripts/compile_generated_data.py             # checkpoints → producción
python3 scripts/build_web_regions.py                  # capa ligera del mapa
python3 scripts/sebastian_dev_server.py               # SebastIAn local en :8732
./scripts/start_panel.sh                              # panel en http://localhost:3169
```
