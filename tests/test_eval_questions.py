"""eval/questions.json stays well-formed: every case has a question and something to check."""
import json
import re
from pathlib import Path

import pytest

CASES = json.loads((Path(__file__).resolve().parent.parent / "eval" / "questions.json").read_text(encoding="utf-8"))
STORED_PERIOD = re.compile(r"^\d{4}(?:-Q[1-4]|-(?:0[1-9]|1[0-2])|-D\d|/\d{4})?$")
KEYS = {"q", "indicator", "regions", "years", "freq", "period", "clarify", "note", "new", "v2"}


def test_count_and_unique():
    assert len(CASES) >= 40
    # the same question may appear once more in the v2 set (run_eval.py --v2 runs only those)
    keys = [(c["q"], bool(c.get("v2"))) for c in CASES]
    assert len(keys) == len(set(keys)), "duplicate questions"


@pytest.mark.parametrize("c", CASES, ids=lambda c: c["q"][:40])
def test_case_shape(c):
    assert set(c) <= KEYS, f"unknown keys: {set(c) - KEYS}"
    assert isinstance(c["q"], str) and c["q"].strip()
    if c.get("clarify"):
        assert "indicator" not in c
        return
    assert isinstance(c["indicator"], int)
    assert c["regions"] and all(isinstance(r, str) and r.isdigit() for r in c["regions"])
    if "years" in c:
        y1, y2 = c["years"]
        assert 1990 <= y1 <= y2 <= 2050
    if "freq" in c:
        assert c["freq"] in ("A", "Q", "M", "S", "D")
    for p in c.get("period", []):  # stored form: 2025, 2025-Q3, 2025-09, 2016/2017, 2026-D1
        assert STORED_PERIOD.match(p), p
