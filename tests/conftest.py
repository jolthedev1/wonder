import pytest
from wonder import llm


@pytest.fixture(autouse=True)
def isolated_mock_state(tmp_path, monkeypatch):
    """Mock runs never share a ledger or reservation file with each other or with the repo."""
    monkeypatch.setattr(llm, "MOCK_LEDGER", tmp_path / "mock_ledger.jsonl")
    monkeypatch.setattr(llm, "RES", tmp_path / "reservations.json")
    yield
