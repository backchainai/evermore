# Copyright (C) 2025 Backchain LLC
# SPDX-License-Identifier: Apache-2.0

"""Request body size limits, applied while the body arrives."""

from __future__ import annotations

from collections.abc import Mapping

from starlette.datastructures import Headers
from starlette.exceptions import HTTPException
from starlette.types import ASGIApp, Message, Receive, Scope, Send

# Every JSON request fits here: the largest is a 2,000 character question.
DEFAULT_MAX_BODY_BYTES = 64 * 1024

# Room for the multipart boundaries and part headers around an uploaded file.
MULTIPART_OVERHEAD_BYTES = 64 * 1024


class RequestSizeLimitMiddleware:
    """Refuse a request body over its path's limit with a 413.

    The limit applies when a route reads the body, so access checks that run
    first still give their own answer. A body whose declared length is too large
    is refused at the first read, before any of it is taken. One sent without a
    length is refused once it passes the limit.

    Starlette's ``RequestBodyLimitMiddleware`` is not used because it replaces
    whatever a route answers with a 413 when the declared length is too large.
    """

    def __init__(self, app: ASGIApp, *, path_limits: Mapping[str, int]) -> None:
        self._app = app
        self._path_limits = path_limits

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        """Pass the request on with a ``receive`` that enforces the limit."""
        if scope["type"] != "http":
            await self._app(scope, receive, send)
            return

        limit = self._path_limits.get(scope["path"], DEFAULT_MAX_BODY_BYTES)
        declared = Headers(scope=scope).get("content-length", "")
        declared_too_large = declared.isdecimal() and int(declared) > limit
        received = 0

        async def limited_receive() -> Message:
            nonlocal received
            if declared_too_large:
                raise HTTPException(status_code=413)
            message = await receive()
            received += len(message.get("body", b""))
            if received > limit:
                raise HTTPException(status_code=413)
            return message

        await self._app(scope, limited_receive, send)
