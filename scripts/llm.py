#!/usr/bin/env python3
"""
WINE³ai — Router LLM común (LM Studio + Google Gemini)
=====================================================

Un único punto de entrada para todos los scripts del proyecto:

    from scripts.llm import complete, generate_json

    res = complete("Resume la FML en 2 frases", task="translate")
    data, res = generate_json(prompt, schema=STUDY_CARD, task="generate")

Cada *tarea* (generate, translate, verify, vision, extract, default) se asigna a un
proveedor en `config/llm.json`. Cambiar de modelo o de proveedor no requiere tocar
código: basta con editar ese fichero o las variables de entorno.

Proveedores:
  - lmstudio : servidor local compatible con OpenAI (http://127.0.0.1:1234/v1).
               Soporta salida estructurada con `response_format: json_schema`.
  - gemini   : API nativa de Google (generateContent). Soporta salida JSON con
               esquema, visión (imágenes inline) y grounding con Google Search.

Sólo usa la biblioteca estándar (Python 3.9+). La clave de Gemini se lee de la
variable de entorno GEMINI_API_KEY (nunca se escribe en disco ni en logs).
"""

import base64
import json
import mimetypes
import os
import re
import sys
import time
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG_PATH = os.environ.get("WINE3AI_LLM_CONFIG", os.path.join(ROOT, "config", "llm.json"))

DEFAULT_CONFIG = {
    "providers": {
        "lmstudio": {
            "type": "openai_compatible",
            "host_env": "LM_STUDIO_HOST",
            "host": "127.0.0.1:1234",
            "model_env": "LM_STUDIO_MODEL",
            "model": "",
            "preferred_models": ["qwen/qwen3.5-9b", "qwen", "gemma"],
            "timeout": 300,
        },
        "gemini": {
            "type": "gemini",
            "api_key_env": "GEMINI_API_KEY",
            "model_env": "GEMINI_MODEL",
            "model": "gemini-flash-latest",
            "timeout": 120,
        },
    },
    "tasks": {
        "default": "lmstudio",
        "generate": "lmstudio",
        "translate": "lmstudio",
        "verify": "gemini",
        "vision": "gemini",
        "extract": "gemini",
    },
}


# ---------------------------------------------------------------------------
# Configuración
# ---------------------------------------------------------------------------

_config_cache = None


def load_config():
    global _config_cache
    if _config_cache is not None:
        return _config_cache
    cfg = json.loads(json.dumps(DEFAULT_CONFIG))
    if os.path.exists(CONFIG_PATH):
        try:
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                user_cfg = json.load(f)
            for section in ("providers", "tasks"):
                for k, v in user_cfg.get(section, {}).items():
                    if isinstance(v, dict) and isinstance(cfg[section].get(k), dict):
                        cfg[section][k].update(v)
                    else:
                        cfg[section][k] = v
        except Exception as e:
            sys.stderr.write(f"[llm] Aviso: no se pudo leer {CONFIG_PATH}: {e}\n")
    _config_cache = cfg
    return cfg


def provider_for(task):
    cfg = load_config()
    env_override = os.environ.get(f"WINE3AI_TASK_{task.upper()}")
    name = env_override or cfg["tasks"].get(task) or cfg["tasks"]["default"]
    if name not in cfg["providers"]:
        raise ValueError(f"Proveedor desconocido '{name}' para la tarea '{task}'")
    return name, cfg["providers"][name]


# ---------------------------------------------------------------------------
# Resultado y utilidades
# ---------------------------------------------------------------------------

class LLMResult(object):
    """Respuesta normalizada de cualquier proveedor."""

    def __init__(self, text=None, provider="", model="", usage=None, sources=None,
                 finish_reason="", error=None):
        self.text = text
        self.provider = provider
        self.model = model
        self.usage = usage or {}
        self.sources = sources or []
        self.finish_reason = finish_reason
        self.error = error

    @property
    def ok(self):
        return self.text is not None and self.error is None

    @property
    def model_id(self):
        return f"{self.provider}:{self.model}"

    def __repr__(self):
        return f"<LLMResult {self.model_id} ok={self.ok} chars={len(self.text or '')}>"


class LLMError(Exception):
    def __init__(self, msg, status=None, body=""):
        super(LLMError, self).__init__(msg)
        self.status = status
        self.body = body


def extract_json(raw_text):
    """Extrae el primer objeto/array JSON de un texto (bloques ``` incluidos)."""
    if not raw_text:
        return None
    match = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", raw_text)
    if match:
        raw_text = match.group(1)
    try:
        return json.loads(raw_text)
    except Exception:
        pass
    for open_c, close_c in (("{", "}"), ("[", "]")):
        start, end = raw_text.find(open_c), raw_text.rfind(close_c)
        if start != -1 and end > start:
            try:
                return json.loads(raw_text[start:end + 1])
            except Exception:
                continue
    return None


def _http_json(url, payload, headers, timeout):
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers=dict({"Content-Type": "application/json"}, **headers),
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = ""
        try:
            body = e.read().decode("utf-8", errors="replace")[:2000]
        except Exception:
            pass
        raise LLMError(f"HTTP {e.code}: {body[:300]}", status=e.code, body=body)
    except urllib.error.URLError as e:
        raise LLMError(f"Sin conexión: {e.reason}")


def _with_retries(fn, attempts=4, base_delay=2.0):
    """Reintenta en 429/5xx y errores de red con backoff exponencial."""
    last = None
    for i in range(attempts):
        try:
            return fn()
        except LLMError as e:
            last = e
            retriable = e.status is None or e.status == 429 or e.status >= 500
            if not retriable or i == attempts - 1:
                raise
            time.sleep(base_delay * (2 ** i))
    raise last


def _load_image(img):
    """Acepta ruta de fichero, bytes o dict {mime_type, data(base64)}."""
    if isinstance(img, dict):
        return img["mime_type"], img["data"]
    if isinstance(img, (bytes, bytearray)):
        return "image/jpeg", base64.b64encode(img).decode("ascii")
    mime = mimetypes.guess_type(img)[0] or "image/jpeg"
    with open(img, "rb") as f:
        return mime, base64.b64encode(f.read()).decode("ascii")


# ---------------------------------------------------------------------------
# Proveedor: LM Studio (OpenAI compatible)
# ---------------------------------------------------------------------------

def lmstudio_base(pcfg):
    host = os.environ.get(pcfg.get("host_env", ""), "") or pcfg.get("host", "127.0.0.1:1234")
    if not host.startswith("http"):
        host = "http://" + host
    return host.rstrip("/") + "/v1"


def lmstudio_models(pcfg=None):
    pcfg = pcfg or load_config()["providers"]["lmstudio"]
    try:
        req = urllib.request.Request(lmstudio_base(pcfg) + "/models")
        with urllib.request.urlopen(req, timeout=3) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        return [m.get("id", "") for m in data.get("data", []) if "embed" not in m.get("id", "").lower()]
    except Exception:
        return []


def lmstudio_active_model(pcfg=None):
    pcfg = pcfg or load_config()["providers"]["lmstudio"]
    explicit = os.environ.get(pcfg.get("model_env", ""), "") or pcfg.get("model", "")
    if explicit:
        return explicit
    models = lmstudio_models(pcfg)
    for pref in pcfg.get("preferred_models", []):
        for mid in models:
            if pref.lower() in mid.lower():
                return mid
    return models[0] if models else "local-model"


def _call_lmstudio(pcfg, prompt, system, schema, max_tokens, temperature, images, model):
    model = model or lmstudio_active_model(pcfg)
    user_content = prompt
    if images:
        user_content = [{"type": "text", "text": prompt}]
        for img in images:
            mime, b64 = _load_image(img)
            user_content.append({"type": "image_url", "image_url": {"url": f"data:{mime};base64,{b64}"}})
    messages = ([{"role": "system", "content": system}] if system else []) + [
        {"role": "user", "content": user_content}
    ]
    payload = {"model": model, "messages": messages, "max_tokens": max_tokens, "temperature": temperature}
    if schema:
        payload["response_format"] = {
            "type": "json_schema",
            "json_schema": {"name": schema.get("title", "response"), "strict": True, "schema": schema},
        }
    url = lmstudio_base(pcfg) + "/chat/completions"
    timeout = pcfg.get("timeout", 300)

    try:
        data = _with_retries(lambda: _http_json(url, payload, {}, timeout), attempts=2)
    except LLMError as e:
        # Modelos/versiones antiguas sin soporte de json_schema: reintenta sin él.
        if schema and e.status == 400:
            payload.pop("response_format", None)
            data = _with_retries(lambda: _http_json(url, payload, {}, timeout), attempts=2)
        else:
            raise

    choice = data["choices"][0]
    usage = data.get("usage", {}) or {}
    return LLMResult(
        text=(choice["message"].get("content") or "").strip(),
        provider="lmstudio",
        model=data.get("model", model),
        finish_reason=choice.get("finish_reason", ""),
        usage={
            "prompt_tokens": usage.get("prompt_tokens", 0),
            "completion_tokens": usage.get("completion_tokens", 0),
            "total_tokens": usage.get("total_tokens", 0),
            "reasoning_tokens": (usage.get("completion_tokens_details") or {}).get("reasoning_tokens", 0),
        },
    )


# ---------------------------------------------------------------------------
# Proveedor: Google Gemini (API nativa)
# ---------------------------------------------------------------------------

GEMINI_BASE = os.environ.get("GEMINI_API_BASE", "https://generativelanguage.googleapis.com/v1beta")


def gemini_available():
    pcfg = load_config()["providers"]["gemini"]
    return bool(os.environ.get(pcfg.get("api_key_env", "GEMINI_API_KEY")))


def _call_gemini(pcfg, prompt, system, schema, max_tokens, temperature, images, model, grounding):
    api_key = os.environ.get(pcfg.get("api_key_env", "GEMINI_API_KEY"))
    if not api_key:
        raise LLMError("Falta la variable de entorno GEMINI_API_KEY")
    model = model or os.environ.get(pcfg.get("model_env", ""), "") or pcfg.get("model", "gemini-flash-latest")

    parts = [{"text": prompt}]
    for img in images or []:
        mime, b64 = _load_image(img)
        parts.append({"inline_data": {"mime_type": mime, "data": b64}})

    body = {
        "contents": [{"role": "user", "parts": parts}],
        "generationConfig": {"maxOutputTokens": max_tokens, "temperature": temperature},
    }
    if system:
        body["systemInstruction"] = {"parts": [{"text": system}]}
    if grounding:
        body["tools"] = [{"google_search": {}}]
    if schema and not grounding:
        # Con grounding no se fuerza el MIME JSON (no todos los modelos lo admiten);
        # el JSON se extrae del texto y se valida después.
        body["generationConfig"]["responseMimeType"] = "application/json"
        body["generationConfig"]["responseJsonSchema"] = schema

    url = f"{GEMINI_BASE}/models/{model}:generateContent"
    headers = {"x-goog-api-key": api_key}
    timeout = pcfg.get("timeout", 120)

    try:
        data = _with_retries(lambda: _http_json(url, body, headers, timeout))
    except LLMError as e:
        if schema and e.status == 400 and "responseJsonSchema" in body["generationConfig"]:
            body["generationConfig"].pop("responseJsonSchema", None)
            data = _with_retries(lambda: _http_json(url, body, headers, timeout))
        else:
            raise

    cands = data.get("candidates") or []
    if not cands:
        reason = (data.get("promptFeedback") or {}).get("blockReason", "sin candidatos")
        raise LLMError(f"Gemini no devolvió respuesta ({reason})")
    cand = cands[0]
    text = "".join(p.get("text", "") for p in (cand.get("content") or {}).get("parts", []) if not p.get("thought"))

    sources, seen = [], set()
    for chunk in (cand.get("groundingMetadata") or {}).get("groundingChunks", []):
        web = chunk.get("web") or {}
        uri = web.get("uri")
        if uri and uri not in seen:
            seen.add(uri)
            sources.append({"title": web.get("title", ""), "uri": uri})

    um = data.get("usageMetadata", {}) or {}
    return LLMResult(
        text=text.strip(),
        provider="gemini",
        model=data.get("modelVersion", model),
        finish_reason=cand.get("finishReason", ""),
        sources=sources,
        usage={
            "prompt_tokens": um.get("promptTokenCount", 0),
            "completion_tokens": um.get("candidatesTokenCount", 0),
            "total_tokens": um.get("totalTokenCount", 0),
            "reasoning_tokens": um.get("thoughtsTokenCount", 0),
        },
    )


# ---------------------------------------------------------------------------
# API pública
# ---------------------------------------------------------------------------

def complete(prompt, system=None, task="default", provider=None, model=None, schema=None,
             max_tokens=4000, temperature=0.2, images=None, grounding=False):
    """Llama al proveedor asignado a `task` y devuelve un LLMResult (nunca lanza)."""
    try:
        if provider:
            pname, pcfg = provider, load_config()["providers"][provider]
        else:
            pname, pcfg = provider_for(task)
        ptype = pcfg.get("type")
        if ptype == "gemini":
            res = _call_gemini(pcfg, prompt, system, schema, max_tokens, temperature, images, model, grounding)
        elif ptype == "openai_compatible":
            if grounding:
                sys.stderr.write("[llm] Aviso: grounding no disponible en LM Studio; se ignora.\n")
            res = _call_lmstudio(pcfg, prompt, system, schema, max_tokens, temperature, images, model)
        else:
            raise LLMError(f"Tipo de proveedor no soportado: {ptype}")
        if res.finish_reason in ("length", "MAX_TOKENS"):
            sys.stderr.write(f"[llm] Aviso: respuesta truncada por max_tokens={max_tokens} ({res.model_id}).\n")
        return res
    except Exception as e:
        sys.stderr.write(f"[llm] Error ({task}): {type(e).__name__}: {e}\n")
        return LLMResult(text=None, provider=provider or "", model=model or "", error=str(e))


def generate_json(prompt, schema, system=None, task="generate", retries=2, **kwargs):
    """Genera JSON validado contra `schema`. Reintenta mostrando los errores al modelo.

    Devuelve (data, LLMResult); data es None si no se consiguió un JSON válido.
    """
    try:  # import diferido; funciona como paquete (scripts.llm) o módulo suelto (llm)
        from scripts.schemas import validate
    except ImportError:
        from schemas import validate

    attempt_prompt = prompt
    total_usage = {}
    res = None
    for _ in range(retries + 1):
        res = complete(attempt_prompt, system=system, task=task, schema=schema, **kwargs)
        for k, v in (res.usage or {}).items():
            total_usage[k] = total_usage.get(k, 0) + (v or 0)
        if not res.ok:
            continue
        data = extract_json(res.text)
        errors = validate(data, schema) if data is not None else ["La respuesta no contiene JSON parseable."]
        if not errors:
            res.usage = total_usage
            return data, res
        attempt_prompt = (
            prompt
            + "\n\nTu respuesta anterior NO cumplía el esquema. Corrige estos errores y devuelve SOLO el JSON:\n- "
            + "\n- ".join(errors[:10])
        )
    if res is not None:
        res.usage = total_usage
    return None, res


def provenance(res, **extra):
    """Bloque de procedencia estándar para guardar junto a cada registro generado."""
    p = {"generated_by": res.model_id if res else "unknown",
         "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S")}
    p.update(extra)
    return p


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser(description="Prueba rápida del router LLM de WINE³ai")
    ap.add_argument("prompt", nargs="?", help="Texto a enviar")
    ap.add_argument("--task", default="default")
    ap.add_argument("--provider")
    ap.add_argument("--system")
    ap.add_argument("--image", action="append", help="Ruta a imagen (repetible)")
    ap.add_argument("--grounding", action="store_true", help="Gemini + Google Search")
    ap.add_argument("--status", action="store_true", help="Muestra proveedores y modelos")
    a = ap.parse_args()

    if a.status or not a.prompt:
        cfg = load_config()
        print("Tareas:", json.dumps(cfg["tasks"], ensure_ascii=False))
        models = lmstudio_models()
        print("LM Studio:", ("✓ " + ", ".join(models)) if models else "✗ no responde")
        print("Gemini   :", "✓ GEMINI_API_KEY definida" if gemini_available() else "✗ falta GEMINI_API_KEY")
        sys.exit(0)

    r = complete(a.prompt, system=a.system, task=a.task, provider=a.provider,
                 images=a.image, grounding=a.grounding)
    if not r.ok:
        sys.exit(1)
    print(r.text)
    for s in r.sources:
        print(f"  · {s['title']} — {s['uri']}")
    sys.stderr.write(f"[{r.model_id}] {r.usage}\n")
