from pathlib import Path

from atlas.ingest.sources import load_config, read_csv, read_markdown


def test_read_markdown_with_front_matter(tmp_path: Path) -> None:
    markdown = """---
owner: IT Support
tags:
  - network
  - vpn
---

# VPN Troubleshooting

General information.

## Connection Problems

Check your internet connection.

## Password Issues

Reset your password.
"""

    file_path = tmp_path / "vpn-guide.md"
    file_path.write_text(markdown, encoding="utf-8")

    records = read_markdown(file_path)

    assert len(records) == 2
    assert records[0]["doc"] == "vpn-guide"
    assert records[0]["heading"] == "Connection Problems"
    assert records[0]["body"] == "Check your internet connection."
    assert records[0]["owner"] == "IT Support"
    assert records[0]["tags"] == ["network", "vpn"]

    assert records[1]["heading"] == "Password Issues"


def test_read_markdown_without_front_matter(tmp_path: Path) -> None:
    markdown = """# VPN Guide

## Connection Problems

Check your connection.
"""

    file_path = tmp_path / "simple-guide.md"
    file_path.write_text(markdown, encoding="utf-8")

    records = read_markdown(file_path)

    assert len(records) == 1
    assert records[0]["doc"] == "simple-guide"
    assert records[0]["heading"] == "Connection Problems"
    assert records[0]["body"] == "Check your connection."


def test_read_csv_returns_dictionary_rows(tmp_path: Path) -> None:
    csv_content = """id,title,priority
1001,VPN issue,HIGH
1002,Email issue,medium
"""

    file_path = tmp_path / "tickets.csv"
    file_path.write_text(csv_content, encoding="utf-8")

    records = read_csv(file_path)

    assert len(records) == 2
    assert records[0]["id"] == "1001"
    assert records[0]["title"] == "VPN issue"
    assert records[0]["priority"] == "HIGH"


def test_read_csv_handles_utf8_bom(tmp_path: Path) -> None:
    csv_content = """id,title,priority
1001,VPN issue,HIGH
"""

    file_path = tmp_path / "tickets.csv"
    file_path.write_text(csv_content, encoding="utf-8-sig")

    records = read_csv(file_path)

    assert records[0]["id"] == "1001"
    assert "\ufeffid" not in records[0]


def test_load_config(tmp_path: Path) -> None:
    config_content = """
markdown:
  path: data/raw/kb

csv:
  path: data/raw/tickets.csv
  encoding: utf-8-sig

api:
  page_size: 20
  region: "NO"
"""
    file_path = tmp_path / "sources.yaml"
    file_path.write_text(config_content, encoding="utf-8")

    config = load_config(file_path)

    assert config["markdown"]["path"] == "data/raw/kb"
    assert config["csv"]["encoding"] == "utf-8-sig"
    assert config["api"]["page_size"] == 20
    assert config["api"]["region"] == "NO"
