"""Post-hoc analysis of exported graphs against the manual reference.

The official metrics in evaluation.py use exact offsets. This module adds two
diagnostics used in the report: a relaxed match (same type and overlapping
spans) and a breakdown of entity errors into boundary, type, spurious and
missed mentions.
"""

from collections import Counter


def _overlap(a, b):
    return max(a[0], b[0]) < min(a[1], b[1])


def _entities(graph_data):
    return [node for node in graph_data["nodes"] if node["type"] != "Patient"]


def _relations(graph_data):
    nodes = {node["id"]: node for node in graph_data["nodes"]}
    return [(nodes[edge["source"]], nodes[edge["target"]], edge["type"])
            for edge in graph_data["edges"] if edge["source"] != "patient"]


def _greedy(predicted, expected, same):
    used, hits = set(), 0
    for item in predicted:
        for index, gold in enumerate(expected):
            if index not in used and same(item, gold):
                used.add(index)
                hits += 1
                break
    return hits


def _prf(tp, predicted, expected):
    return {
        "tp": tp, "predicted": predicted, "reference": expected,
        "precision": tp / predicted if predicted else None,
        "recall": tp / expected if expected else None,
        "f1": 2 * tp / (predicted + expected) if predicted + expected else None,
    }


def relaxed_scores(predictions, expected):
    """One-to-one greedy match by type (and relation type) with overlapping spans."""
    totals = {"entities": [0, 0, 0], "relations": [0, 0, 0]}
    for case_id, gold in expected.items():
        found = predictions[case_id]
        pairs = (
            ("entities", _entities(found), _entities(gold),
             lambda a, b: a["type"] == b["type"] and _overlap(a["span"], b["span"])),
            ("relations", _relations(found), _relations(gold),
             lambda a, b: a[2] == b[2] and _overlap(a[0]["span"], b[0]["span"])
             and _overlap(a[1]["span"], b[1]["span"])),
        )
        for name, predicted, wanted, same in pairs:
            totals[name][0] += _greedy(predicted, wanted, same)
            totals[name][1] += len(predicted)
            totals[name][2] += len(wanted)
    return {name: _prf(*values) for name, values in totals.items()}


def error_categories(entity_errors):
    """Group exact-match entity errors from report.json by cause.

    A false positive with the same offsets as a missed mention is a type error.
    One that overlaps a missed mention is a boundary error. Any other false
    positive is spurious, and missed mentions not explained above are omissions.
    """
    by_case = {}
    for error in entity_errors:
        side = "fp" if error["error"] == "false_positive" else "fn"
        by_case.setdefault(error["case_id"], {"fp": [], "fn": []})[side].append(tuple(error["key"]))
    counts = Counter({"boundary": 0, "type": 0, "spurious": 0, "missed": 0})
    for found in by_case.values():
        explained = set()
        for start, end, _ in found["fp"]:
            hits = [gold for gold in found["fn"] if _overlap((start, end), gold)]
            same = [gold for gold in hits if gold[:2] == (start, end)]
            if same:
                counts["type"] += 1
                explained.update(same)
            elif hits:
                counts["boundary"] += 1
                explained.update(hits)
            else:
                counts["spurious"] += 1
        counts["missed"] += sum(gold not in explained for gold in found["fn"])
    return dict(counts)


def type_confusions(predictions, expected):
    """Count (reference type, predicted type) pairs for overlapping mentions."""
    counts = Counter()
    for case_id, gold in expected.items():
        for found in _entities(predictions[case_id]):
            for wanted in _entities(gold):
                if _overlap(found["span"], wanted["span"]) and found["type"] != wanted["type"]:
                    counts[(wanted["type"], found["type"])] += 1
    return counts
