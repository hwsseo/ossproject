"""기능 2 — 플래그 평가 엔진 (환경 변수 / 대상 사용자 / 비율 롤아웃).

우선순위: 환경변수 강제(FF_*) > enabled=false > 배포 환경(envs) > 대상 사용자·그룹 > 비율(rollout)
"""
import pytest

from server.features.evaluator import Context, evaluate, overrides_from_env
from server.features.hashing import bucket

FLAG = {
    "enabled": True,
    "envs": ["production", "preview", "local"],
    "rollout": 0,
    "allow_users": ["beta-01"],
    "allow_groups": ["beta"],
}


def ctx(user="someone", groups=(), env="production"):
    return Context(user_id=user, groups=tuple(groups), env=env)


def test_target_user_gets_flag_even_at_zero_rollout():
    d = evaluate("daily_checkin", FLAG, ctx("beta-01"))
    assert d.enabled and d.reason == "target_user"


def test_target_group_gets_flag():
    d = evaluate("daily_checkin", FLAG, ctx("x", groups=["beta"]))
    assert d.enabled and d.reason == "target_group"


def test_non_target_user_is_off_at_zero_rollout():
    d = evaluate("daily_checkin", FLAG, ctx("x"))
    assert not d.enabled and d.reason == "rollout_excluded"


def test_disabled_flag_is_off_even_for_targets():
    d = evaluate("daily_checkin", {**FLAG, "enabled": False}, ctx("beta-01"))
    assert not d.enabled and d.reason == "disabled"


def test_env_not_listed_is_off():
    d = evaluate("daily_checkin", {**FLAG, "envs": ["preview"]}, ctx("beta-01", env="production"))
    assert not d.enabled and d.reason == "env_excluded"


def test_env_override_beats_everything():
    off = {**FLAG, "enabled": False}
    d = evaluate("daily_checkin", off, ctx("x"), overrides={"daily_checkin": True})
    assert d.enabled and d.reason == "override"
    d = evaluate("daily_checkin", FLAG, ctx("beta-01"), overrides={"daily_checkin": False})
    assert not d.enabled and d.reason == "override"


def test_full_rollout_is_on_for_everyone():
    flag = {**FLAG, "rollout": 100, "allow_users": [], "allow_groups": []}
    assert all(evaluate("f", flag, ctx(f"u{i}")).enabled for i in range(200))


def test_partial_rollout_matches_bucket_threshold():
    flag = {**FLAG, "rollout": 10, "allow_users": [], "allow_groups": []}
    for i in range(500):
        user = f"u{i}"
        expected = bucket("self_care_tips", user) < 1000
        assert evaluate("self_care_tips", flag, ctx(user)).enabled is expected


def test_rollout_supports_one_percent_steps():
    flag = {**FLAG, "rollout": 1, "allow_users": [], "allow_groups": []}
    on = sum(evaluate("canary", flag, ctx(f"user-{i}")).enabled for i in range(20000))
    assert 120 < on < 280  # 약 1%


def test_increasing_rollout_never_removes_users():
    # 1% → 10% → 50% 로 늘릴 때 이미 켜진 사용자는 계속 켜져 있어야 한다 (Canary 전제)
    users = [f"u{i}" for i in range(3000)]
    prev = set()
    for pct in (1, 10, 50, 100):
        flag = {**FLAG, "rollout": pct, "allow_users": [], "allow_groups": []}
        now = {u for u in users if evaluate("canary", flag, ctx(u)).enabled}
        assert prev <= now
        prev = now


def test_missing_fields_use_safe_defaults():
    d = evaluate("bare", {}, ctx("x"))
    assert not d.enabled


@pytest.mark.parametrize(
    "raw,expected",
    [("on", True), ("true", True), ("1", True), ("OFF", False), ("false", False), ("0", False)],
)
def test_overrides_from_env_parses_values(raw, expected):
    env = {"FF_SELF_CARE_TIPS": raw, "PATH": "/usr/bin"}
    assert overrides_from_env(env) == {"self_care_tips": expected}


def test_overrides_from_env_ignores_garbage():
    assert overrides_from_env({"FF_X": "maybe", "OTHER": "on"}) == {}
