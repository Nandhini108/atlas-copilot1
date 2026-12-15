import csv
import re
from pathlib import Path

import yaml

FRONT = re.compile(r"\A---\n(.*?)\n---\n", re.S)


def read_markdown(path: Path) -> list[dict]:
    text = path.read_text(encoding="utf-8")

    metadata: dict[str, object] = {}

    # Extract YAML front matter, if available
    match = FRONT.match(text)

    if match:
        metadata = yaml.safe_load(match.group(1)) or {}
        text = text[match.end() :]

    # Split content using level-2 headings (##)
    sections = re.split(r"^## +", text, flags=re.M)

    records = []

    for section in sections[1:]:
        if not section.strip():
            continue

        lines = section.strip().splitlines()

        heading = lines[0].strip()
        body = "\n".join(lines[1:]).strip()

        records.append(
            {
                "doc": path.stem,
                "heading": heading,
                "body": body,
                **metadata,
            }
        )

    return records


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(
        "r",
        newline="",
        encoding="utf-8-sig",
    ) as file:
        reader = csv.DictReader(file)
        return list(reader)


def load_config(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as file:
        config = yaml.safe_load(file)

    return config
