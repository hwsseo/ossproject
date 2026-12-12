"""기능 6 — Canary 헬스 게이트 판정 (진행 / 롤백)."""
from server.features.canary import GatePolicy, Sample, decide, next_stage

POLICY = GatePolicy(min_samples=5, max_error_rate=0.2, max_p95_ms=2000)


def ok(ms=100):
    return Sample(ok=True, status=200, latency_ms=ms)


def bad(status=503):
    return Sample(ok=False, status=status, latency_ms=50)


def test_all_healthy_proceeds():
    r = decide([ok()] * 10, POLICY)
    assert r.proceed and r.reasons == []


def test_too_few_samples_rolls_back():
    r = decide([ok()] * 3, POLICY)
    assert not r.proceed and any("표본" in x for x in r.reasons)


def test_error_rate_over_limit_rolls_back():
    r = decide([ok()] * 7 + [bad()] * 3, POLICY)  # 30% > 20%
    assert not r.proceed and any("오류율" in x for x in r.reasons)


def test_error_rate_at_limit_still_proceeds():
    r = decide([ok()] * 8 + [bad()] * 2, POLICY)  # 20% == 20%
    assert r.proceed


def test_slow_p95_rolls_back():
    r = decide([ok(100)] * 8 + [ok(5000)] * 2, POLICY)
    assert not r.proceed and any("p95" in x for x in r.reasons)


def test_metrics_are_reported():
    r = decide([ok(100)] * 9 + [bad()], POLICY)
    assert r.metrics["samples"] == 10
    assert r.metrics["error_rate"] == 0.1
    assert r.metrics["p95_ms"] >= 100


def test_next_stage_walks_the_plan():
    plan = [1, 10, 50, 100]
    assert next_stage(plan, 0) == 1
    assert next_stage(plan, 1) == 10
    assert next_stage(plan, 50) == 100
    assert next_stage(plan, 100) is None


def test_next_stage_from_unknown_value_goes_to_next_higher():
    assert next_stage([1, 10, 50, 100], 5) == 10
