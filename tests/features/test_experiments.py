"""기능 3 — A/B 실험 변형 할당 (2 variants, 사용자 할당 일관성)."""
from collections import Counter

import pytest

from server.features.evaluator import Context
from server.features.experiments import assign, validate_variants

EXP = {
    "type": "experiment",
    "enabled": True,
    "rollout": 100,
    "variants": {"control": 50, "treatment": 50},
}


def c(user):
    return Context(user_id=user)


def test_same_user_always_gets_same_variant():
    first = assign("crisis_ui_v2", EXP, c("user-1"))
    for _ in range(50):
        assert assign("crisis_ui_v2", EXP, c("user-1")) == first
    assert first.variant in ("control", "treatment")


def test_split_is_close_to_weights():
    counts = Counter(assign("crisis_ui_v2", EXP, c(f"u{i}")).variant for i in range(20000))
    assert abs(counts["control"] - 10000) < 500
    assert abs(counts["treatment"] - 10000) < 500


def test_uneven_weights_are_respected():
    exp = {**EXP, "variants": {"control": 90, "treatment": 10}}
    counts = Counter(assign("e", exp, c(f"u{i}")).variant for i in range(20000))
    assert 1600 < counts["treatment"] < 2400


def test_user_outside_rollout_is_not_in_experiment():
    exp = {**EXP, "rollout": 0}
    a = assign("crisis_ui_v2", exp, c("u1"))
    assert a.variant is None and a.reason == "rollout_excluded"


def test_disabled_experiment_assigns_nobody():
    a = assign("crisis_ui_v2", {**EXP, "enabled": False}, c("u1"))
    assert a.variant is None


def test_variant_is_independent_from_rollout_bucket():
    # rollout 50% 안에 든 사용자들도 control/treatment 가 반반이어야 한다 (같은 해시를 쓰면 한쪽으로 쏠림)
    exp = {**EXP, "rollout": 50}
    counts = Counter(
        a.variant for i in range(20000) if (a := assign("crisis_ui_v2", exp, c(f"u{i}"))).variant
    )
    total = sum(counts.values())
    assert 0.45 < counts["treatment"] / total < 0.55


def test_forced_variant_for_qa_user():
    exp = {**EXP, "force_variants": {"qa-treatment": "treatment"}}
    a = assign("crisis_ui_v2", exp, c("qa-treatment"))
    assert a.variant == "treatment" and a.reason == "forced"


def test_override_off_removes_user_from_experiment():
    a = assign("crisis_ui_v2", EXP, c("u1"), overrides={"crisis_ui_v2": False})
    assert a.variant is None and a.reason == "override"


@pytest.mark.parametrize(
    "variants",
    [{}, {"control": 50}, {"control": 60, "treatment": 50}, {"control": -10, "treatment": 110}],
)
def test_invalid_variants_are_rejected(variants):
    with pytest.raises(ValueError):
        validate_variants(variants)


def test_valid_variants_pass():
    validate_variants({"control": 50, "treatment": 50})
