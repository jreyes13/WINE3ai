#!/usr/bin/env python3
"""
WINE³ai — Servidor local de desarrollo para SebastIAnus
=====================================================

Sirve la web estática y emula `api/sebastianus.php` con el MISMO contrato, pero
usando el router común (scripts/llm.py). Así puedes probar SebastIAnus:

  - 100 % local con un modelo de visión en LM Studio (p. ej. qwen2.5-vl):
        WINE3AI_TASK_VISION=lmstudio WINE3AI_TASK_DEFAULT=lmstudio python3 scripts/sebastianus_dev_server.py
  - o con Gemini (por defecto para visión, si GEMINI_API_KEY está definida):
        GEMINI_API_KEY=... python3 scripts/sebastianus_dev_server.py

Abre http://127.0.0.1:8732/sebastianus.html
App SebastIAnus en el navegador:  (cd sebastianus && npm run build) y luego
        python3 scripts/sebastianus_dev_server.py --root sebastianus/www   →  http://127.0.0.1:8732/
"""

import argparse
import json
import os
import sys
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from scripts.llm import complete, generate_json  # noqa: E402
from scripts.schemas import LABEL_SCAN, WINE_LIST_PICK  # noqa: E402

# Voces de SebastIAnus (neutra, masculina, femenina). Mismo texto en api/sebastianus.php y sebastianus/server/api/lib/gemini.php.
PERSONAS = {
    "sebastianus": ("SebastIAnus", "Eres SebastIAnus, la voz neutra y canónica de WINE³ai: sabiduría clásica y científica, "
                    "objetiva y atemporal, con ecos del tratado latino (Columela, Plinio). Al hablar de ti no uses marcas de género."),
    "sebastian": ("SebastIAn", "Eres SebastIAn, sumiller mentor clásico: maestro de sala y protocolo, con el trato cálido "
                  "y elegante de un maître. Hablas de ti en masculino."),
    "sebastiane": ("SebastIAne", "Eres SebastIAne, head sommelier contemporánea: analítica, vanguardista y apasionada de "
                   "la cata deductiva y del terruño. Hablas de ti en femenino."),
}
LABEL_TASK = (
    " Tarea: lee la etiqueta de vino de la foto. Extrae SOLO lo que se ve "
    "o se deduce con seguridad; deja cadena vacía si no se lee. En 'warnings' señala incoherencias "
    "(añada imposible, D.O. que no corresponde, variedades no autorizadas, faltas de ortografía). "
    "Responde exclusivamente con el JSON."
)
ASK_TASK = (
    " Estilo: rigor (WSET, CMS, ASI), cercanía y brevedad (máx. 200 "
    "palabras). Si recibes «Contexto de WINE³ai», apóyate en él y cita los fragmentos que uses con [n]; "
    "si no cubre la pregunta, responde con tu conocimiento y dilo. Si no estás seguro de un dato, dilo. "
    "Sólo temas de vino. Responde en texto plano, sin Markdown."
)
MENU_TASK = (
    " Tarea, con criterio CMS y ASI: lee la carta de vinos de la foto. En 'wines' transcribe los "
    "vinos legibles (nombre, precio tal cual o cadena vacía, estilo breve). En 'picks' recomienda de 1 a 3 vinos "
    "DE ESA CARTA explicando el porqué en una o dos frases. 'advice': un consejo de servicio breve. "
    "No inventes vinos que no estén en la carta."
)
MAX_BODY = 6 * 1024 * 1024


SERVE_DIR = ROOT  # --root sebastianus/www sirve la app SebastIAnus empaquetada


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=SERVE_DIR, **kw)

    def _json(self, status, body):
        raw = json.dumps(body, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_POST(self):
        if self.path.split("?")[0] not in ("/api/sebastianus.php", "/api/sebastian.php"):   # el segundo, por compatibilidad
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
        persona = body.get("persona") if body.get("persona") in PERSONAS else "sebastianus"
        pname, intro = PERSONAS[persona]

        mode = body.get("mode")
        if mode in ("label", "menu"):
            img = str(body.get("image", ""))
            header, _, b64 = img.partition(",")
            if not header.startswith("data:image/") or ";base64" not in header or not b64:
                return self._json(400, {"ok": False, "error": "Imagen no válida"})
            mime = header[5:].split(";")[0]
            if mode == "label":
                prompt, schema, system, tokens = ("Analiza esta etiqueta y responde con el JSON.", LABEL_SCAN,
                                                  intro + LABEL_TASK, 1200)
            else:
                dish = str(body.get("dish", "")).strip()[:200]
                prompt = ("Plato: %s. Elige de esta carta." % dish) if dish else "Recomiéndame de esta carta."
                schema, system, tokens = WINE_LIST_PICK, intro + MENU_TASK, 2500
            data, res = generate_json(prompt, schema, system=system + idioma, task="vision", retries=1,
                                      images=[{"mime_type": mime, "data": b64}], max_tokens=tokens)
            if data is None:
                return self._json(502, {"ok": False, "error": (res.error if res else None) or "Respuesta ilegible"})
            return self._json(200, {"ok": True, "mode": mode, "persona": persona, "data": data,
                                    "provider": res.provider, "model": res.model})

        if mode == "ask":
            msg = str(body.get("message", "")).strip()
            if not msg or len(msg) > 1500:
                return self._json(400, {"ok": False, "error": "Pregunta vacía o demasiado larga"})
            prompt = msg
            ctx = [c for c in (body.get("context") or [])[:8] if isinstance(c, dict)]
            if ctx:
                frag = "".join("[%d] %s\n%s\n\n" % (i + 1, str(c.get("title", ""))[:200], str(c.get("text", ""))[:1500])
                               for i, c in enumerate(ctx))[:8000]
                prompt = "Contexto de WINE³ai:\n" + frag + "Pregunta: " + msg
            hist = [h for h in (body.get("history") or [])[-6:] if isinstance(h, dict) and h.get("text")]
            if hist:
                convo = "\n".join(("Usuario: " if h.get("role") != "model" else pname + ": ") + str(h["text"])[:600]
                                  for h in hist)
                prompt = "Conversación previa:\n" + convo + "\n\n" + prompt
            res = complete(prompt, system=intro + ASK_TASK + idioma, task="default", max_tokens=900)
            if not res.ok:
                return self._json(502, {"ok": False, "error": res.error})
            return self._json(200, {"ok": True, "mode": "ask", "persona": persona, "text": res.text,
                                    "provider": res.provider, "model": res.model})

        return self._json(400, {"ok": False, "error": 'mode debe ser "label", "menu" o "ask"'})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8732)
    ap.add_argument("--root", default="", help="carpeta a servir (p. ej. sebastianus/www); por defecto la raíz del repo")
    a = ap.parse_args()
    global SERVE_DIR
    if a.root:
        SERVE_DIR = os.path.abspath(os.path.join(ROOT, a.root))
    srv = ThreadingHTTPServer(("127.0.0.1", a.port), Handler)
    page = "index.html" if a.root else "sebastianus.html"
    print(f"SebastIAnus dev → http://127.0.0.1:{a.port}/{page}")
    srv.serve_forever()


if __name__ == "__main__":
    main()
