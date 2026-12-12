"""13주차 A/B 분석·시뮬레이션 스크립트 검증."""
import importlib.util
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


ab = _load("analyze_ab")
sim = _load("simulate_ab")


def test_two_proportion_matches_hand_calculation():
    t = ab.two_proportion(100, 1000, 150, 1000)
    assert math.isclose(t["diff"], 0.05)
    pooled = 0.125
    z = 0.05 / math.sqrt(pooled * (1 - pooled) * 2 / 1000)
    assert math.isclose(t["z"], z)
    assert t["p_value"] < 0.001
    assert t["ci95"][0] < 0.05 < t["ci95"][1]


def test_no_difference_gives_p_one():
    t = ab.two_proportion(50, 500, 50, 500)
    assert t["diff"] == 0 and math.isclose(t["p_value"], 1.0)


def test_srm_detects_imbalance():
    assert ab.srm(500, 500)["ok"]
    assert not ab.srm(600, 400)["ok"]


def test_user_metrics_counts_unique_users_and_requires_exposure():
    ev = [
        {"ts": "2026-12-01T00:00:00+00:00", "user_id": "u1", "event": "exposure",
         "experiment": "crisis_ui_v2", "variant": "control"},
        {"ts": "2026-12-01T00:00:01+00:00", "user_id": "u1", "event": "exposure",
         "experiment": "crisis_ui_v2", "variant": "control"},
        {"ts": "2026-12-01T00:00:02+00:00", "user_id": "u1", "event": "help_click",
         "experiment": "crisis_ui_v2", "variant": "control"},
        {"ts": "2026-12-01T00:00:03+00:00", "user_id": "u2", "event": "help_click",
         "experiment": "crisis_ui_v2", "variant": "treatment"},
    ]
    m = ab.user_metrics(ev)
    assert m["control"] == {"exposed": 1, "converted": 1, "rate": 1.0}
    assert m["treatment"]["converted"] == 0  # 노출 없이 클릭한 사용자는 전환으로 세지 않음


def test_simulation_is_deterministic_and_uses_real_assignment(tmp_path):
    from datetime import date

    from server.features.evaluator import Context
    from server.features.experiments import assign

    a = sim.simulate(200, 7, date(2026, 11, 30), 3, 0.3)
    b = sim.simulate(200, 7, date(2026, 11, 30), 3, 0.3)
    assert a == b and a
    flags = json.loads((ROOT / "config" / "flags.json").read_text(encoding="utf-8"))
    flag = flags["flags"]["crisis_ui_v2"]
    for e in a:
        if e["variant"]:
            expected = assign("crisis_ui_v2", flag, Context(user_id=e["user_id"])).variant
            assert e["variant"] == expected


def test_collect_merge_dedupes_by_kst_day(tmp_path):
    col = _load("collect_events")
    e1 = {"ts": "2026-12-12T16:30:00+00:00", "user_id": "u1", "event": "exposure",
          "experiment": "crisis_ui_v2", "variant": "control", "props": {}}
    e2 = {**e1, "ts": "2026-12-12T14:00:00+00:00"}
    assert col.merge([e1, e2], tmp_path) == {"2026-12-13": 1, "2026-12-12": 1}
    assert col.merge([e1], tmp_path) == {"2026-12-13": 0}  # 다시 받아도 중복 저장 안 함
    assert len((tmp_path / "2026-12-13.jsonl").read_text(encoding="utf-8").splitlines()) == 1
