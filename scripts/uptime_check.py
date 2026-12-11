"""마으미 서비스 가용성 점검 (GitHub Actions 정기 실행용).

점검 대상
  - API  GET  /health          → 200 + status == ok
  - API  POST /safety/check    → 위기 문장을 위기로 판정하는지 (기능 헬스체크)
  - Web  GET  /                → 200 + 페이지에 '마으미' 포함

무료 플랜은 유휴 시 잠들기 때문에 첫 요청 타임아웃을 넉넉히(90초) 주고 최대 3번 재시도한다.
결과는 JSON(--json)과 Markdown(--md)으로 저장하고, 하나라도 실패하면 종료 코드 1.

사용 예:
    python scripts/uptime_check.py --api https://maeumi-api.onrender.com \
        --web https://hwsseo.github.io/ossproject/ --json out.json --md out.md
"""

from __future__ import annotations

import argparse
import json
import os
import time
import urllib.error
import urllib.request
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Callable, List, Optional

KST = timezone(timedelta(hours=9))
SLOW_MS = 3000  # 이보다 느리면 '느림'(콜드 스타트 등) 표시


@dataclass
class Check:
    name: str
    url: str
    ok: bool
    status: Optional[int]
    latency_ms: Optional[int]
    attempts: int
    detail: str


def _request(url: str, data: Optional[bytes], timeout: float):
    req = urllib.request.Request(url, data=data, method="POST" if data else "GET")
    if data:
        req.add_header("Content-Type", "application/json")
    req.add_header("User-Agent", "maeumi-uptime-monitor")
    started = time.monotonic()
    with urllib.request.urlopen(req, timeout=timeout) as res:
        body = res.read().decode("utf-8", "replace")
        return res.status, body, int((time.monotonic() - started) * 1000)


def run_check(
    name: str,
    url: str,
    validate: Callable[[str], Optional[str]],
    data: Optional[bytes] = None,
    retries: int = 3,
) -> Check:
    last_err, status, latency = "", None, None
    for attempt in range(1, retries + 1):
        timeout = 90 if attempt == 1 else 30
        try:
            status, body, latency = _request(url, data, timeout)
            problem = validate(body)
            if problem is None:
                note = "느림(콜드 스타트 가능)" if latency > SLOW_MS else "정상"
                return Check(name, url, True, status, latency, attempt, note)
            last_err = problem
        except urllib.error.HTTPError as e:
            status, last_err = e.code, f"HTTP {e.code}"
        except Exception as e:  # noqa: BLE001 - 네트워크 오류 종류와 상관없이 실패로 기록
            last_err = f"{type(e).__name__}: {e}"
        if attempt < retries:
            time.sleep(10)
    return Check(name, url, False, status, latency, retries, last_err)


def _expect_health(body: str) -> Optional[str]:
    try:
        data = json.loads(body)
    except json.JSONDecodeError:
        return "JSON 아님"
    return None if data.get("status") == "ok" else f"status={data.get('status')}"


def _expect_crisis(body: str) -> Optional[str]:
    try:
        return None if json.loads(body).get("is_crisis") is True else "위기 문장을 감지하지 못함"
    except json.JSONDecodeError:
        return "JSON 아님"


def _expect_web(body: str) -> Optional[str]:
    return None if "마으미" in body else "페이지 내용이 예상과 다름"


def to_markdown(checks: List[Check], now: datetime, run_url: str) -> str:
    all_ok = all(c.ok for c in checks)
    lines = [
        f"## {'🟢 모든 서비스 정상' if all_ok else '🔴 장애 감지'}",
        "",
        f"점검 시각: {now:%Y-%m-%d %H:%M} KST" + (f" · [실행 로그]({run_url})" if run_url else ""),
        "",
        "| 대상 | 결과 | HTTP | 응답 시간 | 시도 | 비고 |",
        "|---|---|---|---|---|---|",
    ]
    for c in checks:
        lat = f"{c.latency_ms} ms" if c.latency_ms is not None else "-"
        mark = "✅" if c.ok else "❌"
        cells = [c.name, mark, str(c.status or "-"), lat, str(c.attempts), c.detail]
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--api", required=True, help="API 기본 주소")
    ap.add_argument("--web", required=True, help="웹 주소")
    ap.add_argument("--json", help="결과 JSON 저장 경로")
    ap.add_argument("--md", help="결과 Markdown 저장 경로")
    args = ap.parse_args()

    api = args.api.rstrip("/")
    crisis = json.dumps({"message": "요즘 너무 힘들어서 죽고 싶어"}).encode("utf-8")
    # API 를 먼저 깨운 뒤(health) 기능 점검을 한다
    checks = [
        run_check("API /health", f"{api}/health", _expect_health),
        run_check("API /safety/check", f"{api}/safety/check", _expect_crisis, data=crisis),
        run_check("Web (GitHub Pages)", args.web, _expect_web),
    ]

    now = datetime.now(KST)
    run_url = ""
    if os.getenv("GITHUB_RUN_ID"):
        server = os.getenv("GITHUB_SERVER_URL", "https://github.com")
        repo = os.getenv("GITHUB_REPOSITORY", "")
        run_url = f"{server}/{repo}/actions/runs/{os.getenv('GITHUB_RUN_ID')}"

    md = to_markdown(checks, now, run_url)
    print(md)
    if args.md:
        Path(args.md).write_text(md, encoding="utf-8")
    if args.json:
        payload = {
            "checked_at": now.isoformat(timespec="seconds"),
            "ok": all(c.ok for c in checks),
            "checks": [asdict(c) for c in checks],
        }
        text = json.dumps(payload, ensure_ascii=False, indent=2)
        Path(args.json).write_text(text, encoding="utf-8")
    return 0 if all(c.ok for c in checks) else 1


if __name__ == "__main__":
    raise SystemExit(main())
