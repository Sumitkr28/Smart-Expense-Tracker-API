"""Shared test fixtures.

Living at the repo root does double duty: pytest puts this directory on sys.path, which
is what makes `from src.main import app` work without any packaging or PYTHONPATH setup.
"""

import pytest
from fastapi.testclient import TestClient

from src.main import app


@pytest.fixture(autouse=True)
def temp_store(tmp_path, monkeypatch):
    """Point the JSON store at a throwaway file so tests never touch data/expenses.json."""
    monkeypatch.setenv("EXPENSES_FILE", str(tmp_path / "expenses.json"))


@pytest.fixture
def client():
    return TestClient(app)
