from __future__ import annotations

import sys
from contextlib import contextmanager
from pathlib import Path

import polars as pl
import pytest
import requests

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import extract_ria  # noqa: E402
from common import replace_partition_with_polars  # noqa: E402


class RecordingConnection:
    def __init__(self) -> None:
        self.statements: list[str] = []

    def execute(self, statement, params=None):
        self.statements.append(str(statement))


class RecordingEngine:
    def __init__(self) -> None:
        self.connection = RecordingConnection()
        self.transaction_count = 0

    @contextmanager
    def begin(self):
        self.transaction_count += 1
        yield self.connection


def test_partition_delete_and_insert_share_one_transaction():
    engine = RecordingEngine()
    frame = pl.DataFrame({"fecha": ["2026-12-17"], "valor": [1]})

    count = replace_partition_with_polars(
        engine, frame, "raw", "observations", "fecha", "2026-12-17"
    )

    assert count == 1
    assert engine.transaction_count == 1
    assert "DELETE FROM raw.observations" in engine.connection.statements[0]
    assert "INSERT INTO raw.observations" in engine.connection.statements[1]


def test_empty_partition_does_not_delete_existing_data():
    engine = RecordingEngine()
    frame = pl.DataFrame()

    assert (
        replace_partition_with_polars(
            engine, frame, "raw", "observations", "fecha", "2026-12-17"
        )
        == 0
    )
    assert engine.transaction_count == 0


def test_ria_server_errors_are_not_treated_as_missing_observations(monkeypatch):
    class Response:
        status_code = 503

        @staticmethod
        def raise_for_status():
            raise requests.HTTPError("service unavailable")

    monkeypatch.setattr(extract_ria.requests, "get", lambda *args, **kwargs: Response())

    with pytest.raises(requests.HTTPError):
        extract_ria.fetch_station_day(1, "station", "2026-12-17")


def test_ria_not_found_remains_a_valid_empty_station_day(monkeypatch):
    class Response:
        status_code = 404

    monkeypatch.setattr(extract_ria.requests, "get", lambda *args, **kwargs: Response())

    assert extract_ria.fetch_station_day(1, "station", "2026-12-17") == []
