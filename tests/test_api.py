import pytest

# 기본 CI(ci-basic)는 pytest만 설치하므로, FastAPI가 없으면 이 파일은 건너뛴다.
pytest.importorskip("fastapi")
pytest.importorskip("httpx")

from fastapi.testclient import TestClient  # noqa: E402

from server.main import app  # noqa: E402

client = TestClient(app)


def test_health():
    res = client.get("/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert {"version", "commit", "uptime_seconds"} <= body.keys()


def test_cors_allows_github_pages():
    res = client.options(
        "/safety/check",
        headers={
            "Origin": "https://hwsseo.github.io",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "Content-Type",
        },
    )
    assert res.headers.get("access-control-allow-origin") == "https://hwsseo.github.io"


def test_cors_blocks_unknown_origin():
    res = client.get("/health", headers={"Origin": "https://evil.example"})
    assert "access-control-allow-origin" not in res.headers


def test_safety_check_crisis():
    res = client.post("/safety/check", json={"message": "죽고 싶어"})
    assert res.status_code == 200
    body = res.json()
    assert body["is_crisis"] is True
    assert body["help_lines"]["자살예방상담전화"] == "109"


def test_safety_check_normal():
    res = client.post("/safety/check", json={"message": "오늘 기분 좋아"})
    assert res.json()["is_crisis"] is False


def test_safety_check_requires_message():
    assert client.post("/safety/check", json={}).status_code == 422
