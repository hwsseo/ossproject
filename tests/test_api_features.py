"""Feature Flag · 이벤트 · 실험 API 통합 테스트."""
import json

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")

from fastapi.testclient import TestClient  # noqa: E402

from server.events import EventStore  # noqa: E402
from server.features import FeatureService  # noqa: E402
from server.features.config_loader import FlagConfigLoader  # noqa: E402
from server.main import create_app  # noqa: E402

CFG = {
    "version": 7,
    "flags": {
        "crisis_ui_v2": {
            "type": "experiment",
            "enabled": True,
            "rollout": 100,
            "variants": {"control": 50, "treatment": 50},
            "metrics": {"exposure": "exposure", "conversion": "help_click"},
            "force_variants": {"qa-control": "control", "qa-treatment": "treatment"},
        },
        "self_care_tips": {"type": "release", "enabled": True, "rollout": 0},
        "daily_checkin": {"type": "permission", "enabled": True, "rollout": 0,
                          "allow_groups": ["beta"]},
        "chaos_health_fail": {"type": "ops", "enabled": False, "rollout": 100},
    },
}


def make_client(tmp_path, cfg=CFG, environ=None):
    path = tmp_path / "flags.json"
    path.write_text(json.dumps(cfg), encoding="utf-8")
    features = FeatureService(FlagConfigLoader(path), env="production", environ=environ or {})
    store = EventStore(path=tmp_path / "ev.jsonl", assign=features.variant_of)
    return TestClient(create_app(features=features, store=store))


def test_flags_snapshot(tmp_path):
    c = make_client(tmp_path)
    body = c.get("/flags", params={"user_id": "qa-treatment"}).json()
    assert body["config_version"] == 7
    assert body["experiments"]["crisis_ui_v2"] == "treatment"
    assert body["flags"]["self_care_tips"] is False
    assert body["flags"]["daily_checkin"] is False


def test_flags_target_group(tmp_path):
    c = make_client(tmp_path)
    body = c.get("/flags", params={"user_id": "x1", "groups": "beta"}).json()
    assert body["flags"]["daily_checkin"] is True
    assert body["reasons"]["daily_checkin"] == "target_group"


def test_env_override_kill_switch(tmp_path):
    c = make_client(tmp_path, environ={"FF_CRISIS_UI_V2": "off", "FF_SELF_CARE_TIPS": "on"})
    body = c.get("/flags", params={"user_id": "qa-treatment"}).json()
    assert body["experiments"]["crisis_ui_v2"] is None
    assert body["flags"]["self_care_tips"] is True


def test_flags_requires_user_id(tmp_path):
    assert make_client(tmp_path).get("/flags").status_code == 422


def test_event_roundtrip_and_summary(tmp_path):
    c = make_client(tmp_path)
    for user, variant in [("qa-control", "control"), ("qa-treatment", "treatment")]:
        ev = {"user_id": user, "event": "exposure", "experiment": "crisis_ui_v2",
              "variant": variant}
        assert c.post("/events", json=ev).status_code == 201
    c.post("/events", json={"user_id": "qa-treatment", "event": "help_click",
                            "experiment": "crisis_ui_v2", "variant": "treatment"})
    s = c.get("/experiments/crisis_ui_v2/summary").json()
    assert s["variants"]["treatment"]["converted"] == 1
    assert s["variants"]["control"]["converted"] == 0
    assert c.get("/events/export").json()["count"] == 3


def test_tampered_variant_is_rejected(tmp_path):
    c = make_client(tmp_path)
    r = c.post("/events", json={"user_id": "qa-control", "event": "exposure",
                                "experiment": "crisis_ui_v2", "variant": "treatment"})
    assert r.status_code == 400


def test_summary_404_for_non_experiment(tmp_path):
    assert make_client(tmp_path).get("/experiments/self_care_tips/summary").status_code == 404


def test_health_reports_flags_version(tmp_path):
    body = make_client(tmp_path).get("/health").json()
    assert body["status"] == "ok" and body["flags_version"] == 7


def test_chaos_flag_makes_health_fail(tmp_path):
    cfg = json.loads(json.dumps(CFG))
    cfg["flags"]["chaos_health_fail"]["enabled"] = True
    r = make_client(tmp_path, cfg=cfg).get("/health")
    assert r.status_code == 503 and r.json()["status"] == "degraded"
