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

import re
import os
import sys
import json
import time
import glob
import shutil
import signal
import threading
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
LOG_FILE_EXAM = os.path.join(ROOT_DIR, "logs", "exam_generation.log")
PID_FILE_WORKER = os.path.join(ROOT_DIR, "logs", "worker.pid")
PID_FILE_AUDITOR = os.path.join(ROOT_DIR, "reports", "auditor.pid")
PID_FILE_PRODUCERS = os.path.join(ROOT_DIR, "logs", "producers.pid")
PID_FILE_CORRECTOR = os.path.join(ROOT_DIR, "reports", "corrector.pid")
PID_FILE_ESQUIRE = os.path.join(ROOT_DIR, "logs", "esquire.pid")
PID_FILE_EXAM = os.path.join(ROOT_DIR, "logs", "exam.pid")
GEN_DIR = os.path.join(ROOT_DIR, "data", "generated")
REPORTS_DIR = os.path.join(ROOT_DIR, "reports")
LM_STUDIO_HOST = os.environ.get("LM_STUDIO_HOST", "127.0.0.1:1234")
LM_STUDIO_URL = f"http://{LM_STUDIO_HOST}/v1"

# ST3LLA (proyecto independiente) — integración OPCIONAL.
# Se activa con la variable ST3LLA_DIR o, por compatibilidad, si existe la ruta histórica.
_ST3LLA_LEGACY = os.path.expanduser("~/GitHub/st3lla")
ST3LLA_DIR = os.environ.get("ST3LLA_DIR") or (_ST3LLA_LEGACY if os.path.isdir(_ST3LLA_LEGACY) else "")
ST3LLA_ENABLED = bool(ST3LLA_DIR) and os.path.isdir(ST3LLA_DIR)
ST3LLA_PYTHON = os.path.join(ST3LLA_DIR, ".venv", "bin", "python") if ST3LLA_ENABLED else sys.executable
if not os.path.exists(ST3LLA_PYTHON):
    ST3LLA_PYTHON = sys.executable
ST3LLA_MASTER_JSON = os.path.join(ST3LLA_DIR, "data", "st3lla_sr", "st3lla_master_data.json") if ST3LLA_ENABLED else ""
ST3LLA_REPORTS_DIR = os.path.join(ST3LLA_DIR, "data", "st3lla_sr", "reports") if ST3LLA_ENABLED else ""
if ST3LLA_ENABLED:
    os.makedirs(os.path.join(ST3LLA_DIR, "logs"), exist_ok=True)
    LOG_FILE_SEQ_QUEUE = os.path.join(ST3LLA_DIR, "logs", "sequential_queue.log")
else:
    LOG_FILE_SEQ_QUEUE = os.path.join(ROOT_DIR, "logs", "sequential_queue.log")

# Despliegue (rsync + ssh). Configurable por entorno; ver .env.example
DEPLOY_USER = os.environ.get("WINE3AI_DEPLOY_USER", "root")
DEPLOY_HOST = os.environ.get("WINE3AI_DEPLOY_HOST", "jreyes13.net")
DEPLOY_PATH = os.environ.get("WINE3AI_DEPLOY_PATH", "/var/www/vhosts/jreyes13.net/wine3ai/")
DEPLOY_KEY = os.path.expanduser(os.environ.get("WINE3AI_DEPLOY_KEY", "~/.ssh/id_ionos_vps"))
DEPLOY_OWNER = os.environ.get("WINE3AI_DEPLOY_OWNER", "jreyes169:psaserv")
# accept-new: confía en el host la primera vez y RECHAZA si su clave cambia después
# (protege frente a suplantación, a diferencia de StrictHostKeyChecking=no).
SSH_OPTS = ["-i", DEPLOY_KEY, "-o", "StrictHostKeyChecking=accept-new", "-o", "BatchMode=yes"]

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
    # First check /api/v0/models to identify the model actually loaded in VRAM (avoids unwanted model swaps!)
    try:
        req0 = urllib.request.Request(f"http://{LM_STUDIO_HOST}/api/v0/models", headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req0, timeout=4.0) as resp0:
            d0 = json.loads(resp0.read().decode("utf-8"))
            all_m = [m.get("id") for m in d0.get("data", []) if m.get("id")]
            loaded_m = [
                m.get("id") for m in d0.get("data", [])
                if m.get("state") == "loaded" and "embed" not in m.get("id", "").lower()
            ]
            if loaded_m:
                return True, loaded_m[0], all_m
    except Exception:
        pass

    try:
        req = urllib.request.Request(f"{LM_STUDIO_URL}/models", headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=5.0) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            models = [m.get("id") for m in data.get("data", []) if "embed" not in m.get("id", "").lower()]
            active = "google/gemma-4-e4b" if "google/gemma-4-e4b" in models else (models[0] if models else "Desconocido")
            return True, active, models
    except Exception:
        return False, None, []

def query_lm_studio(prompt, system_prompt=None, max_tokens=1500):
    try:
        ok_h, active_model, _ = check_lm_studio_health()
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        body_dict = {
            "messages": messages,
            "temperature": 0.25,
            "max_tokens": max_tokens
        }
        if ok_h and active_model and active_model != "Desconocido":
            body_dict["model"] = active_model

        payload = json.dumps(body_dict).encode("utf-8")

        req = urllib.request.Request(
            f"{LM_STUDIO_URL}/chat/completions",
            data=payload,
            headers={"Content-Type": "application/json"}
        )
        with urllib.request.urlopen(req, timeout=150) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            choice = data["choices"][0]["message"]
            txt = (choice.get("content") or "").strip()
            txt = re.sub(r"<think>[\s\S]*?</think>", "", txt).strip()
            if not txt and choice.get("reasoning_content"):
                lines = [ln.strip() for ln in choice["reasoning_content"].splitlines() if len(ln.strip()) > 35]
                txt = "\n".join(lines[-4:]) if lines else ""
            return True, txt
    except Exception as e:
        return False, f"Error conectando con LM Studio ({LM_STUDIO_HOST}): {e}"


# ==============================================================================
# SEQUENTIAL TASK QUEUE ORCHESTRATOR (1 TASK AT A TIME — GPU + LM STUDIO SAFE)
# ==============================================================================

SEQUENTIAL_TASK_CATALOG = [
    {
        "id": "wine_corrector_world_overnight",
        "project": "WINE³ai",
        "badge": "Overnight LM Studio (601 pendientes)",
        "icon": "🌍",
        "title": "Noche · Subsanador Mundial de Mapas & Terruños (Hasta las 06:45)",
        "desc": "España ya está al 100% (76/76). Procesa durante la noche las 601 apelaciones internacionales pendientes (Francia, Italia, Portugal, Alemania, EE.UU., Argentina...) a ~37s/región.",
        "cwd": ROOT_DIR,
        "cmd": [sys.executable, "scripts/lm_studio_corrector.py", "--end", "06:45"],
        "default_checked": True,
    },
    {
        "id": "gemini_verify",
        "project": "WINE³ai",
        "badge": "Gemini",
        "icon": "🔎",
        "title": "Verificación cruzada · Gemini + Google Search (2 h)",
        "desc": "Contrasta con fuentes reales las fichas generadas por LM Studio, añade procedencia y envía las discrepancias a reports/verification_queue.json. Requiere GEMINI_API_KEY.",
        "cwd": ROOT_DIR,
        "cmd": [sys.executable, "scripts/verify_with_gemini.py", "--collection", "all", "--hours", "2"],
        "default_checked": bool(os.environ.get("GEMINI_API_KEY")),
    },
    {
        "id": "build_web_regions",
        "project": "WINE³ai",
        "badge": "GIS",
        "icon": "🗺️",
        "title": "Capa ligera del mapa · Simplificar wine_regions para la web",
        "desc": "Regenera data/wine_regions.min.js / .min.geojson desde la geometría maestra.",
        "cwd": ROOT_DIR,
        "cmd": [sys.executable, "scripts/build_web_regions.py"],
        "default_checked": False,
    },
    {
        "id": "wine_compile_dawn",
        "project": "WINE³ai",
        "badge": "Auto-Compilación",
        "icon": "📦",
        "title": "Amanecer · Compilar Catálogo y Regiones Subsanadas de WINE³ai",
        "desc": "Al terminar la tanda nocturna a las 06:45, compila automáticamente todas las nuevas regiones subsanadas en los ficheros listos para producción.",
        "cwd": ROOT_DIR,
        "cmd": [sys.executable, "scripts/compile_generated_data.py"],
        "default_checked": True,
    },
    {
        "id": "st3lla_calibrate",
        "project": "ST3LLA",
        "badge": "✓ Ya completado",
        "icon": "✨",
        "title": "Opcional · ST3LLA Recalibración Anti-Grano Real-ESRGAN",
        "desc": "Ya completado y desplegado en https://st3lla.jreyes13.net. Desmarcado por defecto.",
        "cwd": ST3LLA_DIR,
        "cmd": [ST3LLA_PYTHON, "scripts/copernicus/st3lla_sequential_pipeline.py", "--stage", "calibrate"],
        "default_checked": False,
    },
    {
        "id": "st3lla_deploy",
        "project": "ST3LLA",
        "badge": "✓ Ya desplegado",
        "icon": "🚀",
        "title": "Opcional · ST3LLA Republicar en st3lla.jreyes13.net",
        "desc": "Ya desplegado en vivo. Desmarcado por defecto.",
        "cwd": ST3LLA_DIR,
        "cmd": [ST3LLA_PYTHON, "scripts/copernicus/st3lla_sequential_pipeline.py", "--stage", "deploy"],
        "default_checked": False,
    },
]

if not ST3LLA_ENABLED:
    SEQUENTIAL_TASK_CATALOG = [t for t in SEQUENTIAL_TASK_CATALOG if t.get("project") != "ST3LLA"]

TASK_BY_ID = {t["id"]: t for t in SEQUENTIAL_TASK_CATALOG}


class SequentialQueueManager:
    def __init__(self):
        self.lock = threading.Lock()
        self.running = False
        self.stop_requested = False
        self.skip_requested = False
        self.continue_on_error = True
        self.stop_at_hhmm = ""
        self.queue_ids = []
        self.current_task_id = None
        self.current_proc = None
        self.queue_started_at = None
        self.task_states = {
            t["id"]: {"status": "idle", "duration_s": None, "exit_code": None, "started_at": None}
            for t in SEQUENTIAL_TASK_CATALOG
        }

    def _append_log(self, line):
        ts = datetime.now().strftime("%H:%M:%S")
        with open(LOG_FILE_SEQ_QUEUE, "a", encoding="utf-8") as f:
            f.write(f"[{ts}] {line}\n")

    def _past_deadline(self):
        if not self.stop_at_hhmm:
            return False
        now_hhmm = datetime.now().strftime("%H:%M")
        return now_hhmm == self.stop_at_hhmm

    def start_queue(self, task_ids, continue_on_error=True, stop_at_hhmm="", custom_task=None):
        with self.lock:
            if self.running:
                return False, "La cola secuencial ya está en ejecución."
            valid_ids = [tid for tid in task_ids if tid in TASK_BY_ID]
            if not valid_ids and not custom_task:
                return False, "Selecciona al menos una tarea para lanzar la cola secuencial."

            self.running = True
            self.stop_requested = False
            self.skip_requested = False
            self.continue_on_error = bool(continue_on_error)
            self.stop_at_hhmm = (stop_at_hhmm or "").strip()
            self.queue_ids = valid_ids
            self.queue_started_at = time.time()

            for pos, tid in enumerate(valid_ids, 1):
                self.task_states[tid] = {
                    "status": "queued",
                    "queue_pos": pos,
                    "duration_s": None,
                    "exit_code": None,
                    "started_at": None,
                }

        t = threading.Thread(target=self._worker_loop, args=(valid_ids, custom_task), daemon=True)
        t.start()
        total = len(valid_ids) + (1 if custom_task else 0)
        return True, f"Cola secuencial iniciada ({total} tarea(s) en orden estricto)."

    def _worker_loop(self, task_ids, custom_task=None):
        items = []
        if custom_task:
            items.append(custom_task)
        for tid in task_ids:
            items.append(TASK_BY_ID[tid])

        self._append_log("=========================================================================")
        self._append_log(f"⛓️ INICIANDO COLA SECUENCIAL ({len(items)} TAREA(S)) · HOST LM STUDIO: {LM_STUDIO_HOST}")
        self._append_log("=========================================================================")

        for idx, item in enumerate(items, 1):
            tid = item["id"]
            with self.lock:
                if self.stop_requested:
                    if tid in self.task_states:
                        self.task_states[tid]["status"] = "stopped"
                    continue
                if self._past_deadline():
                    self._append_log(f"⏰ Hora límite ({self.stop_at_hhmm}) alcanzada antes del paso {idx}. Deteniendo cola.")
                    self.stop_requested = True
                    if tid in self.task_states:
                        self.task_states[tid]["status"] = "stopped"
                    continue

                self.current_task_id = tid
                self.skip_requested = False
                t_start = time.time()
                if tid in self.task_states:
                    self.task_states[tid] = {
                        "status": "running",
                        "queue_pos": idx,
                        "duration_s": 0.0,
                        "exit_code": None,
                        "started_at": t_start,
                    }

            self._append_log(f"\n▶ [PASO {idx}/{len(items)}] {item['title']}")
            self._append_log(f"  Directorio: {item['cwd']} | Comando: {' '.join(item['cmd'])}")

            env = build_subprocess_env()
            env["LM_STUDIO_HOST"] = LM_STUDIO_HOST
            env["PYTHONUNBUFFERED"] = "1"

            log_fh = open(LOG_FILE_SEQ_QUEUE, "a", encoding="utf-8")
            try:
                proc = subprocess.Popen(
                    item["cmd"],
                    cwd=item["cwd"],
                    stdout=log_fh,
                    stderr=subprocess.STDOUT,
                    env=env,
                )
                with self.lock:
                    self.current_proc = proc

                while proc.poll() is None:
                    time.sleep(0.8)
                    with self.lock:
                        if tid in self.task_states and self.task_states[tid]["started_at"]:
                            self.task_states[tid]["duration_s"] = round(time.time() - self.task_states[tid]["started_at"], 1)
                        if self.stop_requested or self.skip_requested or self._past_deadline():
                            try:
                                terminate_pid(proc.pid)
                            except Exception:
                                pass
                            break

                rc = proc.wait(timeout=10)
            except Exception as e:
                self._append_log(f"❌ Excepción lanzando {tid}: {e}")
                rc = -1
            finally:
                log_fh.close()
                with self.lock:
                    self.current_proc = None

            dur = round(time.time() - t_start, 1)
            with self.lock:
                was_stopped = self.stop_requested
                was_skipped = self.skip_requested
                if tid in self.task_states:
                    if was_stopped:
                        self.task_states[tid]["status"] = "stopped"
                    elif was_skipped:
                        self.task_states[tid]["status"] = "skipped"
                    elif rc == 0:
                        self.task_states[tid]["status"] = "completed"
                    else:
                        self.task_states[tid]["status"] = "failed"
                    self.task_states[tid]["duration_s"] = dur
                    self.task_states[tid]["exit_code"] = rc

            if was_stopped:
                self._append_log(f"⏹ Tarea '{item['title']}' detenida por el usuario tras {dur}s.")
                break
            elif was_skipped:
                self._append_log(f"⏭️ Tarea '{item['title']}' saltada tras {dur}s. Pasando a la siguiente...")
                continue
            elif rc == 0:
                self._append_log(f"✅ [PASO {idx}/{len(items)} COMPLETADO] {item['title']} ({dur}s)")
            else:
                self._append_log(f"❌ [PASO {idx}/{len(items)} ERROR código {rc}] {item['title']} ({dur}s)")
                if not self.continue_on_error:
                    self._append_log("⚠️ Cola detenida porque 'Continuar si falla' está desactivado.")
                    break

        with self.lock:
            for tid, st in self.task_states.items():
                if st.get("status") == "queued":
                    st["status"] = "stopped"
            self.running = False
            self.current_task_id = None
            self.current_proc = None

        self._append_log("🏁 COLA SECUENCIAL FINALIZADA.\n")

    def skip_current(self):
        with self.lock:
            if not self.running:
                return False, "No hay ninguna tarea ejecutándose en la cola."
            self.skip_requested = True
            return True, "Saltando tarea actual; la siguiente comenzará en unos segundos..."

    def stop_all(self):
        with self.lock:
            if not self.running:
                return False, "La cola secuencial no está en ejecución."
            self.stop_requested = True
            return True, "Deteniendo tarea activa y cancelando el resto de la cola..."

    def reset_states(self):
        with self.lock:
            if self.running:
                return False, "No se puede reiniciar mientras la cola está en ejecución."
            for tid in self.task_states:
                self.task_states[tid] = {"status": "idle", "duration_s": None, "exit_code": None, "started_at": None}
            return True, "Estados de la cola reiniciados."

    def snapshot(self):
        with self.lock:
            pid = self.current_proc.pid if self.current_proc else None
            elapsed = round(time.time() - self.queue_started_at, 1) if (self.running and self.queue_started_at) else None
            tasks_out = []
            done_cnt = 0
            for t in SEQUENTIAL_TASK_CATALOG:
                st = self.task_states.get(t["id"], {})
                if st.get("status") == "completed":
                    done_cnt += 1
                tasks_out.append({
                    "id": t["id"],
                    "project": t["project"],
                    "badge": t["badge"],
                    "icon": t["icon"],
                    "title": t["title"],
                    "desc": t["desc"],
                    "default_checked": t["default_checked"],
                    "status": st.get("status", "idle"),
                    "duration_s": st.get("duration_s"),
                    "exit_code": st.get("exit_code"),
                })
            return {
                "running": self.running,
                "current_task_id": self.current_task_id,
                "current_pid": pid,
                "elapsed_s": elapsed,
                "queued_total": len(self.queue_ids),
                "completed_count": done_cnt,
                "tasks": tasks_out,
            }


SEQ_MANAGER = SequentialQueueManager()


def get_st3lla_live_summary():
    if not os.path.exists(ST3LLA_MASTER_JSON):
        return {}
    try:
        with open(ST3LLA_MASTER_JSON, "r", encoding="utf-8") as f:
            m = json.load(f)
        bench = {b["id"]: b for b in m.get("fuentecen_sr", {}).get("levels_benchmark", [])}
        return {
            "generated_at": m.get("generated_at", "--"),
            "sisr_psnr": bench.get("sisr", {}).get("psnr_db", "--"),
            "misr_psnr": bench.get("misr", {}).get("psnr_db", "--"),
            "refsr_psnr": bench.get("refsr", {}).get("psnr_db", "--"),
            "refsr_ssim": bench.get("refsr", {}).get("ssim", "--"),
            "madring_frames": len(m.get("madring_evolution", {}).get("frames", [])),
            "a11_frames": len(m.get("a11_evolution", {}).get("frames", [])),
            "harvest_r2": m.get("ribera_harvest_correlation", {}).get("metrics", {}).get("multi_season_r2", "--"),
            "harvest_mae": m.get("ribera_harvest_correlation", {}).get("metrics", {}).get("loocv_mae_million_kg", "--"),
            "custom_count": len(m.get("custom_explorations", [])),
        }
    except Exception:
        return {}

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

    exam_count = 0
    exam_file = os.path.join(GEN_DIR, "exam_questions.json")
    if os.path.exists(exam_file):
        try:
            with open(exam_file, "r", encoding="utf-8") as f:
                exam_count = len(json.load(f))
        except Exception:
            pass

    target_articles = 400
    target_cards = 550
    target_grapes = 470
    target_producers = 111
    total_target = target_articles + target_cards + target_grapes

    pending_articles = max(0, target_articles - articles_count)
    pending_cards = max(0, target_cards - cards_count)
    pending_grapes = max(0, target_grapes - grapes_count)
    pending_producers = max(0, target_producers - producers_count)
    total_pending = pending_articles + pending_cards + pending_grapes
    total_generated = articles_count + cards_count + grapes_count
    percent_done = min(100.0, round((total_generated / total_target) * 100, 1)) if total_target else 0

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
        "exam_questions": exam_count,
        "exam_target": 427,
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
            exam_running, exam_pid = check_process_alive(PID_FILE_EXAM)
            lm_ok, lm_active, lm_models = check_lm_studio_health()

            self._send_json({
                "worker": {"running": worker_running, "pid": worker_pid},
                "auditor": {"running": auditor_running, "pid": auditor_pid},
                "producers": {"running": producers_running, "pid": producers_pid},
                "corrector": {"running": corrector_running, "pid": corrector_pid},
                "esquire": {"running": esquire_running, "pid": esquire_pid},
                "exam": {"running": exam_running, "pid": exam_pid},
                "seq_queue": SEQ_MANAGER.snapshot(),
                "st3lla": get_st3lla_live_summary(),
                "lm_studio": {"ok": lm_ok, "active_model": lm_active, "models": lm_models, "host": LM_STUDIO_HOST},
                "stats": get_stats(),
                "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            })
        elif url.path == "/api/logs":
            params = url.query
            target = "worker"
            line_limit = 60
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
            elif "target=exam" in params:
                target = "exam"
                log_file = LOG_FILE_EXAM
            elif "target=seq_queue" in params:
                target = "seq_queue"
                log_file = LOG_FILE_SEQ_QUEUE
                line_limit = 95
            else:
                log_file = LOG_FILE_WORKER

            self._send_json({
                "target": target,
                "logs": get_recent_logs(log_file, line_limit)
            })
        elif url.path == "/api/st3lla_stage_reports":
            out_md = []
            for fn in (sorted(glob.glob(os.path.join(ST3LLA_REPORTS_DIR, "stage*.md"))) if ST3LLA_ENABLED else []):
                try:
                    with open(fn, "r", encoding="utf-8") as f:
                        out_md.append(f"<!-- {os.path.basename(fn)} -->\n" + f.read().strip())
                except Exception:
                    pass
            if out_md:
                self._send_json({"ok": True, "content": "\n\n---\n\n".join(out_md)})
            else:
                self._send_json({"ok": False, "content": "# Aún no se han ejecutado etapas con informe en data/st3lla_sr/reports/."})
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

        # ---------------- EXAM QUESTIONS GENERATOR ----------------
        elif url.path == "/api/exam/start":
            running, pid = check_process_alive(PID_FILE_EXAM)
            if running:
                self._send_json({"ok": False, "msg": f"El generador de examen ya está ejecutándose (PID {pid})."})
                return
            mode = data.get("mode", "indefinite")
            cmd = [sys.executable, "scripts/generate_exam_questions.py"]
            if mode == "indefinite":
                cmd.append("--indefinite")
            elif mode == "limit_10":
                cmd += ["--limit", "10"]
            elif mode == "hours_1":
                cmd += ["--hours", "1"]
            elif mode == "hours_7":
                cmd += ["--hours", "7"]
            elif mode == "end_0730":
                cmd += ["--end", "07:30"]
            elif mode == "end_1615":
                cmd += ["--end", "16:15"]

            log_out = open(LOG_FILE_EXAM, "a", encoding="utf-8")
            proc = subprocess.Popen(cmd, cwd=ROOT_DIR, stdout=log_out, stderr=subprocess.STDOUT)
            with open(PID_FILE_EXAM, "w") as f:
                f.write(str(proc.pid))
            self._send_json({"ok": True, "msg": f"Generador de Examen Test iniciado (PID {proc.pid}).", "pid": proc.pid})

        elif url.path == "/api/exam/stop":
            running, pid = check_process_alive(PID_FILE_EXAM)
            if not running:
                self._send_json({"ok": False, "msg": "El generador de examen no está en ejecución."})
                return
            try:
                os.kill(pid, signal.SIGTERM)
                time.sleep(1)
                if os.path.exists(PID_FILE_EXAM):
                    os.remove(PID_FILE_EXAM)
                self._send_json({"ok": True, "msg": f"Generador de examen (PID {pid}) detenido correctamente."})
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

        # ---------------- SEQUENTIAL QUEUE ENDPOINTS ----------------
        elif url.path == "/api/seq_queue/start":
            task_ids = data.get("task_ids", [])
            cont_err = bool(data.get("continue_on_error", True))
            stop_at = data.get("stop_at", "")
            ok, msg = SEQ_MANAGER.start_queue(task_ids, continue_on_error=cont_err, stop_at_hhmm=stop_at)
            self._send_json({"ok": ok, "msg": msg})

        elif url.path == "/api/seq_queue/run_one":
            tid = data.get("task_id", "")
            ok, msg = SEQ_MANAGER.start_queue([tid], continue_on_error=True)
            self._send_json({"ok": ok, "msg": msg})

        elif url.path == "/api/seq_queue/skip_current":
            ok, msg = SEQ_MANAGER.skip_current()
            self._send_json({"ok": ok, "msg": msg})

        elif url.path == "/api/seq_queue/stop":
            ok, msg = SEQ_MANAGER.stop_all()
            self._send_json({"ok": ok, "msg": msg})

        elif url.path == "/api/seq_queue/reset":
            ok, msg = SEQ_MANAGER.reset_states()
            self._send_json({"ok": ok, "msg": msg})

        # ---------------- ST3LLA & TRISAT ORCHESTRATION (INDEPENDENT) ----------------
        elif url.path == "/api/stella/analyze":
            prompt = data.get("prompt", "")
            system_prompt = (
                "Eres el motor científico de teledetección espacial y Super-Resolución True-Color del proyecto "
                "100% independiente ST3LLA (Copernicus Sentinel-2 L2A 10m, Sentinel-1 C-SAR y PNOA 0.25m). "
                "Especializado en redes neuronales RRDB-SRNet8x, Deep MISR multi-órbita, RefSR con puerta de cambio, "
                "seguimiento de obra civil rápida (Madring F1, Autovía A-11), correlación agro-climática de cosechas "
                "y deforestación cafetalera. Responde en español con rigor físico y formato Markdown."
            )
            ok, result = query_lm_studio(prompt, system_prompt=system_prompt, max_tokens=1200)
            self._send_json({"ok": ok, "result": result})

        elif url.path == "/api/stella/custom_coords":
            if not ST3LLA_ENABLED:
                self._send_json({"ok": False, "msg": "Integración ST3LLA desactivada (define ST3LLA_DIR)."})
                return
            name = data.get("name", "Exploracion_ST3LLA")
            lat = float(data.get("lat", 40.4718))
            lon = float(data.get("lon", -3.6200))
            date1 = data.get("date1", "2025-03-31")
            date2 = data.get("date2", "2026-09-21")
            custom_item = {
                "id": "st3lla_custom_coords",
                "title": f"Coordenadas a la Carta: {name} ({lat}, {lon})",
                "cwd": ST3LLA_DIR,
                "cmd": [
                    ST3LLA_PYTHON, "scripts/copernicus/st3lla_sequential_pipeline.py",
                    "--stage", "custom",
                    "--name", str(name),
                    "--lat", str(lat),
                    "--lon", str(lon),
                    "--date1", str(date1),
                    "--date2", str(date2),
                ],
            }
            ok, msg = SEQ_MANAGER.start_queue([], continue_on_error=True, custom_task=custom_item)
            self._send_json({"ok": ok, "msg": msg})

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

                # 1. Compile generated data (si falla, NO se commitea ni se despliega)
                comp_res = subprocess.run(
                    [sys.executable, "scripts/compile_generated_data.py"],
                    cwd=ROOT_DIR,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    env=sub_env,
                )
                if comp_res.returncode != 0:
                    self._send_json({
                        "ok": False,
                        "msg": "🚨 DESPLIEGUE BLOQUEADO: la compilación de datos falló.",
                        "details": (comp_res.stdout or "") + (comp_res.stderr or ""),
                    })
                    return
                results.append("✓ Compilación local completada.")

                # 2. Git commit
                timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")
                git_bin = find_git_executable()
                subprocess.run([
                    git_bin, "add",
                    "data/", "reports/", "scripts/", "config/", "api/",
                    "winepedia.html", "flashcards.html", "sebastianus.html",
                    "map.html", "roadmap.html", "radar.html", "iconic.html", "exam.html", "app.js", "style.css",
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

                # 3. Rsync al VPS (cuando rsync y la clave SSH estén disponibles)
                rsync_bin = shutil.which("rsync")
                ssh_bin = shutil.which("ssh")
                remote = f"{DEPLOY_USER}@{DEPLOY_HOST}"
                if rsync_bin and ssh_bin and os.path.exists(DEPLOY_KEY):
                    deploy_items = [
                        "winepedia.html", "flashcards.html", "sebastianus.html", "map.html", "roadmap.html", "radar.html", "iconic.html", "exam.html",
                        "app.js", "style.css", "index.html", "index_es.html", "sw.js", "manifest.json", ".htaccess",
                        "grapes.html", "grapes.js", "grapes.css", "OVERNIGHT_REPORT.md",
                        "assets", "libs", "data", "reports", "api",
                    ]
                    deploy_items = [p for p in deploy_items if os.path.exists(os.path.join(ROOT_DIR, p))]
                    rsync_args = [
                        rsync_bin, "-avz",
                        # Nunca publicar checkpoints, maestros pesados ni secretos
                        "--exclude", "data/generated/", "--exclude", "data/raw/",
                        "--exclude", "data/wine_regions.geojson", "--exclude", "*.log", "--exclude", ".env",
                        "-e", "ssh " + " ".join(SSH_OPTS),
                    ] + deploy_items + [f"{remote}:{DEPLOY_PATH}"]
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
                        results.append(f"✓ Sincronización con {DEPLOY_HOST} completada (usuario {DEPLOY_USER}).")
                    else:
                        results.append("⚠️ Rsync terminó con errores (revisa detalles).")

                    # 4. Permisos remotos (chown sólo si se despliega como root)
                    remote_cmd = (
                        f"find {DEPLOY_PATH} -type f -exec chmod 644 {{}} + && "
                        f"find {DEPLOY_PATH} -type d -exec chmod 755 {{}} +"
                    )
                    if DEPLOY_USER == "root" and DEPLOY_OWNER:
                        remote_cmd += f" && chown -R {DEPLOY_OWNER} {DEPLOY_PATH}"
                        results.append("⚠️ Desplegando como root: crea un usuario de despliegue y define WINE3AI_DEPLOY_USER.")
                    subprocess.run([ssh_bin] + SSH_OPTS + [remote, remote_cmd],
                                   capture_output=True, text=True, encoding="utf-8", errors="replace", env=sub_env)
                    results.append("✓ Permisos web (644/755) aplicados.")
                else:
                    results.append(f"ℹ Despliegue omitido en este equipo (requiere rsync y la clave {DEPLOY_KEY}).")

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
        <button onclick="switchProject('seq')" id="nav-btn-seq" class="flex items-center gap-2 px-4 py-2 rounded-xl bg-white/5 text-slate-400 hover:text-white border border-white/10 transition-all">
          <span>⛓️</span> Cola Secuencial
          <span id="seq-nav-pill" class="text-[9px] px-1.5 py-0.5 rounded-full bg-indigo-500/30 text-indigo-200 border border-indigo-400/40 font-bold">NUEVO</span>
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
        <div class="text-xl sm:text-2xl font-bold text-rose-300"><span id="stat-grapes">--</span> <span class="text-xs font-normal text-slate-500">/ 470</span></div>
        <div class="text-[9px] text-slate-400 mt-0.5" id="stat-grapes-sub">Quedan -- pendientes</div>
      </div>
      <div class="p-4 rounded-2xl bg-[#12141c]/80 border border-white/10">
        <div class="flex items-center justify-between text-[10px] text-slate-400 uppercase tracking-wider mb-1">
          <span>👑 Productores</span>
          <span id="stat-producers-badge" class="text-emerald-400 font-bold">✓ 100%</span>
        </div>
        <div class="text-xl sm:text-2xl font-bold text-yellow-300"><span id="stat-producers">0</span> <span class="text-xs font-normal text-slate-500">/ 111</span></div>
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
              <option value="" selected>🌍 Todos los Países (31 pendientes)</option>
              <option value="Spain">🇪🇸 España (DOP / IGP / Pagos)</option>
            </select>
          </div>
          <div>
            <label class="block text-xs font-mono text-slate-400 mb-1.5">Tiempo Límite:</label>
            <select id="corrector-preset" class="w-full px-3 py-2 rounded-xl bg-black/50 border border-white/15 text-white font-mono text-xs focus:outline-none focus:border-amber-400">
              <option value="indefinite" selected>♾️ Indefinido (Hasta completar el 100%)</option>
              <option value="hours_1">⏱️ 1 Hora</option>
              <option value="end_1615">💼 Hasta 16:15</option>
              <option value="end_0645">🌙 Hasta 06:45 (Overnight)</option>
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

      <!-- Box 6: Generador de Preguntas de Examen (Test WSET 3 / CMS / ASI) -->
      <div class="md:col-span-2 p-6 rounded-3xl bg-gradient-to-r from-[#121622] via-[#151828] to-[#12141c] border border-indigo-500/25 shadow-lg space-y-4">
        <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-2 border-b border-white/10 pb-3">
          <div class="flex items-center gap-2.5">
            <span class="text-xl">📝</span>
            <div>
              <h2 class="text-base font-bold font-serif-wine text-white">Simulador de Examen — Preguntas Tipo Test (WSET 3 / CMS / ASI)</h2>
              <p class="text-[11px] font-mono text-slate-400">
                Genera preguntas de 4 opciones (A/B/C/D) bilingües desde WINEp3dIA (<span id="exam-stats-text" class="text-indigo-300 font-bold">0 / 427 preguntas</span>)
              </p>
            </div>
          </div>
          <span id="exam-status-badge" class="text-xs font-mono px-2.5 py-0.5 rounded-full bg-slate-800 text-slate-400 border border-white/10 self-start sm:self-center">
            ⚪ Detenido
          </span>
        </div>

        <div class="grid grid-cols-1 sm:grid-cols-2 gap-3 items-end">
          <div>
            <label class="block text-xs font-mono text-slate-400 mb-1.5">Modo / Límite:</label>
            <select id="exam-preset" class="w-full px-3 py-2.5 rounded-xl bg-black/50 border border-white/15 text-white font-mono text-xs focus:outline-none focus:border-indigo-400">
              <option value="indefinite" selected>♾️ Generar todas las pendientes (hasta 427)</option>
              <option value="end_0730">🌙 Toda la noche (hasta las 07:30)</option>
              <option value="hours_7">⏱️ 7 Horas</option>
              <option value="hours_1">⏱️ 1 Hora</option>
              <option value="limit_10">🧪 Prueba rápida (10 preguntas)</option>
              <option value="end_1615">💼 Hasta las 16:15</option>
            </select>
          </div>
          <div class="flex items-center gap-3">
            <button id="btn-exam-start" onclick="startExam()" class="flex-1 py-2.5 px-4 rounded-xl bg-gradient-to-r from-indigo-500 to-violet-500 hover:from-indigo-400 hover:to-violet-400 text-white font-mono text-xs font-bold transition-all shadow-lg flex items-center justify-center gap-2 active:scale-95">
              <span>▶</span> Generar Preguntas Test
            </button>
            <button id="btn-exam-stop" onclick="stopExam()" class="py-2.5 px-5 rounded-xl bg-red-950 hover:bg-red-900 text-red-200 border border-red-800/50 font-mono text-xs font-semibold transition-all flex items-center justify-center gap-2 active:scale-95 disabled:opacity-30" disabled>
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
          <button id="tab-log-exam" onclick="switchLogTab('exam')" class="px-3.5 py-1.5 rounded-xl bg-white/5 text-slate-400 hover:text-white border border-white/10 transition-all">
            📝 Examen Test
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
  <!-- VIEW NEW: COLA SECUENCIAL DE TAREAS (GPU MPS + LM STUDIO · 0 TOKENS)  -->
  <!-- ===================================================================== -->
  <div id="view-seq" class="hidden space-y-6">
    <!-- Hero Header & Master Progress -->
    <div class="p-6 rounded-3xl bg-gradient-to-r from-indigo-950/50 via-[#131726] to-[#12141c] border border-indigo-500/35 shadow-xl space-y-4">
      <div class="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
        <div class="flex items-center gap-3.5">
          <div class="w-12 h-12 rounded-2xl bg-indigo-500/20 border border-indigo-400/40 flex items-center justify-center text-2xl shadow-inner shrink-0">
            ⛓️
          </div>
          <div>
            <div class="flex flex-wrap items-center gap-2">
              <h2 class="text-xl font-bold font-mono text-white tracking-wide">
                Orquestador de Cola Secuencial Desatendida
              </h2>
              <span id="seq-global-badge" class="text-xs font-mono px-2.5 py-0.5 rounded-full bg-white/10 text-slate-300 border border-white/15">
                ⚪ En espera
              </span>
            </div>
            <p class="text-xs text-slate-400 font-mono mt-0.5">
              Ejecuta etapas una tras otra sin colisiones de VRAM ni gasto de tokens online (GPU Apple Metal MPS + Modelo cargado en LM Studio).
            </p>
          </div>
        </div>

        <div class="flex flex-wrap items-center gap-2 text-xs font-mono">
          <button onclick="viewSt3llaReports()" class="px-3.5 py-2 rounded-xl bg-amber-500/15 hover:bg-amber-500/25 text-amber-300 border border-amber-500/35 font-bold transition-all">
            📄 Informes Etapas (MD)
          </button>
          <a href="https://st3lla.jreyes13.net/app.html" target="_blank" class="px-3.5 py-2 rounded-xl bg-emerald-500/15 hover:bg-emerald-500/25 text-emerald-300 border border-emerald-500/35 font-bold transition-all">
            🌐 Abrir ST3LLA Studio ↗
          </a>
        </div>
      </div>

      <!-- Progress Bar -->
      <div class="space-y-1.5">
        <div class="flex items-center justify-between text-xs font-mono text-slate-300">
          <span id="seq-progress-label">Selecciona las etapas en orden y pulsa «Lanzar Cola Secuencial»</span>
          <span id="seq-elapsed-label" class="text-indigo-300 font-bold">0 / 5 completadas</span>
        </div>
        <div class="w-full bg-black/60 rounded-full h-3 p-0.5 border border-white/10">
          <div id="seq-progress-bar" class="bg-gradient-to-r from-indigo-500 via-cyan-400 to-emerald-400 h-2 rounded-full transition-all duration-500" style="width: 0%"></div>
        </div>
      </div>

      <!-- Master Action Buttons & Queue Options -->
      <div class="flex flex-col xl:flex-row xl:items-center justify-between gap-3 pt-1 border-t border-white/10">
        <div class="flex flex-wrap items-center gap-2.5">
          <button id="btn-seq-start" onclick="startSequentialQueue()" class="px-5 py-2.5 rounded-xl bg-gradient-to-r from-indigo-500 to-cyan-500 hover:from-indigo-400 hover:to-cyan-400 text-black font-mono text-xs font-bold shadow-lg transition-all active:scale-95 flex items-center gap-2">
            <span>▶</span> Lanzar Cola Secuencial Seleccionada
          </button>
          <button id="btn-seq-skip" onclick="skipSeqTask()" disabled class="px-4 py-2.5 rounded-xl bg-amber-950/70 hover:bg-amber-900 text-amber-200 border border-amber-700/50 font-mono text-xs font-semibold transition-all disabled:opacity-30">
            ⏭️ Saltar Actual
          </button>
          <button id="btn-seq-stop" onclick="stopSequentialQueue()" disabled class="px-4 py-2.5 rounded-xl bg-red-950 hover:bg-red-900 text-red-200 border border-red-800/50 font-mono text-xs font-semibold transition-all disabled:opacity-30">
            ⏹ Detener Cola
          </button>
          <button id="btn-seq-reset" onclick="resetSequentialQueue()" class="px-3.5 py-2.5 rounded-xl bg-white/5 hover:bg-white/10 text-slate-300 border border-white/10 font-mono text-xs transition-all">
            🔄 Reiniciar Estados
          </button>
        </div>

        <div class="flex flex-wrap items-center gap-3 text-xs font-mono">
          <label class="flex items-center gap-2 px-3 py-1.5 rounded-xl bg-black/40 border border-white/10 text-slate-300 cursor-pointer">
            <input type="checkbox" id="seq-continue-error" checked class="rounded accent-indigo-500">
            <span>Continuar si una etapa falla</span>
          </label>
          <div class="flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-black/40 border border-white/10 text-slate-300">
            <span class="text-slate-400">Parada opcional:</span>
            <select id="seq-stop-at" class="bg-transparent text-cyan-300 font-bold focus:outline-none">
              <option value="" selected>Sin límite</option>
              <option value="06:45">06:45 (Mañana)</option>
              <option value="16:15">16:15 (Tarde)</option>
              <option value="23:55">23:55 (Noche)</option>
            </select>
          </div>
        </div>
      </div>

      <div id="seq-feedback" class="hidden p-3 rounded-xl bg-black/60 border border-indigo-500/30 text-xs font-mono text-indigo-200"></div>
    </div>

    <!-- Preset Selection Bar + Ordered Task Queue Cards -->
    <div class="p-6 rounded-3xl bg-[#12141c] border border-white/10 shadow-lg space-y-4">
      <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-2 border-b border-white/10 pb-3">
        <div>
          <h3 class="text-base font-bold font-mono text-white">📋 Secuencia de Ejecución (Puedes marcar/desmarcar, reordenar ↑↓ o lanzar 1 sola)</h3>
          <p class="text-[11px] font-mono text-slate-400">Las tareas marcadas se ejecutarán estrictamente de arriba abajo de una en una.</p>
        </div>
        <div class="flex flex-wrap items-center gap-2 text-[11px] font-mono">
          <button onclick="selectSeqPreset('esrgan_polish')" class="px-3 py-1.5 rounded-lg bg-emerald-500/20 text-emerald-300 border border-emerald-500/40 font-bold hover:bg-emerald-500/30">
            ✨ Pulido Anti-Grano + Deploy (~6 min)
          </button>
          <button onclick="selectSeqPreset('st3lla_full')" class="px-3 py-1.5 rounded-lg bg-indigo-500/20 text-indigo-300 border border-indigo-500/40 font-bold hover:bg-indigo-500/30">
            🛰️ Todo ST3LLA
          </button>
          <button onclick="selectSeqPreset('none')" class="px-3 py-1.5 rounded-lg bg-white/5 text-slate-400 border border-white/10 hover:text-white">
            Desmarcar todo
          </button>
        </div>
      </div>

      <div id="seq-tasks-container" class="space-y-2.5">
        <div class="p-4 text-xs font-mono text-slate-400">Cargando catálogo de tareas secuenciales...</div>
      </div>
    </div>

    <!-- Live Console Output for Sequential Queue -->
    <div class="p-6 rounded-3xl bg-[#12141c] border border-white/10 shadow-lg space-y-3">
      <div class="flex items-center justify-between border-b border-white/10 pb-3">
        <div class="flex items-center gap-2 text-xs font-mono">
          <span class="w-2.5 h-2.5 rounded-full bg-indigo-400 animate-pulse"></span>
          <span class="font-bold text-white">Consola en Tiempo Real — Cola Secuencial (`st3lla/logs/sequential_queue.log`)</span>
        </div>
        <button onclick="fetchSeqLogs()" class="text-xs font-mono text-slate-400 hover:text-white px-2.5 py-1 rounded-lg bg-white/5 border border-white/10">
          🔄 Refrescar Log
        </button>
      </div>
      <pre id="seq-log-console" class="w-full p-4 rounded-2xl bg-black/75 border border-white/10 text-[11px] font-mono text-slate-300 overflow-x-auto max-h-80 overflow-y-auto leading-relaxed">Esperando inicio de tareas secuenciales...</pre>
    </div>
  </div>

  <!-- ===================================================================== -->
  <!-- VIEW 2: ST3LLA (Independent Copernicus Super-Resolution & Cortinillas)-->
  <!-- ===================================================================== -->
  <div id="view-stella" class="hidden space-y-6">
    <div class="p-6 rounded-3xl bg-gradient-to-r from-emerald-950/40 via-[#131b18] to-[#12141c] border border-emerald-500/30 shadow-xl space-y-3">
      <div class="flex flex-col lg:flex-row lg:items-center justify-between gap-3">
        <div class="flex items-center gap-3">
          <div class="w-12 h-12 rounded-2xl bg-emerald-500/20 border border-emerald-500/40 flex items-center justify-center text-2xl shadow-inner">
            🛰️
          </div>
          <div>
            <div class="flex flex-wrap items-center gap-2">
              <h2 class="text-xl font-bold font-mono text-white tracking-wide">
                ST3LLA — Super-Resolución Fotográfica True-Color & Cortinillas
              </h2>
              <span class="text-[10px] font-mono px-2 py-0.5 rounded-full bg-emerald-500/20 text-emerald-300 border border-emerald-500/30">Proyecto Independiente</span>
            </div>
            <p class="text-xs text-slate-400 font-mono mt-0.5">
              Copernicus Sentinel-2 (10m → 1.25m RRDB-SRNet8x / Deep MISR / RefSR) · Fuentecén · Madring F1 · Autovía A-11 · Cosechas D.O. · Café
            </p>
          </div>
        </div>
        <div class="flex flex-wrap items-center gap-2 text-xs font-mono">
          <button onclick="switchProject('seq')" class="px-3.5 py-2 rounded-xl bg-indigo-500/20 hover:bg-indigo-500/30 text-indigo-200 border border-indigo-400/40 font-bold transition-all">
            ⛓️ Ir a Cola Secuencial (Etapas 1→5)
          </button>
          <a href="https://st3lla.jreyes13.net" target="_blank" class="px-3.5 py-2 rounded-xl bg-emerald-500/20 hover:bg-emerald-500/30 text-emerald-300 border border-emerald-500/40 font-bold transition-all">
            🌐 st3lla.jreyes13.net ↗
          </a>
        </div>
      </div>
    </div>

    <!-- Live Metrics Read Directly from ST3LLA Master JSON -->
    <div class="grid grid-cols-2 sm:grid-cols-4 gap-3 font-mono">
      <div class="p-4 rounded-2xl bg-[#12141c]/80 border border-white/10">
        <div class="text-[10px] text-slate-400 mb-1">FUENTECÉN BENCHMARK</div>
        <div class="text-lg font-bold text-emerald-300"><span id="st3lla-refsr-psnr">--</span> dB · SSIM <span id="st3lla-refsr-ssim">--</span></div>
        <div class="text-[10px] text-slate-400 mt-1">SISR: <span id="st3lla-sisr-psnr">--</span> dB | MISR: <span id="st3lla-misr-psnr">--</span> dB</div>
      </div>
      <div class="p-4 rounded-2xl bg-[#12141c]/80 border border-white/10">
        <div class="text-[10px] text-slate-400 mb-1">OBRA CIVIL SIN GOOGLE MAPS</div>
        <div class="text-lg font-bold text-white"><span id="st3lla-madring-cnt">--</span> Hitos Madring F1</div>
        <div class="text-[10px] text-cyan-400 mt-1"><span id="st3lla-a11-cnt">--</span> Hitos Autovía A-11</div>
      </div>
      <div class="p-4 rounded-2xl bg-[#12141c]/80 border border-white/10">
        <div class="text-[10px] text-slate-400 mb-1">COSECHAS D.O. (2017–2026)</div>
        <div class="text-lg font-bold text-amber-300">R² = <span id="st3lla-r2">--</span></div>
        <div class="text-[10px] text-slate-400 mt-1">LOOCV MAE: ±<span id="st3lla-mae">--</span> M kg</div>
      </div>
      <div class="p-4 rounded-2xl bg-[#12141c]/80 border border-white/10">
        <div class="text-[10px] text-slate-400 mb-1">ÚLTIMA COMPILACIÓN ST3LLA</div>
        <div class="text-sm font-bold text-purple-300" id="st3lla-updated-at">--</div>
        <div class="text-[10px] text-purple-400 mt-1">GPU Metal MPS + Gemma Local</div>
      </div>
    </div>

    <div class="grid grid-cols-1 lg:grid-cols-2 gap-6">
      <!-- Box A: On-Demand Coordinate Super-Resolution Generator -->
      <div class="p-6 rounded-3xl bg-[#12141c] border border-white/10 shadow-lg space-y-4">
        <div class="flex items-center justify-between border-b border-white/10 pb-3">
          <div class="flex items-center gap-2">
            <span class="text-xl">📍</span>
            <h3 class="text-base font-bold text-white font-mono">Super-Resolución a la Carta por Coordenadas</h3>
          </div>
          <span class="text-xs font-mono px-2 py-0.5 rounded-full bg-emerald-950/60 text-emerald-300 border border-emerald-800/40">GPU MPS Local</span>
        </div>

        <div class="space-y-3 text-xs font-mono">
          <div>
            <label class="block text-slate-400 mb-1">Nombre del Sector / Experimento:</label>
            <input type="text" id="st3lla-cust-name" value="Circuito_Jarama_Test" class="w-full px-3 py-2 rounded-xl bg-black/50 border border-white/15 text-white focus:outline-none focus:border-emerald-400">
          </div>
          <div class="grid grid-cols-2 gap-3">
            <div>
              <label class="block text-slate-400 mb-1">Latitud (WGS84):</label>
              <input type="number" step="0.0001" id="st3lla-cust-lat" value="40.6172" class="w-full px-3 py-2 rounded-xl bg-black/50 border border-white/15 text-emerald-300 focus:outline-none focus:border-emerald-400">
            </div>
            <div>
              <label class="block text-slate-400 mb-1">Longitud (WGS84):</label>
              <input type="number" step="0.0001" id="st3lla-cust-lon" value="-3.5855" class="w-full px-3 py-2 rounded-xl bg-black/50 border border-white/15 text-emerald-300 focus:outline-none focus:border-emerald-400">
            </div>
          </div>
          <div class="grid grid-cols-2 gap-3">
            <div>
              <label class="block text-slate-400 mb-1">Fecha 1 (Antes):</label>
              <input type="text" id="st3lla-cust-d1" value="2024-06-15" class="w-full px-3 py-2 rounded-xl bg-black/50 border border-white/15 text-white focus:outline-none focus:border-emerald-400">
            </div>
            <div>
              <label class="block text-slate-400 mb-1">Fecha 2 (Después):</label>
              <input type="text" id="st3lla-cust-d2" value="2026-08-15" class="w-full px-3 py-2 rounded-xl bg-black/50 border border-white/15 text-white focus:outline-none focus:border-emerald-400">
            </div>
          </div>
          <button onclick="runStellaCustomCoords()" class="w-full py-3 px-4 rounded-xl bg-emerald-500 hover:bg-emerald-400 text-black font-mono text-xs font-bold transition-all shadow-lg flex items-center justify-center gap-2 active:scale-95">
            <span>▶</span> Descargar Sentinel-2 y Generar Super-Resolución GPU
          </button>
        </div>
      </div>

      <!-- Box B: Independent ST3LLA Technical Query with LM Studio -->
      <div class="p-6 rounded-3xl bg-[#12141c] border border-white/10 shadow-lg space-y-3 flex flex-col">
        <div class="flex items-center justify-between border-b border-white/10 pb-3">
          <h3 class="text-sm font-bold text-white font-mono flex items-center gap-2">
            <span>🧠</span> Consulta Física Teledetección & Super-Resolución (LM Studio)
          </h3>
          <span id="stella-status" class="text-xs font-mono text-slate-400">Listo</span>
        </div>
        <select id="stella-parcel" class="w-full px-3 py-2 rounded-xl bg-black/50 border border-white/15 text-white text-xs font-mono">
          <option value="Caso 1: Fuentecén — Límite físico de Nyquist en Super-Resolución Ciega SISR vs Deep MISR 16 órbitas vs RefSR con puerta de cambio">🔬 Caso 1: Fuentecén — Límite físico IA (SISR vs Deep MISR vs RefSR)</option>
          <option value="Caso 2: Circuito F1 Madring y Autovía A-11 — Seguimiento de obra civil rápida con Sentinel-2 True-Color Super-Resuelto">🏎️ Caso 2: Madring F1 y Autovía A-11 — Obra civil sin Google Maps</option>
          <option value="Caso 3: Correlación cosechas oficiales D.O. Ribera del Duero (2017-2026) con fenología Sentinel-2, SWIR y heladas ERA5">🍇 Caso 3: Correlación Cosechas Oficiales + Heladas ERA5 + SWIR</option>
          <option value="Caso 4: Deforestación cafetalera en Brasil, Vietnam y Honduras fusionando Sentinel-2 Super-Resolución y radar Sentinel-1 SAR">☕ Caso 4: Anexo Café y Deforestación (Brasil, Vietnam, Honduras)</option>
        </select>
        <input type="hidden" id="stella-indices" value="Sentinel-2 L2A 10m [B04,B03,B02,B08,B11] + PNOA 0.25m + Sentinel-1 RTC VV/VH">
        <input type="hidden" id="stella-granule" value="Serie Multitemporal Copernicus 2017-2026">
        <textarea id="stella-custom-prompt" rows="2" class="w-full p-2.5 rounded-xl bg-black/50 border border-white/15 text-white text-xs font-mono">Analiza los límites físicos de resolución, riesgos de alucinación neuronal y ventajas de la consistencia radiométrica en este caso de ST3LLA.</textarea>
        <button id="btn-stella-run" onclick="runStellaAnalysis()" class="w-full py-2.5 px-4 rounded-xl bg-white/10 hover:bg-emerald-500 hover:text-black text-emerald-300 border border-emerald-500/30 font-mono text-xs font-bold transition-all">
          ⚡ Consultar Modelo Cargado en LM Studio
        </button>
        <div id="stella-output" class="flex-1 min-h-[120px] max-h-[220px] overflow-y-auto p-3.5 rounded-2xl bg-black/70 border border-white/10 text-xs font-mono text-slate-300 leading-relaxed whitespace-pre-wrap">Usa la pestaña «⛓️ Cola Secuencial» para lanzar las etapas pesadas de entrenamiento GPU y procesado satelital en serie.</div>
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
        'seq': 'view-seq',
        'stella': 'view-stella',
        'trisat': 'view-trisat',
        'cluster': 'view-cluster'
      };
      const buttons = {
        'wine3ai': { id: 'nav-btn-wine3ai', color: 'amber' },
        'seq': { id: 'nav-btn-seq', color: 'indigo' },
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

      if (projectKey === 'seq') {
        fetchSeqLogs();
      }

      try {
        localStorage.setItem('active_project_view', projectKey);
      } catch (e) {}
    }

    // ---------------- SEQUENTIAL QUEUE FRONTEND CONTROLLER ----------------
    let seqTaskOrder = [];
    let seqCheckedMap = {};
    let seqCatalogCache = [];

    function formatSecs(s) {
      if (s === null || s === undefined) return '';
      const sec = Math.max(0, Math.round(s));
      const m = Math.floor(sec / 60);
      const r = sec % 60;
      return m > 0 ? `${m}m ${String(r).padStart(2, '0')}s` : `${r}s`;
    }

    function syncSequentialData(seqData) {
      if (!seqData || !seqData.tasks) return;
      seqCatalogCache = seqData.tasks;
      if (seqTaskOrder.length === 0) {
        seqTaskOrder = seqData.tasks.map(t => t.id);
        seqData.tasks.forEach(t => {
          seqCheckedMap[t.id] = !!t.default_checked;
        });
      }

      const pill = document.getElementById('seq-nav-pill');
      const gBadge = document.getElementById('seq-global-badge');
      const pLabel = document.getElementById('seq-progress-label');
      const eLabel = document.getElementById('seq-elapsed-label');
      const pBar = document.getElementById('seq-progress-bar');
      const btnStart = document.getElementById('btn-seq-start');
      const btnSkip = document.getElementById('btn-seq-skip');
      const btnStop = document.getElementById('btn-seq-stop');
      const btnReset = document.getElementById('btn-seq-reset');

      const byId = {};
      seqData.tasks.forEach(t => { byId[t.id] = t; });

      const selectedCount = seqTaskOrder.filter(id => seqCheckedMap[id]).length;
      const doneInQueue = seqData.tasks.filter(t => t.status === 'completed').length;
      const denom = seqData.running ? Math.max(1, seqData.queued_total) : Math.max(1, selectedCount);
      const pct = Math.min(100, Math.round((doneInQueue / denom) * 100));

      if (seqData.running) {
        const cur = byId[seqData.current_task_id];
        const curTitle = cur ? cur.title : seqData.current_task_id;
        gBadge.textContent = `🟢 Ejecutando (PID ${seqData.current_pid || '...'})`;
        gBadge.className = "text-xs font-mono px-2.5 py-0.5 rounded-full bg-emerald-950 text-emerald-300 border border-emerald-700/60 font-bold animate-pulse";
        pLabel.textContent = `En curso: ${curTitle}`;
        eLabel.textContent = `${doneInQueue} / ${seqData.queued_total} completadas · Tiempo total: ${formatSecs(seqData.elapsed_s)}`;
        pBar.style.width = `${Math.max(8, pct)}%`;
        if (pill) {
          pill.textContent = 'ACTIVA';
          pill.className = 'text-[9px] px-1.5 py-0.5 rounded-full bg-emerald-500/30 text-emerald-200 border border-emerald-400/50 font-bold animate-pulse';
        }
        btnStart.disabled = true; btnStart.classList.add('opacity-40');
        btnSkip.disabled = false;
        btnStop.disabled = false;
        btnReset.disabled = true; btnReset.classList.add('opacity-40');
      } else {
        gBadge.textContent = doneInQueue > 0 ? `✅ Lista (${doneInQueue} completadas)` : '⚪ En espera';
        gBadge.className = "text-xs font-mono px-2.5 py-0.5 rounded-full bg-white/10 text-slate-300 border border-white/15";
        pLabel.textContent = `${selectedCount} tarea(s) marcadas para ejecución secuencial`;
        eLabel.textContent = `${doneInQueue} completadas`;
        pBar.style.width = `${pct}%`;
        if (pill) {
          pill.textContent = 'COLA';
          pill.className = 'text-[9px] px-1.5 py-0.5 rounded-full bg-indigo-500/30 text-indigo-200 border border-indigo-400/40 font-bold';
        }
        btnStart.disabled = false; btnStart.classList.remove('opacity-40');
        btnSkip.disabled = true;
        btnStop.disabled = true;
        btnReset.disabled = false; btnReset.classList.remove('opacity-40');
      }

      renderSequentialTasks(byId, seqData.running);
    }

    function renderSequentialTasks(byId, isQueueRunning) {
      const box = document.getElementById('seq-tasks-container');
      if (!box) return;

      let stepNum = 0;
      let html = '';
      seqTaskOrder.forEach((tid, idx) => {
        const t = byId[tid];
        if (!t) return;
        const checked = !!seqCheckedMap[tid];
        if (checked) stepNum++;

        let stBadge = '<span class="px-2.5 py-1 rounded-lg bg-white/5 text-slate-400 border border-white/10">⚪ Pendiente</span>';
        let cardBorder = checked ? 'border-indigo-500/35 bg-[#151927]' : 'border-white/10 bg-[#10131c] opacity-65';

        if (t.status === 'running') {
          stBadge = `<span class="px-2.5 py-1 rounded-lg bg-emerald-950 text-emerald-300 border border-emerald-600/50 font-bold animate-pulse">🟢 Ejecutando · ${formatSecs(t.duration_s)}</span>`;
          cardBorder = 'border-emerald-500/60 bg-emerald-950/20 shadow-lg';
        } else if (t.status === 'queued') {
          stBadge = `<span class="px-2.5 py-1 rounded-lg bg-indigo-950/80 text-indigo-300 border border-indigo-600/40 font-semibold">⏳ En Cola</span>`;
        } else if (t.status === 'completed') {
          stBadge = `<span class="px-2.5 py-1 rounded-lg bg-emerald-950/60 text-emerald-300 border border-emerald-700/40 font-bold">✅ Completada · ${formatSecs(t.duration_s)}</span>`;
          cardBorder = 'border-emerald-500/35 bg-[#131d1b]';
        } else if (t.status === 'failed') {
          stBadge = `<span class="px-2.5 py-1 rounded-lg bg-rose-950/80 text-rose-300 border border-rose-700/50 font-bold">❌ Error (${t.exit_code}) · ${formatSecs(t.duration_s)}</span>`;
          cardBorder = 'border-rose-500/45 bg-rose-950/15';
        } else if (t.status === 'skipped') {
          stBadge = `<span class="px-2.5 py-1 rounded-lg bg-amber-950/60 text-amber-300 border border-amber-700/40">⏭️ Saltada</span>`;
        } else if (t.status === 'stopped') {
          stBadge = `<span class="px-2.5 py-1 rounded-lg bg-slate-800 text-slate-300 border border-white/10">⏹ Detenida</span>`;
        }

        const projColor = t.project === 'ST3LLA' ? 'text-emerald-300 bg-emerald-500/15 border-emerald-500/30' : 'text-amber-300 bg-amber-500/15 border-amber-500/30';

        html += `
          <div class="p-4 rounded-2xl border transition-all flex flex-col lg:flex-row lg:items-center justify-between gap-3 ${cardBorder}">
            <div class="flex items-start gap-3 flex-1">
              <input type="checkbox" ${checked ? 'checked' : ''} ${isQueueRunning ? 'disabled' : ''}
                onchange="toggleSeqCheck('${tid}', this.checked)"
                class="mt-1.5 w-4 h-4 rounded accent-indigo-500 cursor-pointer shrink-0">

              <div class="flex flex-col gap-1">
                <button onclick="moveSeqTask(${idx}, -1)" ${isQueueRunning || idx === 0 ? 'disabled' : ''} class="text-[10px] px-1.5 py-0.5 rounded bg-white/5 hover:bg-white/15 text-slate-400 disabled:opacity-20">▲</button>
                <button onclick="moveSeqTask(${idx}, 1)" ${isQueueRunning || idx === seqTaskOrder.length - 1 ? 'disabled' : ''} class="text-[10px] px-1.5 py-0.5 rounded bg-white/5 hover:bg-white/15 text-slate-400 disabled:opacity-20">▼</button>
              </div>

              <div class="space-y-1 flex-1">
                <div class="flex flex-wrap items-center gap-2 text-xs font-mono">
                  ${checked ? `<span class="px-2 py-0.5 rounded-md bg-indigo-500/25 text-indigo-200 font-bold">#${stepNum}</span>` : ''}
                  <span class="px-2 py-0.5 rounded-md border text-[10px] font-bold ${projColor}">${t.project}</span>
                  <span class="font-bold text-white text-sm">${t.icon} ${t.title}</span>
                  <span class="text-[10px] px-2 py-0.5 rounded bg-black/50 text-cyan-300 border border-white/10">${t.badge}</span>
                </div>
                <p class="text-xs text-slate-400 font-mono leading-relaxed">${t.desc}</p>
              </div>
            </div>

            <div class="flex flex-wrap items-center gap-2 text-xs font-mono shrink-0 self-end lg:self-center">
              ${stBadge}
              <button onclick="runSingleSeqTask('${tid}')" ${isQueueRunning ? 'disabled' : ''}
                class="px-3 py-1.5 rounded-xl bg-white/10 hover:bg-indigo-500 hover:text-black text-slate-200 border border-white/15 font-bold transition-all disabled:opacity-30"
                title="Ejecutar únicamente esta etapa ahora">
                ▶ Solo esta
              </button>
            </div>
          </div>
        `;
      });

      box.innerHTML = html;
    }

    function toggleSeqCheck(tid, val) {
      seqCheckedMap[tid] = !!val;
      const byId = {};
      seqCatalogCache.forEach(t => { byId[t.id] = t; });
      renderSequentialTasks(byId, false);
    }

    function moveSeqTask(idx, delta) {
      const target = idx + delta;
      if (target < 0 || target >= seqTaskOrder.length) return;
      const tmp = seqTaskOrder[idx];
      seqTaskOrder[idx] = seqTaskOrder[target];
      seqTaskOrder[target] = tmp;
      const byId = {};
      seqCatalogCache.forEach(t => { byId[t.id] = t; });
      renderSequentialTasks(byId, false);
    }

    function selectSeqPreset(preset) {
      seqTaskOrder.forEach(tid => {
        if (preset === 'esrgan_polish') {
          seqCheckedMap[tid] = ['st3lla_calibrate', 'st3lla_stage2', 'st3lla_stage4', 'st3lla_deploy'].includes(tid);
        } else if (preset === 'st3lla_full') {
          seqCheckedMap[tid] = tid.startsWith('st3lla_');
        } else if (preset === 'st3lla_local') {
          seqCheckedMap[tid] = tid.startsWith('st3lla_') && tid !== 'st3lla_deploy';
        } else {
          seqCheckedMap[tid] = false;
        }
      });
      const byId = {};
      seqCatalogCache.forEach(t => { byId[t.id] = t; });
      renderSequentialTasks(byId, false);
    }

    function showSeqFeedback(msg) {
      const fb = document.getElementById('seq-feedback');
      if (fb) {
        fb.classList.remove('hidden');
        fb.textContent = msg;
      }
    }

    async function startSequentialQueue() {
      const chosen = seqTaskOrder.filter(tid => seqCheckedMap[tid]);
      if (!chosen.length) {
        showSeqFeedback('⚠️ Marca al menos una etapa en la lista antes de iniciar la cola.');
        return;
      }
      const contErr = document.getElementById('seq-continue-error').checked;
      const stopAt = document.getElementById('seq-stop-at').value;
      showSeqFeedback(`Iniciando cola secuencial (${chosen.length} etapas)...`);
      try {
        const res = await fetch('/api/seq_queue/start', {
          method: 'POST',
          headers: {'Content-Type': 'application/json'},
          body: JSON.stringify({ task_ids: chosen, continue_on_error: contErr, stop_at: stopAt })
        });
        const data = await res.json();
        showSeqFeedback(data.msg);
        fetchStatus();
        fetchSeqLogs();
      } catch (e) {
        showSeqFeedback('Error iniciando cola: ' + e);
      }
    }

    async function runSingleSeqTask(tid) {
      showSeqFeedback(`Lanzando etapa individual (${tid})...`);
      try {
        const res = await fetch('/api/seq_queue/run_one', {
          method: 'POST',
          headers: {'Content-Type': 'application/json'},
          body: JSON.stringify({ task_id: tid })
        });
        const data = await res.json();
        showSeqFeedback(data.msg);
        fetchStatus();
        fetchSeqLogs();
      } catch (e) {
        showSeqFeedback('Error lanzando etapa: ' + e);
      }
    }

    async function skipSeqTask() {
      try {
        const res = await fetch('/api/seq_queue/skip_current', { method: 'POST' });
        const data = await res.json();
        showSeqFeedback(data.msg);
        fetchStatus();
      } catch (e) {}
    }

    async function stopSequentialQueue() {
      try {
        const res = await fetch('/api/seq_queue/stop', { method: 'POST' });
        const data = await res.json();
        showSeqFeedback(data.msg);
        fetchStatus();
      } catch (e) {}
    }

    async function resetSequentialQueue() {
      try {
        const res = await fetch('/api/seq_queue/reset', { method: 'POST' });
        const data = await res.json();
        showSeqFeedback(data.msg);
        fetchStatus();
      } catch (e) {}
    }

    async function fetchSeqLogs() {
      try {
        const res = await fetch('/api/logs?target=seq_queue');
        const data = await res.json();
        const el = document.getElementById('seq-log-console');
        if (el) {
          el.textContent = data.logs || 'Cola lista. Pulsa «Lanzar Cola Secuencial Seleccionada» para comenzar.';
          el.scrollTop = el.scrollHeight;
        }
      } catch (e) {}
    }

    async function viewSt3llaReports() {
      try {
        const res = await fetch('/api/st3lla_stage_reports');
        const data = await res.json();
        document.getElementById('report-content').textContent = data.content;
        document.getElementById('report-modal').classList.remove('hidden');
      } catch (e) {}
    }

    async function runStellaCustomCoords() {
      const name = document.getElementById('st3lla-cust-name').value.trim() || 'Sector_Custom';
      const lat = parseFloat(document.getElementById('st3lla-cust-lat').value);
      const lon = parseFloat(document.getElementById('st3lla-cust-lon').value);
      const date1 = document.getElementById('st3lla-cust-d1').value.trim();
      const date2 = document.getElementById('st3lla-cust-d2').value.trim();
      switchProject('seq');
      showSeqFeedback(`Lanzando Super-Resolución GPU para ${name} (${lat}, ${lon})...`);
      try {
        const res = await fetch('/api/stella/custom_coords', {
          method: 'POST',
          headers: {'Content-Type': 'application/json'},
          body: JSON.stringify({ name, lat, lon, date1, date2 })
        });
        const data = await res.json();
        showSeqFeedback(data.msg);
        fetchStatus();
        fetchSeqLogs();
      } catch (e) {
        showSeqFeedback('Error lanzando coordenadas personalizadas: ' + e);
      }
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
        'esquire': { id: 'tab-log-esquire', color: 'pink' },
        'exam': { id: 'tab-log-exam', color: 'indigo' }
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

        // 6. Exam Questions Status & Stats
        if (data.stats && data.stats.exam_questions !== undefined) {
          const exTxt = document.getElementById('exam-stats-text');
          if (exTxt) {
            exTxt.textContent = `${data.stats.exam_questions} / ${data.stats.exam_target} preguntas`;
          }
        }
        const exBadge = document.getElementById('exam-status-badge');
        const btnExStart = document.getElementById('btn-exam-start');
        const btnExStop = document.getElementById('btn-exam-stop');
        if (data.exam && data.exam.running) {
          exBadge.textContent = `🟢 En Ejecución (PID ${data.exam.pid})`;
          exBadge.className = "text-xs font-mono px-2.5 py-0.5 rounded-full bg-indigo-950 text-indigo-300 border border-indigo-800/50 font-bold self-start sm:self-center";
          btnExStart.disabled = true;
          btnExStart.classList.add('opacity-40');
          btnExStop.disabled = false;
        } else if (exBadge) {
          exBadge.textContent = "⚪ Detenido";
          exBadge.className = "text-xs font-mono px-2.5 py-0.5 rounded-full bg-slate-800 text-slate-400 border border-white/10 self-start sm:self-center";
          btnExStart.disabled = false;
          btnExStart.classList.remove('opacity-40');
          btnExStop.disabled = true;
        }

        if (data.seq_queue) {
          syncSequentialData(data.seq_queue);
        }

        if (data.st3lla) {
          const s = data.st3lla;
          const setTxt = (id, v) => { const el = document.getElementById(id); if (el && v !== undefined) el.textContent = v; };
          setTxt('st3lla-refsr-psnr', s.refsr_psnr);
          setTxt('st3lla-refsr-ssim', s.refsr_ssim);
          setTxt('st3lla-sisr-psnr', s.sisr_psnr);
          setTxt('st3lla-misr-psnr', s.misr_psnr);
          setTxt('st3lla-madring-cnt', s.madring_frames);
          setTxt('st3lla-a11-cnt', s.a11_frames);
          setTxt('st3lla-r2', s.harvest_r2);
          setTxt('st3lla-mae', s.harvest_mae);
          setTxt('st3lla-updated-at', s.generated_at);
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

    async function startExam() {
      const mode = document.getElementById('exam-preset').value;
      const fb = document.getElementById('sync-feedback');
      fb.classList.remove('hidden');
      fb.textContent = "Iniciando generador de Preguntas de Examen con LM Studio...";

      try {
        const res = await fetch('/api/exam/start', {
          method: 'POST',
          headers: {'Content-Type': 'application/json'},
          body: JSON.stringify({ mode })
        });
        const data = await res.json();
        fb.textContent = data.msg;
        fetchStatus();
        switchLogTab('exam');
      } catch (e) {
        fb.textContent = "Error al iniciar examen: " + e;
      }
    }

    async function stopExam() {
      const fb = document.getElementById('sync-feedback');
      fb.classList.remove('hidden');
      fb.textContent = "Deteniendo generador de examen...";
      try {
        const res = await fetch('/api/exam/stop', { method: 'POST' });
        const data = await res.json();
        fb.textContent = data.msg;
        fetchStatus();
      } catch (e) {
        fb.textContent = "Error al detener: " + e;
      }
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
      const urlTab = new URLSearchParams(window.location.search).get('tab');
      const savedProject = urlTab || localStorage.getItem('active_project_view');
      if (savedProject && ['wine3ai', 'seq', 'stella', 'trisat', 'cluster'].includes(savedProject)) {
        switchProject(savedProject);
      }
    } catch (e) {}

    // Polling intervals
    fetchStatus();
    fetchLogs();
    fetchSeqLogs();
    setInterval(fetchStatus, 3000);
    setInterval(() => {
      fetchLogs();
      const seqView = document.getElementById('view-seq');
      if (seqView && !seqView.classList.contains('hidden')) {
        fetchSeqLogs();
      }
    }, 3500);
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
