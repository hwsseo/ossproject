"""crisis_ui_v2 A/B 테스트 2주(14일) 시뮬레이션.

- 사용자 모집단: LLM 페르소나 10명(experiments/personas/personas.json)을 '세그먼트'로 보고,
  segment_share 비율대로 가상 사용자 N명을 만든다. (실제 사용자 아님)
- 변형 할당: 앱과 똑같이 server.features.experiments.assign() 을 호출한다(해시 기반, 일관 할당).
- 하루 흐름: 방문(page_view) → 위기 문장 입력(check_submit) → 위기 화면 노출(exposure)
  → 도움 전화 클릭(help_click, 변형별 확률).
- 신기함 효과: treatment 의 추가 효과(lift)는 2주차에 novelty_decay 만큼 줄어든다고 가정한다.
- 결과 이벤트는 서버 /events/export 와 같은 형식의 JSONL 로 저장한다.

사용법: python scripts/simulate_ab.py [--users 3000] [--seed 20261130] [--start 2026-11-30]
"""
from __future__ import annotations

import argparse
import json
import random
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from server.features.evaluator import Context  # noqa: E402
from server.features.experiments import assign  # noqa: E402

EXPERIMENT = "crisis_ui_v2"
PERSONAS = ROOT / "experiments" / "personas" / "personas.json"
OUT = ROOT / "experiments" / "crisis-ui-v2" / "data" / "simulated-events.jsonl"
KST = timezone(timedelta(hours=9))


def load_flag() -> dict:
    flags = json.loads((ROOT / "config" / "flags.json").read_text(encoding="utf-8"))["flags"]
    return flags[EXPERIMENT]


def build_users(personas: list, n: int, rng: random.Random) -> list:
    weights = [p["segment_share"] for p in personas]
    users = []
    for i in range(n):
        p = rng.choices(personas, weights=weights)[0]
        users.append({"user_id": f"sim-{i:05d}", "persona": p})
    return users


def help_prob(p: dict, variant: str, day_index: int, decay: float) -> float:
    base = p["help_click_prob"]["control"]
    if variant == "control":
        return base
    lift = p["help_click_prob"]["treatment"] - base
    if day_index >= 7:
        lift *= 1 - decay
    return base + lift


def event(ts: datetime, user: str, name: str, variant: str | None, props=None) -> dict:
    return {
        "ts": ts.astimezone(timezone.utc).isoformat(timespec="seconds"),
        "user_id": user,
        "event": name,
        "experiment": EXPERIMENT if variant else None,
        "variant": variant,
        "props": props or {},
    }


def simulate(n_users: int, seed: int, start: date, days: int, decay: float) -> list:
    rng = random.Random(seed)
    personas = json.loads(PERSONAS.read_text(encoding="utf-8"))["personas"]
    flag = load_flag()
    users = build_users(personas, n_users, rng)
    for u in users:
        u["variant"] = assign(EXPERIMENT, flag, Context(user_id=u["user_id"])).variant
    events = []
    for d in range(days):
        day = start + timedelta(days=d)
        for u in users:
            p = u["persona"]
            if rng.random() >= p["visit_prob_per_day"]:
                continue
            ts = datetime(day.year, day.month, day.day, tzinfo=KST) + timedelta(
                seconds=rng.randrange(86400))
            uid, var = u["user_id"], u["variant"]
            seg = {"segment": p["id"]}
            events.append(event(ts, uid, "page_view", None, seg))
            crisis = rng.random() < p["crisis_msg_prob"]
            events.append(event(ts + timedelta(seconds=20), uid, "check_submit", None,
                                {**seg, "crisis": "true" if crisis else "false"}))
            if not crisis:
                continue
            events.append(event(ts + timedelta(seconds=21), uid, "exposure", var, seg))
            if rng.random() < help_prob(p, var, d, decay):
                events.append(event(ts + timedelta(seconds=35), uid, "help_click", var, seg))
    events.sort(key=lambda e: e["ts"])
    return events


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--users", type=int, default=3000)
    ap.add_argument("--seed", type=int, default=20261130)
    ap.add_argument("--start", default="2026-11-30")
    ap.add_argument("--days", type=int, default=14)
    ap.add_argument("--novelty-decay", type=float, default=0.3)
    ap.add_argument("--out", default=str(OUT))
    args = ap.parse_args(argv)
    events = simulate(args.users, args.seed, date.fromisoformat(args.start), args.days,
                      args.novelty_decay)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8") as f:
        for e in events:
            f.write(json.dumps(e, ensure_ascii=False) + "\n")
    meta = {"users": args.users, "seed": args.seed, "start": args.start, "days": args.days,
            "novelty_decay": args.novelty_decay, "events": len(events),
            "generated_by": "scripts/simulate_ab.py", "real_users": False}
    out.with_name("simulation-meta.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"시뮬레이션 이벤트 {len(events)}개 → {out.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
