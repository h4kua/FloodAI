"""SOS and family endpoints are off by default; community reports back the Laporan page."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from api.main import app

_HEADERS = {"host": "localhost"}


@pytest.mark.parametrize("method,path", [
    ("post", "/sos"),
    ("get", "/sos/recent"),
    ("post", "/family/create"),
])
def test_community_endpoints_not_registered(method, path):
    response = getattr(TestClient(app), method)(path, headers=_HEADERS)
    assert response.status_code == 404


def _paths():
    # FastAPI >= 0.16x keeps included routers as one route object each, so ask the OpenAPI schema.
    return set(app.openapi()["paths"])


def test_community_reports_registered_by_default():
    paths = _paths()
    assert "/reports" in paths


def test_shelter_checkin_still_registered():
    paths = _paths()
    assert "/shelters/checkin" in paths
