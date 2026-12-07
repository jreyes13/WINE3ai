# AGENTS.md — Contexto compartido para agentes de IA en WINE³ai

Este fichero lo leen **Claude Code** (vía `CLAUDE.md`), **Gemini CLI** (vía `GEMINI.md`) y
cualquier otro agente. Es la única fuente de verdad sobre cómo trabajar en el repositorio.

**Antes de empezar, lee [ESTADO.md](ESTADO.md)**: qué está desplegado, qué falta y quién lo hace.
Si tu cambio altera algo de lo que cuenta, actualízalo en el mismo cambio.

## Qué es el proyecto
Plataforma estática (HTML + JS vanilla, sin build) de conocimiento vitivinícola:
mapas GIS de denominaciones (`map.html` + `app.js`, MapLibre), ampelografía (`grapes.*`),
enciclopedia WINEp3dIA, flashcards/examen y el sumiller SebastIAnus (`sebastianus.html`).
El contenido se genera con LLMs desde `scripts/` y se compila a `data/*.js`.

## Reparto de trabajo entre modelos

| Rol | Quién | Herramienta |
|---|---|---|
| Generación masiva nocturna (artículos, fichas, perfiles de uva, traducciones) | LM Studio (local) | `scripts/overnight_worker.py` |
| Verificación factual con fuentes reales (Google Search) | Gemini | `scripts/verify_with_gemini.py` |
| Visión: etiquetas y cartas (SebastIAnus Vision) | Gemini (prod.) / LM Studio VL (local) | `api/sebastianus.php`, `scripts/sebastianus_dev_server.py` |
| Extracción de PDFs normativos (pliegos, cahiers des charges) | Gemini (contexto largo) | `scripts/llm.py`, tarea `extract` |
| App SebastIAnus (iOS/Android/web): chat con contexto de WINE³ai, etiquetas, cartas y cuentas (Mi bodega, historial, estudio) | Gemini vía la API de `sebastianus.jreyes13.net` | `sebastianus/` (Capacitor) y `sebastianus/server/` (PHP + MySQL) |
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
10. **App móvil**: `sebastianus/www/` se genera con `cd sebastianus && npm run build` a partir de la raíz; no se edita a mano.
    Lo propio de la app vive en `sebastianus/src/`. El contrato de `api/sebastianus.php` (modos `ask`, `label` y `menu`, con el campo opcional `persona`)
    debe ser idéntico en `scripts/sebastianus_dev_server.py` y en `sebastianus/server/api/lib/gemini.php`. Detalles en `sebastianus/README.md`.
11. **Dos dominios**: `wine3ai.jreyes13.net` es el núcleo de conocimiento (la web de la raíz y su proxy anónimo);
    `sebastianus.jreyes13.net` es la app con cuentas (`sebastianus/server/`, PHP 8.1+ y MySQL). Su configuración vive en
    `private/sebastianus.config.php` del servidor, nunca en el repo. Toda consulta SQL usa parámetros enlazados.
    Despliegue en `sebastianus/server/DEPLOY.md`.

12. **Claves**: nunca se piden ni se pegan en el chat de un agente. El usuario las escribe en el servidor
    (`/var/www/vhosts/jreyes13.net/private/`). Para comprobarlas, muestra sólo la longitud o el prefijo.
13. **IA en producción**: `api/sebastianus.php` y `sebastianus/server/api/lib/gemini.php` prueban varios modelos de Gemini
    en orden (lista y motivos en ESTADO.md §3), con un límite total de 50 s porque nginx corta a los 60 s.

## Comandos útiles
```bash
python3 scripts/llm.py --status                       # ¿LM Studio y Gemini disponibles?
python3 scripts/overnight_worker.py --hours 3         # generar con LM Studio
python3 scripts/verify_with_gemini.py --stats         # cobertura de verificación
python3 scripts/verify_with_gemini.py --collection study_cards --limit 50
python3 scripts/compile_generated_data.py             # checkpoints → producción
python3 scripts/build_web_regions.py                  # capa ligera del mapa
python3 scripts/sebastianus_dev_server.py               # SebastIAnus local en :8732
./scripts/start_panel.sh                              # panel en http://localhost:3169
cd sebastianus && npm run build && npx cap sync            # app SebastIAnus (iOS/Android)
sebastianus/server/deploy.sh --dry-run                     # API y web de sebastianus.jreyes13.net
```
