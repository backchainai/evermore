---
title: Validate uploads earlier in retriever
issue: 352
date: 2026-12-25
---

# Validate uploads earlier in retriever

## Requirements

1. `POST /api/v1/documents/upload` checks sign-in, subscription, and the admin role before it reads the form. A caller refused by one of them gets the same `401` or `403` as on any other route, whatever the size of the upload.
2. An upload body over 20 MB plus 64 KB for the form's own framing gets a `413`. A file of exactly 20 MB is accepted.
3. Every other request body over 64 KB gets a `413`. The longest allowed question, 2,000 characters in any script, fits.
4. A body that declares its length is judged by that length. One that does not is refused once it passes the limit. The limit applies when a route reads the body, so a route that does not read it gives its usual answer. A streamed response would be an exception, and no route streams one.
5. A `413` carries CORS headers and a request ID, like every other error.
6. A form without a file in the `file` field gets a `422` that points at `file`. A form that cannot be read, including one the client cancels, gets a `400`.
7. `services/retriever/openapi.json` describes the same upload request and responses, and the portal's generated types match it.

## Design

**Size.** `RequestSizeLimitMiddleware`, in `services/retriever/src/retriever/infrastructure/request_limits.py`, picks a limit by path and wraps the function a route reads its body with. A read past the limit raises a `413`, which FastAPI answers like any other HTTP error, so it passes out through the request ID and CORS layers. The upload limit is built from `MAX_FILE_SIZE_BINARY`, so the file limit has one definition.

Starlette has a `RequestBodyLimitMiddleware`, but it replaces any answer with a `413` when the declared length is too large. That would put size before access.

**Order.** The upload route takes its file from a dependency that itself depends on `require_admin` and then reads the form, so the checks keep their order: access, size, content. The subscription check is a router dependency and runs first.

**API description.** FastAPI cannot describe a form it does not read, so the route supplies the request body through `openapi_extra`. The form's schema moves inline, and the generated type `Body_upload_document_api_v1_documents_upload_post` goes away. Nothing in the portal uses it.

The document service keeps its own checks: file type, the 1 MB limit for text files, and empty files.

## Decisions applied

- ADR 0024: this uses FastAPI and Starlette as they are, with no new dependency.
- ADR 0029: the limits live in the application, not in the Cloudflare Worker.
- ADR 0039: this change runs through intent, spec, and plan.

## Flagged concerns

- The app can answer while a client is still sending. Clients read the answer correctly in local tests, directly and through Cloudflare's local Worker runtime. The deployed Worker and container pair is only exercised after the merge, so an upload that is refused early is part of the checks then. The Worker may log a line about reading a request after its response was sent.

## Acceptance tests

- Requirements 1 to 6: `services/retriever/tests/test_request_limits.py`.
- Requirement 7: `services/retriever/tests/test_openapi_spec.py`, and `npm run gen:types` in `apps/stacker` leaves the tree clean.
- All: `make check` and `make verify` exit 0.
