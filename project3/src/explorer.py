"""Generate the static explorer from exported graphs."""

import html
import json
from pathlib import Path


def render(destination, graphs, title):
    template = Path(__file__).with_name("explorador.html").read_text(encoding="utf-8")
    payload = json.dumps(graphs, ensure_ascii=False).replace("<", "\\u003c")
    page = (template.replace("__TITLE__", html.escape(title), 1)
            .replace("__GRAPHS__", payload, 1)
            .replace("__EXTRACTION_DISPLAY__", "none", 1)
            .replace("__EXTRACTION_OPEN__", "", 1))
    destination.write_text(page, encoding="utf-8")
