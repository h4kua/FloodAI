from __future__ import annotations

from unittest.mock import Mock

import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

from api import main, observability
from api.main import app
from api.observability import RequestIdMiddleware


def _request_id_test_app() -> FastAPI:
    test_app = FastAPI()
    test_app.add_middleware(RequestIdMiddleware)

    @test_app.get("/ok")
    async def ok() -> dict[str, bool]:
        return {"ok": True}

    @test_app.get("/handled")
    async def handled() -> None:
        raise HTTPException(status_code=418, detail="teapot")

    @test_app.get("/boom")
    async def boom() -> None:
        raise RuntimeError("boom")

    return test_app


def test_security_headers_present_on_success_response():
    with TestClient(app) as client:
        response = client.get("/healthz", headers={"host": "localhost"})

    assert response.status_code == 200
    assert response.headers["Content-Security-Policy"] == (
        "default-src 'self'; "
        "script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
        "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
        "img-src 'self' data: https:; "
        "font-src 'self' data: https://cdn.jsdelivr.net"
    )
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["Referrer-Policy"] == "no-referrer"
    assert response.headers["Permissions-Policy"] == "geolocation=()"
    assert response.headers["X-Frame-Options"] == "DENY"


def test_security_headers_present_on_not_found_response():
    with TestClient(app) as client:
        response = client.get("/missing", headers={"host": "localhost"})

    assert response.status_code == 404
    assert response.headers["Content-Security-Policy"] == (
        "default-src 'self'; "
        "script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
        "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
        "img-src 'self' data: https:; "
        "font-src 'self' data: https://cdn.jsdelivr.net"
    )
    assert response.headers["X-Frame-Options"] == "DENY"


def test_prometheus_instrumentation_failure_logs_warning(monkeypatch):
    fake_log = Mock()
    monkeypatch.setattr(main, "_log", fake_log)
    monkeypatch.delenv("FLOOD_FAIL_FAST_PROMETHEUS", raising=False)

    class BrokenInstrumentator:
        def __init__(self, *args, **kwargs) -> None:
            raise RuntimeError("instrumentator unavailable")

    main._configure_prometheus_instrumentation(FastAPI(), instrumentator_cls=BrokenInstrumentator)

    fake_log.warning.assert_called_once()
    _, kwargs = fake_log.warning.call_args
    assert kwargs["error"] == "instrumentator unavailable"
    assert kwargs["fail_fast"] is False


def test_prometheus_instrumentation_failure_can_fail_fast(monkeypatch):
    monkeypatch.setenv("FLOOD_FAIL_FAST_PROMETHEUS", "1")

    class BrokenInstrumentator:
        def __init__(self, *args, **kwargs) -> None:
            raise RuntimeError("instrumentator unavailable")

    with pytest.raises(RuntimeError, match="Prometheus instrumentation initialization failed"):
        main._configure_prometheus_instrumentation(FastAPI(), instrumentator_cls=BrokenInstrumentator)


def test_safe_error_response_falls_back_when_structured_logger_fails(monkeypatch):
    fake_log = Mock()
    fake_log.error.side_effect = RuntimeError("logger down")
    fallback_logger = Mock()

    monkeypatch.setattr(main, "_log", fake_log)
    monkeypatch.setattr(main.logging, "getLogger", lambda name=None: fallback_logger)

    with pytest.raises(HTTPException) as exc_info:
        main._safe_error_response(RuntimeError("api boom"), status=503)

    assert exc_info.value.status_code == 503
    fallback_logger.error.assert_called_once()


def test_request_id_header_preserved_on_handled_error():
    client = TestClient(_request_id_test_app())
    response = client.get("/handled", headers={"x-request-id": "req-123"})

    assert response.status_code == 418
    assert response.headers["x-request-id"] == "req-123"


def test_request_id_middleware_logs_exception_context(monkeypatch):
    fake_log = Mock()
    monkeypatch.setattr(observability, "_log", fake_log)

    client = TestClient(_request_id_test_app(), raise_server_exceptions=False)
    response = client.get("/boom", headers={"x-request-id": "req-456"})

    assert response.status_code == 500
    fake_log.exception.assert_called_once()
    _, kwargs = fake_log.exception.call_args
    assert kwargs["request_id"] == "req-456"
    assert kwargs["path"] == "/boom"
    assert kwargs["method"] == "GET"


def test_cors_allows_only_the_site_origins():
    client = TestClient(app)
    ok = client.get("/healthz", headers={"Origin": "https://deflood.vercel.app"})
    assert ok.headers["access-control-allow-origin"] == "https://deflood.vercel.app"
    assert "access-control-allow-credentials" not in ok.headers
    evil = client.get("/healthz", headers={"Origin": "https://evil.example"})
    assert "access-control-allow-origin" not in evil.headers
    pre = client.options("/api/chat", headers={"Origin": "https://evil.example", "Access-Control-Request-Method": "POST"})
    assert "access-control-allow-origin" not in pre.headers


def test_metrics_on_fly_needs_the_internal_secret(monkeypatch):
    client = TestClient(app)
    monkeypatch.setenv("FLY_APP_NAME", "test")
    monkeypatch.delenv("INTERNAL_SECRET", raising=False)
    assert client.get("/metrics").status_code == 404
    monkeypatch.setenv("INTERNAL_SECRET", "s3cret")
    assert client.get("/metrics", headers={"X-Internal-Secret": "wrong"}).status_code == 404
    assert client.get("/metrics", headers={"X-Internal-Secret": "s3cret"}).status_code == 200


def test_api_docs_are_off_on_fly(monkeypatch):
    monkeypatch.delenv("API_DOCS_ENABLED", raising=False)
    monkeypatch.setenv("FLY_APP_NAME", "test")
    assert main._docs_enabled() is False
    monkeypatch.setenv("API_DOCS_ENABLED", "true")
    assert main._docs_enabled() is True
    monkeypatch.delenv("API_DOCS_ENABLED")
    monkeypatch.delenv("FLY_APP_NAME")
    assert main._docs_enabled() is True


def test_allowed_hosts_default_on_fly_is_the_app_name(monkeypatch):
    from api.main import _allowed_hosts

    monkeypatch.delenv("ALLOWED_HOSTS", raising=False)
    monkeypatch.setenv("FLY_APP_NAME", "floodai-8eclra")
    assert _allowed_hosts() == ["floodai-8eclra.fly.dev", "localhost", "127.0.0.1"]
    monkeypatch.delenv("FLY_APP_NAME")
    assert _allowed_hosts() == ["*"]
    monkeypatch.setenv("ALLOWED_HOSTS", "a.example, b.example")
    assert _allowed_hosts() == ["a.example", "b.example"]


def test_foreign_host_rejected_but_liveness_always_answers():
    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    from api.main import _HealthExemptTrustedHost

    mini = FastAPI()
    mini.add_middleware(_HealthExemptTrustedHost, allowed_hosts=["floodai-8eclra.fly.dev"])

    @mini.get("/healthz")
    def healthz():
        return {"status": "ok"}

    @mini.get("/readyz")
    def readyz():
        return {"status": "ready"}

    client = TestClient(mini)
    assert client.get("/readyz", headers={"host": "evil.example"}).status_code == 400
    assert client.get("/readyz", headers={"host": "floodai-8eclra.fly.dev"}).status_code == 200
    assert client.get("/healthz", headers={"host": "172.19.0.2:8080"}).status_code == 200
