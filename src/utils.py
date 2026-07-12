from __future__ import annotations

import csv
import hashlib
import random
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
    return int.from_bytes(hashlib.blake2b(f"{base}|{label}".encode(), digest_size=8).digest(), "big")


def load_items(path: Path) -> list[dict[str, str]]:
    rows = list(csv.DictReader(path.open(encoding="utf-8-sig")))
    if len(rows) != 180 or len({row["word"] for row in rows}) != 180:
        raise ValueError("stimuli.csv must contain 180 unique items")
    if any(len(row["word"]) != 5 for row in rows):
        raise ValueError("all study and recognition words must have five letters")
    return rows


def generate_encoding_plans(path: Path, *, per_cell: int, seed: int) -> list[TrialPlan]:
    rows = [row for row in load_items(path) if row["item_role"] == "target"]
    selected: list[dict[str, str]] = []
    for level in ("structural", "phonemic", "semantic"):
        for answer in ("yes", "no"):
            cell = [row for row in rows if row["encoding_level"] == level and row["expected_answer"] == answer]
            selected.extend(cell[:int(per_cell)])
    random.Random(_seed(seed, "encoding")).shuffle(selected)
    return [TrialPlan(phase="encoding", item=row, index=i) for i, row in enumerate(selected)]


def generate_recognition_plans(path: Path, *, encoded: list[TrialPlan], distractors: int, seed: int) -> list[TrialPlan]:
    rows = load_items(path)
    encoded_ids = {plan.item["item_id"] for plan in encoded}
    old = [row for row in rows if row["item_id"] in encoded_ids]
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

