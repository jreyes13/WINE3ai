#!/usr/bin/env python3
"""
WINE³ai — Servidor local de desarrollo para SebastIAn
=====================================================

Sirve la web estática y emula `api/sebastian.php` con el MISMO contrato, pero
usando el router común (scripts/llm.py). Así puedes probar SebastIAn:

  - 100 % local con un modelo de visión en LM Studio (p. ej. qwen2.5-vl):
        WINE3AI_TASK_VISION=lmstudio WINE3AI_TASK_DEFAULT=lmstudio python3 scripts/sebastian_dev_server.py
  - o con Gemini (por defecto para visión, si GEMINI_API_KEY está definida):
        GEMINI_API_KEY=... python3 scripts/sebastian_dev_server.py

Abre http://127.0.0.1:8732/sebastian.html
"""

import argparse
import json
import os
import sys
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from scripts.llm import complete, generate_json  # noqa: E402
from scripts.schemas import LABEL_SCAN  # noqa: E402

LABEL_SYSTEM = (
    "Eres SebastIAn, sumiller experto. Lee la etiqueta de vino de la foto. Extrae SOLO lo que se ve "
    "o se deduce con seguridad; deja cadena vacía si no se lee. En 'warnings' señala incoherencias "
    "(añada imposible, D.O. que no corresponde, variedades no autorizadas, faltas de ortografía). "
    "Responde exclusivamente con el JSON."
)
ASK_SYSTEM = (
    "Eres SebastIAn, el sumiller de WINE³ai: riguroso (WSET, CMS, ASI), cercano y breve (máx. 150 "
    "palabras). Si no estás seguro de un dato, dilo. Sólo temas de vino."
)
MAX_BODY = 6 * 1024 * 1024


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=ROOT, **kw)

    def _json(self, status, body):
        raw = json.dumps(body, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_POST(self):
        if self.path.split("?")[0] != "/api/sebastian.php":
            return self._json(404, {"ok": False, "error": "No encontrado"})
        length = int(self.headers.get("Content-Length") or 0)
        if length > MAX_BODY:
            return self._json(413, {"ok": False, "error": "Petición demasiado grande"})
        try:
            body = json.loads(self.rfile.read(length) or b"{}")
        except ValueError:
            return self._json(400, {"ok": False, "error": "JSON inválido"})
        lang = "en" if body.get("lang") == "en" else "es"
        idioma = " Idioma: " + ("English." if lang == "en" else "español.")

        if body.get("mode") == "label":
            img = str(body.get("image", ""))
            header, _, b64 = img.partition(",")
            if not header.startswith("data:image/") or ";base64" not in header or not b64:
                return self._json(400, {"ok": False, "error": "Imagen no válida"})
            mime = header[5:].split(";")[0]
            data, res = generate_json("Analiza esta etiqueta y responde con el JSON.", LABEL_SCAN,
                                      system=LABEL_SYSTEM + idioma, task="vision", retries=1,
                                      images=[{"mime_type": mime, "data": b64}], max_tokens=1200)
            if data is None:
                return self._json(502, {"ok": False, "error": (res.error if res else None) or "Respuesta ilegible"})
            return self._json(200, {"ok": True, "mode": "label", "data": data,
                                    "provider": res.provider, "model": res.model})

        if body.get("mode") == "ask":
            msg = str(body.get("message", "")).strip()
            if not msg or len(msg) > 1500:
                return self._json(400, {"ok": False, "error": "Pregunta vacía o demasiado larga"})
            res = complete(msg, system=ASK_SYSTEM + idioma, task="default", max_tokens=600)
            if not res.ok:
                return self._json(502, {"ok": False, "error": res.error})
            return self._json(200, {"ok": True, "mode": "ask", "text": res.text,
                                    "provider": res.provider, "model": res.model})

        return self._json(400, {"ok": False, "error": 'mode debe ser "label" o "ask"'})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8732)
    a = ap.parse_args()
    srv = ThreadingHTTPServer(("127.0.0.1", a.port), Handler)
    print(f"SebastIAn dev → http://127.0.0.1:{a.port}/sebastian.html")
    srv.serve_forever()


if __name__ == "__main__":
    main()
