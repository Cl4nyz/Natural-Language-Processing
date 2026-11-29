"""Manual reference annotations and micro metrics for mentions and directed relations."""

from extraction import EDGES, exact_span, graph


def reference(case, annotation):
    start, end = exact_span(case["text"], annotation["text"])
    text = case["text"][start:end]
    case = {**case, "text": text, "original_start": start}
    entities = [
        {"id": str(i), "text": label, "type": kind, "evidence": text, "status": state}
        for i, (label, kind, state) in enumerate(annotation["entities"], 1)
    ]
    relations = [
        {"source": str(source), "target": str(target), "type": kind, "evidence": text, "status": state}
        for source, target, kind, state in annotation.get("relations", [])
    ]
    result = graph(case, [(0, text, {"entities": entities, "relations": relations})])
    if result["issues"]:
        raise ValueError(f"Invalid reference for {case['case_id']}: {result['issues']}")
    return case, result


def claims(graph_data, relations):
    nodes = {node["id"]: node for node in graph_data["nodes"] if node["type"] != "Patient"}

    def key(node):
        return (*node["span"], node["type"])

    if not relations:
        return {key(node): [node] for node in nodes.values()}
    result = {}
    for edge in graph_data["edges"]:
        if edge["type"] in EDGES:
            identifier = (key(nodes[edge["source"]]), key(nodes[edge["target"]]), edge["type"])
            result.setdefault(identifier, []).append(edge)
    return result


def node_jaccard_similarity(left_graph, right_graph):
    def signatures(graph_data):
        return {
            (node["type"], " ".join(node["label"].split()).casefold(), node.get("status"))
            for node in graph_data["nodes"]
            if node["type"] != "Patient"
        }

    left = signatures(left_graph)
    right = signatures(right_graph)
    union = left | right
    shared = len(left & right)
    return {
        "shared_nodes": shared,
        "union_nodes": len(union),
        "similarity": shared / len(union) if union else None,
    }


def score(predictions, expected, relations=False):
    tp = fp = fn = correct_state = evidence_overlap = 0
    errors = []
    for case_id, gold in expected.items():
        found = claims(predictions[case_id], relations)
        wanted = claims(gold, relations)
        shared = found.keys() & wanted.keys()
        tp += len(shared)
        fp += len(found.keys() - wanted.keys())
        fn += len(wanted.keys() - found.keys())
        for key in sorted(shared):
            correct_state += {item["status"] for item in found[key]} == {
                item["status"] for item in wanted[key]
            }
            evidence_overlap += any(
                max(a["evidence_span"][0], b["evidence_span"][0])
                < min(a["evidence_span"][1], b["evidence_span"][1])
                for a in found[key] for b in wanted[key]
            )
        for keys, label, records in (
            (found.keys() - wanted.keys(), "false_positive", found),
            (wanted.keys() - found.keys(), "false_negative", wanted),
        ):
            errors.extend({"case_id": case_id, "error": label, "key": key, "claims": records[key]}
                          for key in sorted(keys))
    return {
        "tp": tp, "fp": fp, "fn": fn,
        "precision": tp / (tp + fp) if tp + fp else None,
        "recall": tp / (tp + fn) if tp + fn else None,
        "f1": 2 * tp / (2 * tp + fp + fn) if tp + fp + fn else None,
        "assertion_accuracy_on_matches": correct_state / tp if tp else None,
        "evidence_overlap_on_matches": evidence_overlap / tp if tp else None,
        "errors": errors,
    }
