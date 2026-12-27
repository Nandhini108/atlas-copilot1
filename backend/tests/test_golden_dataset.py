
import json
from pathlib import Path

GOLDEN_FILE = Path(__file__).parent / "golden" / "summarize.jsonl"

VALID_SEVERITIES = {"low", "medium", "high", "urgent"}


def test_golden_dataset_contains_at_least_15_cases() -> None:
    cases = [
        json.loads(line)
        for line in GOLDEN_FILE.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]

    assert len(cases) >= 15


def test_golden_dataset_has_unique_ids() -> None:
    cases = [
        json.loads(line)
        for line in GOLDEN_FILE.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]

    ids = [case["id"] for case in cases]

    assert len(ids) == len(set(ids))


def test_golden_dataset_has_valid_expected_fields() -> None:
    cases = [
        json.loads(line)
        for line in GOLDEN_FILE.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]

    for case in cases:
        assert case["input"].strip()
        assert case["expected"]["severity"] in VALID_SEVERITIES
        assert case["expected"]["category"].strip()
        assert isinstance(case["expected"]["entities"], list)
