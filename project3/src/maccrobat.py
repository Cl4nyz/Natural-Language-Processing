"""Import entity examples from the official MACCROBAT v2 ZIP archive."""

import csv
import re
from pathlib import PurePosixPath
from zipfile import ZipFile

LABELS = {
    "diagnostic_procedure": "Exam",
    "biological_structure": "Anatomy",
    "disease_disorder": "Diagnosis",
    "medication": "Treatment",
    "therapeutic_procedure": "Treatment",
    "outcome": "Outcome",
    "lab_value": "ExamResult",
}


def shingles(text):
    words = re.findall(r"\w+", text.lower())
    return set(zip(*(words[i:] for i in range(8))))


def overlaps(text, held_out):
    source = shingles(text)
    return any(len(source & target) >= max(1, 0.35 * min(len(source), len(target)))
               for target in held_out)


def examples_from_zip(archive, metadata, test_cases, limit=8):
    articles = {case["article_id"] for case in test_cases}
    with metadata.open(encoding="utf-8-sig", newline="") as stream:
        pmids = {row["pmid"].strip().removesuffix(".0") for row in csv.DictReader(stream)
                 if row["article_id"] in articles and row["pmid"].strip()}
    held_out = [shingles(case["text"]) for case in test_cases]
    examples, seen_types = [], set()
    with ZipFile(archive) as bundle:
        names = set(bundle.namelist())
        for name in sorted(names):
            path = PurePosixPath(name)
            annotation = str(path.with_suffix(".ann"))
            if path.suffix != ".txt" or not path.stem.isdigit() or annotation not in names:
                continue
            if path.stem in pmids:
                continue
            text = bundle.read(name).decode("utf-8-sig")
            if overlaps(text, held_out):
                continue
            for line in bundle.read(annotation).decode("utf-8-sig").splitlines():
                fields = line.split("\t")
                if len(fields) != 3 or not fields[0].startswith("T"):
                    continue
                parts = fields[1].split()
                if len(parts) != 3 or not all(part.isdigit() for part in parts[1:]):
                    continue
                source_type = parts[0]
                kind = LABELS.get(source_type.lower())
                if not kind or kind in seen_types:
                    continue
                start, end = map(int, parts[1:])
                if not 0 <= start < end <= len(text) or text[start:end] != fields[2]:
                    continue
                left = text.rfind("\n", 0, start) + 1
                right = text.find("\n", end)
                sentence = text[left:right if right != -1 else len(text)]
                if len(sentence) > 500:
                    continue
                examples.append({"pmid": path.stem, "annotation": fields[0], "source_type": source_type,
                                 "text": sentence, "entity": fields[2], "type": kind})
                seen_types.add(kind)
                if len(examples) == min(limit, len(set(LABELS.values()))):
                    return examples
    if not examples:
        raise ValueError("No compatible examples found in the MACCROBAT ZIP archive.")
    return examples
