import math

import pytest

from app.ai import embeddings
from app.ai.embeddings import (
    MockEmbeddingProvider,
    OpenAIEmbeddingProvider,
    get_embedding_provider,
)
from app.core.config import settings


def test_mock_embedding_has_configured_dimension_and_unit_length():
    vec = MockEmbeddingProvider().get_embedding("quarterly revenue report")
    assert len(vec) == settings.EMBEDDING_DIMENSION
    assert math.isclose(math.sqrt(sum(v * v for v in vec)), 1.0, abs_tol=1e-3)


def test_mock_embedding_is_deterministic():
    provider = MockEmbeddingProvider()
    assert provider.get_embedding("leave policy") == provider.get_embedding("leave policy")


def test_mock_embedding_of_text_without_words_is_zero_vector():
    vec = MockEmbeddingProvider().get_embedding("   !!! ")
    assert len(vec) == settings.EMBEDDING_DIMENSION
    assert not any(vec)


def test_mock_embedding_ranks_similar_text_higher():
    provider = MockEmbeddingProvider()
    query, close, far = provider.get_embeddings(
        ["employee leave policy", "annual leave policy for employees", "server rack cooling"]
    )
    dot = lambda a, b: sum(x * y for x, y in zip(a, b))
    assert dot(query, close) > dot(query, far)


def test_mock_batch_matches_single_calls():
    provider = MockEmbeddingProvider()
    texts = ["alpha", "beta gamma"]
    assert provider.get_embeddings(texts) == [provider.get_embedding(t) for t in texts]


@pytest.mark.parametrize("key", [None, "", "your_api_key_here", "placeholder-key"])
def test_openai_provider_falls_back_to_mock_without_a_real_key(monkeypatch, key):
    monkeypatch.setattr(settings, "EMBEDDING_API_KEY", key)
    monkeypatch.setattr(settings, "LLM_API_KEY", key)
    result = OpenAIEmbeddingProvider().get_embeddings(["hello world"])
    assert result == MockEmbeddingProvider().get_embeddings(["hello world"])


def test_openai_provider_returns_vectors_in_index_order(monkeypatch):
    monkeypatch.setattr(settings, "EMBEDDING_API_KEY", "sk-real")

    class FakeResponse:
        def raise_for_status(self):
            pass

        def json(self):
            return {"data": [
                {"index": 1, "embedding": [0.0, 1.0]},
                {"index": 0, "embedding": [1.0, 0.0]},
            ]}

    class FakeClient:
        def __init__(self, *args, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

        def post(self, url, json, headers):
            assert url.endswith("/embeddings")
            assert headers["Authorization"] == "Bearer sk-real"
            assert json["input"] == ["first", "second"]
            return FakeResponse()

    monkeypatch.setattr(embeddings.httpx, "Client", FakeClient)
    assert OpenAIEmbeddingProvider().get_embeddings(["first", "second"]) == [[1.0, 0.0], [0.0, 1.0]]


def test_openai_provider_falls_back_to_mock_when_the_request_fails(monkeypatch):
    monkeypatch.setattr(settings, "EMBEDDING_API_KEY", "sk-real")

    class FailingClient:
        def __init__(self, *args, **kwargs):
            raise RuntimeError("network down")

    monkeypatch.setattr(embeddings.httpx, "Client", FailingClient)
    assert OpenAIEmbeddingProvider().get_embeddings(["hello"]) == MockEmbeddingProvider().get_embeddings(["hello"])


def test_get_embedding_provider_follows_the_setting(monkeypatch):
    monkeypatch.setattr(settings, "EMBEDDING_PROVIDER", "openai")
    assert isinstance(get_embedding_provider(), OpenAIEmbeddingProvider)
    monkeypatch.setattr(settings, "EMBEDDING_PROVIDER", "mock")
    assert isinstance(get_embedding_provider(), MockEmbeddingProvider)
