from __future__ import annotations

import json
from contextlib import contextmanager
from dataclasses import replace
from pathlib import Path

import httpx
from fastapi.testclient import TestClient

from app.config import get_settings
from app.main import create_app


class FakeResult:
    def mappings(self):
        return self

    def first(self):
        return None

    @property
    def rowcount(self):
        return 0


class FakeSession:
    def execute(self, *_args, **_kwargs):
        return FakeResult()

    def commit(self):
        pass

    def close(self):
        pass


class FakeDatabase:
    def verify_schema(self):
        pass

    def session(self):
        yield FakeSession()

    def close(self):
        pass


class FakeInference:
    labels = json.loads((Path(__file__).parents[1] / "models/class_labels.json").read_text())
    loaded_models = ["crop", "sugarcane", "onion", "mango"]

    def meta(self):
        return {"crops": [], "crop_classifier": {"test_accuracy": 0.9994, "n_test": 1700}}

    def predict(self, _raw: bytes, request_id: str):
        return {"status": "ok", "request_id": request_id, "inference_ms": 4, "crop": "Mango", "crop_prediction": "Mango", "crop_confidence": 0.99, "crop_candidates": [], "disease": "Anthracnose", "disease_display": "Anthracnose", "is_healthy": False, "disease_confidence": 0.9, "top3_diseases": [], "reliability": {"level": "high", "warnings": []}}


def mock_transport() -> httpx.MockTransport:
    async def handler(request: httpx.Request) -> httpx.Response:
        if "europepmc" in request.url.host:
            return httpx.Response(200, json={"resultList": {"result": [{"title": "Mango anthracnose", "abstractText": "Mango anthracnose disease is associated with Colletotrichum fungi.", "journalTitle": "Plant health", "pubYear": "2024", "doi": "10.1234/leafcare"}]}})
        if request.url.host == "api.openalex.org":
            return httpx.Response(200, json={"results": []})
        if "wikipedia.org" in request.url.host:
            return httpx.Response(200, json={"query": {"pages": {"1": {"title": "Mango anthracnose", "extract": "Anthracnose is a fungal disease of mango leaves.", "fullurl": "https://en.wikipedia.org/wiki/Anthracnose"}}}})
        content = {"summary": "Mango anthracnose may affect leaves [1] and unsupported claim [9].", "symptoms": ["Dark lesions [1]"], "immediate_actions": [], "organic_options": [], "chemical_options": [], "prevention": [], "when_to_consult_expert": "Ask an extension officer [9]."}
        return httpx.Response(200, json={"choices": [{"message": {"content": json.dumps(content)}}]})
    return httpx.MockTransport(handler)


def make_client(api_key: str | None = None, limit: int = 20) -> TestClient:
    settings = replace(
        get_settings(), api_key=api_key, openrouter_api_key="test-key", jwt_secret="test-secret",
        enable_europepmc=True, enable_openalex=True, enable_wikipedia=True,
        rate_limit_recommend_per_min=limit, max_upload_mb=1,
    )
    client = httpx.AsyncClient(transport=mock_transport())
    app = create_app(settings, client, FakeDatabase(), FakeInference())
    return TestClient(app)


def test_api_key_and_unknown_disease_contract() -> None:
    with make_client(api_key="expected") as client:
        assert client.get("/api/meta").status_code == 401
        assert client.get("/api/meta", headers={"X-API-Key": "expected"}).status_code == 200
        response = client.post("/api/recommend", json={"crop": "Mango", "disease": "not a disease"}, headers={"X-API-Key": "expected"})
        assert response.status_code == 422


def test_recommendation_sanitizes_citations() -> None:
    with make_client() as client:
        response = client.post("/api/recommend", json={"crop": "Mango", "disease": "Anthracnose"})
        assert response.status_code == 200
        payload = response.json()
        assert "[9]" not in payload["summary"]
        assert payload["sources"]


def test_sse_event_order_and_upload_limit() -> None:
    with make_client() as client:
        response = client.post("/api/recommend", json={"crop": "Mango", "disease": "Anthracnose", "stream": True})
        events = [line.removeprefix("event: ") for line in response.text.splitlines() if line.startswith("event:")]
        assert events == ["status", "sources", "status", "result", "done"]
        upload = client.post("/api/predict", files={"image": ("big.png", b"x" * (1024 * 1024 + 1), "image/png")})
        assert upload.status_code == 413


def test_recommendation_rate_limit() -> None:
    with make_client(limit=1) as client:
        body = {"crop": "Mango", "disease": "Anthracnose"}
        assert client.post("/api/recommend", json=body).status_code == 200
        assert client.post("/api/recommend", json=body).status_code == 429