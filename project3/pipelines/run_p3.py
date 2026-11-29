"""Run the Project 3 demo, extraction, or evaluation."""

import argparse
import csv
import hashlib
import json
import sys
from pathlib import Path
from time import monotonic
from urllib.error import URLError
from zipfile import BadZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from evaluation import reference, score
from extraction import OPTIONS, SYSTEM, VARIANTS, candidates, graph, ollama, predict, windows
from explorer import render
from maccrobat import examples_from_zip
from serve import serve

RAW = ROOT.parent / "project2" / "data" / "raw"
def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def load_cases(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return {row["case_id"]: {"case_id": row["case_id"], "article_id": row["article_id"],
                                "text": row["case_text"]}
                for row in csv.DictReader(stream)}


def run_case(case, args, variant, examples):
    outputs, failures = [], []
    chunks = list(windows(case["text"]))
    for index, (offset, text) in enumerate(chunks, 1):
        progress = f"  Window {index}/{len(chunks)}"
        started = monotonic()
        print(f"{progress}: preparing and querying the model", flush=True)
        try:
            hints = None if variant == "direct" else candidates(text)
            response = predict(args.endpoint, args.model, text, hints,
                               examples if variant == "hybrid_maccrobat" else [])
            outputs.append((offset, text, response))
        except (ValueError, KeyError, TypeError, URLError, TimeoutError) as error:
            failures.append({"offset": offset, "error": str(error)})
            print(f"{progress}: failed after {monotonic() - started:.1f}s ({error})", flush=True)
        else:
            print(f"{progress}: response received in {monotonic() - started:.1f}s", flush=True)
    return {**graph(case, outputs), "failures": failures}


def export(folder, graphs, title):
    folder.mkdir(parents=True, exist_ok=True)
    write_json(folder / "graphs.json", graphs)
    for name, fields in (("nodes", ("id", "type", "label", "span")),
                         ("edges", ("source", "target", "type"))):
        fields = ("case_id", "article_id", *fields, "status", "evidence", "evidence_span")
        with (folder / f"{name}.csv").open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
            writer.writeheader()
            for item in graphs:
                for row in item[name]:
                    writer.writerow({"case_id": item["case_id"], "article_id": item["article_id"], **row})
    render(folder / "explorador.html", graphs, title)


def arguments():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("demo", "extract", "evaluate", "serve"))
    parser.add_argument("--variant", choices=VARIANTS,
                        help="Mode for batch extraction; choose it in the browser when using serve.")
    parser.add_argument("--model", help="Tag of a model installed in Ollama.")
    parser.add_argument("--endpoint", default="http://localhost:11434")
    parser.add_argument("--maccrobat", type=Path, help="Official MACCROBAT v2 ZIP archive.")
    parser.add_argument("--cases", type=Path, default=RAW / "cases.csv")
    parser.add_argument("--metadata", type=Path, default=RAW / "metadata.csv")
    parser.add_argument("--case-id", action="append", help="Development case ID for extract mode.")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--host", default="127.0.0.1", help="Web server address (default: local only).")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    if args.mode != "demo" and not args.model:
        parser.error("Provide --model.")
    if args.mode == "serve":
        if args.variant is not None:
            parser.error("Choose the extraction mode in the web interface when using serve.")
        if not args.maccrobat:
            parser.error("Provide --maccrobat so all extraction modes are available in the web interface.")
    else:
        args.variant = args.variant or "hybrid"
    if (args.mode == "evaluate" or args.mode == "extract" and args.variant == "hybrid_maccrobat") and not args.maccrobat:
        parser.error("Provide --maccrobat with the official ZIP archive.")
    return args


def main():
    args = arguments()
    if args.mode == "serve":
        try:
            inventory = ollama(args.endpoint, "/api/tags")
        except URLError as error:
            raise ValueError(f"Ollama is unavailable at {args.endpoint}: {error.reason}") from error
        installed = {item["name"] for item in inventory["models"]}
        model_tag = args.model if ":" in args.model.rsplit("/", 1)[-1] else args.model + ":latest"
        if model_tag not in installed:
            raise ValueError(f"Model {model_tag} is not installed in Ollama.")
        examples = examples_from_zip(args.maccrobat, args.metadata, [])
        serve(model_tag, args.endpoint, examples, args.host, args.port)
        return 0
    folder = args.out or ROOT / "data" / "processed" / args.mode
    cases = load_cases(args.cases)
    if args.mode == "demo":
        example = read_json(ROOT / "data" / "interim" / "demo.json")
        _, manual = reference(cases[example["case_id"]], example)
        export(folder, [manual], "Manual annotation demo")
        print(folder / "explorador.html")
        return 0
    split = read_json(ROOT / "data" / "interim" / "split.json")
    annotations = read_json(ROOT / "data" / "interim" / "reference.json")
    reserved = [cases[case_id] for case_id in annotations]
    dev_articles = {cases[case_id]["article_id"] for case_id in split["development"]}
    if dev_articles & {case["article_id"] for case in reserved}:
        raise ValueError("Articles overlap between the development and test sets.")
    if args.mode == "extract":
        identifiers = args.case_id or split["development"]
        if any(case_id not in split["development"] for case_id in identifiers):
            raise ValueError("Use case IDs from the development set for extract mode.")
        selected = [cases[case_id] for case_id in identifiers]
        variants = (args.variant,)
    else:
        pairs = [reference(cases[case_id], item) for case_id, item in annotations.items()]
        selected = [case for case, _ in pairs]
        expected = {item["case_id"]: item for _, item in pairs}
        variants = VARIANTS
    try:
        inventory = ollama(args.endpoint, "/api/tags")
    except URLError as error:
        raise ValueError(f"Ollama is unavailable at {args.endpoint}: {error.reason}") from error
    installed = {item["name"]: item.get("digest") for item in inventory["models"]}
    model_tag = args.model if ":" in args.model.rsplit("/", 1)[-1] else args.model + ":latest"
    if model_tag not in installed:
        raise ValueError(f"Model {model_tag} is not installed in Ollama.")
    examples = examples_from_zip(args.maccrobat, args.metadata, reserved) if "hybrid_maccrobat" in variants else []
    folder.mkdir(parents=True, exist_ok=True)
    write_json(folder / "run.json", {
        "model": model_tag, "model_digest": installed[model_tag], "options": OPTIONS, "prompt": SYSTEM,
        "cases": [case["case_id"] for case in selected], "variants": variants,
        "maccrobat": {
            "version": 2,
            "license": "CC BY 4.0",
            "sha256": hashlib.sha256(args.maccrobat.read_bytes()).hexdigest(),
            "examples": examples,
        } if examples else None,
    })
    report = {}
    for variant in variants:
        graphs = []
        for case in selected:
            print(f"{variant}: {case['case_id']}", flush=True)
            graphs.append(run_case(case, args, variant, examples))
        export(folder / variant, graphs, f"Extraction {variant} · {model_tag}")
        entry = {
            "failed_windows": sum(len(item["failures"]) for item in graphs),
            "rejected_items": sum(len(item["issues"]) for item in graphs),
            "nodes": sum(len(item["nodes"]) - 1 for item in graphs),
            "edges": sum(len(item["edges"]) for item in graphs),
        }
        if args.mode == "evaluate":
            predictions = {item["case_id"]: item for item in graphs}
            entry.update(entities=score(predictions, expected), relations=score(predictions, expected, True))
        report[variant] = entry
    write_json(folder / "report.json", report)
    print(folder / "report.json")
    return int(any(item["failed_windows"] for item in report.values()))


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, KeyError, OSError, LookupError, ImportError, BadZipFile) as error:
        sys.exit(str(error))
