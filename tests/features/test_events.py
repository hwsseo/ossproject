"""기능 4 — 이벤트 추적 (검증·저장) + 실험 변형별 지표 집계."""
import json

import pytest

from server.events import EventStore, EventValidationError


def fake_assign(experiment, user_id):
    # 서버가 다시 계산한 "정답" 변형 (테스트에선 user 이름으로 결정)
    return "treatment" if user_id.endswith("t") else "control"


@pytest.fixture
def store(tmp_path):
    return EventStore(path=tmp_path / "events.jsonl", assign=fake_assign)


def test_valid_event_is_recorded_with_server_timestamp(store):
    e = store.record({"user_id": "u1", "event": "page_view"})
    assert e["event"] == "page_view" and "ts" in e
    assert store.count() == 1


def test_event_is_appended_to_jsonl_file(store, tmp_path):
    store.record({"user_id": "u1", "event": "page_view"})
    store.record({"user_id": "u2", "event": "check_submit", "props": {"crisis": True}})
    lines = (tmp_path / "events.jsonl").read_text(encoding="utf-8").splitlines()
    assert [json.loads(x)["user_id"] for x in lines] == ["u1", "u2"]


@pytest.mark.parametrize(
    "raw",
    [
        {"event": "page_view"},
        {"user_id": "u1"},
        {"user_id": "u1", "event": "hack"},
        {"user_id": "<script>", "event": "page_view"},
        {"user_id": "u" * 65, "event": "page_view"},
        {"user_id": "u1", "event": "page_view", "props": {f"k{i}": i for i in range(11)}},
        {"user_id": "u1", "event": "page_view", "props": {"k": "x" * 201}},
        {"user_id": "u1", "event": "page_view", "props": {"k": {"nested": 1}}},
        {"user_id": "u1", "event": "exposure", "experiment": "crisis_ui_v2"},
    ],
)
def test_invalid_events_are_rejected(store, raw):
    with pytest.raises(EventValidationError):
        store.record(raw)
    assert store.count() == 0


def test_variant_reported_by_client_must_match_server(store):
    # 클라이언트가 변형을 조작해 보내면 거부 → 실험 데이터 오염 방지
    with pytest.raises(EventValidationError):
        store.record({"user_id": "u1", "event": "exposure", "experiment": "crisis_ui_v2",
                      "variant": "treatment"})
    ok = store.record({"user_id": "u1t", "event": "exposure", "experiment": "crisis_ui_v2",
                       "variant": "treatment"})
    assert ok["variant"] == "treatment"


def _exp(store, user, event):
    variant = fake_assign("crisis_ui_v2", user)
    store.record({"user_id": user, "event": event, "experiment": "crisis_ui_v2",
                  "variant": variant})


def test_summary_counts_unique_users_per_variant(store):
    # control: c1,c2,c3 노출, c1 전환 (c1 은 노출 두 번, 전환 두 번 → 1명으로 셈)
    for u in ["c1", "c1", "c2", "c3"]:
        _exp(store, u, "exposure")
    _exp(store, "c1", "help_click")
    _exp(store, "c1", "help_click")
    # treatment: at, bt 노출, 둘 다 전환
    for u in ["at", "bt"]:
        _exp(store, u, "exposure")
        _exp(store, u, "help_click")

    s = store.summary("crisis_ui_v2", exposure="exposure", conversion="help_click")
    assert s["control"] == {"exposed": 3, "converted": 1, "rate": pytest.approx(1 / 3)}
    assert s["treatment"] == {"exposed": 2, "converted": 2, "rate": 1.0}


def test_conversion_without_exposure_is_not_counted(store):
    _exp(store, "zt", "help_click")
    s = store.summary("crisis_ui_v2", exposure="exposure", conversion="help_click")
    assert s.get("treatment", {"converted": 0})["converted"] == 0


def test_memory_is_bounded(tmp_path):
    s = EventStore(path=None, assign=fake_assign, max_memory=3)
    for i in range(5):
        s.record({"user_id": f"u{i}", "event": "page_view"})
    assert s.count() == 3
    assert [e["user_id"] for e in s.export()] == ["u2", "u3", "u4"]


def test_counts_by_event(store):
    store.record({"user_id": "u1", "event": "page_view"})
    store.record({"user_id": "u2", "event": "page_view"})
    store.record({"user_id": "u2", "event": "check_submit"})
    assert store.counts() == {"page_view": 2, "check_submit": 1}
