"""Tests for how the ask route and the answer cache treat conversations.

The route and the RAG service are real. The message store, the cache, and the
model are in-memory stand-ins, so the tests need no database or network.
"""

from __future__ import annotations

import uuid
from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from retriever.config import Settings
from retriever.infrastructure.cache.protocol import CachedAnswer, SemanticCache
from retriever.infrastructure.vectordb.protocol import SearchResult
from retriever.modules.auth import AuthUser
from retriever.modules.auth.dependencies import require_auth
from retriever.modules.rag.dependencies import (
    get_message_repository,
    get_rag_service,
    get_semantic_cache,
)
from retriever.modules.rag.routes import router
from retriever.modules.rag.service import RAGService

QUESTION = "When is the second visit?"


class InMemoryCache:
    """Cache that matches every question, the way near-identical ones match."""

    def __init__(self) -> None:
        self.entries: list[CachedAnswer] = []

    async def get(
        self,
        query_embedding: list[float],
        tenant_id: uuid.UUID,
        *,
        threshold: float = 0.95,
    ) -> CachedAnswer | None:
        return self.entries[0] if self.entries else None

    async def set(
        self,
        query: str,
        query_embedding: list[float],
        answer: str,
        sources: list[dict[str, Any]],
        tenant_id: uuid.UUID,
    ) -> None:
        self.entries.append(CachedAnswer(answer=answer, sources=sources))

    async def invalidate(self, tenant_id: uuid.UUID) -> None:
        self.entries.clear()


class InMemoryMessages:
    """Message store with one conversation per user."""

    def __init__(self) -> None:
        self._messages: dict[uuid.UUID, list[SimpleNamespace]] = {}

    async def get_recent_messages(
        self, user_id: uuid.UUID, tenant_id: uuid.UUID, *, limit: int = 20
    ) -> list[SimpleNamespace]:
        return self._messages.get(user_id, [])[-limit:]

    async def save_message(
        self, user_id: uuid.UUID, role: str, content: str, tenant_id: uuid.UUID
    ) -> None:
        self._messages.setdefault(user_id, []).append(
            SimpleNamespace(role=role, content=content)
        )


class ModelStandIn:
    """Model whose answer names the first message of the conversation it gets."""

    def __init__(self) -> None:
        self.calls = 0

    async def complete(
        self, system_prompt: str, user_message: str, *, model: str | None = None
    ) -> str:
        self.calls += 1
        return "Answer with no conversation"

    async def complete_with_history(
        self,
        system_prompt: str,
        messages: list[dict[str, str]],
        *,
        model: str | None = None,
    ) -> str:
        self.calls += 1
        return f"Answer for: {messages[0]['content']}"


class AskHarness:
    """The ask route wired to the stand-ins, called as any user."""

    def __init__(self, cache: SemanticCache | None) -> None:
        self.model = ModelStandIn()
        chunks = [
            SearchResult(
                chunk_id=uuid.uuid4(),
                content="The handbook lists every visit.",
                source="handbook.md",
                title="Handbook",
                score=0.9,
            )
            for _ in range(2)
        ]
        service = RAGService(
            session_factory=MagicMock(),
            llm_provider=self.model,
            embedding_provider=AsyncMock(embed=AsyncMock(return_value=[0.1] * 1536)),
            vector_store=AsyncMock(search=AsyncMock(return_value=chunks)),
            document_processor=MagicMock(),
            semantic_cache=cache,
            tenant_id=uuid.uuid4(),
        )
        messages = InMemoryMessages()
        self._app = FastAPI()
        self._app.include_router(router)
        self._app.dependency_overrides[get_rag_service] = lambda: service
        self._app.dependency_overrides[get_message_repository] = lambda: messages
        self._client = TestClient(self._app)

    def ask(self, user: AuthUser, question: str) -> str:
        self._app.dependency_overrides[require_auth] = lambda: user
        response = self._client.post("/api/v1/ask", json={"question": question})
        assert response.status_code == 200
        return str(response.json()["answer"])


def _user() -> AuthUser:
    return AuthUser(sub=str(uuid.uuid4()), email="user@example.com", is_admin=False)


def test_default_settings_generate_every_answer(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """With the default settings, a repeated question is answered anew."""
    monkeypatch.delenv("CACHE_ENABLED", raising=False)
    settings = Settings(_env_file=None)  # type: ignore[call-arg]
    with (
        patch("retriever.modules.rag.dependencies.get_settings", return_value=settings),
        patch(
            "retriever.modules.rag.dependencies.PgSemanticCache",
            side_effect=lambda _factory: InMemoryCache(),
        ),
        patch("retriever.modules.rag.dependencies.get_session_factory"),
    ):
        harness = AskHarness(get_semantic_cache())

    harness.ask(_user(), QUESTION)
    harness.ask(_user(), QUESTION)

    assert harness.model.calls == 2


def test_cache_on_generates_follow_up_answers() -> None:
    """With the cache on, a question that continues a conversation is generated."""
    cache = InMemoryCache()
    harness = AskHarness(cache)
    first, second = _user(), _user()
    harness.ask(first, "Tell me about dog visits.")
    harness.ask(second, "Tell me about cat visits.")
    cache.entries.clear()

    assert harness.ask(first, QUESTION) == "Answer for: Tell me about dog visits."
    assert harness.ask(second, QUESTION) == "Answer for: Tell me about cat visits."
    assert harness.ask(_user(), QUESTION) == "Answer with no conversation"


def test_cache_on_reuses_answer_to_question_without_history() -> None:
    """With the cache on, a repeated question with no history uses the cache."""
    harness = AskHarness(InMemoryCache())

    first = harness.ask(_user(), QUESTION)
    second = harness.ask(_user(), QUESTION)

    assert first == second == "Answer with no conversation"
    assert harness.model.calls == 1
