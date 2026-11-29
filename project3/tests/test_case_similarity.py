import importlib
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

node_jaccard_similarity = importlib.import_module("evaluation").node_jaccard_similarity


def graph(*nodes):
    return {"nodes": [{"type": "Patient", "label": "Patient"}, *nodes]}


def node(kind, label, status="confirmed"):
    return {"type": kind, "label": label, "status": status}


class NodeJaccardSimilarityTests(unittest.TestCase):
    def test_normalizes_case_and_whitespace_and_excludes_patient(self):
        left = graph(node("Symptom", "Fever"), node("Finding", "fatigue"))
        right = graph(node("Symptom", " fever  "), node("Finding", "nausea"))

        self.assertEqual(
            node_jaccard_similarity(left, right),
            {"shared_nodes": 1, "union_nodes": 3, "similarity": 1 / 3},
        )

    def test_assertion_status_is_part_of_node_identity(self):
        left = graph(node("Diagnosis", "asthma", "confirmed"))
        right = graph(node("Diagnosis", "asthma", "negated"))

        self.assertEqual(
            node_jaccard_similarity(left, right),
            {"shared_nodes": 0, "union_nodes": 2, "similarity": 0},
        )

    def test_duplicate_signatures_count_once_and_empty_graphs_are_not_identical(self):
        repeated = graph(node("Symptom", "fever"), node("Symptom", "FEVER"))
        single = graph(node("Symptom", "Fever"))
        self.assertEqual(node_jaccard_similarity(repeated, single)["similarity"], 1)

        self.assertEqual(
            node_jaccard_similarity(graph(), graph()),
            {"shared_nodes": 0, "union_nodes": 0, "similarity": None},
        )


if __name__ == "__main__":
    unittest.main()
