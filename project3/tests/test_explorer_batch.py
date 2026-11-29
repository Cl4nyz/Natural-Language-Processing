import importlib
import json
import re
import sys
import threading
import time
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

serve = importlib.import_module("serve")


class ExplorerBatchTests(unittest.TestCase):
    def setUp(self):
        self.calls = []
        self.examples = [{"entity": "example", "type": "Finding"}]

        def fake_predict(*args):
            _, _, text, hints, examples = args
            self.calls.append((hints, examples))
            mention = re.search(r"fever", text, re.IGNORECASE)
            entities = []
            if mention:
                entities.append({
                    "id": "e1",
                    "text": mention.group(),
                    "type": "Symptom",
                    "status": "confirmed",
                    "evidence": text,
                })
            return {"entities": entities, "relations": []}

        self.candidates_patch = patch.object(serve, "candidates", return_value=["candidate"])
        self.predict_patch = patch.object(serve, "predict", side_effect=fake_predict)
        self.candidates_patch.start()
        self.predict_patch.start()
        self.server = ThreadingHTTPServer(
            ("127.0.0.1", 0), serve.make_handler("model", "endpoint", self.examples)
        )
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.base_url = f"http://127.0.0.1:{self.server.server_port}"

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)
        self.predict_patch.stop()
        self.candidates_patch.stop()

    def post(self, payload):
        request = urllib.request.Request(
            self.base_url + "/api/extract",
            data=json.dumps(payload).encode(),
            headers={"Content-Type": "application/json"},
        )
        return urllib.request.urlopen(request)

    def test_processes_each_case_in_each_selected_mode_and_compares_per_mode(self):
        with self.post({
            "cases": [
                {"case_id": "Case 1", "text": "Patient has Fever."},
                {"case_id": "Case 2", "text": "Patient reported fever."},
            ],
            "variants": ["direct", "hybrid", "hybrid_maccrobat"],
        }) as response:
            job_id = json.load(response)["job_id"]

        deadline = time.monotonic() + 5
        while time.monotonic() < deadline:
            with urllib.request.urlopen(self.base_url + "/api/jobs/" + job_id) as response:
                progress = json.load(response)
            if progress["done"]:
                break
            time.sleep(.01)
        else:
            self.fail("Batch extraction did not finish")

        self.assertEqual(len(progress["results"]), 6)
        self.assertEqual(len(progress["similarities"]), 3)
        self.assertTrue(all(item["similarity"] == 1 for item in progress["similarities"]))
        self.assertEqual(
            self.calls,
            [
                (None, []),
                (["candidate"], []),
                (["candidate"], self.examples),
                (None, []),
                (["candidate"], []),
                (["candidate"], self.examples),
            ],
        )

    def test_rejects_empty_cases_and_modes(self):
        for payload in (
            {"cases": [{"case_id": "Case 1", "text": ""}], "variants": ["direct"]},
            {"cases": [{"case_id": "Case 1", "text": "A case."}], "variants": []},
        ):
            with self.assertRaises(urllib.error.HTTPError) as raised:
                self.post(payload)
            self.assertEqual(raised.exception.code, 400)
            raised.exception.close()

    def test_rejects_more_than_two_cases(self):
        with self.assertRaises(urllib.error.HTTPError) as raised:
            self.post({
                "cases": [
                    {"case_id": f"Case {index}", "text": f"Case text {index}."}
                    for index in range(1, 4)
                ],
                "variants": ["direct"],
            })
        self.assertEqual(raised.exception.code, 400)
        raised.exception.close()

    def test_keeps_legacy_single_text_request_shape(self):
        with self.post({"text": "Patient has fever.", "variant": "direct"}) as response:
            job_id = json.load(response)["job_id"]

        deadline = time.monotonic() + 5
        while time.monotonic() < deadline:
            with urllib.request.urlopen(self.base_url + "/api/jobs/" + job_id) as response:
                progress = json.load(response)
            if progress["done"]:
                break
            time.sleep(.01)
        else:
            self.fail("Single-text extraction did not finish")

        self.assertEqual(progress["results"][0]["variant"], "direct")
        self.assertIsNotNone(progress["graph"])


if __name__ == "__main__":
    unittest.main()
