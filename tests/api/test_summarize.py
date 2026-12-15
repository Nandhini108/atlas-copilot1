import json
from pathlib import Path

from fastapi.testclient import TestClient

from atlas.api.deps import get_llm_service
from atlas.api.main import app
from atlas.api.routes import summarize
from atlas.llm.fake import FakeLLM
from atlas.llm.service import LLMService


def test_summarize_endpoint_with_fake_llm(
    tmp_path: Path,
    monkeypatch,
) -> None:
    telemetry_path = tmp_path / "telemetry.jsonl"

    monkeypatch.setattr(
        summarize.telemetry_store,
        "path",
        telemetry_path,
    )

    fake_service = LLMService(provider=FakeLLM())

    app.dependency_overrides[get_llm_service] = lambda: fake_service

    try:
        with TestClient(app) as client:
            response = client.post(
                "/summarize",
                json={
                    "text": (
                        "Users cannot connect to the corporate VPN "
                        "after a security update."
                    )
                },
            )
    finally:
        app.dependency_overrides.clear()
    print("Response status:", response.status_code)
    print("Response body:", response.text)
    assert response.status_code == 200

    result = response.json()

    assert result["summary"]["severity"] == "high"
    assert result["summary"]["category"] == "VPN Authentication Issue"

    assert result["telemetry"]["model"] == "fake-model"
    assert result["telemetry"]["outcome"] == "ok"
    assert result["telemetry"]["input_tokens"] == 100

    assert telemetry_path.exists()

    records = [json.loads(line) for line in telemetry_path.read_text().splitlines()]

    assert len(records) == 1
    assert records[0]["outcome"] == "ok"


def test_summarize_endpoint_records_failure(
    tmp_path: Path,
    monkeypatch,
) -> None:
    telemetry_path = tmp_path / "telemetry.jsonl"

    monkeypatch.setattr(
        summarize.telemetry_store,
        "path",
        telemetry_path,
    )

    fake_provider = FakeLLM(
        structured_response={
            "severity": "critical",
            "category": "X",
            "summary": "Invalid response",
        }
    )

    fake_service = LLMService(provider=fake_provider)

    app.dependency_overrides[get_llm_service] = lambda: fake_service

    try:
        with TestClient(app) as client:
            response = client.post(
                "/summarize",
                json={
                    "text": (
                        "Users cannot connect to the corporate VPN "
                        "after a security update."
                    )
                },
            )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 502
    assert telemetry_path.exists()

    records = [json.loads(line) for line in telemetry_path.read_text().splitlines()]

    assert len(records) == 1
    assert records[0]["outcome"] == "invalid_output"
    assert records[0]["model"] == "fake-model"
    assert records[0]["attempts"] == 3
    assert records[0]["error"] is not None


def test_summarize_rejects_missing_input() -> None:
    with TestClient(app) as client:
        response = client.post("/summarize", json={})

    assert response.status_code == 422


def test_summarize_rejects_both_inputs() -> None:
    with TestClient(app) as client:
        response = client.post(
            "/summarize",
            json={
                "text": "A valid support ticket description.",
                "document_id": "some-document-id",
            },
        )

    assert response.status_code == 422


def test_summarize_returns_404_for_unknown_document() -> None:
    with TestClient(app) as client:
        response = client.post(
            "/summarize",
            json={"document_id": "unknown-document-id"},
        )

    assert response.status_code == 404
