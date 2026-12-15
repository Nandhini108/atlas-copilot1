from dataclasses import dataclass, field


@dataclass(slots=True)
class IngestResult:
    records: list[dict] = field(default_factory=list)
    failed: list[int] = field(default_factory=list)

    def add(self, record: dict) -> None:
        self.records.append(record)
