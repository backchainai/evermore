"""Tests for petdata's log output."""

from __future__ import annotations

from typing import TYPE_CHECKING

from petdata import main

if TYPE_CHECKING:
    import pytest
    from fastapi.testclient import TestClient


def test_health_db_failure_logs_plain_traceback(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    def fail() -> None:
        raise RuntimeError("database unavailable")

    monkeypatch.setattr(main, "_get_factory", fail)

    client.get("/health")

    output = capsys.readouterr().out
    assert "health_check_db_failed" in output
    assert "\nTraceback (most recent call last):\n  File " in output
    assert output.rstrip().endswith("RuntimeError: database unavailable")
