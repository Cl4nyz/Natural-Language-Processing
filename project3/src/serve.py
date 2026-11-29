"""Servidor local para extrair grafos a partir de texto enviado pelo navegador."""

import json
import html
import threading
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from extraction import candidates, graph, predict, windows

TEMPLATE = Path(__file__).with_name("explorador.html")
MAX_BODY = 100_000


def make_handler(model, endpoint, variant, examples):
    jobs = {}
    jobs_lock = threading.Lock()

    def extract_work(job_id, case):
        job = jobs[job_id]
        outputs, failures = [], []
        chunks = list(windows(case["text"]))
        durations = []
        job.update(total=len(chunks), completed=0, started=time.monotonic())
        for offset, chunk in chunks:
            started = time.monotonic()
            try:
                hints = None if variant == "direct" else candidates(chunk)
                result = predict(endpoint, model, chunk, hints,
                                 examples if variant == "hybrid_maccrobat" else [])
            except Exception as error:
                failures.append({"offset": offset, "error": str(error)})
            else:
                outputs.append((offset, chunk, result))
            durations.append(time.monotonic() - started)
            job["completed"] += 1
            job["average_seconds"] = sum(durations) / len(durations)
        result = graph(case, outputs)
        result["failures"] = failures
        job.update(done=True, graph=result)

    def extract(job_id, case):
        try:
            extract_work(job_id, case)
        except Exception as error:
            jobs[job_id].update(done=True, error=f"Falha na extração: {error}")

    class Handler(BaseHTTPRequestHandler):
        def send_json(self, status, value):
            body = json.dumps(value, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            path = urlparse(self.path).path
            if path.startswith("/api/jobs/"):
                job_id = path.rsplit("/", 1)[-1]
                with jobs_lock:
                    job = jobs.get(job_id)
                if not job:
                    self.send_json(404, {"error": "Tarefa não encontrada."})
                    return
                remaining = max(0, job.get("total", 0) - job.get("completed", 0))
                average = job.get("average_seconds")
                self.send_json(200, {
                    "total": job.get("total", 0), "completed": job.get("completed", 0),
                    "done": job.get("done", False), "graph": job.get("graph"),
                    "error": job.get("error"),
                    "eta_seconds": round(average * remaining) if average is not None else None,
                })
                return
            if path not in ("/", "/index.html"):
                self.send_error(404)
                return
            page = TEMPLATE.read_text(encoding="utf-8")
            page = (page.replace("__TITLE__", html.escape(f"Extração interativa · {model}"), 1)
                    .replace("__GRAPHS__", "[]", 1)
                    .replace("__EXTRACTION_DISPLAY__", "none", 1).encode("utf-8"))
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(page)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(page)

        def do_POST(self):
            if urlparse(self.path).path != "/api/extract":
                self.send_error(404)
                return
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if not 0 < length <= MAX_BODY:
                    self.send_json(400, {"error": f"Envie um texto de até {MAX_BODY // 1000} kB."})
                    return
                payload = json.loads(self.rfile.read(length))
                text = payload.get("text", "") if isinstance(payload, dict) else ""
                if not isinstance(text, str) or not text.strip():
                    self.send_json(400, {"error": "Digite um texto clínico para extrair o grafo."})
                    return
                if len(text) > MAX_BODY:
                    self.send_json(400, {"error": f"O texto deve ter até {MAX_BODY // 1000} kB."})
                    return
                case = {"case_id": "texto-inserido", "article_id": "interativo", "text": text.strip()}
                job_id = uuid.uuid4().hex
                jobs[job_id] = {"total": 0, "completed": 0, "done": False}
                worker = threading.Thread(target=extract, args=(job_id, case), daemon=True)
                worker.start()
                self.send_json(202, {"job_id": job_id})
            except (json.JSONDecodeError, UnicodeDecodeError, ValueError) as error:
                self.send_json(400, {"error": str(error) or "Corpo JSON inválido."})
            except Exception as error:
                self.send_json(502, {"error": f"Falha na extração: {error}"})

        def log_message(self, format, *args):
            print(f"{self.log_date_time_string()} {self.address_string()} {format % args}")

    return Handler


def serve(model, endpoint, variant, examples, host="127.0.0.1", port=8000):
    server = ThreadingHTTPServer((host, port), make_handler(model, endpoint, variant, examples))
    print(f"Explorador: http://{host}:{server.server_port}/ (Ctrl+C para encerrar)", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServidor encerrado.", flush=True)
    finally:
        server.server_close()
