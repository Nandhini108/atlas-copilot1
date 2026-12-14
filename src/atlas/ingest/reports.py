import pandas as pd


def build_reject_report(bad: list[dict]) -> pd.DataFrame:
    rows = []

    for item in bad:
        for error in item["errors"]:
            rows.append(
                {
                    "source": item.get("source", "csv"),
                    "id": item["row"].get("id"),
                    "field": ".".join(str(part) for part in error["loc"]),
                    "problem": error["type"],
                }
            )

    return pd.DataFrame(
        rows,
        columns=["source", "id", "field", "problem"],
    )


PRIORITIES = {"low", "medium", "high"}


def quality_report(df: pd.DataFrame) -> dict[str, int]:
    # Normalize priority values before checking them.
    normalized_priority = df["priority"].astype("string").str.strip().str.lower()

    # Identify missing or whitespace-only titles.
    missing_title = df["title"].isna() | df["title"].astype("string").str.strip().eq("")

    # Convert timestamps to UTC.
    # Invalid or missing timestamps become NaT.
    created_at = pd.to_datetime(
        df["created_at"],
        utc=True,
        errors="coerce",
    )

    # Count timestamps later than the current UTC time.
    now = pd.Timestamp.now(tz="UTC")
    future_count = int((created_at > now).sum())

    # Calculate days since the newest valid timestamp.
    valid_dates = created_at.dropna()

    days_since_newest = (
        int((now - valid_dates.max()).total_seconds() // 86400)
        if not valid_dates.empty
        else -1
    )

    return {
        "rows": len(df),
        "duplicate_ids": int(df["id"].duplicated().sum()),
        "missing_title": int(missing_title.sum()),
        "bad_priority": int((~normalized_priority.isin(PRIORITIES)).sum()),
        "future": future_count,
        "days_since_newest": days_since_newest,
    }


def validate_quality(
    report: dict[str, int],
    expected_rows: int,
) -> None:
    # Reject duplicate ticket IDs
    if report["duplicate_ids"] > 0:
        raise ValueError(f"Duplicate IDs found: {report['duplicate_ids']}")

    # Reject future-dated tickets
    if report["future"] > 0:
        raise ValueError(f"Future timestamps found: {report['future']}")

    # Ensure at least 95% of expected records are available
    minimum_rows = expected_rows * 0.95

    if report["rows"] < minimum_rows:
        raise ValueError(
            f"Insufficient rows: {report['rows']}. "
            f"Expected at least {minimum_rows:.0f}"
        )

    # Ensure at least one valid timestamp exists
    if report["days_since_newest"] == -1:
        raise ValueError("No valid timestamps found")