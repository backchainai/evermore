"""Tests for the Alembic migration environment."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import asyncpg
import dotenv
import pytest
from alembic import command
from alembic.config import Config
from alembic.util import CommandError

_SCRIPT_LOCATION = Path(__file__).resolve().parents[1] / "alembic"


class _StopAtConnect(Exception):
    """Raised by the driver stand-in to end the upgrade at the connect call."""


def _upgrade(monkeypatch: pytest.MonkeyPatch, database_url: str) -> None:
    monkeypatch.setattr(dotenv, "load_dotenv", lambda *args, **kwargs: False)
    monkeypatch.setenv("DATABASE_URL", database_url)
    config = Config()
    config.set_main_option("script_location", str(_SCRIPT_LOCATION))
    command.upgrade(config, "head")


def test_url_encoded_password_reaches_driver_decoded(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    received: dict[str, Any] = {}

    async def connect(*_: Any, **kwargs: Any) -> None:
        received.update(kwargs)
        raise _StopAtConnect

    monkeypatch.setattr(asyncpg, "connect", connect)

    with pytest.raises(_StopAtConnect):
        _upgrade(monkeypatch, "postgresql://app:p%40ss%2Fword@localhost:5432/example")

    assert received["password"] == "p@ss/word"


@pytest.mark.parametrize(
    "database_url",
    [
        "postgresql://app:secret@localhost:port/example",
        "postgresql://app:pa@ss@localhost:5432/example",
        "not a url",
    ],
)
def test_unparseable_url_stops_with_message(
    monkeypatch: pytest.MonkeyPatch, database_url: str
) -> None:
    with pytest.raises(CommandError) as error:
        _upgrade(monkeypatch, database_url)

    assert str(error.value) == "The database URL is not valid."
