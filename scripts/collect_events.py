"""운영 서버 이벤트 수집 — /events/export 를 받아 KST 날짜별 JSONL 로 합친다(중복 제거).

Render 무료 플랜은 재시작/슬립 때 서버의 /tmp 이벤트가 사라지므로, 매일 저장소로 옮겨 둔다.
사용법: python scripts/collect_events.py --api https://maeumi-api.onrender.com
"""
from __future__ import annotations

import argparse
import json
import time
import urllib.request
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "experiments" / "crisis-ui-v2" / "data" / "real"
KST = timezone(timedelta(hours=9))


def fetch(api: str, attempts: int = 6, wait: int = 20) -> list:
    url = api.rstrip("/") + "/events/export?limit=5000"
    for i in range(1, attempts + 1):
        try:
            with urllib.request.urlopen(url, timeout=60) as r:  # noqa: S310 (고정 URL)
                return json.load(r)["events"]
        except Exception as exc:  # 슬립 중인 Render 는 깨어나는 데 1분쯤 걸린다
            print(f"시도 {i}/{attempts} 실패: {exc}")
            time.sleep(wait)
    raise SystemExit("이벤트를 가져오지 못했습니다")


def key(e: dict) -> tuple:
    return (e["ts"], e["user_id"], e["event"], e.get("variant"))


def merge(events: list, out_dir: Path = OUT_DIR) -> dict:
    by_day = defaultdict(list)
    for e in events:
        day = datetime.fromisoformat(e["ts"]).astimezone(KST).date().isoformat()
        by_day[day].append(e)
    added = {}
    out_dir.mkdir(parents=True, exist_ok=True)
    for day, new in sorted(by_day.items()):
        path = out_dir / f"{day}.jsonl"
        old = [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()] \
            if path.exists() else []
        seen = {key(e) for e in old}
        fresh = [e for e in new if key(e) not in seen]
        if fresh:
            rows = sorted(old + fresh, key=lambda e: e["ts"])
            path.write_text("".join(json.dumps(e, ensure_ascii=False) + "\n" for e in rows),
                            encoding="utf-8")
        added[day] = len(fresh)
    return added


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--api", required=True)
    args = ap.parse_args(argv)
    events = fetch(args.api)
    added = merge(events)
    print(f"받은 이벤트 {len(events)}개, 새로 저장 {sum(added.values())}개: {added}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
