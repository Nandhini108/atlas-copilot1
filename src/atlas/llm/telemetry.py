import json
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from time import perf_counter
from uuid import uuid4


@dataclass
class TelemetryRecord:
    request_id: str
    model: str
    prompt_version: str
    started_at: str
    outcome: str = "pending"
    attempts: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    cost_usd: float = 0.0
    latency_ms: float = 0.0
    error: str | None = None
    _start_time: float = field(
        default_factory=perf_counter,
        repr=False,
    )

    def finish(
        self,
        input_tokens: int,
        output_tokens: int,
        cost_usd: float,
        attempts: int,
    ) -> None:
        self.outcome = "ok"
        self.input_tokens = input_tokens
        self.output_tokens = output_tokens
        self.cost_usd = cost_usd
        self.attempts = attempts
        self._complete()

    def fail(
        self,
        outcome: str,
        error: str,
        attempts: int,
    ) -> None:
        self.outcome = outcome
        self.error = error
        self.attempts = attempts
        self._complete()

    def _complete(self) -> None:
        self.latency_ms = (perf_counter() - self._start_time) * 1000


class Telemetry:
    def __init__(
        self,
        path: Path = Path("data/telemetry.jsonl"),
    ) -> None:
        self.path = path

    def start(
        self,
        model: str,
        prompt_version: str = "v1",
    ) -> TelemetryRecord:
        return TelemetryRecord(
            request_id=str(uuid4()),
            model=model,
            prompt_version=prompt_version,
            started_at=datetime.now(UTC).isoformat(),
        )

    def write(self, record: TelemetryRecord) -> None:
        self.path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        data = asdict(record)
        data.pop("_start_time", None)

        with self.path.open("a", encoding="utf-8") as file:
            file.write(json.dumps(data) + "\n")
