# Copyright (C) 2025 Backchain LLC
# SPDX-License-Identifier: Apache-2.0

"""Request size limits and the order of checks on document upload.

These tests call the real app wiring as an ASGI callable, because the point is
how much of a request body the app reads before it answers. A test client sends
the whole body up front and cannot show that.
"""

from __future__ import annotations

import json
from collections.abc import Iterator
from dataclasses import dataclass, field
from typing import Any
from unittest.mock import AsyncMock

import pytest
import structlog
from fastapi import FastAPI
from starlette.datastructures import FormData

from retriever.config import get_settings
from retriever.main import create_app
from retriever.modules.auth import AuthUser
from retriever.modules.auth.dependencies import require_auth
from retriever.modules.documents.routes import get_document_service_dependency
from retriever.modules.documents.schemas import (
    DocumentDeleteResponse,
    DocumentUploadResponse,
)
from retriever.modules.documents.services import DocumentService
from retriever.modules.rag.loader import MAX_FILE_SIZE_BINARY

USER_ID = "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"
UPLOAD_PATH = "/api/v1/documents/upload"
ASK_PATH = "/api/v1/ask"
ASK_LIMIT = 64 * 1024
DOCUMENT_ID = "11111111-2222-3333-4444-555555555555"
ALLOWED_ORIGIN = get_settings().allowed_origins_list[0]
CHUNK = 64 * 1024
MIB = 1024 * 1024
FORM_HEAD = (
    b'--b\r\nContent-Disposition: form-data; name="file"; filename="a.pdf"\r\n'
    b"Content-Type: application/pdf\r\n\r\n"
)
FORM_TAIL = b"\r\n--b--\r\n"
FORM_TYPE = "multipart/form-data; boundary=b"


@dataclass
class Result:
    """What the app answered, and how much of the body it read first."""

    status: int = 0
    headers: dict[str, str] = field(default_factory=dict)
    body: bytes = b""
    bytes_read: int = 0

    def json(self) -> Any:
        return json.loads(self.body)


async def _send(
    app: FastAPI,
    path: str,
    body: bytes,
    content_type: str,
    *,
    method: str = "POST",
    declare_length: bool = True,
    disconnect_after: int | None = None,
) -> Result:
    """Send ``body`` in chunks and record how much of it the app asked for.

    With ``disconnect_after``, the client goes away once that much is sent.
    """
    result = Result()
    headers = [
        (b"host", b"test"),
        (b"origin", ALLOWED_ORIGIN.encode()),
        (b"content-type", content_type.encode()),
    ]
    if declare_length:
        headers.append((b"content-length", str(len(body)).encode()))

    def chunks() -> Iterator[bytes]:
        for start in range(0, len(body), CHUNK):
            yield body[start : start + CHUNK]

    remaining = chunks()

    async def receive() -> dict[str, Any]:
        gone = disconnect_after is not None and result.bytes_read >= disconnect_after
        chunk = None if gone else next(remaining, None)
        if chunk is None:
            return {"type": "http.disconnect"}
        result.bytes_read += len(chunk)
        more = result.bytes_read < len(body)
        return {"type": "http.request", "body": chunk, "more_body": more}

    async def send(message: Any) -> None:
        if message["type"] == "http.response.start":
            result.status = message["status"]
            result.headers = {k.decode(): v.decode() for k, v in message["headers"]}
        elif message["type"] == "http.response.body":
            result.body += message.get("body", b"")

    scope = {
        "type": "http",
        "asgi": {"version": "3.0"},
        "http_version": "1.1",
        "method": method,
        "scheme": "http",
        "path": path,
        "raw_path": path.encode(),
        "query_string": b"",
        "root_path": "",
        "headers": headers,
        "client": ("test", 1),
        "server": ("test", 80),
    }
    await app(scope, receive, send)
    return result


def _form(size: int) -> bytes:
    return FORM_HEAD + b"x" * size + FORM_TAIL


def _app(user: AuthUser | None = None) -> tuple[FastAPI, AsyncMock]:
    """Build the real app, signed in as ``user``, with a stub document service."""
    app = create_app()
    service = AsyncMock(spec=DocumentService)
    service.upload_document.return_value = DocumentUploadResponse(
        id=DOCUMENT_ID,
        filename="a.pdf",
        title="A",
        chunks_created=1,
        message="Uploaded",
    )
    app.dependency_overrides[get_document_service_dependency] = lambda: service
    if user is not None:
        app.dependency_overrides[require_auth] = lambda: user
    return app, service


def _user(*, admin: bool, subscribed: bool = True) -> AuthUser:
    return AuthUser(
        sub=USER_ID,
        email="test@example.com",
        is_admin=admin,
        subscribed_tools=("retriever",) if subscribed else (),
    )


# ── Checks run before the upload is read ────────────────────────────────────


@pytest.mark.parametrize(
    ("user", "status"),
    [
        pytest.param(None, 401, id="not signed in"),
        pytest.param(_user(admin=True, subscribed=False), 403, id="not subscribed"),
        pytest.param(_user(admin=False), 403, id="not an admin"),
    ],
)
@pytest.mark.parametrize("size", [5 * MIB, 30 * MIB], ids=["allowed", "too large"])
@pytest.mark.parametrize("declare_length", [True, False], ids=["length", "no length"])
async def test_access_is_checked_before_the_body_is_read(
    user: AuthUser | None, status: int, size: int, declare_length: bool
) -> None:
    app, service = _app(user)

    result = await _send(
        app, UPLOAD_PATH, _form(size), FORM_TYPE, declare_length=declare_length
    )

    assert result.status == status
    assert result.bytes_read == 0
    service.upload_document.assert_not_called()


# ── Size limits ─────────────────────────────────────────────────────────────


async def test_largest_allowed_file_is_accepted() -> None:
    app, service = _app(_user(admin=True))

    result = await _send(app, UPLOAD_PATH, _form(MAX_FILE_SIZE_BINARY), FORM_TYPE)

    assert result.status == 201
    content = service.upload_document.call_args.kwargs["file_content"]
    assert len(content) == MAX_FILE_SIZE_BINARY


async def test_oversized_upload_is_refused_from_its_declared_length() -> None:
    app, service = _app(_user(admin=True))

    body = _form(MAX_FILE_SIZE_BINARY + MIB)
    result = await _send(app, UPLOAD_PATH, body, FORM_TYPE)

    assert result.status == 413
    assert result.bytes_read == 0
    assert result.json() == {"detail": "Content Too Large"}
    assert result.headers["access-control-allow-origin"] == ALLOWED_ORIGIN
    assert result.headers["x-request-id"]
    service.upload_document.assert_not_called()


async def test_oversized_upload_without_a_length_stops_at_the_limit() -> None:
    app, service = _app(_user(admin=True))

    body = _form(MAX_FILE_SIZE_BINARY + 10 * MIB)
    result = await _send(app, UPLOAD_PATH, body, FORM_TYPE, declare_length=False)

    assert result.status == 413
    assert result.bytes_read < MAX_FILE_SIZE_BINARY + MIB
    service.upload_document.assert_not_called()


@pytest.mark.parametrize("declare_length", [True, False])
async def test_oversized_question_is_refused(declare_length: bool) -> None:
    app, _ = _app()

    body = json.dumps({"question": "x" * MIB}).encode()
    result = await _send(
        app, ASK_PATH, body, "application/json", declare_length=declare_length
    )

    assert result.status == 413
    assert result.bytes_read <= 2 * CHUNK


@pytest.mark.parametrize("declare_length", [True, False], ids=["length", "no length"])
@pytest.mark.parametrize(
    ("over", "status"),
    [pytest.param(0, 401, id="at the limit"), pytest.param(1, 413, id="one over")],
)
async def test_limit_is_exact(over: int, status: int, declare_length: bool) -> None:
    app, _ = _app()

    empty = len(json.dumps({"question": ""}))
    text = "x" * (ASK_LIMIT + over - empty)
    body = json.dumps({"question": text}).encode()
    result = await _send(
        app, ASK_PATH, body, "application/json", declare_length=declare_length
    )

    assert len(body) == ASK_LIMIT + over
    assert result.status == status


async def test_longest_allowed_question_fits_the_limit() -> None:
    """2,000 characters at their largest JSON size still reach the sign-in check."""
    app, _ = _app()

    body = json.dumps({"question": "\U0001f43e" * 2000}).encode()
    result = await _send(app, ASK_PATH, body, "application/json")

    assert result.status == 401


async def test_a_body_no_route_reads_does_not_change_the_answer() -> None:
    """The document is deleted, so the answer must say so, not 413."""
    app, service = _app(_user(admin=True))
    service.delete_document.return_value = DocumentDeleteResponse(message="Deleted")

    path = f"/api/v1/documents/{DOCUMENT_ID}"
    result = await _send(app, path, b"x" * MIB, "text/plain", method="DELETE")

    assert result.status == 200
    service.delete_document.assert_called_once()


# ── The form is still validated ─────────────────────────────────────────────


async def test_uploaded_file_is_closed_after_the_answer(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    app, _ = _app(_user(admin=True))
    closed: list[FormData] = []
    close = FormData.close

    async def spy(form: FormData) -> None:
        closed.append(form)
        await close(form)

    monkeypatch.setattr(FormData, "close", spy)

    result = await _send(app, UPLOAD_PATH, _form(5 * MIB), FORM_TYPE)

    assert result.status == 201
    assert len(closed) == 1


async def test_cancelled_upload_is_not_a_server_error() -> None:
    app, service = _app(_user(admin=True))

    with structlog.testing.capture_logs() as logs:
        result = await _send(
            app, UPLOAD_PATH, _form(5 * MIB), FORM_TYPE, disconnect_after=MIB
        )

    assert result.status == 400
    assert "unhandled_exception" not in [entry["event"] for entry in logs]
    service.upload_document.assert_not_called()


@pytest.mark.parametrize(
    "disposition",
    [
        pytest.param(b'form-data; name="other"; filename="a.pdf"', id="wrong field"),
        pytest.param(b'form-data; name="file"', id="text instead of a file"),
    ],
)
async def test_upload_without_a_file_is_a_validation_error(disposition: bytes) -> None:
    app, service = _app(_user(admin=True))

    body = b"--b\r\nContent-Disposition: " + disposition + b"\r\n\r\nhi" + FORM_TAIL
    result = await _send(app, UPLOAD_PATH, body, FORM_TYPE)

    assert result.status == 422
    assert result.json()["detail"][0]["loc"] == ["body", "file"]
    service.upload_document.assert_not_called()
