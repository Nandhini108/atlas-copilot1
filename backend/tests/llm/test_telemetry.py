from pathlib import Path

from atlas.llm.telemetry import Telemetry


def test_telemetry_records_success(tmp_path: Path) -> None:
    telemetry = Telemetry(tmp_path / "telemetry.jsonl")

    record = telemetry.start(model="gpt-4.1-mini")
    record.finish(
        input_tokens=100,
        output_tokens=50,
        cost_usd=0.00012,
        attempts=1,
    )
    telemetry.write(record)

    lines = telemetry.path.read_text().splitlines()

    assert len(lines) == 1
    assert '"outcome": "ok"' in lines[0]
    assert '"input_tokens": 100' in lines[0]
    assert '"output_tokens": 50' in lines[0]
    assert '"attempts": 1' in lines[0]


def test_telemetry_records_failure(tmp_path: Path) -> None:
    telemetry = Telemetry(tmp_path / "telemetry.jsonl")

    record = telemetry.start(model="gpt-4.1-mini")
    record.fail(
        outcome="invalid_output",
        error="Invalid structured response",
        attempts=3,
    )
    telemetry.write(record)

    lines = telemetry.path.read_text().splitlines()

    assert len(lines) == 1
    assert '"outcome": "invalid_output"' in lines[0]
    assert '"attempts": 3' in lines[0]
    assert '"Invalid structured response"' in lines[0]
