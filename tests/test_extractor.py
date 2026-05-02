import json
import os
from pathlib import Path

import pytest

from leads.extractor import extract_connections, extract_messages
from leads.schemas import ConnectionsPage, MessagesPage

SAMPLES = Path(__file__).resolve().parent.parent / "samples"


@pytest.fixture(autouse=True)
def _ensure_mock_unless_ollama():
    """Default to mock mode so tests run offline.

    To exercise the real Ollama runner, run with `LEADS_MOCK=` (empty) or unset.
    """
    if "LEADS_MOCK" not in os.environ:
        os.environ["LEADS_MOCK"] = "1"
    yield


def test_connections_sample_validates_against_schema():
    text = (SAMPLES / "connections_sample.txt").read_text()
    result = extract_connections(text)
    page = ConnectionsPage.model_validate(result)
    assert page.page_type == "connections"
    assert len(page.connections) >= 5
    assert all(c.name for c in page.connections)


def test_connections_sample_handles_missing_url():
    text = (SAMPLES / "connections_sample.txt").read_text()
    result = extract_connections(text)
    by_name = {c["name"]: c for c in result["connections"]}
    assert "Marcus Brown" in by_name
    assert by_name["Marcus Brown"]["profile_url"] is None
    assert by_name["Jane Doe"]["profile_url"] == "https://linkedin.com/in/janedoe"


def test_messages_sample_validates_against_schema():
    text = (SAMPLES / "messages_sample.txt").read_text()
    result = extract_messages(text)
    page = MessagesPage.model_validate(result)
    assert page.page_type == "messages"
    assert len(page.conversations) == 2


def test_messages_sample_handles_missing_datetime():
    text = (SAMPLES / "messages_sample.txt").read_text()
    result = extract_messages(text)
    rahul_convo = next(
        c for c in result["conversations"] if c["conversation"] == "Rahul Mehta"
    )
    no_date = [m for m in rahul_convo["messages"] if m["datetime"] is None]
    assert len(no_date) == 1
    assert no_date[0]["sender"] == "You"


def test_connections_mock_matches_expected_json():
    """Stronger regression: full equality against expected output, mock mode only."""
    text = (SAMPLES / "connections_sample.txt").read_text()
    expected = json.loads((SAMPLES / "connections_expected.json").read_text())
    result = extract_connections(text)
    assert result == expected


def test_messages_mock_matches_expected_json():
    text = (SAMPLES / "messages_sample.txt").read_text()
    expected = json.loads((SAMPLES / "messages_expected.json").read_text())
    result = extract_messages(text)
    assert result == expected
