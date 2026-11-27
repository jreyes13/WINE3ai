#!/usr/bin/env python3
"""
WINE³ai — Local Web Control Panel & Multi-Script Manager
========================================================
Lightweight administrative dashboard running on http://localhost:3169.
Zero dependencies (uses standard library http.server).

Features:
  - Real-time LM Studio readiness & active model indicator
  - Generation Worker control (Presets: 16:15, 06:45, Indefinido, Custom)
  - Map & Region Auditor control (lm_studio_auditor.py)
  - Full Synchronization (Compile + Git Commit/Push + IONOS VPS Rsync)
  - Dual live console streaming (Fichas log vs Auditoría log)
"""

import os
import sys
import json
import time
import glob
import shutil
import signal
import subprocess
import urllib.request
from datetime import datetime
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        try:
            _stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

IS_WINDOWS = (os.name == "nt")

PORT = 3169
ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG_FILE_WORKER = os.path.join(ROOT_DIR, "logs", "overnight_generation.log")
LOG_FILE_AUDITOR = os.path.join(ROOT_DIR, "reports", "auditor.log")
LOG_FILE_PRODUCERS = os.path.join(ROOT_DIR, "logs", "producers_generation.log")
LOG_FILE_CORRECTOR = os.path.join(ROOT_DIR, "reports", "corrector.log")
LOG_FILE_ESQUIRE = os.path.join(ROOT_DIR, "logs", "esquire_drinks.log")
PID_FILE_WORKER = os.path.join(ROOT_DIR, "logs", "worker.pid")
PID_FILE_AUDITOR = os.path.join(ROOT_DIR, "reports", "auditor.pid")
PID_FILE_PRODUCERS = os.path.join(ROOT_DIR, "logs", "producers.pid")
PID_FILE_CORRECTOR = os.path.join(ROOT_DIR, "reports", "corrector.pid")
PID_FILE_ESQUIRE = os.path.join(ROOT_DIR, "logs", "esquire.pid")
GEN_DIR = os.path.join(ROOT_DIR, "data", "generated")
REPORTS_DIR = os.path.join(ROOT_DIR, "reports")
LM_STUDIO_HOST = os.environ.get("LM_STUDIO_HOST", "127.0.0.1:1234")
LM_STUDIO_URL = f"http://{LM_STUDIO_HOST}/v1"

FAVICON_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32">
  <defs>
    <linearGradient id="g" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#8b5cf6"/>
      <stop offset="50%" stop-color="#ec4899"/>
      <stop offset="100%" stop-color="#06b6d4"/>
    </linearGradient>
  </defs>
  <rect width="32" height="32" rx="8" fill="#0b0d13"/>
  <rect x="2" y="2" width="28" height="28" rx="6" fill="none" stroke="url(#g)" stroke-width="1.5" stroke-opacity="0.8"/>
  <path d="M16 6 L25 11 L25 21 L16 26 L7 21 L7 11 Z" fill="none" stroke="url(#g)" stroke-width="1.8"/>
  <circle cx="16" cy="16" r="3.2" fill="url(#g)"/>
  <line x1="16" y1="6" x2="16" y2="12.8" stroke="#8b5cf6" stroke-width="1.2"/>
  <line x1="25" y1="11" x2="18.8" y2="14.6" stroke="#ec4899" stroke-width="1.2"/>
  <line x1="25" y1="21" x2="18.8" y2="17.4" stroke="#ec4899" stroke-width="1.2"/>
  <line x1="16" y1="26" x2="16" y2="19.2" stroke="#06b6d4" stroke-width="1.2"/>
  <line x1="7" y1="21" x2="13.2" y2="17.4" stroke="#06b6d4" stroke-width="1.2"/>
  <line x1="7" y1="11" x2="13.2" y2="14.6" stroke="#8b5cf6" stroke-width="1.2"/>
</svg>"""

os.makedirs(os.path.join(ROOT_DIR, "logs"), exist_ok=True)
os.makedirs(REPORTS_DIR, exist_ok=True)
os.makedirs(GEN_DIR, exist_ok=True)

def build_subprocess_env():
    env = os.environ.copy()
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    return env

def background_popen_kwargs():
    kwargs = {"env": build_subprocess_env()}
    if IS_WINDOWS and hasattr(subprocess, "CREATE_NO_WINDOW"):
        kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW
    return kwargs

def find_git_executable():
    git_bin = shutil.which("git")
    if git_bin:
        return git_bin
    if IS_WINDOWS:
        local_app = os.environ.get("LOCALAPPDATA", "")
        candidates = sorted(
            glob.glob(os.path.join(local_app, "GitHubDesktop", "app-*", "resources", "app", "git", "cmd", "git.exe")),
            reverse=True,
        )
        if candidates:
            return candidates[0]
    return "git"

def is_pid_running(pid):
    if pid <= 0:
        return False
    if IS_WINDOWS:
        import ctypes
        PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
        STILL_ACTIVE = 259
        handle = ctypes.windll.kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, int(pid))
        if not handle:
            return False
        try:
            exit_code = ctypes.c_ulong()
            if ctypes.windll.kernel32.GetExitCodeProcess(handle, ctypes.byref(exit_code)):
                return exit_code.value == STILL_ACTIVE
            return False
        finally:
            ctypes.windll.kernel32.CloseHandle(handle)
    else:
        try:
            os.kill(pid, 0)
            return True
        except OSError:
            return False

def terminate_pid(pid):
    if IS_WINDOWS:
        res = subprocess.run(
            ["taskkill", "/PID", str(pid), "/T", "/F"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            **background_popen_kwargs(),
        )
        if res.returncode != 0:
            os.kill(pid, signal.SIGTERM)
    else:
        os.kill(pid, signal.SIGTERM)

def check_process_alive(pid_path, script_pattern=None):
    if not os.path.exists(pid_path):
        return False, None
    try:
        with open(pid_path, "r", encoding="utf-8") as f:
            pid = int(f.read().strip())
        if is_pid_running(pid):
            return True, pid
        return False, None
    except (OSError, ValueError):
        pass

    if os.path.exists(pid_path):
        try:
            os.remove(pid_path)
        except Exception:
            pass
    return False, None

def check_lm_studio_health():
    try:
        req = urllib.request.Request(f"{LM_STUDIO_URL}/models", headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=5.0) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            models = [m.get("id") for m in data.get("data", [])]
            active = models[0] if models else "Desconocido"
            return True, active, models
    except Exception as e:
        return False, None, []

def query_lm_studio(prompt, system_prompt=None, max_tokens=1500):
    try:
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        payload = json.dumps({
            "messages": messages,
            "temperature": 0.2,
            "max_tokens": max_tokens
        }).encode("utf-8")

        req = urllib.request.Request(
            f"{LM_STUDIO_URL}/chat/completions",
            data=payload,
            headers={"Content-Type": "application/json"}
        )
        with urllib.request.urlopen(req, timeout=120) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            choice = data["choices"][0]["message"]
            return True, choice.get("content", "").strip()
    except Exception as e:
        return False, f"Error conectando con LM Studio ({LM_STUDIO_HOST}): {e}"

def get_stats():
    articles_count = 0
    cards_count = 0
    grapes_count = 0
    audit_findings_count = 0

    art_file = os.path.join(GEN_DIR, "winepedia_articles.json")
    if os.path.exists(art_file):
        try:
            with open(art_file, "r", encoding="utf-8") as f:
                articles_count = len(json.load(f))
        except Exception:
            pass

    cards_file = os.path.join(GEN_DIR, "study_cards.json")
    if os.path.exists(cards_file):
        try:
            with open(cards_file, "r", encoding="utf-8") as f:
                cards_count = len(json.load(f))
        except Exception:
            pass

    grapes_file = os.path.join(GEN_DIR, "grape_profiles.json")
    if os.path.exists(grapes_file):
        try:
            with open(grapes_file, "r", encoding="utf-8") as f:
                grapes_count = len(json.load(f))
        except Exception:
            pass

    findings_file = os.path.join(REPORTS_DIR, "audit_findings.json")
    if os.path.exists(findings_file):
        try:
            with open(findings_file, "r", encoding="utf-8") as f:
                fdata = json.load(f)
                audit_findings_count = fdata.get("summary", {}).get("total_issues", len(fdata.get("issues_by_region", {})))
        except Exception:
            pass

    producers_count = 0
    producers_file = os.path.join(GEN_DIR, "iconic_producers.json")
    if os.path.exists(producers_file):
        try:
            with open(producers_file, "r", encoding="utf-8") as f:
                producers_count = len(json.load(f))
        except Exception:
            pass

    corrected_count = 0
    corrected_file = os.path.join(REPORTS_DIR, "corrected_regions.json")
    if os.path.exists(corrected_file):
        try:
            with open(corrected_file, "r", encoding="utf-8") as f:
                corrected_count = len(json.load(f))
        except Exception:
            pass

    esquire_emails_total = 0
    esquire_emails_done = 0
    esquire_wines_count = 0
    esquire_raw = os.path.join(ROOT_DIR, "data", "raw", "esquire_drinks_emails.json")
    esquire_gen = os.path.join(GEN_DIR, "esquire_drinks_wines.json")
    if os.path.exists(esquire_raw):
        try:
            with open(esquire_raw, "r", encoding="utf-8") as f:
                esquire_emails_total = len(json.load(f))
        except Exception:
            pass
    if os.path.exists(esquire_gen):
        try:
            with open(esquire_gen, "r", encoding="utf-8") as f:
                ed = json.load(f)
                esquire_emails_done = len(ed.get("processed_ids", []))
                esquire_wines_count = len(ed.get("wines", []))
        except Exception:
            pass

    target_articles = 400
    target_cards = 550
    target_grapes = 500
    target_producers = 120
    total_target = target_articles + target_cards + target_grapes

    pending_articles = max(0, target_articles - articles_count)
    pending_cards = max(0, target_cards - cards_count)
    pending_grapes = max(0, target_grapes - grapes_count)
    pending_producers = max(0, target_producers - producers_count)
    total_pending = pending_articles + pending_cards + pending_grapes
    total_generated = articles_count + cards_count + grapes_count
    percent_done = round((total_generated / total_target) * 100, 1) if total_target else 0

    return {
        "articles": articles_count,
        "articles_target": target_articles,
        "articles_pending": pending_articles,
        "cards": cards_count,
        "cards_target": target_cards,
        "cards_pending": pending_cards,
        "grapes": grapes_count,
        "grapes_target": target_grapes,
        "grapes_pending": pending_grapes,
        "producers": producers_count,
        "producers_target": target_producers,
        "producers_pending": pending_producers,
        "corrected_regions": corrected_count,
        "corrected_target": 677,
        "esquire_emails_total": esquire_emails_total,
        "esquire_emails_done": esquire_emails_done,
        "esquire_wines": esquire_wines_count,
        "total_generated": total_generated,
        "total_target": total_target,
        "total_pending": total_pending,
        "percent_done": percent_done,
        "audit_findings": audit_findings_count
    }

def get_recent_logs(log_path, lines=50):
    if not os.path.exists(log_path):
        return f"Sin registros en {os.path.basename(log_path)}."
    try:
        with open(log_path, "r", encoding="utf-8", errors="ignore") as f:
            all_lines = f.readlines()
            return "".join(all_lines[-lines:])
    except Exception as e:
        return f"Error leyendo log: {e}"

class DashboardHandler(BaseHTTPRequestHandler):
    def _send_json(self, data, status=200):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def _send_html(self, html):
        body = html.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_HEAD(self):
        url = urlparse(self.path)
        if url.path == "/favicon.ico" or url.path == "/favicon.svg":
            body = FAVICON_SVG.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "image/svg+xml")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "public, max-age=86400")
            self.end_headers()
        else:
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()

    def do_GET(self):
        url = urlparse(self.path)
        if url.path == "/favicon.ico" or url.path == "/favicon.svg":
            body = FAVICON_SVG.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "image/svg+xml")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "public, max-age=86400")
            self.end_headers()
            self.wfile.write(body)
            return
        elif url.path == "/" or url.path == "/index.html":
            self._send_html(HTML_TEMPLATE)
        elif url.path == "/api/status":
            worker_running, worker_pid = check_process_alive(PID_FILE_WORKER)
            auditor_running, auditor_pid = check_process_alive(PID_FILE_AUDITOR)
            producers_running, producers_pid = check_process_alive(PID_FILE_PRODUCERS)
            corrector_running, corrector_pid = check_process_alive(PID_FILE_CORRECTOR)
            esquire_running, esquire_pid = check_process_alive(PID_FILE_ESQUIRE)
            lm_ok, lm_active, lm_models = check_lm_studio_health()

            self._send_json({
                "worker": {"running": worker_running, "pid": worker_pid},
                "auditor": {"running": auditor_running, "pid": auditor_pid},
                "producers": {"running": producers_running, "pid": producers_pid},
                "corrector": {"running": corrector_running, "pid": corrector_pid},
                "esquire": {"running": esquire_running, "pid": esquire_pid},
                "lm_studio": {"ok": lm_ok, "active_model": lm_active, "models": lm_models, "host": LM_STUDIO_HOST},
                "stats": get_stats(),
                "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            })
        elif url.path == "/api/logs":
            params = url.query
            target = "worker"
            if "target=auditor" in params:
                target = "auditor"
                log_file = LOG_FILE_AUDITOR
            elif "target=producers" in params:
                target = "producers"
                log_file = LOG_FILE_PRODUCERS
            elif "target=corrector" in params:
                target = "corrector"
                log_file = LOG_FILE_CORRECTOR
            elif "target=esquire" in params:
                target = "esquire"
                log_file = LOG_FILE_ESQUIRE
            else:
                log_file = LOG_FILE_WORKER

            self._send_json({
                "target": target,
                "logs": get_recent_logs(log_file, 60)
            })
        elif url.path == "/api/report_markdown":
            md_path = os.path.join(REPORTS_DIR, "AUDIT_WINE_REGIONS_LMSTUDIO.md")
            if os.path.exists(md_path):
                with open(md_path, "r", encoding="utf-8") as f:
                    self._send_json({"ok": True, "content": f.read()})
            else:
                self._send_json({"ok": False, "content": "# Aún no se ha generado el informe de auditoría."})
        elif url.path == "/api/audit/findings":
            findings_file = os.path.join(REPORTS_DIR, "audit_findings.json")
            if os.path.exists(findings_file):
                try:
                    with open(findings_file, "r", encoding="utf-8") as f:
                        fdata = json.load(f)
                        self._send_json({"ok": True, "data": fdata})
                except Exception as e:
                    self._send_json({"ok": False, "error": str(e)})
            else:
                self._send_json({"ok": False, "error": "Archivo no encontrado"})
        else:
            self.send_error(404, "Not Found")

    def do_POST(self):
        url = urlparse(self.path)
        content_len = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(content_len).decode("utf-8") if content_len > 0 else ""
        data = {}
        if body:
            try:
                data = json.loads(body)
            except Exception:
                pass

        # ---------------- WORKER (FICHAS) START / STOP ----------------
        if url.path == "/api/worker/start":
            running, pid = check_process_alive(PID_FILE_WORKER)
            if running:
                self._send_json({"ok": False, "msg": f"El generador ya está en ejecución (PID {pid})."})
                return

            mode = data.get("mode", "end_1615")
            worker_cmd = [sys.executable, "scripts/overnight_worker.py"]

            if mode == "indefinite":
                worker_cmd += ["--indefinite"]
            elif mode == "end_1615":
                worker_cmd += ["--end", "16:15"]
            elif mode == "end_0645":
                worker_cmd += ["--end", "06:45"]
            elif mode == "hours_1":
                worker_cmd += ["--hours", "1"]
            elif mode == "hours_3":
                worker_cmd += ["--hours", "3"]
            elif mode == "hours_5":
                worker_cmd += ["--hours", "5"]
            elif mode == "hours_8":
                worker_cmd += ["--hours", "8"]
            elif mode == "custom" and data.get("custom_end"):
                worker_cmd += ["--end", data["custom_end"]]

            log_out = open(LOG_FILE_WORKER, "a", encoding="utf-8")
            proc = subprocess.Popen(worker_cmd, cwd=ROOT_DIR, stdout=log_out, stderr=subprocess.STDOUT, **background_popen_kwargs())
            with open(PID_FILE_WORKER, "w", encoding="utf-8") as f:
                f.write(str(proc.pid))

            self._send_json({"ok": True, "msg": f"Generador de fichas iniciado (PID {proc.pid}).", "pid": proc.pid})

        elif url.path == "/api/worker/stop":
            running, pid = check_process_alive(PID_FILE_WORKER)
            if not running:
                self._send_json({"ok": False, "msg": "El generador no está en ejecución."})
                return

            try:
                terminate_pid(pid)
                time.sleep(1)
                if os.path.exists(PID_FILE_WORKER):
                    os.remove(PID_FILE_WORKER)
                self._send_json({"ok": True, "msg": f"Generador (PID {pid}) detenido correctamente."})
            except Exception as e:
                self._send_json({"ok": False, "msg": f"Error deteniendo PID {pid}: {e}"})

        # ---------------- AUDITOR (MAPAS) START / STOP ----------------
        elif url.path == "/api/auditor/start":
            running, pid = check_process_alive(PID_FILE_AUDITOR)
            if running:
                self._send_json({"ok": False, "msg": f"El auditor de mapas ya está corriendo (PID {pid})."})
                return

            audit_mode = data.get("mode", "spain_mapa")
            country = data.get("country", "all")
            limit = data.get("limit", None)

            auditor_cmd = [sys.executable, "scripts/lm_studio_auditor.py", "--mode", audit_mode, "--country", country]
            if limit and str(limit).isdigit() and int(limit) > 0:
                auditor_cmd += ["--limit", str(limit)]

            log_out = open(LOG_FILE_AUDITOR, "a", encoding="utf-8")
            proc = subprocess.Popen(auditor_cmd, cwd=ROOT_DIR, stdout=log_out, stderr=subprocess.STDOUT, **background_popen_kwargs())
            with open(PID_FILE_AUDITOR, "w", encoding="utf-8") as f:
                f.write(str(proc.pid))

            self._send_json({"ok": True, "msg": f"Auditor de mapas iniciado (PID {proc.pid}).", "pid": proc.pid})

        elif url.path == "/api/auditor/stop":
            running, pid = check_process_alive(PID_FILE_AUDITOR)
            if not running:
                self._send_json({"ok": False, "msg": "El auditor de mapas no está en ejecución."})
                return

            try:
                terminate_pid(pid)
                time.sleep(1)
                if os.path.exists(PID_FILE_AUDITOR):
                    os.remove(PID_FILE_AUDITOR)
                self._send_json({"ok": True, "msg": f"Auditor (PID {pid}) detenido correctamente."})
            except Exception as e:
                self._send_json({"ok": False, "msg": f"Error deteniendo auditor PID {pid}: {e}"})

        # ---------------- PRODUCERS (HALL OF FAME) START / STOP ----------------
        elif url.path == "/api/producers/start":
            running, pid = check_process_alive(PID_FILE_PRODUCERS)
            if running:
                self._send_json({"ok": False, "msg": f"El generador de productores ya está corriendo (PID {pid})."})
                return

            mode = data.get("mode", "end_1615")
            cmd = [sys.executable, "scripts/generate_iconic_producers.py"]
            if mode == "indefinite":
                cmd += ["--indefinite"]
            elif mode == "end_1615":
                cmd += ["--end", "16:15"]
            elif mode == "end_0645":
                cmd += ["--end", "06:45"]
            elif mode == "hours_1":
                cmd += ["--hours", "1"]
            elif mode == "hours_3":
                cmd += ["--hours", "3"]
            elif mode == "hours_5":
                cmd += ["--hours", "5"]
            elif mode == "custom" and data.get("custom_end"):
                cmd += ["--end", data["custom_end"]]

            log_out = open(LOG_FILE_PRODUCERS, "a", encoding="utf-8")
            proc = subprocess.Popen(cmd, cwd=ROOT_DIR, stdout=log_out, stderr=subprocess.STDOUT)
            with open(PID_FILE_PRODUCERS, "w") as f:
                f.write(str(proc.pid))
            self._send_json({"ok": True, "msg": f"Generador de Productores Míticos iniciado (PID {proc.pid}).", "pid": proc.pid})

        elif url.path == "/api/producers/stop":
            running, pid = check_process_alive(PID_FILE_PRODUCERS)
            if not running:
                self._send_json({"ok": False, "msg": "El generador de productores no está en ejecución."})
                return
            try:
                os.kill(pid, signal.SIGTERM)
                time.sleep(1)
                if os.path.exists(PID_FILE_PRODUCERS):
                    os.remove(PID_FILE_PRODUCERS)
                self._send_json({"ok": True, "msg": f"Generador de productores (PID {pid}) detenido correctamente."})
            except Exception as e:
                self._send_json({"ok": False, "msg": f"Error deteniendo PID {pid}: {e}"})

        # ---------------- CORRECTOR (MAPS & PLIEGOS) START / STOP ----------------
        elif url.path == "/api/corrector/start":
            running, pid = check_process_alive(PID_FILE_CORRECTOR)
            if running:
                self._send_json({"ok": False, "msg": f"El subsanador de mapas ya está corriendo (PID {pid})."})
                return

            mode = data.get("mode", "end_1615")
            country = data.get("country", "")
            cmd = [sys.executable, "scripts/lm_studio_corrector.py"]
            if country:
                cmd += ["--country", country]
            if mode == "indefinite":
                cmd += ["--indefinite"]
            elif mode == "end_1615":
                cmd += ["--end", "16:15"]
            elif mode == "end_0645":
                cmd += ["--end", "06:45"]
            elif mode == "hours_1":
                cmd += ["--hours", "1"]
            elif mode == "hours_3":
                cmd += ["--hours", "3"]
            elif mode == "custom" and data.get("custom_end"):
                cmd += ["--end", data["custom_end"]]

            log_out = open(LOG_FILE_CORRECTOR, "a", encoding="utf-8")
            proc = subprocess.Popen(cmd, cwd=ROOT_DIR, stdout=log_out, stderr=subprocess.STDOUT)
            with open(PID_FILE_CORRECTOR, "w") as f:
                f.write(str(proc.pid))
            self._send_json({"ok": True, "msg": f"Subsanador de mapas iniciado (PID {proc.pid}).", "pid": proc.pid})

        elif url.path == "/api/corrector/stop":
            running, pid = check_process_alive(PID_FILE_CORRECTOR)
            if not running:
                self._send_json({"ok": False, "msg": "El subsanador de mapas no está en ejecución."})
                return
            try:
                os.kill(pid, signal.SIGTERM)
                time.sleep(1)
                if os.path.exists(PID_FILE_CORRECTOR):
                    os.remove(PID_FILE_CORRECTOR)
                self._send_json({"ok": True, "msg": f"Subsanador de mapas (PID {pid}) detenido correctamente."})
            except Exception as e:
                self._send_json({"ok": False, "msg": f"Error deteniendo PID {pid}: {e}"})

        # ---------------- ESQUIRE DRINKS (SANTI RIVAS) ----------------
        elif url.path == "/api/esquire/start":
            running, pid = check_process_alive(PID_FILE_ESQUIRE)
            if running:
                self._send_json({"ok": False, "msg": f"El extractor de Esquire Drinks ya está ejecutándose (PID {pid})."})
                return

            mode = data.get("mode", "indefinite")
            sync_gmail = bool(data.get("sync_gmail", False))
            cmd = [sys.executable, "scripts/lm_studio_esquire.py"]
            if sync_gmail:
                cmd.append("--sync-gmail")
            if mode == "indefinite":
                cmd.append("--indefinite")
            elif mode == "end_1615":
                cmd += ["--end", "16:15"]
            elif mode == "hours_1":
                cmd += ["--hours", "1"]
            elif mode == "limit_5":
                cmd += ["--limit", "5"]

            log_out = open(LOG_FILE_ESQUIRE, "a", encoding="utf-8")
            proc = subprocess.Popen(cmd, cwd=ROOT_DIR, stdout=log_out, stderr=subprocess.STDOUT)
            with open(PID_FILE_ESQUIRE, "w") as f:
                f.write(str(proc.pid))
            self._send_json({"ok": True, "msg": f"Radar Santi Rivas iniciado (PID {proc.pid}).", "pid": proc.pid})

        elif url.path == "/api/esquire/stop":
            running, pid = check_process_alive(PID_FILE_ESQUIRE)
            if not running:
                self._send_json({"ok": False, "msg": "El extractor de Esquire Drinks no está en ejecución."})
                return
            try:
                os.kill(pid, signal.SIGTERM)
                time.sleep(1)
                if os.path.exists(PID_FILE_ESQUIRE):
                    os.remove(PID_FILE_ESQUIRE)
                self._send_json({"ok": True, "msg": f"Radar Santi Rivas (PID {pid}) detenido correctamente."})
            except Exception as e:
                self._send_json({"ok": False, "msg": f"Error deteniendo PID {pid}: {e}"})

        # ---------------- CLUSTER & LM STUDIO HOST CONTROL ----------------
        elif url.path == "/api/cluster/set_host":
            global LM_STUDIO_HOST, LM_STUDIO_URL
            new_host = data.get("host", "").strip()
            if new_host:
                LM_STUDIO_HOST = new_host
                LM_STUDIO_URL = f"http://{LM_STUDIO_HOST}/v1"
                ok, active, models = check_lm_studio_health()
                self._send_json({
                    "ok": True,
                    "msg": f"Host LM Studio cambiado a {LM_STUDIO_HOST} ({'Conectado' if ok else 'Desconectado'}).",
                    "lm_studio": {"ok": ok, "active_model": active, "models": models, "host": LM_STUDIO_HOST}
                })
            else:
                self._send_json({"ok": False, "msg": "Host no válido."})

        # ---------------- ST3LLA & TRISAT ORCHESTRATION ----------------
        elif url.path == "/api/stella/analyze":
            prompt = data.get("prompt", "")
            system_prompt = (
                "Eres el subsistema analítico de ST3LLA (Copernicus Sentinel-2 L2A & PNOA 0.25m). "
                "Especializado en teledetección multiespectral, índices NDVI/NDRE/NDWI/SAVI, "
                "desmezclado sub-píxel y monitorización agronómica de viñedos en Ribera del Duero (Fuentecén). "
                "Responde en español de forma técnica, estructurada, con viñetas y Markdown profesional."
            )
            ok, result = query_lm_studio(prompt, system_prompt=system_prompt, max_tokens=1500)
            self._send_json({"ok": ok, "result": result})

        elif url.path == "/api/trisat/analyze":
            prompt = data.get("prompt", "")
            system_prompt = (
                "Eres el subsistema criptográfico y de telemetría de TRISAT (Galileo OSNMA / E6 HAS). "
                "Especializado en análisis de pseudoranges, C/N0 SNR, autenticación de mensajes de navegación "
                "mediante cadenas TESLA / Root ECDSA y detección temprana de spoofing/jamming GNSS. "
                "Responde en español con rigor técnico, estructurado en secciones y formato Markdown."
            )
            ok, result = query_lm_studio(prompt, system_prompt=system_prompt, max_tokens=1500)
            self._send_json({"ok": ok, "result": result})

        # ---------------- SYNC TOTAL (COMPILE + GIT + IONOS) ----------------
        elif url.path == "/api/sync_all":
            results = []
            deploy_details = ""
            sub_env = build_subprocess_env()
            try:
                # 0. Pre-Flight Syntax Validation Gate (Zero Broken Deployments)
                val_res = subprocess.run(
                    [sys.executable, "scripts/validate_syntax.py"],
                    cwd=ROOT_DIR,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    env=sub_env,
                )
                if val_res.returncode != 0:
                    self._send_json({
                        "ok": False,
                        "msg": "🚨 DESPLIEGUE BLOQUEADO: Se detectaron errores de sintaxis en los archivos. La web pública ha sido protegida.",
                        "details": val_res.stdout or val_res.stderr
                    })
                    return
                results.append("✓ Pre-flight: Sintaxis JS, JSON y Python verificada (0 errores).")

                # 1. Compile generated data
                subprocess.run(
                    [sys.executable, "scripts/compile_generated_data.py"],
                    cwd=ROOT_DIR,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    env=sub_env,
                )
                results.append("✓ Compilación local completada.")

                # 2. Git commit
                timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")
                git_bin = find_git_executable()
                subprocess.run([
                    git_bin, "add",
                    "data/", "web/", "reports/", "scripts/",
                    "winepedia.html", "flashcards.html", "sebastian.html",
                    "map.html", "app.js", "style.css",
                    "index.html", "index_es.html", "grapes.html", "grapes.js", "grapes.css",
                    "OVERNIGHT_REPORT.md", "ROADMAP_TASKS.md"
                ], cwd=ROOT_DIR, capture_output=True, text=True, encoding="utf-8", errors="replace", env=sub_env)
                git_commit = subprocess.run(
                    [git_bin, "commit", "-m", f"chore(sync): automated sync via control panel at {timestamp}"],
                    cwd=ROOT_DIR,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    env=sub_env,
                )
                if git_commit.returncode == 0:
                    results.append("✓ Commit local registrado en Git.")
                else:
                    results.append("ℹ Git: Sin cambios pendientes para commitear.")

                # 3. Rsync to IONOS VPS (cuando rsync y la clave SSH estén disponibles)
                rsync_bin = shutil.which("rsync")
                ssh_bin = shutil.which("ssh")
                ssh_key = os.path.expanduser("~/.ssh/id_ionos_vps")
                if rsync_bin and ssh_bin and os.path.exists(ssh_key):
                    rsync_args = [
                        rsync_bin, "-avz",
                        "-e", f"ssh -i {ssh_key} -o StrictHostKeyChecking=no",
                        "winepedia.html", "flashcards.html", "sebastian.html", "map.html", "roadmap.html",
                        "app.js", "style.css", "index.html", "index_es.html",
                        "grapes.html", "grapes.js", "grapes.css", "OVERNIGHT_REPORT.md",
                        "web", "data/", "reports/",
                        "root@jreyes13.net:/var/www/vhosts/jreyes13.net/wine3ai/",
                    ]
                    deploy_res = subprocess.run(
                        rsync_args,
                        cwd=ROOT_DIR,
                        capture_output=True,
                        text=True,
                        encoding="utf-8",
                        errors="replace",
                        env=sub_env,
                    )
                    deploy_details = deploy_res.stdout or deploy_res.stderr
                    if deploy_res.returncode == 0:
                        results.append("✓ Sincronización con servidor IONOS (VPS) completada.")
                    else:
                        results.append("⚠️ Rsync IONOS terminó con advertencias.")

                    # 4. Set remote permissions
                    perm_args = [
                        ssh_bin, "-i", ssh_key, "-o", "StrictHostKeyChecking=no",
                        "root@jreyes13.net",
                        "find /var/www/vhosts/jreyes13.net/wine3ai -type f -exec chmod 644 {} + && "
                        "find /var/www/vhosts/jreyes13.net/wine3ai -type d -exec chmod 755 {} + && "
                        "chown -R jreyes169:psaserv /var/www/vhosts/jreyes13.net/wine3ai/",
                    ]
                    subprocess.run(perm_args, capture_output=True, text=True, encoding="utf-8", errors="replace", env=sub_env)
                    results.append("✓ Permisos web (644/755) aplicados.")
                else:
                    results.append("ℹ Despliegue IONOS omitido en este equipo (requiere rsync y clave ~/.ssh/id_ionos_vps).")

                self._send_json({
                    "ok": True,
                    "msg": " | ".join(results),
                    "details": deploy_details
                })
            except Exception as e:
                self._send_json({"ok": False, "msg": f"Error durante la sincronización: {e}"})

        else:
            self.send_error(404, "Not Found")

HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="es" class="dark">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>LM Studio Orchestrator — WINE³ai · ST3LLA · TRISAT</title>
  <link rel="icon" type="image/svg+xml" href="/favicon.svg">
  <script src="https://cdn.tailwindcss.com"></script>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link href="https://fonts.googleapis.com/css2?family=Cinzel:wght@600;800&family=JetBrains+Mono:wght@400;600;700&family=Plus+Jakarta+Sans:wght@400;600;700&display=swap" rel="stylesheet">
  <style>
    body { font-family: 'Plus Jakarta Sans', sans-serif; background-color: #0b0d13; color: #e2e8f0; }
    .font-serif-wine { font-family: 'Cinzel', serif; }
    .font-mono { font-family: 'JetBrains Mono', monospace; }
  </style>
</head>
<body class="min-h-screen p-3 sm:p-5 flex flex-col items-center">

  <div class="max-w-[1600px] w-full space-y-5">
    
    <!-- Top Bar with Global LM Studio Hub Branding -->
    <header class="flex flex-col xl:flex-row xl:items-center justify-between gap-4 px-6 py-5 rounded-3xl bg-[#12141c] border border-white/10 shadow-xl relative overflow-hidden">
      <!-- Glow ambient accent -->
      <div class="absolute -top-24 -left-24 w-64 h-64 bg-purple-600/10 rounded-full blur-3xl pointer-events-none"></div>
      <div class="absolute -bottom-24 -right-24 w-64 h-64 bg-cyan-600/10 rounded-full blur-3xl pointer-events-none"></div>

      <div class="flex items-center gap-4 relative z-10">
        <!-- Glowing Neural Icon -->
        <div class="w-12 h-12 rounded-2xl bg-gradient-to-br from-purple-500/20 via-pink-500/20 to-cyan-500/20 border border-white/15 flex items-center justify-center p-2 shadow-inner shrink-0">
          <svg class="w-full h-full" viewBox="0 0 32 32">
            <defs>
              <linearGradient id="hdr_g" x1="0%" y1="0%" x2="100%" y2="100%">
                <stop offset="0%" stop-color="#a855f7"/>
                <stop offset="50%" stop-color="#ec4899"/>
                <stop offset="100%" stop-color="#06b6d4"/>
              </linearGradient>
            </defs>
            <path d="M16 6 L25 11 L25 21 L16 26 L7 21 L7 11 Z" fill="none" stroke="url(#hdr_g)" stroke-width="2"/>
            <circle cx="16" cy="16" r="3.2" fill="url(#hdr_g)"/>
            <line x1="16" y1="6" x2="16" y2="12.8" stroke="#a855f7" stroke-width="1.4"/>
            <line x1="25" y1="11" x2="18.8" y2="14.6" stroke="#ec4899" stroke-width="1.4"/>
            <line x1="25" y1="21" x2="18.8" y2="17.4" stroke="#ec4899" stroke-width="1.4"/>
            <line x1="16" y1="26" x2="16" y2="19.2" stroke="#06b6d4" stroke-width="1.4"/>
            <line x1="7" y1="21" x2="13.2" y2="17.4" stroke="#06b6d4" stroke-width="1.4"/>
            <line x1="7" y1="11" x2="13.2" y2="14.6" stroke="#a855f7" stroke-width="1.4"/>
          </svg>
        </div>
        <div>
          <div class="flex items-center gap-2">
            <h1 class="text-2xl font-bold font-mono tracking-tight text-white">
              LM STUDIO <span class="bg-gradient-to-r from-purple-400 via-pink-400 to-cyan-400 bg-clip-text text-transparent font-black">ORCHESTRATOR</span>
            </h1>
            <span class="text-[10px] font-mono px-2 py-0.5 rounded-full bg-white/10 text-slate-300 border border-white/10">v2.5 Multi-Project</span>
          </div>
          <p class="text-xs text-slate-400 font-mono mt-0.5">
            Clúster Central de Inferencia Offline · <span class="text-amber-300 font-semibold">WINE³ai</span> · <span class="text-purple-300 font-semibold">ST3LLA</span> · <span class="text-cyan-300 font-semibold">TRISAT</span>
          </p>
        </div>
      </div>

      <!-- Live Readiness Badges -->
      <div class="flex flex-wrap items-center gap-2.5 text-xs font-mono relative z-10 shrink-0">
        <!-- Active Host Badge -->
        <div id="host-badge" onclick="switchProject('cluster')" class="cursor-pointer flex items-center gap-2 px-3 py-2 rounded-2xl bg-white/5 hover:bg-white/10 border border-white/10 transition-colors whitespace-nowrap" title="Clic para cambiar nodo de cálculo">
          <span class="text-slate-400">Host:</span>
          <span id="host-text" class="text-cyan-300 font-bold">127.0.0.1:1234</span>
        </div>

        <!-- LM Studio Ready Badge -->
        <div id="lm-studio-badge" class="flex items-center gap-2 px-3.5 py-2 rounded-2xl bg-white/5 border border-white/10 transition-colors whitespace-nowrap">
          <span class="w-2.5 h-2.5 rounded-full bg-slate-500 shrink-0" id="lm-dot"></span>
          <span id="lm-text" class="text-slate-300">Verificando LM Studio...</span>
        </div>

        <!-- System Clock -->
        <div class="px-3 py-2 rounded-2xl bg-white/5 border border-white/10 text-slate-400 hidden sm:block whitespace-nowrap" id="system-clock">
          --:--:--
        </div>
      </div>
    </header>

    <!-- Multi-Project Segmented Navigation Bar -->
    <nav class="flex flex-wrap items-center justify-between gap-3 p-2 rounded-2xl bg-[#12141c] border border-white/10 shadow-lg">
      <div class="flex flex-wrap items-center gap-2 text-xs font-mono">
        <button onclick="switchProject('wine3ai')" id="nav-btn-wine3ai" class="flex items-center gap-2 px-4 py-2 rounded-xl bg-amber-500/20 text-amber-300 border border-amber-500/40 font-bold transition-all shadow-sm">
          <span>🍷</span> WINE³ai
        </button>
        <button onclick="switchProject('stella')" id="nav-btn-stella" class="flex items-center gap-2 px-4 py-2 rounded-xl bg-white/5 text-slate-400 hover:text-white border border-white/10 transition-all">
          <span>🛰️</span> ST3LLA
        </button>
        <button onclick="switchProject('trisat')" id="nav-btn-trisat" class="flex items-center gap-2 px-4 py-2 rounded-xl bg-white/5 text-slate-400 hover:text-white border border-white/10 transition-all">
          <span>🌐</span> TRISAT
        </button>
        <button onclick="switchProject('cluster')" id="nav-btn-cluster" class="flex items-center gap-2 px-4 py-2 rounded-xl bg-white/5 text-slate-400 hover:text-white border border-white/10 transition-all">
          <span>⚙️</span> Clúster LM Studio
        </button>
      </div>

      <div class="flex items-center gap-2 text-[11px] font-mono text-slate-400 px-3 py-1 rounded-xl bg-black/40 border border-white/5">
        <span class="w-2 h-2 rounded-full bg-emerald-400 animate-pulse"></span>
        <span>Puerto: <strong class="text-white">3169</strong></span>
      </div>
    </nav>

    <!-- ===================================================================== -->
    <!-- VIEW 1: WINE³ai (Vitivinicultura, Mapas, Ampelografía y Fichas)       -->
    <!-- ===================================================================== -->
    <div id="view-wine3ai" class="space-y-6">

    <!-- Progress & Queue Overview Banner -->
    <div class="p-5 rounded-2xl bg-gradient-to-r from-[#171a26] via-[#1a121e] to-[#12141c] border border-white/10 shadow-lg">
      <div class="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3 mb-3">
        <div>
          <span class="text-xs font-mono uppercase tracking-wider text-amber-400 font-bold">📊 Estado Global del Catálogo Ampliado (1.450 Fichas)</span>
          <h3 class="text-lg font-bold text-white mt-0.5">Progreso de Inferencia Local: <span id="global-percent" class="text-amber-300 font-mono">--%</span></h3>
        </div>
        <div class="flex items-center gap-2">
          <span class="text-xs font-mono text-slate-400">Restan por generar:</span>
          <span id="global-pending" class="px-2.5 py-1 rounded-lg bg-amber-500/20 text-amber-300 font-mono font-bold text-sm border border-amber-500/30">-- fichas</span>
        </div>
      </div>
      <div class="w-full bg-black/50 rounded-full h-3 p-0.5 border border-white/10">
        <div id="global-bar" class="bg-gradient-to-r from-amber-500 via-rose-500 to-emerald-400 h-2 rounded-full transition-all duration-500" style="width: 0%"></div>
      </div>
    </div>

    <!-- Stats Counter Bar -->
    <div class="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3 font-mono">
      <div class="p-4 rounded-2xl bg-[#12141c]/80 border border-white/10">
        <div class="flex items-center justify-between text-[10px] text-slate-400 uppercase tracking-wider mb-1">
          <span>📚 WINEp3dIA</span>
          <span id="stat-articles-badge" class="text-emerald-400 font-bold">100%</span>
        </div>
        <div class="text-xl sm:text-2xl font-bold text-amber-300"><span id="stat-articles">--</span> <span class="text-xs font-normal text-slate-500">/ 400</span></div>
        <div class="text-[9px] text-slate-400 mt-0.5" id="stat-articles-sub">Meta completada</div>
      </div>
      <div class="p-4 rounded-2xl bg-[#12141c]/80 border border-white/10">
        <div class="flex items-center justify-between text-[10px] text-slate-400 uppercase tracking-wider mb-1">
          <span>🎴 Flashcards</span>
          <span id="stat-cards-badge" class="text-amber-400 font-bold">--%</span>
        </div>
        <div class="text-xl sm:text-2xl font-bold text-purple-300"><span id="stat-cards">--</span> <span class="text-xs font-normal text-slate-500">/ 550</span></div>
        <div class="text-[9px] text-slate-400 mt-0.5" id="stat-cards-sub">Quedan -- pendientes</div>
      </div>
      <div class="p-4 rounded-2xl bg-[#12141c]/80 border border-white/10">
        <div class="flex items-center justify-between text-[10px] text-slate-400 uppercase tracking-wider mb-1">
          <span>🍇 Uvas</span>
          <span id="stat-grapes-badge" class="text-rose-400 font-bold">--%</span>
        </div>
        <div class="text-xl sm:text-2xl font-bold text-rose-300"><span id="stat-grapes">--</span> <span class="text-xs font-normal text-slate-500">/ 500</span></div>
        <div class="text-[9px] text-slate-400 mt-0.5" id="stat-grapes-sub">Quedan -- pendientes</div>
      </div>
      <div class="p-4 rounded-2xl bg-[#12141c]/80 border border-white/10">
        <div class="flex items-center justify-between text-[10px] text-slate-400 uppercase tracking-wider mb-1">
          <span>👑 Productores</span>
          <span id="stat-producers-badge" class="text-amber-400 font-bold">Fase 2</span>
        </div>
        <div class="text-xl sm:text-2xl font-bold text-yellow-300"><span id="stat-producers">0</span> <span class="text-xs font-normal text-slate-500">/ 120</span></div>
        <div class="text-[9px] text-slate-400 mt-0.5" id="stat-producers-sub">Hall of Fame</div>
      </div>
      <div class="p-4 rounded-2xl bg-[#12141c]/80 border border-white/10">
        <div class="flex items-center justify-between text-[10px] text-slate-400 uppercase tracking-wider mb-1">
          <span>🗺️ Auditoría</span>
          <span class="text-slate-500">Pliegos</span>
        </div>
        <div class="text-xl sm:text-2xl font-bold text-emerald-300" id="stat-audit">--</div>
        <div class="text-[9px] text-slate-500 mt-0.5">Incidencias GeoJSON</div>
      </div>
      <div class="p-4 rounded-2xl bg-[#12141c]/80 border border-white/10">
        <div class="flex items-center justify-between text-[10px] text-slate-400 uppercase tracking-wider mb-1">
          <span>🛠️ Subsanadas</span>
          <span id="stat-corrected-badge" class="text-cyan-400 font-bold">Terruño</span>
        </div>
        <div class="text-xl sm:text-2xl font-bold text-cyan-300"><span id="stat-corrected">0</span> <span class="text-xs font-normal text-slate-500">/ 677</span></div>
        <div class="text-[9px] text-slate-400 mt-0.5">Regiones Corregidas</div>
      </div>
    </div>

    <!-- Alert Banner when LM Studio is disconnected -->
    <div id="lm-alert-banner" class="hidden p-4 rounded-2xl bg-rose-950/40 border border-rose-500/50 text-rose-200 text-xs font-mono flex items-center justify-between">
      <div class="flex items-center gap-2">
        <span class="text-lg">⚠️</span>
        <span><strong>LM Studio no está activo en http://127.0.0.1:1234.</strong> Inicia la aplicación LM Studio y carga el modelo <code class="bg-black/50 px-1 py-0.5 rounded text-amber-300">qwen/qwen3.5-9b</code> para arrancar los procesos.</span>
      </div>
      <button onclick="fetchStatus()" class="px-2.5 py-1 rounded-lg bg-rose-900/60 hover:bg-rose-800 text-white transition-colors">Reintentar</button>
    </div>

    <!-- Action Boxes Grid -->
    <div class="grid grid-cols-1 md:grid-cols-2 gap-6">
      
      <!-- Box 1: Generador de Fichas (WINEp3dIA & Flashcards) -->
      <div class="p-6 rounded-3xl bg-[#12141c] border border-white/10 shadow-lg space-y-4">
        <div class="flex items-center justify-between border-b border-white/10 pb-3">
          <div class="flex items-center gap-2.5">
            <span class="text-xl">🍷</span>
            <h2 class="text-base font-bold font-serif-wine text-white">Generador de Fichas</h2>
          </div>
          <span id="worker-status-badge" class="text-xs font-mono px-2.5 py-0.5 rounded-full bg-slate-800 text-slate-400 border border-white/10">
            ⚪ Detenido
          </span>
        </div>

        <div>
          <label class="block text-xs font-mono text-slate-400 mb-1.5">Programación y Límite de Tiempo:</label>
          <select id="worker-preset" onchange="toggleCustomTime()" class="w-full px-3.5 py-2.5 rounded-xl bg-black/50 border border-white/15 text-white font-mono text-xs focus:outline-none focus:border-amber-400">
            <option value="end_1615" selected>💼 Hasta las 16:15 (Jornada laboral)</option>
            <option value="end_0645">🌙 Hasta las 06:45 (Overnight nocturno)</option>
            <option value="indefinite">♾️ Modo Indefinido (Hasta pulsar Detener)</option>
            <option value="hours_1">⏱️ 1 Hora (Prueba rápida)</option>
            <option value="hours_3">⏱️ 3 Horas (Sesión estándar)</option>
            <option value="hours_5">⏱️ 5 Horas (Sesión extendida)</option>
            <option value="hours_8">⏱️ 8 Horas continuas</option>
            <option value="custom">🕒 Hora personalizada (HH:MM)...</option>
          </select>
          <input type="text" id="custom-time-input" placeholder="Ej: 19:45" class="hidden mt-2 w-full px-3.5 py-2 rounded-xl bg-black/50 border border-white/15 text-white font-mono text-xs focus:outline-none focus:border-amber-400">
        </div>

        <div class="flex items-center gap-3 pt-2">
          <button id="btn-worker-start" onclick="startWorker()" class="flex-1 py-3 px-4 rounded-xl bg-amber-500 hover:bg-amber-400 text-black font-mono text-xs font-bold transition-all shadow-lg flex items-center justify-center gap-2 active:scale-95">
            <span>▶</span> Iniciar Generador
          </button>
          <button id="btn-worker-stop" onclick="stopWorker()" class="py-3 px-5 rounded-xl bg-red-950 hover:bg-red-900 text-red-200 border border-red-800/50 font-mono text-xs font-semibold transition-all flex items-center justify-center gap-2 active:scale-95 disabled:opacity-30" disabled>
            <span>⏹</span> Detener
          </button>
        </div>
        <p class="text-[11px] text-slate-500 font-mono">
          * Salta automáticamente temas completados. Genera WINEp3dIA, CMS, ASI y Uvas con 0 tokens externos.
        </p>
      </div>

      <!-- Box 2: Auditor de Mapas y Pliegos con LM Studio -->
      <div class="p-6 rounded-3xl bg-[#12141c] border border-white/10 shadow-lg space-y-4">
        <div class="flex items-center justify-between border-b border-white/10 pb-3">
          <div class="flex items-center gap-2.5">
            <span class="text-xl">🗺️</span>
            <h2 class="text-base font-bold font-serif-wine text-white">Auditor de Mapas Vitícolas</h2>
          </div>
          <span id="auditor-status-badge" class="text-xs font-mono px-2.5 py-0.5 rounded-full bg-slate-800 text-slate-400 border border-white/10">
            ⚪ Detenido
          </span>
        </div>

        <div class="grid grid-cols-2 gap-3">
          <div>
            <label class="block text-xs font-mono text-slate-400 mb-1.5">Modo de Auditoría:</label>
            <select id="auditor-mode" class="w-full px-3 py-2 rounded-xl bg-black/50 border border-white/15 text-white font-mono text-xs focus:outline-none focus:border-amber-400">
              <option value="spain_mapa" selected>🇪🇸 España vs MAPA Oficial</option>
              <option value="full">🌍 Mundial Completo (Full AI)</option>
              <option value="pliegos">📄 Pliegos de Condiciones</option>
            </select>
          </div>
          <div>
            <label class="block text-xs font-mono text-slate-400 mb-1.5">Límite de Regiones:</label>
            <select id="auditor-limit" class="w-full px-3 py-2 rounded-xl bg-black/50 border border-white/15 text-white font-mono text-xs focus:outline-none focus:border-amber-400">
              <option value="0" selected>♾️ Indefinido (todas)</option>
              <option value="10">10 Regiones</option>
              <option value="25">25 Regiones</option>
              <option value="50">50 Regiones</option>
            </select>
          </div>
        </div>

        <div class="flex items-center gap-3 pt-2">
          <button id="btn-auditor-start" onclick="startAuditor()" class="flex-1 py-3 px-4 rounded-xl bg-emerald-500 hover:bg-emerald-400 text-black font-mono text-xs font-bold transition-all shadow-lg flex items-center justify-center gap-2 active:scale-95">
            <span>▶</span> Iniciar Auditoría
          </button>
          <button id="btn-auditor-stop" onclick="stopAuditor()" class="py-3 px-5 rounded-xl bg-red-950 hover:bg-red-900 text-red-200 border border-red-800/50 font-mono text-xs font-semibold transition-all flex items-center justify-center gap-2 active:scale-95 disabled:opacity-30" disabled>
            <span>⏹</span> Detener
          </button>
        </div>
        <p class="text-[11px] text-slate-500 font-mono">
          * Analiza polígonos GeoJSON, municipios y pliegos. Guarda estado en <code>reports/audit_state.json</code>.
        </p>
      </div>

      <!-- Box 3: Generador de Productores Míticos (Fase 2) -->
      <div class="p-6 rounded-3xl bg-[#12141c] border border-white/10 shadow-lg space-y-4">
        <div class="flex items-center justify-between border-b border-white/10 pb-3">
          <div class="flex items-center gap-2.5">
            <span class="text-xl">👑</span>
            <h2 class="text-base font-bold font-serif-wine text-white">Productores Míticos (Hall of Fame)</h2>
          </div>
          <span id="producers-status-badge" class="text-xs font-mono px-2.5 py-0.5 rounded-full bg-slate-800 text-slate-400 border border-white/10">
            ⚪ Detenido
          </span>
        </div>

        <div>
          <label class="block text-xs font-mono text-slate-400 mb-1.5">Programación y Límite de Tiempo:</label>
          <select id="producers-preset" onchange="toggleCustomProducersTime()" class="w-full px-3.5 py-2.5 rounded-xl bg-black/50 border border-white/15 text-white font-mono text-xs focus:outline-none focus:border-amber-400">
            <option value="end_1615" selected>💼 Hasta las 16:15 (Jornada laboral)</option>
            <option value="end_0645">🌙 Hasta las 06:45 (Overnight nocturno)</option>
            <option value="indefinite">♾️ Modo Indefinido (Hasta pulsar Detener)</option>
            <option value="hours_1">⏱️ 1 Hora (Prueba rápida)</option>
            <option value="hours_3">⏱️ 3 Horas (Sesión estándar)</option>
            <option value="hours_5">⏱️ 5 Horas (Sesión extendida)</option>
            <option value="custom">🕒 Hora personalizada (HH:MM)...</option>
          </select>
          <input type="text" id="custom-producers-time" placeholder="Ej: 19:45" class="hidden mt-2 w-full px-3.5 py-2 rounded-xl bg-black/50 border border-white/15 text-white font-mono text-xs focus:outline-none focus:border-amber-400">
        </div>

        <div class="flex items-center gap-3 pt-2">
          <button id="btn-producers-start" onclick="startProducers()" class="flex-1 py-3 px-4 rounded-xl bg-gradient-to-r from-amber-500 to-yellow-500 hover:from-amber-400 hover:to-yellow-400 text-black font-mono text-xs font-bold transition-all shadow-lg flex items-center justify-center gap-2 active:scale-95">
            <span>▶</span> Iniciar Productores
          </button>
          <button id="btn-producers-stop" onclick="stopProducers()" class="py-3 px-5 rounded-xl bg-red-950 hover:bg-red-900 text-red-200 border border-red-800/50 font-mono text-xs font-semibold transition-all flex items-center justify-center gap-2 active:scale-95 disabled:opacity-30" disabled>
            <span>⏹</span> Detener
          </button>
        </div>
        <p class="text-[11px] text-slate-500 font-mono">
          * Genera 120 bodegas míticas mundiales y flashcards inversas (Productor ↔ Gran Cru / Cuvée).
        </p>
      </div>

      <!-- Box 4: Subsanador de Mapas & Terruños (LM Studio) -->
      <div class="p-6 rounded-3xl bg-[#12141c] border border-white/10 shadow-lg space-y-4">
        <div class="flex items-center justify-between border-b border-white/10 pb-3">
          <div class="flex items-center gap-2.5">
            <span class="text-xl">🛠️</span>
            <h2 class="text-base font-bold font-serif-wine text-white">Subsanador de Mapas & Terruños</h2>
          </div>
          <span id="corrector-status-badge" class="text-xs font-mono px-2.5 py-0.5 rounded-full bg-slate-800 text-slate-400 border border-white/10">
            ⚪ Detenido
          </span>
        </div>

        <div class="grid grid-cols-2 gap-3">
          <div>
            <label class="block text-xs font-mono text-slate-400 mb-1.5">Filtro de País:</label>
            <select id="corrector-country" class="w-full px-3 py-2 rounded-xl bg-black/50 border border-white/15 text-white font-mono text-xs focus:outline-none focus:border-amber-400">
              <option value="Spain" selected>🇪🇸 España (DOP / IGP / Pagos)</option>
              <option value="">🌍 Todos los Países</option>
            </select>
          </div>
          <div>
            <label class="block text-xs font-mono text-slate-400 mb-1.5">Tiempo Límite:</label>
            <select id="corrector-preset" class="w-full px-3 py-2 rounded-xl bg-black/50 border border-white/15 text-white font-mono text-xs focus:outline-none focus:border-amber-400">
              <option value="end_1615" selected>💼 Hasta 16:15</option>
              <option value="indefinite">♾️ Indefinido</option>
              <option value="hours_1">⏱️ 1 Hora</option>
              <option value="hours_3">⏱️ 3 Horas</option>
            </select>
          </div>
        </div>

        <div class="flex items-center gap-3 pt-2">
          <button id="btn-corrector-start" onclick="startCorrector()" class="flex-1 py-3 px-4 rounded-xl bg-gradient-to-r from-cyan-500 to-blue-500 hover:from-cyan-400 hover:to-blue-400 text-black font-mono text-xs font-bold transition-all shadow-lg flex items-center justify-center gap-2 active:scale-95">
            <span>▶</span> Iniciar Subsanación
          </button>
          <button id="btn-corrector-stop" onclick="stopCorrector()" class="py-3 px-5 rounded-xl bg-red-950 hover:bg-red-900 text-red-200 border border-red-800/50 font-mono text-xs font-semibold transition-all flex items-center justify-center gap-2 active:scale-95 disabled:opacity-30" disabled>
            <span>⏹</span> Detener
          </button>
        </div>
        <p class="text-[11px] text-slate-500 font-mono">
          * Extrae municipios canónicos, variedades y suelos para corregir las 677 regiones auditadas.
        </p>
      </div>

      <!-- Box 5: Radar Santi Rivas — Club Esquire Drinks (Sugerencias Curiosas) -->
      <div class="md:col-span-2 p-6 rounded-3xl bg-gradient-to-r from-[#17121b] via-[#1a131f] to-[#12141c] border border-pink-500/25 shadow-lg space-y-4">
        <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-2 border-b border-white/10 pb-3">
          <div class="flex items-center gap-2.5">
            <span class="text-xl">🍷</span>
            <div>
              <h2 class="text-base font-bold font-serif-wine text-white">Radar Santi Rivas — Club Esquire Drinks</h2>
              <p class="text-[11px] font-mono text-slate-400">
                Extrae recomendaciones semanales fuera de lo clásico (acumulativo por entrega: <span id="esquire-stats-text" class="text-pink-300 font-bold">0 / 76 entregas · 0 vinos</span>)
              </p>
            </div>
          </div>
          <span id="esquire-status-badge" class="text-xs font-mono px-2.5 py-0.5 rounded-full bg-slate-800 text-slate-400 border border-white/10 self-start sm:self-center">
            ⚪ Detenido
          </span>
        </div>

        <div class="grid grid-cols-1 sm:grid-cols-3 gap-3 items-end">
          <div>
            <label class="block text-xs font-mono text-slate-400 mb-1.5">Modo / Alcance:</label>
            <select id="esquire-preset" class="w-full px-3 py-2.5 rounded-xl bg-black/50 border border-white/15 text-white font-mono text-xs focus:outline-none focus:border-pink-400">
              <option value="indefinite" selected>♾️ Procesar todas las entregas pendientes</option>
              <option value="limit_5">🧪 Prueba rápida (5 entregas)</option>
              <option value="hours_1">⏱️ 1 Hora</option>
              <option value="end_1615">💼 Hasta las 16:15</option>
            </select>
          </div>
          <label class="flex items-center gap-2.5 px-3.5 py-2.5 rounded-xl bg-black/40 border border-white/10 text-xs font-mono text-slate-300 cursor-pointer hover:border-pink-400/40">
            <input type="checkbox" id="esquire-sync-gmail" class="rounded accent-pink-500">
            <span>Sincronizar nuevos correos de Gmail</span>
          </label>
          <div class="flex items-center gap-3">
            <button id="btn-esquire-start" onclick="startEsquire()" class="flex-1 py-2.5 px-4 rounded-xl bg-gradient-to-r from-pink-500 to-rose-500 hover:from-pink-400 hover:to-rose-400 text-white font-mono text-xs font-bold transition-all shadow-lg flex items-center justify-center gap-2 active:scale-95">
              <span>▶</span> Extraer Vinos
            </button>
            <button id="btn-esquire-stop" onclick="stopEsquire()" class="py-2.5 px-5 rounded-xl bg-red-950 hover:bg-red-900 text-red-200 border border-red-800/50 font-mono text-xs font-semibold transition-all flex items-center justify-center gap-2 active:scale-95 disabled:opacity-30" disabled>
              <span>⏹</span> Detener
            </button>
          </div>
        </div>
      </div>

    </div>

    <!-- Master Synchronization Bar (Compile + Git + IONOS) -->
    <div class="p-6 rounded-3xl bg-gradient-to-r from-purple-950/30 via-[#131622] to-indigo-950/30 border border-purple-500/30 shadow-xl space-y-4">
      <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h2 class="text-base font-bold font-serif-wine text-white flex items-center gap-2">
            <span>🚀</span> Sincronización Total con 1 Clic (Producción)
          </h2>
          <p class="text-xs text-slate-400 font-mono mt-0.5">
            Compila los datos generados, registra commit en Git y sincroniza en caliente con el VPS de IONOS.
          </p>
        </div>

        <button onclick="syncAllProduction()" id="btn-sync-all" class="px-6 py-3 rounded-2xl bg-gradient-to-r from-purple-600 to-indigo-600 hover:from-purple-500 hover:to-indigo-500 text-white font-mono text-xs font-bold shadow-lg transition-transform active:scale-95 shrink-0 flex items-center gap-2">
          <span>🚀</span> Sincronizar con GitHub y Servidor IONOS
        </button>
      </div>

      <div id="sync-feedback" class="hidden p-3.5 rounded-xl bg-black/60 border border-white/10 text-xs font-mono text-amber-300"></div>
    </div>

    <!-- Dual Live Console Log Viewer -->
    <div class="p-6 rounded-3xl bg-[#12141c] border border-white/10 shadow-lg space-y-3">
      <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-2 border-b border-white/10 pb-3">
        <!-- Log Selector Tabs -->
        <div class="flex flex-wrap items-center gap-2 text-xs font-mono">
          <button id="tab-log-worker" onclick="switchLogTab('worker')" class="px-3.5 py-1.5 rounded-xl bg-amber-500/20 text-amber-300 border border-amber-500/40 font-bold transition-all">
            🍷 Fichas Catálogo
          </button>
          <button id="tab-log-auditor" onclick="switchLogTab('auditor')" class="px-3.5 py-1.5 rounded-xl bg-white/5 text-slate-400 hover:text-white border border-white/10 transition-all">
            🗺️ Auditoría
          </button>
          <button id="tab-log-producers" onclick="switchLogTab('producers')" class="px-3.5 py-1.5 rounded-xl bg-white/5 text-slate-400 hover:text-white border border-white/10 transition-all">
            👑 Productores Míticos
          </button>
          <button id="tab-log-corrector" onclick="switchLogTab('corrector')" class="px-3.5 py-1.5 rounded-xl bg-white/5 text-slate-400 hover:text-white border border-white/10 transition-all">
            🛠️ Subsanador Mapas
          </button>
          <button id="tab-log-esquire" onclick="switchLogTab('esquire')" class="px-3.5 py-1.5 rounded-xl bg-white/5 text-slate-400 hover:text-white border border-white/10 transition-all">
            🍷 Esquire Drinks
          </button>
        </div>

        <div class="flex items-center gap-2">
          <button onclick="refreshLogs()" class="text-xs font-mono text-slate-400 hover:text-white px-2.5 py-1 rounded-lg bg-white/5 border border-white/10">
            🔄 Refrescar
          </button>
          <button onclick="viewMarkdownReport()" class="text-xs font-mono text-amber-300 hover:text-amber-200 px-2.5 py-1 rounded-lg bg-amber-500/10 border border-amber-500/30">
            📄 Ver Informe Auditoría
          </button>
          <button onclick="viewFindingsModal()" class="text-xs font-mono text-emerald-300 hover:text-emerald-200 px-2.5 py-1 rounded-lg bg-emerald-500/10 border border-emerald-500/30 font-bold">
            🔍 Explorar 1.069 Hallazgos
          </button>
        </div>
      </div>

      <pre id="log-console" class="w-full p-4 rounded-2xl bg-black/70 border border-white/10 text-[11px] font-mono text-slate-300 overflow-x-auto max-h-72 overflow-y-auto leading-relaxed">Cargando registros...</pre>
    </div>

  </div>

  <!-- ===================================================================== -->
  <!-- VIEW 2: ST3LLA (Copernicus Sentinel-2 & PNOA Multi-spectral)         -->
  <!-- ===================================================================== -->
  <div id="view-stella" class="hidden space-y-6">
    <div class="p-6 rounded-3xl bg-gradient-to-r from-emerald-950/40 via-[#131b18] to-[#12141c] border border-emerald-500/30 shadow-xl space-y-3">
      <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div class="flex items-center gap-3">
          <div class="w-12 h-12 rounded-2xl bg-emerald-500/20 border border-emerald-500/40 flex items-center justify-center text-2xl shadow-inner">
            🛰️
          </div>
          <div>
            <div class="flex items-center gap-2">
              <h2 class="text-xl font-bold font-mono text-white tracking-wide">
                ST3LLA — Earth Observation & Sentinel-2 L2A
              </h2>
              <span class="text-[10px] font-mono px-2 py-0.5 rounded-full bg-emerald-500/20 text-emerald-300 border border-emerald-500/30">Copernicus Hub</span>
            </div>
            <p class="text-xs text-slate-400 font-mono mt-0.5">
              Teledetección multiespectral 10m/20m · Desmezclado sub-píxel calibrado con ortofoto PNOA 0.25m
            </p>
          </div>
        </div>
        <div class="flex items-center gap-2 text-xs font-mono">
          <span class="px-3 py-1.5 rounded-xl bg-black/50 border border-white/10 text-emerald-300">
            📍 Fuentecén (Ribera del Duero) · 41°37'N 3°52'W
          </span>
        </div>
      </div>
    </div>

    <!-- Quick Stats Grid ST3LLA -->
    <div class="grid grid-cols-2 sm:grid-cols-4 gap-3 font-mono">
      <div class="p-4 rounded-2xl bg-[#12141c]/80 border border-white/10">
        <div class="text-[10px] text-slate-400 mb-1">CONSTELACIÓN</div>
        <div class="text-lg font-bold text-white">Sentinel-2A / 2B</div>
        <div class="text-[10px] text-emerald-400 mt-1">MSI 13 Bandas (VNIR/SWIR)</div>
      </div>
      <div class="p-4 rounded-2xl bg-[#12141c]/80 border border-white/10">
        <div class="text-[10px] text-slate-400 mb-1">GROUND TRUTH</div>
        <div class="text-lg font-bold text-emerald-300">PNOA 0.25m</div>
        <div class="text-[10px] text-slate-400 mt-1">IGN España Ortofotografía</div>
      </div>
      <div class="p-4 rounded-2xl bg-[#12141c]/80 border border-white/10">
        <div class="text-[10px] text-slate-400 mb-1">ÍNDICES ESPECTRALES</div>
        <div class="text-lg font-bold text-cyan-300">NDVI · NDRE · NDWI</div>
        <div class="text-[10px] text-slate-400 mt-1">Vigor, clorofila y estrés</div>
      </div>
      <div class="p-4 rounded-2xl bg-[#12141c]/80 border border-white/10">
        <div class="text-[10px] text-slate-400 mb-1">MOTOR IA LOCAL</div>
        <div class="text-lg font-bold text-purple-300">LM Studio Qwen</div>
        <div class="text-[10px] text-purple-400 mt-1">Inferencia offline 0 €</div>
      </div>
    </div>

    <!-- Interactive Inference Tool ST3LLA -->
    <div class="grid grid-cols-1 lg:grid-cols-2 gap-6">
      <div class="p-6 rounded-3xl bg-[#12141c] border border-white/10 shadow-lg space-y-4">
        <div class="flex items-center justify-between border-b border-white/10 pb-3">
          <div class="flex items-center gap-2">
            <span class="text-xl">🌿</span>
            <h3 class="text-base font-bold text-white font-mono">Diagnóstico Vegetativo & Estrés Hídrico</h3>
          </div>
          <span class="text-xs font-mono px-2 py-0.5 rounded-full bg-emerald-950/60 text-emerald-300 border border-emerald-800/40">Inferencia Offline</span>
        </div>

        <div class="space-y-3 text-xs font-mono">
          <div>
            <label class="block text-slate-400 mb-1.5">Sector / Viñedo de Referencia:</label>
            <select id="stella-parcel" class="w-full px-3.5 py-2.5 rounded-xl bg-black/50 border border-white/15 text-white focus:outline-none focus:border-emerald-400">
              <option value="Fuentecén (Burgos) - Parcela Pago Valderrobles - Tempranillo 45 años, suelo franco-arcilloso con caliza activa, altitud 830m">🍇 Fuentecén — Parcela Pago Valderrobles (Tempranillo 45a)</option>
              <option value="Roa de Duero - Terraza Cuaternaria del Duero - Tinta del País, suelo cascajoso drenante, altitud 800m">🍇 Roa de Duero — Terraza Cuaternaria (Cascajo aluvial)</option>
              <option value="Pesquera de Duero - Ladera Norte - Tinto Fino, ladera calcárea 850m con exposición solana">🍇 Pesquera de Duero — Ladera Norte Calcárea</option>
            </select>
          </div>

          <div class="grid grid-cols-2 gap-3">
            <div>
              <label class="block text-slate-400 mb-1.5">Valores Teledetección:</label>
              <input type="text" id="stella-indices" value="NDVI: 0.68, NDRE: 0.42, NDWI: -0.15, SAVI: 0.54" class="w-full px-3 py-2 rounded-xl bg-black/50 border border-white/15 text-emerald-300 focus:outline-none focus:border-emerald-400 text-xs font-mono">
            </div>
            <div>
              <label class="block text-slate-400 mb-1.5">Fecha Gránulo Sentinel-2:</label>
              <select id="stella-granule" class="w-full px-3 py-2 rounded-xl bg-black/50 border border-white/15 text-white focus:outline-none focus:border-emerald-400">
                <option value="S2A_MSIL2A_20240915T105621_N0511_R094 (Víspera de Vendimia)">2024-09-15 (Maduración final)</option>
                <option value="S2B_MSIL2A_20240722T105829_N0511_R094 (Envero)">2024-07-22 (Envero / Canopia pico)</option>
                <option value="S2A_MSIL2A_20240610T105031_N0511_R094 (Floración)">2024-06-10 (Crecimiento vegetativo)</option>
              </select>
            </div>
          </div>

          <div>
            <label class="block text-slate-400 mb-1.5">Instrucción / Enfoque del Diagnóstico:</label>
            <textarea id="stella-custom-prompt" rows="3" class="w-full p-3 rounded-xl bg-black/50 border border-white/15 text-white placeholder-slate-500 focus:outline-none focus:border-emerald-400 text-xs font-mono" placeholder="Evaluar el estado del dosel foliar, equilibrio hídrico y riesgo de estrés hídrico moderado frente a estrés severo antes de la vendimia...">Evalúa el vigor del canopeo, equilibrio de nitrógeno (NDRE vs NDVI), suficiencia hídrica (NDWI) y recomienda intervenciones vitícolas antes del despalillado o riego deficitario controlado.</textarea>
          </div>

          <button id="btn-stella-run" onclick="runStellaAnalysis()" class="w-full py-3 px-4 rounded-xl bg-emerald-500 hover:bg-emerald-400 text-black font-mono text-xs font-bold transition-all shadow-lg flex items-center justify-center gap-2 active:scale-95">
            <span>▶</span> Ejecutar Diagnóstico Espectral con LM Studio
          </button>
        </div>
      </div>

      <!-- Output Window -->
      <div class="p-6 rounded-3xl bg-[#12141c] border border-white/10 shadow-lg space-y-3 flex flex-col">
        <div class="flex items-center justify-between border-b border-white/10 pb-3">
          <h3 class="text-sm font-bold text-white font-mono flex items-center gap-2">
            <span>📋</span> Dictamen Agronómico y Espectral
          </h3>
          <span id="stella-status" class="text-xs font-mono text-slate-400">Listo</span>
        </div>
        <div id="stella-output" class="flex-1 min-h-[220px] max-h-[380px] overflow-y-auto p-4 rounded-2xl bg-black/70 border border-white/10 text-xs font-mono text-slate-300 leading-relaxed whitespace-pre-wrap">Selecciona los parámetros y pulsa "Ejecutar Diagnóstico Espectral" para que el modelo local de LM Studio analice las bandas multiespectrales y genere el dictamen técnico agronómico.</div>
      </div>
    </div>
  </div>

  <!-- ===================================================================== -->
  <!-- VIEW 3: TRISAT (Galileo OSNMA / E6 HAS Cryptographic Satellites)      -->
  <!-- ===================================================================== -->
  <div id="view-trisat" class="hidden space-y-6">
    <div class="p-6 rounded-3xl bg-gradient-to-r from-cyan-950/40 via-[#121824] to-[#12141c] border border-cyan-500/30 shadow-xl space-y-3">
      <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div class="flex items-center gap-3">
          <div class="w-12 h-12 rounded-2xl bg-cyan-500/20 border border-cyan-500/40 flex items-center justify-center text-2xl shadow-inner">
            🌐
          </div>
          <div>
            <div class="flex items-center gap-2">
              <h2 class="text-xl font-bold font-mono text-white tracking-wide">
                TRISAT — Galileo OSNMA & Anti-Spoofing Telemetry
              </h2>
              <span class="text-[10px] font-mono px-2 py-0.5 rounded-full bg-cyan-500/20 text-cyan-300 border border-cyan-500/30">EUSPA Space Security</span>
            </div>
            <p class="text-xs text-slate-400 font-mono mt-0.5">
              Navegación por satélite autenticada criptográficamente (TESLA / Root ECDSA) · Tri-banda E1B / E5b / E6 HAS
            </p>
          </div>
        </div>
        <div class="flex items-center gap-2 text-xs font-mono">
          <span class="px-3 py-1.5 rounded-xl bg-black/50 border border-white/10 text-cyan-300">
            🛡️ Terminal Criptográfico GNSS Multiplataforma
          </span>
        </div>
      </div>
    </div>

    <!-- Quick Stats Grid TRISAT -->
    <div class="grid grid-cols-2 sm:grid-cols-4 gap-3 font-mono">
      <div class="p-4 rounded-2xl bg-[#12141c]/80 border border-white/10">
        <div class="text-[10px] text-slate-400 mb-1">SISTEMA GNSS</div>
        <div class="text-lg font-bold text-white">Galileo E1 / E5 / E6</div>
        <div class="text-[10px] text-cyan-400 mt-1">E6 HAS (Alta Precisión 20cm)</div>
      </div>
      <div class="p-4 rounded-2xl bg-[#12141c]/80 border border-white/10">
        <div class="text-[10px] text-slate-400 mb-1">CRIPTOGRAFÍA</div>
        <div class="text-lg font-bold text-cyan-300">OSNMA TESLA</div>
        <div class="text-[10px] text-slate-400 mt-1">Cadenas HMAC SHA-256</div>
      </div>
      <div class="p-4 rounded-2xl bg-[#12141c]/80 border border-white/10">
        <div class="text-[10px] text-slate-400 mb-1">PROTECCIÓN</div>
        <div class="text-lg font-bold text-amber-300">Anti-Spoofing / Jamming</div>
        <div class="text-[10px] text-slate-400 mt-1">Análisis de pseudoranges</div>
      </div>
      <div class="p-4 rounded-2xl bg-[#12141c]/80 border border-white/10">
        <div class="text-[10px] text-slate-400 mb-1">CLIENTES SDR</div>
        <div class="text-lg font-bold text-purple-300">macOS / Linux / Win / Mobile</div>
        <div class="text-[10px] text-purple-400 mt-1">Kotlin Multiplatform + C++</div>
      </div>
    </div>

    <!-- Interactive Inference Tool TRISAT -->
    <div class="grid grid-cols-1 lg:grid-cols-2 gap-6">
      <div class="p-6 rounded-3xl bg-[#12141c] border border-white/10 shadow-lg space-y-4">
        <div class="flex items-center justify-between border-b border-white/10 pb-3">
          <div class="flex items-center gap-2">
            <span class="text-xl">🛰️</span>
            <h3 class="text-base font-bold text-white font-mono">Auditor de Telemetría & Detección de Amenazas</h3>
          </div>
          <span class="text-xs font-mono px-2 py-0.5 rounded-full bg-cyan-950/60 text-cyan-300 border border-cyan-800/40">Inferencia Offline</span>
        </div>

        <div class="space-y-3 text-xs font-mono">
          <div>
            <label class="block text-slate-400 mb-1.5">Escenario de Ataque / Condición Satelital:</label>
            <select id="trisat-scenario" class="w-full px-3.5 py-2.5 rounded-xl bg-black/50 border border-white/15 text-white focus:outline-none focus:border-cyan-400">
              <option value="Inyección de Pseudorange falso en E1B (Delta PR > 120m, C/N0 48 dB-Hz anómalo) con fallo de autenticación de tag MAC OSNMA">🚨 Ataque Meaconing / Spoofing selectivo en Galileo E1B</option>
              <option value="Interferencia de banda ancha (Jamming) en L1/E1, caída abrupta de SNR a < 24 dB-Hz con pérdida de fijación RTK">⚠️ Jamming RF en banda E1 / L1 (Caída severa de SNR)</option>
              <option value="Condiciones nominales: 8 satélites Galileo en seguimiento, OSNMA autenticado al 100%, correcciones E6 HAS convergidas">✅ Telemetría Nominal Óptima (OSNMA Verificado + E6 HAS)</option>
            </select>
          </div>

          <div class="grid grid-cols-2 gap-3">
            <div>
              <label class="block text-slate-400 mb-1.5">PRN Satélites Activos:</label>
              <input type="text" id="trisat-prns" value="E01, E03, E08, E12, E24, E26, E31" class="w-full px-3 py-2 rounded-xl bg-black/50 border border-white/15 text-cyan-300 focus:outline-none focus:border-cyan-400 text-xs font-mono">
            </div>
            <div>
              <label class="block text-slate-400 mb-1.5">C/N0 Umbral (dB-Hz):</label>
              <input type="text" id="trisat-cn0" value="34.5 dB-Hz (Nominal: 42-46 dB-Hz)" class="w-full px-3 py-2 rounded-xl bg-black/50 border border-white/15 text-cyan-300 focus:outline-none focus:border-cyan-400 text-xs font-mono">
            </div>
          </div>

          <div>
            <label class="block text-slate-400 mb-1.5">Directiva de Análisis Criptográfico:</label>
            <textarea id="trisat-custom-prompt" rows="3" class="w-full p-3 rounded-xl bg-black/50 border border-white/15 text-white placeholder-slate-500 focus:outline-none focus:border-cyan-400 text-xs font-mono" placeholder="Analizar las anomalías de fase de portadora, consistencia temporal de la raíz TESLA y determinar si la posición reportada es legítima o comprometida...">Analiza la telemetría de pseudorange y autenticación OSNMA. Evalúa el riesgo de falsificación de posición (spoofing), estado de las claves criptográficas TESLA y determina contramedidas inmediatas para la terminal receptora.</textarea>
          </div>

          <button id="btn-trisat-run" onclick="runTrisatAnalysis()" class="w-full py-3 px-4 rounded-xl bg-cyan-500 hover:bg-cyan-400 text-black font-mono text-xs font-bold transition-all shadow-lg flex items-center justify-center gap-2 active:scale-95">
            <span>▶</span> Ejecutar Diagnóstico de Seguridad GNSS con LM Studio
          </button>
        </div>
      </div>

      <!-- Output Window -->
      <div class="p-6 rounded-3xl bg-[#12141c] border border-white/10 shadow-lg space-y-3 flex flex-col">
        <div class="flex items-center justify-between border-b border-white/10 pb-3">
          <h3 class="text-sm font-bold text-white font-mono flex items-center gap-2">
            <span>🛡️</span> Informe de Seguridad y Criptografía Espacial
          </h3>
          <span id="trisat-status" class="text-xs font-mono text-slate-400">Listo</span>
        </div>
        <div id="trisat-output" class="flex-1 min-h-[220px] max-h-[380px] overflow-y-auto p-4 rounded-2xl bg-black/70 border border-white/10 text-xs font-mono text-slate-300 leading-relaxed whitespace-pre-wrap">Configura el escenario de telemetría y pulsa "Ejecutar Diagnóstico de Seguridad GNSS" para que el modelo local de LM Studio evalúe las firmas criptográficas y dictamine sobre la integridad de las señales satelitales.</div>
      </div>
    </div>
  </div>

  <!-- ===================================================================== -->
  <!-- VIEW 4: CLÚSTER LM STUDIO (Conmutación Berners / Osborne / LAN)       -->
  <!-- ===================================================================== -->
  <div id="view-cluster" class="hidden space-y-6">
    <div class="p-6 rounded-3xl bg-gradient-to-r from-purple-950/40 via-[#1b1424] to-[#12141c] border border-purple-500/30 shadow-xl space-y-3">
      <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div class="flex items-center gap-3">
          <div class="w-12 h-12 rounded-2xl bg-purple-500/20 border border-purple-500/40 flex items-center justify-center text-2xl shadow-inner">
            ⚙️
          </div>
          <div>
            <div class="flex items-center gap-2">
              <h2 class="text-xl font-bold font-mono text-white tracking-wide">
                Clúster Central de Inferencia LM Studio
              </h2>
              <span class="text-[10px] font-mono px-2 py-0.5 rounded-full bg-purple-500/20 text-purple-300 border border-purple-500/30">Offline Inference</span>
            </div>
            <p class="text-xs text-slate-400 font-mono mt-0.5">
              Conmuta en caliente el nodo de cálculo entre el portátil local y la torre remota por red de área local (LAN).
            </p>
          </div>
        </div>
        <div class="flex items-center gap-2 text-xs font-mono">
          <span class="px-3 py-1.5 rounded-xl bg-black/50 border border-white/10 text-purple-300">
            0 € Coste Cloud · 100% Soberanía Local
          </span>
        </div>
      </div>
    </div>

    <!-- Quick Node Presets -->
    <div class="grid grid-cols-1 md:grid-cols-3 gap-4 font-mono">
      <!-- Node 1: Berners -->
      <div class="p-5 rounded-2xl bg-[#12141c] border border-white/10 hover:border-amber-500/40 transition-all flex flex-col justify-between space-y-4">
        <div class="space-y-2">
          <div class="flex items-center justify-between">
            <span class="font-bold text-white text-sm flex items-center gap-2">
              <span>💻</span> Berners (Portátil)
            </span>
            <span class="text-[10px] px-2 py-0.5 rounded-full bg-emerald-950/60 text-emerald-300 border border-emerald-800/40">Localhost</span>
          </div>
          <p class="text-xs text-slate-400">MacBook con Apple Silicon / Metal. Ideal para trabajo en movilidad y validaciones rápidas.</p>
          <div class="text-[11px] text-cyan-300 font-bold bg-black/40 px-3 py-1.5 rounded-lg border border-white/5">
            127.0.0.1:1234
          </div>
        </div>
        <button onclick="setClusterHost('127.0.0.1:1234')" class="w-full py-2.5 px-4 rounded-xl bg-white/5 hover:bg-amber-500/20 text-slate-300 hover:text-amber-300 border border-white/10 hover:border-amber-500/40 text-xs font-bold transition-all">
          Conectar a Berners
        </button>
      </div>

      <!-- Node 2: Osborne -->
      <div class="p-5 rounded-2xl bg-[#12141c] border border-white/10 hover:border-purple-500/40 transition-all flex flex-col justify-between space-y-4">
        <div class="space-y-2">
          <div class="flex items-center justify-between">
            <span class="font-bold text-white text-sm flex items-center gap-2">
              <span>🖥️</span> Osborne (Torre GPU)
            </span>
            <span class="text-[10px] px-2 py-0.5 rounded-full bg-purple-950/60 text-purple-300 border border-purple-800/40">LAN GPU</span>
          </div>
          <p class="text-xs text-slate-400">Torre de sobremesa con GPU NVIDIA dedicada (CUDA). Ideal para tandas masivas y overnight intensivo.</p>
          <div class="text-[11px] text-purple-300 font-bold bg-black/40 px-3 py-1.5 rounded-lg border border-white/5">
            192.168.1.50:1234 (o IP de red)
          </div>
        </div>
        <button onclick="setClusterHost('192.168.1.50:1234')" class="w-full py-2.5 px-4 rounded-xl bg-white/5 hover:bg-purple-500/20 text-slate-300 hover:text-purple-300 border border-white/10 hover:border-purple-500/40 text-xs font-bold transition-all">
          Conectar a Osborne
        </button>
      </div>

      <!-- Node 3: Custom Node -->
      <div class="p-5 rounded-2xl bg-[#12141c] border border-white/10 hover:border-cyan-500/40 transition-all flex flex-col justify-between space-y-4">
        <div class="space-y-2">
          <div class="flex items-center justify-between">
            <span class="font-bold text-white text-sm flex items-center gap-2">
              <span>🌐</span> Nodo Personalizado / LAN
            </span>
            <span class="text-[10px] px-2 py-0.5 rounded-full bg-cyan-950/60 text-cyan-300 border border-cyan-800/40">Custom IP</span>
          </div>
          <p class="text-xs text-slate-400">Cualquier equipo con LM Studio Server activo en la red local (ej. Mac permanente conectado).</p>
          <input type="text" id="custom-cluster-input" placeholder="ej. 192.168.1.100:1234" class="w-full px-3 py-1.5 rounded-lg bg-black/50 border border-white/15 text-cyan-300 text-xs font-mono focus:outline-none focus:border-cyan-400">
        </div>
        <button onclick="applyCustomClusterHost()" class="w-full py-2.5 px-4 rounded-xl bg-white/5 hover:bg-cyan-500/20 text-slate-300 hover:text-cyan-300 border border-white/10 hover:border-cyan-500/40 text-xs font-bold transition-all">
          Probar y Conectar
        </button>
      </div>
    </div>

    <!-- Live Diagnostics Banner -->
    <div id="cluster-feedback" class="hidden p-4 rounded-2xl bg-black/60 border border-white/10 text-xs font-mono text-purple-300"></div>
  </div>

  <!-- Markdown Report Modal -->
  <div id="report-modal" class="fixed inset-0 z-50 bg-black/80 backdrop-blur-md hidden flex items-center justify-center p-4 overflow-y-auto">
    <div class="bg-[#12141c] border border-white/15 rounded-3xl max-w-4xl w-full max-h-[88vh] flex flex-col p-6 shadow-2xl relative">
      <div class="flex items-center justify-between border-b border-white/10 pb-3 mb-4">
        <h3 class="text-lg font-bold font-serif-wine text-white">📄 Informe de Auditoría de Mapas (Markdown)</h3>
        <button onclick="closeReportModal()" class="w-8 h-8 rounded-full bg-white/10 hover:bg-white/20 text-white flex items-center justify-center text-sm">✕</button>
      </div>
      <div class="overflow-y-auto flex-1 text-xs font-mono text-slate-300 whitespace-pre-wrap leading-relaxed bg-black/40 p-4 rounded-2xl border border-white/5" id="report-content">
        Cargando informe...
      </div>
    </div>
  </div>

  <!-- Audit Findings Explorer Modal -->
  <div id="findings-modal" class="fixed inset-0 z-50 bg-black/80 backdrop-blur-md hidden flex items-center justify-center p-4 overflow-y-auto">
    <div class="bg-[#12141c] border border-white/15 rounded-3xl max-w-5xl w-full max-h-[88vh] flex flex-col p-6 shadow-2xl relative">
      <div class="flex items-center justify-between border-b border-white/10 pb-3 mb-4">
        <div>
          <h3 class="text-lg font-bold font-serif-wine text-white">🔍 Explorador de Hallazgos de Auditoría (1.069 Incidencias)</h3>
          <p class="text-xs text-slate-400 font-mono">Filtra y revisa regiones con pliegos ausentes o geometrías simplificadas.</p>
        </div>
        <button onclick="closeFindingsModal()" class="w-8 h-8 rounded-full bg-white/10 hover:bg-white/20 text-white flex items-center justify-center text-sm">✕</button>
      </div>

      <!-- Controls: Filters & Search -->
      <div class="flex flex-wrap items-center justify-between gap-3 mb-4 text-xs font-mono">
        <div class="flex flex-wrap items-center gap-2">
          <button onclick="filterFindings('all')" id="btn-flt-all" class="px-3 py-1.5 rounded-xl bg-amber-500/20 text-amber-300 border border-amber-500/40 font-bold">Todos (<span id="cnt-all">0</span>)</button>
          <button onclick="filterFindings('missing_pliego')" id="btn-flt-pliego" class="px-3 py-1.5 rounded-xl bg-white/5 text-rose-300 hover:bg-rose-950/40 border border-white/10">🔴 Pliegos Faltantes (<span id="cnt-pliego">0</span>)</button>
          <button onclick="filterFindings('rough_box')" id="btn-flt-rough" class="px-3 py-1.5 rounded-xl bg-white/5 text-amber-300 hover:bg-amber-950/40 border border-white/10">📐 Geometrías Toscas (<span id="cnt-rough">0</span>)</button>
          <button onclick="filterFindings('spain')" id="btn-flt-spain" class="px-3 py-1.5 rounded-xl bg-white/5 text-emerald-300 hover:bg-emerald-950/40 border border-white/10">🇪🇸 España (<span id="cnt-spain">0</span>)</button>
        </div>
        <div class="flex items-center gap-2 w-full sm:w-auto">
          <input type="text" id="findings-search" oninput="renderFindings()" placeholder="Buscar región o DO..." class="px-3 py-1.5 rounded-xl bg-black/50 border border-white/15 text-white placeholder-slate-500 text-xs focus:outline-none focus:border-amber-400 w-full sm:w-60">
        </div>
      </div>

      <!-- Table / List of Findings -->
      <div class="overflow-y-auto flex-1 bg-black/40 p-3 rounded-2xl border border-white/5 space-y-2 text-xs font-mono" id="findings-list">
        Cargando hallazgos...
      </div>
    </div>
  </div>

  <script>
    let currentLogTab = 'worker';

    // ---------------- PROJECT SWITCHING LOGIC ----------------
    function switchProject(projectKey) {
      const views = {
        'wine3ai': 'view-wine3ai',
        'stella': 'view-stella',
        'trisat': 'view-trisat',
        'cluster': 'view-cluster'
      };
      const buttons = {
        'wine3ai': { id: 'nav-btn-wine3ai', color: 'amber' },
        'stella': { id: 'nav-btn-stella', color: 'emerald' },
        'trisat': { id: 'nav-btn-trisat', color: 'cyan' },
        'cluster': { id: 'nav-btn-cluster', color: 'purple' }
      };

      for (const [k, vId] of Object.entries(views)) {
        const vEl = document.getElementById(vId);
        if (vEl) {
          if (k === projectKey) {
            vEl.classList.remove('hidden');
          } else {
            vEl.classList.add('hidden');
          }
        }
      }

      for (const [k, b] of Object.entries(buttons)) {
        const bEl = document.getElementById(b.id);
        if (bEl) {
          if (k === projectKey) {
            bEl.className = `flex items-center gap-2 px-4 py-2 rounded-xl bg-${b.color}-500/20 text-${b.color}-300 border border-${b.color}-500/40 font-bold transition-all shadow-sm`;
          } else {
            bEl.className = "flex items-center gap-2 px-4 py-2 rounded-xl bg-white/5 text-slate-400 hover:text-white border border-white/10 transition-all";
          }
        }
      }

      try {
        localStorage.setItem('active_project_view', projectKey);
      } catch (e) {}
    }

    // ---------------- CLUSTER HOST MANAGEMENT ----------------
    async function setClusterHost(newHost) {
      const fb = document.getElementById('cluster-feedback');
      fb.classList.remove('hidden');
      fb.textContent = `Conectando con nodo ${newHost}...`;
      try {
        const res = await fetch('/api/cluster/set_host', {
          method: 'POST',
          headers: {'Content-Type': 'application/json'},
          body: JSON.stringify({ host: newHost })
        });
        const data = await res.json();
        fb.textContent = data.msg;
        const hostEl = document.getElementById('host-text');
        if (hostEl) hostEl.textContent = newHost;
        fetchStatus();
      } catch (e) {
        fb.textContent = "Error al conectar con el nodo: " + e;
      }
    }

    function applyCustomClusterHost() {
      const val = document.getElementById('custom-cluster-input').value.trim();
      if (!val) {
        alert('Por favor introduce una dirección válida IP:PUERTO (ej. 192.168.1.50:1234)');
        return;
      }
      setClusterHost(val);
    }

    // ---------------- ST3LLA INFERENCE RUNNER ----------------
    async function runStellaAnalysis() {
      const parcel = document.getElementById('stella-parcel').value;
      const indices = document.getElementById('stella-indices').value;
      const granule = document.getElementById('stella-granule').value;
      const promptText = document.getElementById('stella-custom-prompt').value;
      const outEl = document.getElementById('stella-output');
      const stEl = document.getElementById('stella-status');
      const btn = document.getElementById('btn-stella-run');

      stEl.textContent = 'Procesando en LM Studio...';
      stEl.className = 'text-xs font-mono text-emerald-400 font-bold animate-pulse';
      btn.disabled = true;
      btn.classList.add('opacity-50');
      outEl.textContent = 'Conectando con el clúster local de LM Studio para inferencia espectral...\\n(El modelo local está analizando las bandas multiespectrales de Sentinel-2 L2A y PNOA)...';

      const fullPrompt = `DIAGNÓSTICO ESPECTRAL SENTINEL-2 L2A / PNOA:\n\n- Parcela y Terroir: ${parcel}\n- Gránulo Sentinel-2: ${granule}\n- Índices multiespectrales medidos: ${indices}\n\nObjetivo: ${promptText}`;

      try {
        const res = await fetch('/api/stella/analyze', {
          method: 'POST',
          headers: {'Content-Type': 'application/json'},
          body: JSON.stringify({ prompt: fullPrompt })
        });
        const data = await res.json();
        outEl.textContent = data.result || 'Sin respuesta del modelo.';
        stEl.textContent = data.ok ? '✓ Completado' : '⚠️ Error';
        stEl.className = data.ok ? 'text-xs font-mono text-emerald-300 font-bold' : 'text-xs font-mono text-rose-400 font-bold';
      } catch (e) {
        outEl.textContent = 'Error durante la inferencia: ' + e;
        stEl.textContent = '⚠️ Error';
      } finally {
        btn.disabled = false;
        btn.classList.remove('opacity-50');
      }
    }

    // ---------------- TRISAT INFERENCE RUNNER ----------------
    async function runTrisatAnalysis() {
      const scenario = document.getElementById('trisat-scenario').value;
      const prns = document.getElementById('trisat-prns').value;
      const cn0 = document.getElementById('trisat-cn0').value;
      const promptText = document.getElementById('trisat-custom-prompt').value;
      const outEl = document.getElementById('trisat-output');
      const stEl = document.getElementById('trisat-status');
      const btn = document.getElementById('btn-trisat-run');

      stEl.textContent = 'Procesando en LM Studio...';
      stEl.className = 'text-xs font-mono text-cyan-400 font-bold animate-pulse';
      btn.disabled = true;
      btn.classList.add('opacity-50');
      outEl.textContent = 'Conectando con el clúster local de LM Studio para análisis de criptografía y telemetría GNSS...\\n(El modelo local está auditando las firmas OSNMA y pseudoranges)...';

      const fullPrompt = `AUDITORÍA CRIPTOGRÁFICA Y DE TELEMETRÍA GALILEO OSNMA:\n\n- Escenario registrado: ${scenario}\n- Satélites en tracking: ${prns}\n- Calidad señal C/N0: ${cn0}\n\nDirectiva: ${promptText}`;

      try {
        const res = await fetch('/api/trisat/analyze', {
          method: 'POST',
          headers: {'Content-Type': 'application/json'},
          body: JSON.stringify({ prompt: fullPrompt })
        });
        const data = await res.json();
        outEl.textContent = data.result || 'Sin respuesta del modelo.';
        stEl.textContent = data.ok ? '✓ Completado' : '⚠️ Error';
        stEl.className = data.ok ? 'text-xs font-mono text-cyan-300 font-bold' : 'text-xs font-mono text-rose-400 font-bold';
      } catch (e) {
        outEl.textContent = 'Error durante la inferencia: ' + e;
        stEl.textContent = '⚠️ Error';
      } finally {
        btn.disabled = false;
        btn.classList.remove('opacity-50');
      }
    }

    function toggleCustomTime() {
      const preset = document.getElementById('worker-preset').value;
      const input = document.getElementById('custom-time-input');
      if (preset === 'custom') {
        input.classList.remove('hidden');
      } else {
        input.classList.add('hidden');
      }
    }

    function toggleCustomProducersTime() {
      const preset = document.getElementById('producers-preset').value;
      const input = document.getElementById('custom-producers-time');
      if (preset === 'custom') {
        input.classList.remove('hidden');
      } else {
        input.classList.add('hidden');
      }
    }

    function switchLogTab(tab) {
      currentLogTab = tab;
      const tabs = {
        'worker': { id: 'tab-log-worker', color: 'amber' },
        'auditor': { id: 'tab-log-auditor', color: 'emerald' },
        'producers': { id: 'tab-log-producers', color: 'yellow' },
        'corrector': { id: 'tab-log-corrector', color: 'cyan' },
        'esquire': { id: 'tab-log-esquire', color: 'pink' }
      };
      for (const [k, v] of Object.entries(tabs)) {
        const el = document.getElementById(v.id);
        if (el) {
          if (k === tab) {
            el.className = `px-3.5 py-1.5 rounded-xl bg-${v.color}-500/20 text-${v.color}-300 border border-${v.color}-500/40 font-bold transition-all`;
          } else {
            el.className = "px-3.5 py-1.5 rounded-xl bg-white/5 text-slate-400 hover:text-white border border-white/10 transition-all";
          }
        }
      }
      fetchLogs();
    }

    async function fetchStatus() {
      try {
        const res = await fetch('/api/status');
        const data = await res.json();
        
        document.getElementById('stat-articles').textContent = data.stats.articles;
        document.getElementById('stat-cards').textContent = data.stats.cards;
        document.getElementById('stat-grapes').textContent = data.stats.grapes;
        document.getElementById('stat-audit').textContent = data.stats.audit_findings;
        document.getElementById('system-clock').textContent = data.time.split(' ')[1];

        if (data.stats.producers !== undefined) {
          document.getElementById('stat-producers').textContent = data.stats.producers;
          document.getElementById('stat-producers-sub').textContent = data.stats.producers_pending === 0 ? '✓ 120 completados' : `Quedan ${data.stats.producers_pending} bodegas`;
        }
        if (data.stats.corrected_regions !== undefined) {
          document.getElementById('stat-corrected').textContent = data.stats.corrected_regions;
        }

        // Advanced Queue and Progress Metrics
        if (data.stats.percent_done !== undefined) {
          document.getElementById('global-percent').textContent = `${data.stats.percent_done}% (${data.stats.total_generated} / ${data.stats.total_target})`;
          document.getElementById('global-pending').textContent = `${data.stats.total_pending} fichas`;
          document.getElementById('global-bar').style.width = `${Math.min(100, data.stats.percent_done)}%`;

          document.getElementById('stat-articles-badge').textContent = data.stats.articles_pending === 0 ? '✓ 100%' : `${Math.round(data.stats.articles / data.stats.articles_target * 100)}%`;
          document.getElementById('stat-articles-sub').textContent = data.stats.articles_pending === 0 ? 'Meta completada' : `Quedan ${data.stats.articles_pending} pendientes`;

          const cardsPercent = Math.round((data.stats.cards / data.stats.cards_target) * 100);
          document.getElementById('stat-cards-badge').textContent = `${cardsPercent}%`;
          document.getElementById('stat-cards-sub').textContent = `Quedan ${data.stats.cards_pending} pendientes`;

          const grapesPercent = Math.round((data.stats.grapes / data.stats.grapes_target) * 100);
          document.getElementById('stat-grapes-badge').textContent = `${grapesPercent}%`;
          document.getElementById('stat-grapes-sub').textContent = `Quedan ${data.stats.grapes_pending} pendientes`;
        }

        // LM Studio Readiness
        const lmBadge = document.getElementById('lm-studio-badge');
        const lmDot = document.getElementById('lm-dot');
        const lmText = document.getElementById('lm-text');
        const lmAlert = document.getElementById('lm-alert-banner');

        if (data.lm_studio && data.lm_studio.host) {
          const hostEl = document.getElementById('host-text');
          if (hostEl) hostEl.textContent = data.lm_studio.host;
        }

        if (data.lm_studio.ok) {
          lmDot.className = "w-2.5 h-2.5 rounded-full bg-emerald-400 shadow-[0_0_8px_#34d399]";
          lmText.textContent = `LM Studio Listo (${data.lm_studio.active_model})`;
          lmText.className = "text-emerald-300 font-bold";
          lmBadge.className = "flex items-center gap-2 px-3.5 py-2 rounded-2xl bg-emerald-950/40 border border-emerald-800/40";
          lmAlert.classList.add('hidden');
        } else {
          lmDot.className = "w-2.5 h-2.5 rounded-full bg-rose-500";
          lmText.textContent = "LM Studio Desconectado";
          lmText.className = "text-rose-400 font-bold";
          lmBadge.className = "flex items-center gap-2 px-3.5 py-2 rounded-2xl bg-rose-950/40 border border-rose-800/40";
          lmAlert.classList.remove('hidden');
        }

        // 1. Worker Status
        const wBadge = document.getElementById('worker-status-badge');
        const btnWStart = document.getElementById('btn-worker-start');
        const btnWStop = document.getElementById('btn-worker-stop');

        if (data.worker && data.worker.running) {
          wBadge.textContent = `🟢 En Ejecución (PID ${data.worker.pid})`;
          wBadge.className = "text-xs font-mono px-2.5 py-0.5 rounded-full bg-emerald-950 text-emerald-300 border border-emerald-800/50 font-bold";
          btnWStart.disabled = true;
          btnWStart.classList.add('opacity-40');
          btnWStop.disabled = false;
        } else if (wBadge) {
          wBadge.textContent = "⚪ Detenido";
          wBadge.className = "text-xs font-mono px-2.5 py-0.5 rounded-full bg-white/5 text-slate-400 border border-white/10";
          btnWStart.disabled = false;
          btnWStart.classList.remove('opacity-40');
          btnWStop.disabled = true;
        }

        // 2. Auditor Status
        const aBadge = document.getElementById('auditor-status-badge');
        const btnAStart = document.getElementById('btn-auditor-start');
        const btnAStop = document.getElementById('btn-auditor-stop');

        if (data.auditor && data.auditor.running) {
          aBadge.textContent = `🟢 En Ejecución (PID ${data.auditor.pid})`;
          aBadge.className = "text-xs font-mono px-2.5 py-0.5 rounded-full bg-emerald-950 text-emerald-300 border border-emerald-800/50 font-bold";
          btnAStart.disabled = true;
          btnAStart.classList.add('opacity-40');
          btnAStop.disabled = false;
        } else if (aBadge) {
          aBadge.textContent = "⚪ Detenido";
          aBadge.className = "text-xs font-mono px-2.5 py-0.5 rounded-full bg-white/5 text-slate-400 border border-white/10";
          btnAStart.disabled = false;
          btnAStart.classList.remove('opacity-40');
          btnAStop.disabled = true;
        }

        // 3. Producers Status
        const pBadge = document.getElementById('producers-status-badge');
        const btnPStart = document.getElementById('btn-producers-start');
        const btnPStop = document.getElementById('btn-producers-stop');

        if (data.producers && data.producers.running) {
          pBadge.textContent = `🟢 En Ejecución (PID ${data.producers.pid})`;
          pBadge.className = "text-xs font-mono px-2.5 py-0.5 rounded-full bg-yellow-950 text-yellow-300 border border-yellow-800/50 font-bold";
          btnPStart.disabled = true;
          btnPStart.classList.add('opacity-40');
          btnPStop.disabled = false;
        } else if (pBadge) {
          pBadge.textContent = "⚪ Detenido";
          pBadge.className = "text-xs font-mono px-2.5 py-0.5 rounded-full bg-white/5 text-slate-400 border border-white/10";
          btnPStart.disabled = false;
          btnPStart.classList.remove('opacity-40');
          btnPStop.disabled = true;
        }

        // 4. Corrector Status
        const cBadge = document.getElementById('corrector-status-badge');
        const btnCStart = document.getElementById('btn-corrector-start');
        const btnCStop = document.getElementById('btn-corrector-stop');

        if (data.corrector && data.corrector.running) {
          cBadge.textContent = `🟢 En Ejecución (PID ${data.corrector.pid})`;
          cBadge.className = "text-xs font-mono px-2.5 py-0.5 rounded-full bg-cyan-950 text-cyan-300 border border-cyan-800/50 font-bold";
          btnCStart.disabled = true;
          btnCStart.classList.add('opacity-40');
          btnCStop.disabled = false;
        } else if (cBadge) {
          cBadge.textContent = "⚪ Detenido";
          cBadge.className = "text-xs font-mono px-2.5 py-0.5 rounded-full bg-white/5 text-slate-400 border border-white/10";
          btnCStart.disabled = false;
          btnCStart.classList.remove('opacity-40');
          btnCStop.disabled = true;
        }

        // 5. Esquire Drinks (Santi Rivas) Status & Stats
        if (data.stats && data.stats.esquire_emails_total !== undefined) {
          const esqTxt = document.getElementById('esquire-stats-text');
          if (esqTxt) {
            esqTxt.textContent = `${data.stats.esquire_emails_done} / ${data.stats.esquire_emails_total} entregas · ${data.stats.esquire_wines} vinos`;
          }
        }
        const eBadge = document.getElementById('esquire-status-badge');
        const btnEStart = document.getElementById('btn-esquire-start');
        const btnEStop = document.getElementById('btn-esquire-stop');
        if (data.esquire && data.esquire.running) {
          eBadge.textContent = `🟢 En Ejecución (PID ${data.esquire.pid})`;
          eBadge.className = "text-xs font-mono px-2.5 py-0.5 rounded-full bg-pink-950 text-pink-300 border border-pink-800/50 font-bold self-start sm:self-center";
          btnEStart.disabled = true;
          btnEStart.classList.add('opacity-40');
          btnEStop.disabled = false;
        } else if (eBadge) {
          eBadge.textContent = "⚪ Detenido";
          eBadge.className = "text-xs font-mono px-2.5 py-0.5 rounded-full bg-slate-800 text-slate-400 border border-white/10 self-start sm:self-center";
          btnEStart.disabled = false;
          btnEStart.classList.remove('opacity-40');
          btnEStop.disabled = true;
        }

      } catch (err) {
        console.error('Error fetching status:', err);
      }
    }

    async function fetchLogs() {
      try {
        const res = await fetch(`/api/logs?target=${currentLogTab}`);
        const data = await res.json();
        const el = document.getElementById('log-console');
        el.textContent = data.logs || "Sin registros recientes.";
        el.scrollTop = el.scrollHeight;
      } catch (err) {}
    }

    function refreshLogs() {
      fetchLogs();
    }

    async function startEsquire() {
      const mode = document.getElementById('esquire-preset').value;
      const syncGmail = document.getElementById('esquire-sync-gmail').checked;
      const fb = document.getElementById('sync-feedback');
      fb.classList.remove('hidden');
      fb.textContent = "Iniciando Radar Santi Rivas (Club Esquire Drinks) con LM Studio...";

      try {
        const res = await fetch('/api/esquire/start', {
          method: 'POST',
          headers: {'Content-Type': 'application/json'},
          body: JSON.stringify({ mode, sync_gmail: syncGmail })
        });
        const data = await res.json();
        fb.textContent = data.msg;
        fetchStatus();
        switchLogTab('esquire');
      } catch (e) {
        fb.textContent = "Error al iniciar Esquire Drinks: " + e;
      }
    }

    async function stopEsquire() {
      const fb = document.getElementById('sync-feedback');
      fb.classList.remove('hidden');
      fb.textContent = "Deteniendo Radar Santi Rivas...";
      try {
        const res = await fetch('/api/esquire/stop', { method: 'POST' });
        const data = await res.json();
        fb.textContent = data.msg;
        fetchStatus();
      } catch (e) {
        fb.textContent = "Error al detener: " + e;
      }
    }

    async function startWorker() {
      const mode = document.getElementById('worker-preset').value;
      const customEnd = document.getElementById('custom-time-input').value;
      const fb = document.getElementById('sync-feedback');
      fb.classList.remove('hidden');
      fb.textContent = "Iniciando generador de fichas con LM Studio...";

      try {
        const res = await fetch('/api/worker/start', {
          method: 'POST',
          headers: {'Content-Type': 'application/json'},
          body: JSON.stringify({ mode, custom_end: customEnd })
        });
        const data = await res.json();
        fb.textContent = data.msg;
        fetchStatus();
        fetchLogs();
      } catch (e) {
        fb.textContent = "Error al iniciar generador: " + e;
      }
    }

    async function stopWorker() {
      const fb = document.getElementById('sync-feedback');
      fb.classList.remove('hidden');
      fb.textContent = "Deteniendo generador de fichas...";
      try {
        const res = await fetch('/api/worker/stop', { method: 'POST' });
        const data = await res.json();
        fb.textContent = data.msg;
        fetchStatus();
      } catch (e) {
        fb.textContent = "Error al detener: " + e;
      }
    }

    async function startAuditor() {
      const mode = document.getElementById('auditor-mode').value;
      const limit = document.getElementById('auditor-limit').value;
      const fb = document.getElementById('sync-feedback');
      fb.classList.remove('hidden');
      fb.textContent = "Iniciando auditor de mapas con LM Studio...";

      try {
        const res = await fetch('/api/auditor/start', {
          method: 'POST',
          headers: {'Content-Type': 'application/json'},
          body: JSON.stringify({ mode, limit: parseInt(limit) || 0 })
        });
        const data = await res.json();
        fb.textContent = data.msg;
        fetchStatus();
        switchLogTab('auditor');
      } catch (e) {
        fb.textContent = "Error al iniciar auditor: " + e;
      }
    }

    async function stopAuditor() {
      const fb = document.getElementById('sync-feedback');
      fb.classList.remove('hidden');
      fb.textContent = "Deteniendo auditor de mapas...";
      try {
        const res = await fetch('/api/auditor/stop', { method: 'POST' });
        const data = await res.json();
        fb.textContent = data.msg;
        fetchStatus();
      } catch (e) {
        fb.textContent = "Error al detener: " + e;
      }
    }

    async function startProducers() {
      const mode = document.getElementById('producers-preset').value;
      const customEnd = document.getElementById('custom-producers-time').value;
      const fb = document.getElementById('sync-feedback');
      fb.classList.remove('hidden');
      fb.textContent = "Iniciando generador de Productores Míticos con LM Studio...";

      try {
        const res = await fetch('/api/producers/start', {
          method: 'POST',
          headers: {'Content-Type': 'application/json'},
          body: JSON.stringify({ mode, custom_end: customEnd })
        });
        const data = await res.json();
        fb.textContent = data.msg;
        fetchStatus();
        switchLogTab('producers');
      } catch (e) {
        fb.textContent = "Error al iniciar productores: " + e;
      }
    }

    async function stopProducers() {
      const fb = document.getElementById('sync-feedback');
      fb.classList.remove('hidden');
      fb.textContent = "Deteniendo generador de productores...";
      try {
        const res = await fetch('/api/producers/stop', { method: 'POST' });
        const data = await res.json();
        fb.textContent = data.msg;
        fetchStatus();
      } catch (e) {
        fb.textContent = "Error al detener: " + e;
      }
    }

    async function startCorrector() {
      const mode = document.getElementById('corrector-preset').value;
      const country = document.getElementById('corrector-country').value;
      const fb = document.getElementById('sync-feedback');
      fb.classList.remove('hidden');
      fb.textContent = "Iniciando subsanador de mapas con LM Studio...";

      try {
        const res = await fetch('/api/corrector/start', {
          method: 'POST',
          headers: {'Content-Type': 'application/json'},
          body: JSON.stringify({ mode, country })
        });
        const data = await res.json();
        fb.textContent = data.msg;
        fetchStatus();
        switchLogTab('corrector');
      } catch (e) {
        fb.textContent = "Error al iniciar subsanador: " + e;
      }
    }

    async function stopCorrector() {
      const fb = document.getElementById('sync-feedback');
      fb.classList.remove('hidden');
      fb.textContent = "Deteniendo subsanador de mapas...";
      try {
        const res = await fetch('/api/corrector/stop', { method: 'POST' });
        const data = await res.json();
        fb.textContent = data.msg;
        fetchStatus();
      } catch (e) {
        fb.textContent = "Error al detener: " + e;
      }
    }

    async function syncAllProduction() {
      const fb = document.getElementById('sync-feedback');
      const btn = document.getElementById('btn-sync-all');
      fb.classList.remove('hidden');
      fb.textContent = "Compilando datos, registrando en Git y sincronizando con IONOS VPS... Espera unos segundos.";
      btn.disabled = true;
      btn.classList.add('opacity-50');

      try {
        const res = await fetch('/api/sync_all', { method: 'POST' });
        const data = await res.json();
        fb.textContent = data.msg;
        fetchStatus();
      } catch (e) {
        fb.textContent = "Error en sincronización: " + e;
      } finally {
        btn.disabled = false;
        btn.classList.remove('opacity-50');
      }
    }

    async function viewMarkdownReport() {
      try {
        const res = await fetch('/api/report_markdown');
        const data = await res.json();
        document.getElementById('report-content').textContent = data.content;
        document.getElementById('report-modal').classList.remove('hidden');
      } catch (e) {}
    }

    function closeReportModal() {
      document.getElementById('report-modal').classList.add('hidden');
    }

    let allFindingsData = null;
    let activeFindingFilter = 'all';

    async function viewFindingsModal() {
      const modal = document.getElementById('findings-modal');
      modal.classList.remove('hidden');
      if (!allFindingsData) {
        try {
          const res = await fetch('/api/audit/findings');
          const json = await res.json();
          if (json.ok && json.data) {
            allFindingsData = json.data.issues_by_region || {};
            computeFindingCounts();
          }
        } catch (e) {
          document.getElementById('findings-list').innerHTML = `<div class="p-4 text-rose-400">Error cargando hallazgos: ${e}</div>`;
          return;
        }
      }
      renderFindings();
    }

    function closeFindingsModal() {
      document.getElementById('findings-modal').classList.add('hidden');
    }

    function computeFindingCounts() {
      if (!allFindingsData) return;
      let total = 0, pliego = 0, rough = 0, spain = 0;
      for (const [id, r] of Object.entries(allFindingsData)) {
        total++;
        if (r.pliego_status === 'missing') pliego++;
        if (r.geometry_precision === 'rough_box') rough++;
        if ((r.country || '').toLowerCase().includes('españa') || (r.country || '').toLowerCase().includes('spain')) spain++;
      }
      document.getElementById('cnt-all').textContent = total;
      document.getElementById('cnt-pliego').textContent = pliego;
      document.getElementById('cnt-rough').textContent = rough;
      document.getElementById('cnt-spain').textContent = spain;
    }

    function filterFindings(flt) {
      activeFindingFilter = flt;
      const btns = {
        'all': 'btn-flt-all',
        'missing_pliego': 'btn-flt-pliego',
        'rough_box': 'btn-flt-rough',
        'spain': 'btn-flt-spain'
      };
      for (const [k, id] of Object.entries(btns)) {
        const el = document.getElementById(id);
        if (el) {
          if (k === flt) {
            el.className = "px-3 py-1.5 rounded-xl bg-amber-500/20 text-amber-300 border border-amber-500/40 font-bold";
          } else {
            el.className = "px-3 py-1.5 rounded-xl bg-white/5 text-slate-400 hover:text-white border border-white/10";
          }
        }
      }
      renderFindings();
    }

    function renderFindings() {
      if (!allFindingsData) return;
      const query = (document.getElementById('findings-search').value || '').toLowerCase().trim();
      const listEl = document.getElementById('findings-list');
      
      let html = '';
      let matchCount = 0;

      for (const [regId, r] of Object.entries(allFindingsData)) {
        const name = r.name || regId;
        const country = r.country || '';
        const isPliegoMissing = r.pliego_status === 'missing';
        const isRough = r.geometry_precision === 'rough_box';
        const isSpain = country.toLowerCase().includes('españa') || country.toLowerCase().includes('spain');

        if (activeFindingFilter === 'missing_pliego' && !isPliegoMissing) continue;
        if (activeFindingFilter === 'rough_box' && !isRough) continue;
        if (activeFindingFilter === 'spain' && !isSpain) continue;

        if (query && !name.toLowerCase().includes(query) && !country.toLowerCase().includes(query) && !regId.toLowerCase().includes(query)) {
          continue;
        }

        matchCount++;
        const issuesList = (r.issues || []).map(iss => `<li class="text-slate-300">• ${iss}</li>`).join('');

        html += `
          <div class="p-3 rounded-xl bg-[#12141c] border border-white/10 hover:border-white/20 transition-all flex flex-col md:flex-row md:items-start justify-between gap-3">
            <div class="flex-1 space-y-1">
              <div class="flex items-center gap-2">
                <span class="font-bold text-white text-sm">${name}</span>
                <span class="text-[10px] text-slate-500 font-mono px-1.5 py-0.5 rounded bg-black/40 border border-white/5">${regId}</span>
                <span class="text-xs text-amber-400 font-mono">${country}</span>
              </div>
              <ul class="text-[11px] font-mono space-y-0.5 pl-1 pt-1">${issuesList}</ul>
            </div>
            <div class="flex flex-wrap items-center gap-2 shrink-0 text-[10px] font-mono">
              <span class="px-2 py-1 rounded-lg border ${isPliegoMissing ? 'bg-rose-950/40 text-rose-300 border-rose-800/40' : 'bg-emerald-950/40 text-emerald-300 border-emerald-800/40'}">
                ${isPliegoMissing ? '🔴 Pliego Faltante' : '🟢 Pliego OK'}
              </span>
              <span class="px-2 py-1 rounded-lg border ${isRough ? 'bg-amber-950/40 text-amber-300 border-amber-800/40' : 'bg-emerald-950/40 text-emerald-300 border-emerald-800/40'}">
                ${isRough ? '📐 Bounding Box' : '🟢 Polígono OK'}
              </span>
            </div>
          </div>
        `;
      }

      if (matchCount === 0) {
        html = '<div class="p-6 text-center text-slate-500 font-mono">No se encontraron regiones con los criterios seleccionados.</div>';
      }

      listEl.innerHTML = html;
    }

    // Restore active project view from localStorage if set
    try {
      const savedProject = localStorage.getItem('active_project_view');
      if (savedProject && ['wine3ai', 'stella', 'trisat', 'cluster'].includes(savedProject)) {
        switchProject(savedProject);
      }
    } catch (e) {}

    // Polling intervals
    fetchStatus();
    fetchLogs();
    setInterval(fetchStatus, 3000);
    setInterval(fetchLogs, 4000);
  </script>
</body>
</html>
"""

def main():
    server_address = ("127.0.0.1", PORT)
    httpd = ThreadingHTTPServer(server_address, DashboardHandler)
    print(f"\n==========================================================")
    print(f"🍷 WINE³ai — Panel de Control y Orquestador Local Activo")
    print(f"👉 Abre en tu navegador: http://localhost:{PORT}")
    print(f"==========================================================\n")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nPanel de control cerrado.")

if __name__ == "__main__":
    main()
