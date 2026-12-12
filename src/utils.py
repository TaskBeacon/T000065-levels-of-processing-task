from __future__ import annotations

import csv
import random
import re
from collections import Counter
from pathlib import Path
from typing import Any


class TrialPlan(str):
    def __new__(cls, *, phase: str, item: dict[str, str], index: int) -> "TrialPlan":
        condition = phase if phase == "recognition" else f"{item['encoding_level']}_{item['expected_answer']}"
        obj = str.__new__(cls, condition)
        obj.phase = phase
        obj.item = dict(item)
        obj.index = int(index)
        return obj

    def to_dict(self) -> dict[str, Any]:
        old = self.item["item_role"] == "target"
        return {"phase": self.phase, "condition": str(self), "condition_id": f"{self.phase}_{self.item['item_id']}",
                "trial_index_in_block": self.index, **self.item,
                "is_old": old, "correct_key": "f" if (self.phase == "encoding" and self.item["expected_answer"] == "yes") or (self.phase == "recognition" and old) else "j"}


def _seed(base: int, label: str) -> int:
    # Same 32-bit phase seed as the browser's PythonRandom implementation.
    value = base & 0xffffffff
    for char in label:
        value = ((value ^ ord(char)) * 16777619) & 0xffffffff
    return value


def load_items(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as source:
        rows = list(csv.DictReader(source))
    words = {r["word"] for r in rows}
    ids = {r["item_id"] for r in rows}
    if len(rows) != 180 or len(words) != 180 or len(ids) != 180 or not all(ids):
        raise ValueError("Expected 180 unique words and item IDs")
    if not all(re.fullmatch("[a-z]{5}", word) for word in words):
        raise ValueError("Expected lowercase five-letter English words")
    cells = Counter()
    for r in rows:
        if r["item_role"] == "distractor":
            continue
        level, answer = r["encoding_level"], r["expected_answer"]
        if r["item_role"] != "target" or answer not in ("yes", "no"):
            raise ValueError("Invalid item role or target answer")
        cells[level, answer] += 1
        if level == "structural" and r["case_display"] != ("upper" if answer == "yes" else "lower"):
            raise ValueError("Case inconsistent with expected answer")
        if level != "structural" and r["case_display"]:
            raise ValueError("Case manipulation outside structural judgments")
        if level == "phonemic" and not re.fullmatch("[a-z]+", r["rhyme_cue"]):
            raise ValueError("Invalid rhyme cue")
        if level == "semantic" and r["sentence_frame"].count("_____") != 1:
            raise ValueError("Expected one sentence gap")
        tokens = re.findall("[a-z]+", (r["rhyme_cue"] + " " + r["sentence_frame"]).lower())
        if words.intersection(tokens):
            raise ValueError("Recognition word leaked by question")
    if cells != {(level, answer): 10 for level in ("structural", "phonemic", "semantic") for answer in ("yes", "no")}:
        raise ValueError("Expected six balanced cells of ten targets")
    return rows


def generate_encoding_plans(path: Path, *, per_cell: int, seed: int) -> list[TrialPlan]:
    if not isinstance(per_cell, int) or not 1 <= per_cell <= 10:
        raise ValueError("Expected 1 to 10 targets per cell")
    rows = [row for row in load_items(path) if row["item_role"] == "target"]
    selected: list[dict[str, str]] = []
    for level in ("structural", "phonemic", "semantic"):
        for answer in ("yes", "no"):
            cell = [row for row in rows if row["encoding_level"] == level and row["expected_answer"] == answer]
            selected.extend(cell[:int(per_cell)])
    random.Random(_seed(seed, "encoding")).shuffle(selected)
    return [TrialPlan(phase="encoding", item=row, index=i) for i, row in enumerate(selected)]


def generate_recognition_plans(path: Path, *, encoded: list[TrialPlan], distractors: int, seed: int) -> list[TrialPlan]:
    if not isinstance(distractors, int) or not 1 <= distractors <= 120:
        raise ValueError("Expected 1 to 120 distractors")
    rows = load_items(path)
    encoded_ids = {plan.item["item_id"] for plan in encoded}
    old = [row for row in rows if row["item_id"] in encoded_ids]
    known = {r["item_id"]: r for r in old if r["item_role"] == "target"}
    if not encoded or len(known) != len(encoded) or any(
        plan.phase != "encoding" or plan.item != known.get(plan.item["item_id"]) for plan in encoded
    ):
        raise ValueError("Recognition requires unique, unchanged encoded targets")
    new = [row for row in rows if row["item_role"] == "distractor"][:int(distractors)]
    combined = old + new
    random.Random(_seed(seed, "recognition")).shuffle(combined)
    return [TrialPlan(phase="recognition", item=row, index=i) for i, row in enumerate(combined)]


def summarize_recognition(rows: list[dict[str, Any]]) -> dict[str, Any]:
    rec = [row for row in rows if row.get("phase") == "recognition"]
    new = [row for row in rec if not row.get("is_old")]
    false_alarm = sum(row.get("outcome") == "false_alarm" for row in new) / len(new) if new else 0.0
    result: dict[str, Any] = {"false_alarm_rate": false_alarm}
    for level in ("structural", "phonemic", "semantic"):
        old = [row for row in rec if row.get("is_old") and row.get("encoding_level") == level]
        hit = sum(row.get("outcome") == "hit" for row in old) / len(old) if old else 0.0
        result[f"{level}_hit_rate"] = hit
        result[f"{level}_corrected"] = hit - false_alarm
    return result

