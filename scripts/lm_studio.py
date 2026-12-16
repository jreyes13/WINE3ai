#!/usr/bin/env python3
"""
LM Studio Client Helper for WINE³ai
Delegates generation, translations, summaries, and text processing
to the local LM Studio instance running on http://localhost:1234.
"""

import os
import sys
import json
import urllib.request
import urllib.error

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        try:
            _stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

LM_STUDIO_HOST = os.environ.get("LM_STUDIO_HOST", "127.0.0.1:1234").strip()
LM_STUDIO_BASE_URL = os.environ.get("LM_STUDIO_BASE_URL", f"http://{LM_STUDIO_HOST}/v1").rstrip("/")
LM_STUDIO_URL = f"{LM_STUDIO_BASE_URL}/chat/completions"
DEFAULT_MODEL = os.environ.get("LM_STUDIO_MODEL", "").strip()
DEFAULT_TIMEOUT = int(os.environ.get("LM_STUDIO_TIMEOUT", "900"))
PREFERRED_MODELS = ("google/gemma-4-e4b", "gemma-4", "gemma")

def get_active_model(fallback="google/gemma-4-e4b"):
    """Detect the currently loaded chat LLM in LM Studio (skipping embedding models)."""
    env_model = os.environ.get("LM_STUDIO_MODEL", "").strip() or DEFAULT_MODEL
    if env_model:
        return env_model
    try:
        req = urllib.request.Request(
            f"{LM_STUDIO_BASE_URL}/models",
            headers={"Content-Type": "application/json"}
        )
        with urllib.request.urlopen(req, timeout=5) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            models = [m.get("id", "") for m in data.get("data", []) if m.get("id")]
            chat_models = [m for m in models if "embed" not in m.lower()]
            if chat_models:
                for preferred in PREFERRED_MODELS:
                    for mid in chat_models:
                        if preferred in mid.lower():
                            return mid
                return chat_models[0]
            if models:
                return models[0]
    except Exception:
        pass
    return fallback

def _resolve_reasoning_effort(reasoning_effort):
    env_val = os.environ.get("LM_STUDIO_REASONING_EFFORT", "").strip().lower()
    if env_val:
        return None if env_val in ("default", "auto") else env_val
    if reasoning_effort == "auto":
        # On Windows laptops without dedicated GPU, disable verbose thinking tokens by default (~5x faster)
        return "none" if os.name == "nt" else None
    if reasoning_effort in (None, "", "default"):
        return None
    return reasoning_effort

def _send_completion(payload, timeout):
    req = urllib.request.Request(
        LM_STUDIO_URL,
        headers={"Content-Type": "application/json"},
        data=json.dumps(payload).encode("utf-8")
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))

def query_lm(prompt, system_prompt=None, model=None, max_tokens=5000, temperature=0.2, return_usage=False, timeout=None, reasoning_effort="auto"):
    messages = []
    if system_prompt:
        messages.append({"role": "system", "content": system_prompt})
    messages.append({"role": "user", "content": prompt})

    resolved_model = model or get_active_model()
    resolved_timeout = timeout or DEFAULT_TIMEOUT
    resolved_effort = _resolve_reasoning_effort(reasoning_effort)

    payload = {
        "model": resolved_model,
        "messages": messages,
        "max_tokens": max_tokens,
        "temperature": temperature
    }
    if resolved_effort:
        payload["reasoning_effort"] = resolved_effort

    try:
        try:
            data = _send_completion(payload, resolved_timeout)
        except urllib.error.HTTPError as http_err:
            if http_err.code == 400 and "reasoning_effort" in payload:
                payload.pop("reasoning_effort", None)
                data = _send_completion(payload, resolved_timeout)
            else:
                raise

        choice = data["choices"][0]
        msg = choice["message"]
        content = msg.get("content", "").strip()
        finish_reason = choice.get("finish_reason", "")
        usage = data.get("usage", {})

        prompt_tokens = usage.get("prompt_tokens", 0)
        completion_tokens = usage.get("completion_tokens", 0)
        total_tokens = usage.get("total_tokens", 0)
        reasoning_tokens = usage.get("completion_tokens_details", {}).get("reasoning_tokens", 0)

        token_stats = {
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "total_tokens": total_tokens,
            "reasoning_tokens": reasoning_tokens
        }

        if finish_reason == "length":
            sys.stderr.write(f"[LM Studio Warning] Response hit max_tokens limit ({max_tokens}) and was truncated.\n")

        if return_usage:
            return content, token_stats
        return content
    except Exception as e:
        sys.stderr.write(f"[LM Studio Error] {type(e).__name__}: {e}\n")
        if return_usage:
            return None, {}
        return None

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python3 lm_studio.py '<prompt>' ['<system_prompt>']")
        sys.exit(1)

    user_prompt = sys.argv[1]
    sys_prompt = sys.argv[2] if len(sys.argv) > 2 else None
    
    result = query_lm(user_prompt, sys_prompt)
    if result:
        print(result)
    else:
        sys.exit(1)
