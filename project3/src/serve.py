"""Servidor local para extrair grafos a partir de texto enviado pelo navegador."""

import json
import html
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from extraction import candidates, graph, predict, windows

TEMPLATE = Path(__file__).with_name("explorador.html")
MAX_BODY = 100_000


def make_handler(model, endpoint, variant, examples):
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
            if urlparse(self.path).path not in ("/", "/index.html"):
                self.send_error(404)
                return
            page = TEMPLATE.read_text(encoding="utf-8")
            page = (page.replace("__TITLE__", html.escape(f"Extração interativa · {model}"), 1)
                    .replace("__GRAPHS__", "[]", 1)
                    .replace("__EXTRACTION_DISPLAY__", "grid", 1).encode("utf-8"))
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
                outputs, failures = [], []
                chunks = list(windows(case["text"]))
                for offset, chunk in chunks:
                    hints = None if variant == "direct" else candidates(chunk)
                    try:
                        result = predict(endpoint, model, chunk, hints,
                                         examples if variant == "hybrid_maccrobat" else [])
                    except Exception as error:
                        failures.append({"offset": offset, "error": str(error)})
                    else:
                        outputs.append((offset, chunk, result))
                result = graph(case, outputs)
                result["failures"] = failures
                self.send_json(200, {"graph": result})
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
