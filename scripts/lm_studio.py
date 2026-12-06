#!/usr/bin/env python3
"""
LM Studio Client Helper for WINE³ai (capa de compatibilidad).

Mantiene la API histórica `query_lm(...)` / `get_active_model()` pero delega en el
router común `scripts/llm.py`, de modo que host, modelo y reintentos se configuran
en un único sitio (`config/llm.json` + variables de entorno).
"""

import os
import sys

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        try:
            _stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from llm import complete, lmstudio_active_model, lmstudio_base, load_config  # noqa: E402

_pcfg = load_config()["providers"]["lmstudio"]
LM_STUDIO_URL = lmstudio_base(_pcfg) + "/chat/completions"


def get_active_model():
    return lmstudio_active_model()


def query_lm(prompt, system_prompt=None, model=None, max_tokens=5000, temperature=0.2,
             return_usage=False, schema=None):
    res = complete(prompt, system=system_prompt, provider="lmstudio", model=model,
                   max_tokens=max_tokens, temperature=temperature, schema=schema)
    content = res.text if res.ok else None
    if return_usage:
        return content, (res.usage if res.ok else {})
    return content


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python3 lm_studio.py '<prompt>' ['<system_prompt>']")
        sys.exit(1)
    result = query_lm(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
    if result:
        print(result)
    else:
        sys.exit(1)
