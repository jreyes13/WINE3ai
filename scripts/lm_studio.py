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

LM_STUDIO_HOST = os.environ.get("LM_STUDIO_HOST", "localhost:1234")
LM_STUDIO_URL = f"http://{LM_STUDIO_HOST}/v1/chat/completions"
DEFAULT_MODEL = os.environ.get("LM_STUDIO_MODEL", "")

def get_active_model():
    if DEFAULT_MODEL:
        return DEFAULT_MODEL
    try:
        req = urllib.request.Request(f"http://{LM_STUDIO_HOST}/v1/models")
        with urllib.request.urlopen(req, timeout=3) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            models = [m.get("id", "") for m in data.get("data", []) if "embedding" not in m.get("id", "").lower()]
            if models:
                for preferred in ("google/gemma-4-e4b", "gemma-4", "gemma"):
                    for mid in models:
                        if preferred in mid.lower():
                            return mid
                return models[0]
    except Exception:
        pass
    return "google/gemma-4-e4b"

def query_lm(prompt, system_prompt=None, model=None, max_tokens=5000, temperature=0.2, return_usage=False):
    if not model:
        model = get_active_model()
    messages = []
    if system_prompt:
        messages.append({"role": "system", "content": system_prompt})
    messages.append({"role": "user", "content": prompt})

    payload = {
        "model": model,
        "messages": messages,
        "max_tokens": max_tokens,
        "temperature": temperature
    }

    req = urllib.request.Request(
        LM_STUDIO_URL,
        headers={"Content-Type": "application/json"},
        data=json.dumps(payload).encode("utf-8")
    )

    try:
        with urllib.request.urlopen(req, timeout=300) as resp:
            data = json.loads(resp.read().decode("utf-8"))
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
