from collections import Counter
from hashlib import sha256
from pathlib import Path

import pytest
import yaml

from src.utils import generate_encoding_plans, generate_recognition_plans, load_items, summarize_recognition

ROOT = Path(__file__).resolve().parents[1]
POOL = ROOT / "assets/stimuli.csv"


@pytest.mark.parametrize("name", ["config", "config_qa", "config_scripted_sim", "config_sampler_sim"])
def test_balanced_session(name):
    task = yaml.safe_load((ROOT / "config" / f"{name}.yaml").read_text("utf8"))["task"]
    seed = task["plan_seed"]
    size = task["encoding_items_per_cell"]
    encoded = generate_encoding_plans(POOL, per_cell=size, seed=seed)
    recognition = generate_recognition_plans(POOL, encoded=encoded, distractors=task["recognition_distractors"], seed=seed)
    assert Counter(map(str, encoded)) == {cell: size for cell in task["conditions"] if cell != "recognition"}
    assert len(encoded + recognition) == task["total_trials"] == (240 if name == "config" else 36)
    assert len({r.item["word"] for r in recognition}) == len(recognition)
    assert {r.item["item_id"] for r in recognition if r.to_dict()["is_old"]} == {p.item["item_id"] for p in encoded}
    for p in encoded:
        assert (p.to_dict()["correct_key"] == "f") == (p.item["expected_answer"] == "yes")
    for p in recognition:
        assert (p.to_dict()["correct_key"] == "f") == (p.item["item_role"] == "target")
    if name == "config":
        order = "|".join(p.item["item_id"] for p in encoded + recognition)
        assert sha256(order.encode()).hexdigest() == "9f70737249a273f1751073fdf488a74e4b00b6b56945c61c0ad075cbddacb95b"


@pytest.mark.parametrize("original,replacement", [
    ("CYES02", "CYES01"), ("yes,upper", "yes,lower"), ("kite", "apple"),
    ("She kept the _____", "She kept the badge"),
])
def test_rejects_bad_material(tmp_path, original, replacement):
    path = tmp_path / "items.csv"
    path.write_text(POOL.read_text("utf8").replace(original, replacement, 1), encoding="utf8")
    with pytest.raises(ValueError):
        load_items(path)


def test_duplicate_study_item_is_not_silently_collapsed():
    encoded = generate_encoding_plans(POOL, per_cell=2, seed=65065)
    with pytest.raises(ValueError):
        generate_recognition_plans(POOL, encoded=encoded + encoded[:1], distractors=12, seed=65065)


def test_scores_keep_timeouts_and_ignore_encoding():
    rows = [dict(phase="encoding", is_old=True, encoding_level="semantic", outcome="error")]
    rows.extend(dict(phase="recognition", is_old=True, encoding_level="semantic", outcome=x)
                for x in ("hit", "timeout", "miss"))
    rows.extend(dict(phase="recognition", is_old=False, outcome=x) for x in ("false_alarm", "correct_rejection"))
    s = summarize_recognition(rows)
    assert s["semantic_hit_rate"] == 1 / 3
    assert s["false_alarm_rate"] == 0.5
    assert s["semantic_corrected"] == pytest.approx(-1 / 6)
