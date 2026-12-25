"""Tests for structlog JSON configuration (AC5)."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

import structlog

from grader.observability.logging import configure_logging

if TYPE_CHECKING:
    import pytest


def test_configure_logging_emits_single_parseable_json_line(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Production mode renders exactly one line of parseable JSON per event."""
    configure_logging(debug=False)
    logger = structlog.get_logger("test_grader_logging")
    logger.info("grader_logging_test_event", foo="bar")

    lines = capsys.readouterr().out.strip().splitlines()
    assert len(lines) == 1

    payload = json.loads(lines[0])
    assert payload["event"] == "grader_logging_test_event"
    assert payload["foo"] == "bar"
    assert payload["level"] == "info"


def _fail() -> None:
    """Raise one error from another."""
    try:
        raise KeyError("inner error")
    except KeyError as exc:
        raise RuntimeError("outer error") from exc


def test_configure_logging_logs_compact_traceback(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """An error entry keeps its traceback: file, line, and function per frame."""
    configure_logging(debug=False)
    logger = structlog.get_logger("test_grader_compact_traceback")
    try:
        _fail()
    except RuntimeError:
        logger.error("grader_error_test_event", exc_info=True)

    lines = capsys.readouterr().out.strip().splitlines()
    assert len(lines) == 1
    payload = json.loads(lines[0])
    assert payload["event"] == "grader_error_test_event"

    errors = payload["exception"]
    assert [error["exc_type"] for error in errors] == ["RuntimeError", "KeyError"]
    assert errors[0]["exc_value"] == "outer error"
    assert errors[1]["exc_value"] == "'inner error'"
    assert all(error["frames"][-1]["name"] == "_fail" for error in errors)
    for error in errors:
        for frame in error["frames"]:
            assert set(frame) == {"filename", "lineno", "name"}
