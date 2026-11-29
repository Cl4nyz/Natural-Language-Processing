"""Servidor local para extrair grafos a partir de texto enviado pelo navegador."""

import html
import json
import threading
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from itertools import combinations
from pathlib import Path
from urllib.parse import urlparse

from evaluation import node_jaccard_similarity
from extraction import VARIANTS, candidates, graph, predict, windows

TEMPLATE = Path(__file__).with_name("explorador.html")
DEMO_GRAPHS = TEMPLATE.parent.parent / "data" / "processed" / "demo" / "graphs.json"
MAX_BODY = 100_000
MAX_CASES = 2


def make_handler(model, endpoint, examples):
    jobs = {}
    jobs_lock = threading.Lock()

    def update_job(job_id, **updates):
        with jobs_lock:
            jobs[job_id].update(updates)

    def extract_work(job_id, cases, variants):
        tasks = [
            (case, variant, list(windows(case["text"])))
            for case in cases
            for variant in variants
        ]
        total = sum(len(chunks) for _, _, chunks in tasks)
        durations = []
        results = []
        update_job(job_id, total=total, completed=0, started=time.monotonic())
        for case, variant, chunks in tasks:
            update_job(job_id, current_case=case["case_id"], current_variant=variant)
            outputs, failures = [], []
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
                update_job(job_id, completed=len(durations),
                           average_seconds=sum(durations) / len(durations))
            result = graph(case, outputs)
            result["failures"] = failures
            results.append({"case_id": case["case_id"], "variant": variant, "graph": result})
        similarities = []
        graphs_by_key = {
            (item["case_id"], item["variant"]): item["graph"]
            for item in results
        }
        for variant in variants:
            for left_case, right_case in combinations(cases, 2):
                similarities.append({
                    "variant": variant,
                    "case_a": left_case["case_id"],
                    "case_b": right_case["case_id"],
                    **node_jaccard_similarity(
                        graphs_by_key[(left_case["case_id"], variant)],
                        graphs_by_key[(right_case["case_id"], variant)],
                    ),
                })
        update_job(job_id, done=True, results=results, similarities=similarities,
                   graph=results[0]["graph"] if len(results) == 1 else None)

    def extract(job_id, cases, variants):
        try:
            extract_work(job_id, cases, variants)
        except Exception as error:
            update_job(job_id, done=True, error=f"Extraction failed: {error}")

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
                    job = jobs.get(job_id, {}).copy()
                if not job:
                    self.send_json(404, {"error": "Job not found."})
                    return
                remaining = max(0, job.get("total", 0) - job.get("completed", 0))
                average = job.get("average_seconds")
                response = {
                    "total": job.get("total", 0), "completed": job.get("completed", 0),
                    "current_case": job.get("current_case"),
                    "current_variant": job.get("current_variant"),
                    "done": job.get("done", False), "graph": job.get("graph"),
                    "error": job.get("error"),
                    "eta_seconds": round(average * remaining) if average is not None else None,
                }
                if job.get("done"):
                    response["results"] = job.get("results", [])
                    response["similarities"] = job.get("similarities", [])
                self.send_json(200, response)
                return
            if path not in ("/", "/index.html"):
                self.send_error(404)
                return
            graphs = json.loads(DEMO_GRAPHS.read_text(encoding="utf-8"))
            graph_data = json.dumps(graphs, ensure_ascii=False).replace("<", "\\u003c")
            page = TEMPLATE.read_text(encoding="utf-8")
            page = (page.replace("__TITLE__", html.escape(f"Interactive extraction · {model}"), 1)
                    .replace("__GRAPHS__", graph_data, 1)
                    .replace("__EXTRACTION_DISPLAY__", "none", 1)
                    .replace("__EXTRACTION_OPEN__", "open", 1).encode("utf-8"))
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
                    self.send_json(400, {"error": f"Send text up to {MAX_BODY // 1000} kB."})
                    return
                payload = json.loads(self.rfile.read(length))
                if not isinstance(payload, dict):
                    self.send_json(400, {"error": "The request must be a JSON object."})
                    return
                if "cases" in payload:
                    raw_cases = payload["cases"]
                    variants = payload.get("variants")
                else:
                    raw_cases = [{"case_id": "Case 1", "text": payload.get("text", "")}]
                    variants = [payload.get("variant", "hybrid")]
                if not isinstance(raw_cases, list) or not 1 <= len(raw_cases) <= MAX_CASES:
                    self.send_json(400, {"error": f"Provide between 1 and {MAX_CASES} cases."})
                    return
                if not isinstance(variants, list) or not variants:
                    self.send_json(400, {"error": "Select at least one processing mode."})
                    return
                if (any(not isinstance(variant, str) or variant not in VARIANTS for variant in variants)
                        or len(set(variants)) != len(variants)):
                    self.send_json(400, {"error": "Select valid, non-duplicate processing modes."})
                    return
                cases = []
                case_ids = set()
                for index, item in enumerate(raw_cases, 1):
                    if not isinstance(item, dict):
                        self.send_json(400, {"error": f"Case {index} must be an object with text."})
                        return
                    text = item.get("text", "")
                    if not isinstance(text, str) or not text.strip():
                        self.send_json(400, {"error": f"Enter text for every case (case {index} is empty)."})
                        return
                    if len(text) > MAX_BODY:
                        self.send_json(400, {"error": f"Each text must be at most {MAX_BODY // 1000} kB."})
                        return
                    case_id = item.get("case_id", f"Case {index}")
                    if not isinstance(case_id, str) or not case_id.strip():
                        self.send_json(400, {"error": "Case names must be non-empty and unique."})
                        return
                    case_id = case_id.strip()
                    if case_id in case_ids:
                        self.send_json(400, {"error": "Case names must be non-empty and unique."})
                        return
                    case_ids.add(case_id)
                    cases.append({
                        "case_id": case_id,
                        "article_id": f"interactive-{index}",
                        "text": text.strip(),
                    })
                job_id = uuid.uuid4().hex
                with jobs_lock:
                    jobs[job_id] = {"total": 0, "completed": 0, "done": False}
                worker = threading.Thread(target=extract, args=(job_id, cases, variants), daemon=True)
                worker.start()
                self.send_json(202, {"job_id": job_id})
            except (json.JSONDecodeError, UnicodeDecodeError, ValueError) as error:
                self.send_json(400, {"error": str(error) or "Invalid JSON request body."})
            except Exception as error:
                self.send_json(502, {"error": f"Extraction failed: {error}"})

        def log_message(self, format, *args):
            print(f"{self.log_date_time_string()} {self.address_string()} {format % args}")

    return Handler


def serve(model, endpoint, examples, host="127.0.0.1", port=8000):
    server = ThreadingHTTPServer((host, port), make_handler(model, endpoint, examples))
    print(f"Graph explorer: http://{host}:{server.server_port}/ (Ctrl+C to stop)", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServer stopped.", flush=True)
    finally:
        server.server_close()
