import pandas as pd
import pytest

from atlas.ingest.reports import (
    build_reject_report,
    quality_report,
    validate_quality,
)

NOW = pd.Timestamp.now(tz="UTC")


def test_build_reject_report() -> None:
    bad = [
        {
            "row": {
                "id": "1004",
                "title": "Printer issue",
                "priority": "urgent",
            },
            "errors": [
                {
                    "loc": ("priority",),
                    "type": "literal_error",
                }
            ],
        }
    ]

    report = build_reject_report(bad)

    assert len(report) == 1
    assert report.iloc[0]["source"] == "csv"
    assert report.iloc[0]["id"] == "1004"
    assert report.iloc[0]["field"] == "priority"
    assert report.iloc[0]["problem"] == "literal_error"


def test_build_reject_report_with_api_source() -> None:
    bad = [
        {
            "source": "api",
            "row": {"id": "1042"},
            "errors": [{"loc": ("id",), "type": "int_parsing"}],
        }
    ]

    report = build_reject_report(bad)

    assert len(report) == 1
    assert report.iloc[0]["source"] == "api"
    assert report.iloc[0]["id"] == "1042"
    assert report.iloc[0]["field"] == "id"
    assert report.iloc[0]["problem"] == "int_parsing"


def test_build_reject_report_with_multiple_errors() -> None:
    bad = [
        {
            "source": "api",
            "row": {"id": "1043"},
            "errors": [
                {"loc": ("id",), "type": "int_parsing"},
                {"loc": ("priority",), "type": "literal_error"},
            ],
        }
    ]

    report = build_reject_report(bad)

    assert len(report) == 2
    assert list(report["field"]) == ["id", "priority"]


def test_build_reject_report_with_multiple_records() -> None:
    bad = [
        {
            "source": "csv",
            "row": {"id": "1001"},
            "errors": [{"loc": ("priority",), "type": "literal_error"}],
        },
        {
            "source": "api",
            "row": {"id": "1002"},
            "errors": [{"loc": ("id",), "type": "int_parsing"}],
        },
    ]

    report = build_reject_report(bad)

    assert len(report) == 2
    assert list(report["source"]) == ["csv", "api"]
    assert list(report["id"]) == ["1001", "1002"]


def test_build_reject_report_with_nested_field() -> None:
    bad = [
        {
            "source": "api",
            "row": {"id": "1004"},
            "errors": [
                {
                    "loc": ("metadata", "priority"),
                    "type": "literal_error",
                }
            ],
        }
    ]

    report = build_reject_report(bad)

    assert report.iloc[0]["field"] == "metadata.priority"


def test_build_reject_report_with_no_errors() -> None:
    report = build_reject_report([])

    assert report.empty
    assert list(report.columns) == ["source", "id", "field", "problem"]


def test_quality_report_counts_data_issues() -> None:
    df = pd.DataFrame(
        [
            {
                "id": "1001",
                "title": "VPN issue",
                "priority": "HIGH",
                "created_at": "2026-12-10T10:00:00Z",
            },
            {
                "id": "1001",
                "title": "Email issue",
                "priority": "medium",
                "created_at": "2026-12-10T10:00:00Z",
            },
            {
                "id": "1002",
                "title": "",
                "priority": "urgent",
                "created_at": "2026-12-10T10:00:00Z",
            },
            {
                "id": "1003",
                "title": None,
                "priority": "low",
                "created_at": "2026-12-10T10:00:00Z",
            },
        ]
    )

    report = quality_report(df)

    assert report["rows"] == 4
    assert report["duplicate_ids"] == 1
    assert report["missing_title"] == 2
    assert report["bad_priority"] == 1


def test_quality_report_with_clean_data() -> None:
    df = pd.DataFrame(
        [
            {
                "id": "1001",
                "title": "VPN issue",
                "priority": "high",
                "created_at": "2026-12-10T10:00:00Z",
            },
            {
                "id": "1002",
                "title": "Email issue",
                "priority": "medium",
                "created_at": "2026-12-10T10:00:00Z",
            },
        ]
    )

    report = quality_report(df)

    assert report["rows"] == 2
    assert report["duplicate_ids"] == 0
    assert report["missing_title"] == 0
    assert report["bad_priority"] == 0


def test_quality_report_with_whitespace_title() -> None:
    df = pd.DataFrame(
        [
            {
                "id": "1001",
                "title": "   ",
                "priority": "high",
                "created_at": "2026-12-10T10:00:00Z",
            },
            {
                "id": "1002",
                "title": "VPN issue",
                "priority": "medium",
                "created_at": "2026-12-10T10:00:00Z",
            },
        ]
    )

    report = quality_report(df)

    assert report["missing_title"] == 1


def test_quality_report_normalizes_priority() -> None:
    df = pd.DataFrame(
        [
            {
                "id": "1001",
                "title": "VPN issue",
                "priority": " HIGH ",
                "created_at": "2026-12-10T10:00:00Z",
            },
            {
                "id": "1002",
                "title": "Email issue",
                "priority": "Medium",
                "created_at": "2026-12-10T10:00:00Z",
            },
        ]
    )

    report = quality_report(df)

    assert report["bad_priority"] == 0


def test_quality_report_with_missing_priority() -> None:
    df = pd.DataFrame(
        [
            {
                "id": "1001",
                "title": "VPN issue",
                "priority": None,
                "created_at": "2026-12-10T10:00:00Z",
            },
        ]
    )

    report = quality_report(df)

    assert report["bad_priority"] == 1


def test_quality_report_with_empty_dataframe() -> None:
    df = pd.DataFrame(columns=["id", "title", "priority", "created_at"])

    report = quality_report(df)

    assert report["rows"] == 0
    assert report["duplicate_ids"] == 0
    assert report["missing_title"] == 0
    assert report["bad_priority"] == 0


def test_validate_quality_passes() -> None:
    report = {
        "rows": 100,
        "duplicate_ids": 0,
        "missing_title": 2,
        "bad_priority": 1,
        "future": 0,
        "days_since_newest": 10,
    }

    validate_quality(report, expected_rows=100)


def test_validate_quality_rejects_duplicates() -> None:
    report = {
        "rows": 100,
        "duplicate_ids": 2,
        "missing_title": 0,
        "bad_priority": 0,
        "future": 0,
        "days_since_newest": 10,
    }

    with pytest.raises(ValueError, match="Duplicate IDs"):
        validate_quality(report, expected_rows=100)


def test_validate_quality_rejects_insufficient_rows() -> None:
    report = {
        "rows": 90,
        "duplicate_ids": 0,
        "missing_title": 0,
        "bad_priority": 0,
        "future": 0,
        "days_since_newest": 10,
    }

    with pytest.raises(ValueError, match="Insufficient rows"):
        validate_quality(report, expected_rows=100)


def test_quality_report_counts_future_timestamps() -> None:
    now = pd.Timestamp.now(tz="UTC")

    df = pd.DataFrame(
        [
            {
                "id": "1001",
                "title": "VPN issue",
                "priority": "high",
                "created_at": now - pd.Timedelta(days=2),
            },
            {
                "id": "1002",
                "title": "Email issue",
                "priority": "medium",
                "created_at": now + pd.Timedelta(days=2),
            },
        ]
    )

    report = quality_report(df)

    assert report["future"] == 1


def test_quality_report_calculates_days_since_newest() -> None:
    now = pd.Timestamp.now(tz="UTC")

    df = pd.DataFrame(
        [
            {
                "id": "1001",
                "title": "VPN issue",
                "priority": "high",
                "created_at": now - pd.Timedelta(days=10),
            },
            {
                "id": "1002",
                "title": "Email issue",
                "priority": "medium",
                "created_at": now - pd.Timedelta(days=3),
            },
        ]
    )

    report = quality_report(df)

    assert report["days_since_newest"] in range(2, 4)


def test_validate_quality_accepts_30_day_freshness() -> None:
    report = {
        "rows": 100,
        "duplicate_ids": 0,
        "missing_title": 0,
        "bad_priority": 0,
        "future": 0,
        "days_since_newest": 30,
    }

    validate_quality(report, expected_rows=100)


def test_validate_quality_accepts_historical_data() -> None:
    report = {
        "rows": 100,
        "duplicate_ids": 0,
        "missing_title": 0,
        "bad_priority": 0,
        "future": 0,
        "days_since_newest": 31,
    }

    validate_quality(report, expected_rows=100)


def test_validate_quality_rejects_future_timestamps() -> None:
    report = {
        "rows": 100,
        "duplicate_ids": 0,
        "missing_title": 0,
        "bad_priority": 0,
        "future": 1,
        "days_since_newest": 0,
    }

    with pytest.raises(ValueError, match="Future timestamps"):
        validate_quality(report, expected_rows=100)
