import re
from pathlib import Path

from fastapi.testclient import TestClient

from lightlingo.main import create_app

WEB = Path(__file__).resolve().parents[1] / "web"


def client():
    return TestClient(create_app())


def test_shell_is_served():
    c = client()
    r = c.get("/app/")
    assert r.status_code == 200
    assert "text/html" in r.headers["content-type"]
    assert "Test build" in r.text


def test_manifest_is_installable_json():
    r = client().get("/app/manifest.webmanifest")
    assert r.status_code == 200
    assert r.json()["display"] == "standalone"


def test_service_worker_and_script_are_served():
    c = client()
    assert c.get("/app/sw.js").status_code == 200
    assert c.get("/app/app.js").status_code == 200


def test_page_only_calls_existing_api_routes():
    app = create_app()
    routes = {getattr(r, "path", "") for r in app.routes}
    js = (WEB / "app.js").read_text(encoding="utf-8")
    called = set(re.findall(r'`\$\{API\}(/[^`]+)`', js))
    assert called, "expected the page to call the API"
    assert called <= routes, f"page calls missing routes: {called - routes}"
