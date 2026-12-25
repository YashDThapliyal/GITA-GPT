"""End-to-end API tests: real FastAPI app and Chroma index, scripted LLM."""

from dataclasses import replace

import pytest
from fastapi.testclient import TestClient

from gita_gpt.app import create_app
from gita_gpt.dependencies import Dependencies
from tests.conftest import FakeChat

RELATED = "1. What is karma?\n2. What is dharma?\n3. Who is Arjun?"
ERROR_KEYS = {"error_type", "message", "user_message", "retry_after"}


def client_for(settings, collection, chat):
    return TestClient(create_app(settings, Dependencies(collection=collection, chat=chat)))


@pytest.fixture
def client(settings, indexed_collection):
    with client_for(settings, indexed_collection, FakeChat(["Do your duty.", RELATED])) as client:
        yield client


def test_home_page_is_served(client):
    response = client.get("/")

    assert response.status_code == 200
    assert "GITA-GPT" in response.text


def test_static_assets_are_served(client):
    assert client.get("/static/script.js").status_code == 200


def test_health_reports_a_ready_service(client):
    assert client.get("/api/health").json() == {
        "status": "ok",
        "index_ready": True,
        "verses_indexed": 4,
        "llm_configured": True,
    }


def test_health_reports_missing_pieces(settings):
    with client_for(settings, None, None) as client:
        assert client.get("/api/health").json() == {
            "status": "degraded",
            "index_ready": False,
            "verses_indexed": 0,
            "llm_configured": False,
        }


def test_query_returns_answer_verses_and_related_questions(client):
    response = client.post(
        "/api/query", json={"query": "  duty and the fruits of actions  ", "num_verses": 2}
    )

    assert response.status_code == 200
    body = response.json()
    assert body["query"] == "duty and the fruits of actions"
    assert body["ai_response"] == "Do your duty."
    assert body["related_questions"] == ["What is karma?", "What is dharma?", "Who is Arjun?"]
    assert len(body["verses"]) == 2
    assert set(body["verses"][0]) == {
        "chapter",
        "chapter_title",
        "verse",
        "reference",
        "text",
        "similarity",
    }
    assert body["verses"][0]["reference"] == "2.47"


def test_query_defaults_to_three_verses(client):
    body = client.post("/api/query", json={"query": "duty"}).json()

    assert len(body["verses"]) == 3


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"query": ""},
        {"query": "   "},
        {"query": "x" * 501},
        {"query": "duty", "num_verses": 0},
        {"query": "duty", "num_verses": 11},
        {"query": "duty", "num_verses": "many"},
    ],
)
def test_invalid_requests_get_a_friendly_error(client, payload):
    response = client.post("/api/query", json=payload)

    assert response.status_code == 422
    detail = response.json()["detail"]
    assert set(detail) == ERROR_KEYS
    assert detail["error_type"] == "invalid_request"


def test_query_without_an_api_key_is_unavailable(settings, indexed_collection):
    with client_for(settings, indexed_collection, None) as client:
        response = client.post("/api/query", json={"query": "duty"})

    assert response.status_code == 503
    assert response.json()["detail"]["error_type"] == "not_configured"


def test_query_without_an_index_is_unavailable(settings):
    with client_for(settings, None, FakeChat([])) as client:
        response = client.post("/api/query", json={"query": "duty"})

    assert response.status_code == 503
    assert response.json()["detail"]["error_type"] == "database_unavailable"


def test_llm_failures_do_not_leak_internal_details(settings, indexed_collection):
    chat = FakeChat([RuntimeError("secret internal detail")])
    with client_for(settings, indexed_collection, chat) as client:
        response = client.post("/api/query", json={"query": "duty"})

    assert response.status_code == 500
    assert response.json()["detail"]["error_type"] == "unknown_error"
    assert "secret internal detail" not in response.text


def test_cors_is_off_by_default(client):
    response = client.get("/api/health", headers={"Origin": "https://example.com"})

    assert "access-control-allow-origin" not in response.headers


def test_cors_allows_configured_origins(settings, indexed_collection):
    configured = replace(settings, cors_origins=("https://example.com",))
    with client_for(configured, indexed_collection, FakeChat([])) as client:
        response = client.get("/api/health", headers={"Origin": "https://example.com"})

    assert response.headers["access-control-allow-origin"] == "https://example.com"


def test_dependencies_are_built_at_startup_when_not_injected(settings, monkeypatch):
    built = Dependencies(collection=None, chat=None)
    monkeypatch.setattr("gita_gpt.app.build_dependencies", lambda _settings: built)

    with TestClient(create_app(settings)) as client:
        assert client.get("/api/health").json()["status"] == "degraded"
