"""Score the Project 2 pipeline on the Project 3 reference excerpts.

The Project 2 extractor (POS-tagging + TF-IDF 1-NN + trigger rules) is imported
unchanged. Its labels drop stopwords, so each label is mapped back to the first
matching span of the excerpt, allowing up to two removed words between tokens.
Project 2 has no negation or uncertainty, so every mention is "confirmed".

Run from the repository root:
    python project3/pipelines/p2_baseline.py
"""

import importlib.util
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parent
sys.path.insert(0, str(ROOT / "src"))

from evaluation import reference, score  # noqa: E402
from extraction import EDGES, PATIENT_EDGES  # noqa: E402

sys.path.insert(0, str(ROOT / "pipelines"))
from run_p3 import export, load_cases, read_json, write_json  # noqa: E402

OUT = ROOT / "data" / "processed" / "baseline_p2"


def load_p2():
    os.chdir(REPO)  # the P2 module resolves its vocabulary relative to the repository root
    path = REPO / "project2" / "src" / "02_project2_pos_tagging_pipeline.py"
    spec = importlib.util.spec_from_file_location("p2", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def locate(text, label):
    tokens = re.findall(r"\w+(?:[-/]\w+)*|[^\w\s]", label)
    if not tokens:
        return None
    gap = r"\W*(?:\w+\W+){0,2}?"
    pattern = r"(?<!\w)" + gap.join(re.escape(token) for token in tokens) + r"(?!\w)"
    match = re.search(pattern, text, re.IGNORECASE)
    return [match.start(), match.end()] if match else None


def p2_graph(case, p2):
    text = case["text"]
    kg = p2.build_generic_graph(text)
    whole = [0, len(text)]
    nodes = [{"id": "patient", "type": "Patient", "label": "Patient"}]
    edges, issues, ids, seen = [], [], {}, {}
    for name, data in kg.nodes(data=True):
        kind = data.get("entity_type")
        if kind == "Patient":
            ids[name] = "patient"
            continue
        span = locate(text, name)
        if span is None:
            issues.append({"error": "Label not found in excerpt", "item": name})
            continue
        key = (*span, kind)
        if key not in seen:
            node = {"id": f"n{len(nodes)}", "type": kind, "label": text[span[0]:span[1]],
                    "span": span, "status": "confirmed", "evidence": text, "evidence_span": whole}
            seen[key] = node
            nodes.append(node)
        ids[name] = seen[key]["id"]
    by_id = {node["id"]: node for node in nodes}
    added = set()
    for source, target, data in kg.edges(data=True):
        kind = data.get("label")
        if source not in ids or target not in ids:
            continue
        a, b = by_id[ids[source]], by_id[ids[target]]
        if kind in EDGES and EDGES[kind] != (a["type"], b["type"]):
            issues.append({"error": "Incompatible types", "item": [source, kind, target]})
            continue
        if kind not in EDGES and PATIENT_EDGES.get(b["type"]) != kind:
            continue
        key = (a["id"], b["id"], kind)
        if key not in added:
            added.add(key)
            edges.append({"source": a["id"], "target": b["id"], "type": kind,
                          "status": "confirmed", "evidence": text, "evidence_span": whole})
    return {**case, "nodes": nodes, "edges": edges, "issues": issues, "failures": []}


def main():
    p2 = load_p2()
    cases = load_cases(REPO / "project2" / "data" / "raw" / "cases.csv")
    annotations = read_json(ROOT / "data" / "interim" / "reference.json")
    pairs = [reference(cases[case_id], item) for case_id, item in annotations.items()]
    expected = {item["case_id"]: item for _, item in pairs}
    graphs = [p2_graph(case, p2) for case, _ in pairs]
    export(OUT, graphs, "Project 2 baseline on the Project 3 reference")
    predictions = {item["case_id"]: item for item in graphs}
    report = {"p2": {
        "failed_windows": 0,
        "rejected_items": sum(len(item["issues"]) for item in graphs),
        "nodes": sum(len(item["nodes"]) - 1 for item in graphs),
        "edges": sum(len(item["edges"]) for item in graphs),
        "entities": score(predictions, expected),
        "relations": score(predictions, expected, True),
    }}
    write_json(OUT / "report.json", report)
    print(OUT / "report.json")


if __name__ == "__main__":
    main()
