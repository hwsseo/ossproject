"""Canary 롤아웃 오케스트레이터 (GitHub Actions 에서 실행).

흐름 (단계마다)
  1. gh-pages 의 flags.json 에서 대상 플래그 rollout 을 다음 단계(1→10→50→100%)로 바꾸고 push
     (장애 주입 시나리오면 해당 단계에서 chaos_health_fail 도 켬 = "잘못된 릴리스")
  2. 서버 /health 의 flags_version 이 새 버전이 될 때까지 대기 (Pages 배포 + 서버 TTL 30초)
  3. 헬스체크 표본 수집 → server.features.canary.decide 로 판정
  4. 통과 → 다음 단계 / 실패 → 직전 정상 단계로 롤백(chaos 끔) 후 복구 확인, 종료 코드 1

결과는 JSON(--report)과 Markdown(--log, 실행 요약·롤아웃 로그용)으로 남긴다.
설정 파일 반영·push 는 ``--pages-dir`` 의 git 저장소(gh-pages 체크아웃)에서 한다.
"""
from __future__ import annotations

import argparse
import copy
import json
import subprocess
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Dict, List

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from server.features.canary import GatePolicy, Sample, decide  # noqa: E402

KST = timezone(timedelta(hours=9))
CHAOS_FLAG = "chaos_health_fail"


def now_kst() -> str:
    return datetime.now(KST).strftime("%Y-%m-%d %H:%M:%S")


def stage_config(base: Dict, flag: str, rollout: float, chaos: bool) -> Dict:
    """기존 설정에서 대상 플래그 비율·장애 주입 여부만 바꾸고 버전을 올린 새 설정."""
    cfg = copy.deepcopy(base)
    cfg["version"] = int(base["version"]) + 1
    cfg["updated_at"] = datetime.now(KST).isoformat(timespec="seconds")
    cfg["flags"][flag]["rollout"] = rollout
    if CHAOS_FLAG in cfg["flags"]:
        cfg["flags"][CHAOS_FLAG]["enabled"] = chaos
    return cfg


def _get_json(url: str, timeout: float = 60):
    req = urllib.request.Request(url, headers={"User-Agent": "maeumi-canary"})
    started = time.monotonic()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as res:
            body = json.loads(res.read().decode("utf-8"))
            return res.status, body, int((time.monotonic() - started) * 1000)
    except urllib.error.HTTPError as e:
        try:
            body = json.loads(e.read().decode("utf-8"))
        except Exception:  # noqa: BLE001
            body = {}
        return e.code, body, int((time.monotonic() - started) * 1000)


class Rollout:
    def __init__(self, args, plan: Dict):
        self.args = args
        self.plan = plan
        self.flag = args.flag or plan["flag"]
        self.pages = Path(args.pages_dir)
        self.api = args.api.rstrip("/")
        self.log: List[str] = []
        self.report: Dict = {"flag": self.flag, "started_at": now_kst(), "stages": []}

    # ── 설정 반영 ──────────────────────────────────────────────────────────
    def read_config(self) -> Dict:
        return json.loads((self.pages / "flags.json").read_text(encoding="utf-8"))

    def publish(self, cfg: Dict, message: str) -> None:
        path = self.pages / "flags.json"
        path.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        if self.args.dry_run:
            return
        git = ["git", "-C", str(self.pages)]
        subprocess.run([*git, "add", "flags.json"], check=True)
        subprocess.run([*git, "commit", "-qm", message], check=True)
        for _ in range(3):
            if subprocess.run([*git, "push", "-q", "origin", "HEAD:gh-pages"]).returncode == 0:
                return
            subprocess.run([*git, "pull", "-q", "--rebase", "origin", "gh-pages"], check=True)
        raise RuntimeError("gh-pages push 실패")

    def wait_applied(self, version: int) -> bool:
        """서버가 새 설정 버전을 반영할 때까지 기다린다."""
        deadline = time.monotonic() + self.plan.get("propagation_timeout_seconds", 240)
        while time.monotonic() < deadline:
            status, body, _ = _get_json(f"{self.api}/health")
            if body.get("flags_version") == version:
                self.say(f"   ↳ 서버 반영 확인: flags v{version} (HTTP {status})")
                return True
            time.sleep(self.plan.get("poll_seconds", 10))
        limit = self.plan.get("propagation_timeout_seconds", 240)
        self.say(f"   ↳ ⏱️ {limit}초 안에 v{version} 미반영")
        return False

    def sample(self) -> List[Sample]:
        samples = []
        for _ in range(self.plan.get("samples_per_stage", 8)):
            try:
                status, body, ms = _get_json(f"{self.api}/health", timeout=30)
                samples.append(Sample(ok=status == 200 and body.get("status") == "ok",
                                      status=status, latency_ms=ms))
            except Exception:  # noqa: BLE001 - 타임아웃·연결 실패도 실패 표본
                samples.append(Sample(ok=False, status=0, latency_ms=30000))
            time.sleep(self.plan.get("sample_interval_seconds", 3))
        return samples

    def say(self, line: str) -> None:
        print(line, flush=True)
        self.log.append(line)

    # ── 실행 ────────────────────────────────────────────────────────────────
    def run(self) -> int:
        policy = GatePolicy(**self.plan["gate"])
        inject_at = None if self.args.inject_failure_at in ("", "none") else float(
            self.args.inject_failure_at
        )
        base = self.read_config()
        last_good = float(base["flags"][self.flag].get("rollout", 0))
        self.say(f"🚦 Canary 시작 — {self.flag}: 현재 {last_good:g}% → 계획 {self.plan['stages']}"
                 + (f" · 장애 주입 단계 {inject_at:g}%" if inject_at is not None else ""))

        for stage in self.plan["stages"]:
            if stage <= last_good:
                continue
            chaos = inject_at is not None and stage == inject_at
            cfg = stage_config(self.read_config(), self.flag, stage, chaos)
            self.say(f"\n▶ [{now_kst()}] {stage:g}% 단계 배포 (flags v{cfg['version']}"
                     + (", ⚠️ 장애 주입" if chaos else "") + ")")
            self.publish(cfg, f"canary({self.flag}): {stage:g}% (v{cfg['version']})")
            applied = self.wait_applied(cfg["version"])
            samples = self.sample() if applied else []
            result = decide(samples, policy)
            if not applied:
                result.proceed = False
                result.reasons.insert(0, "설정 반영 시간 초과")
            entry = {"stage": stage, "version": cfg["version"], "chaos": chaos,
                     "proceed": result.proceed, "reasons": result.reasons,
                     "metrics": result.metrics, "at": now_kst()}
            self.report["stages"].append(entry)
            m = result.metrics
            self.say(f"   ↳ 게이트: 표본 {m['samples']} · 오류율 {m['error_rate']:.0%} · "
                     f"p95 {m['p95_ms']}ms → {'✅ 통과' if result.proceed else '❌ 실패'}")
            if not result.proceed:
                for r in result.reasons:
                    self.say(f"     - {r}")
                return self.rollback(last_good)
            last_good = stage

        self.report["result"] = "completed"
        self.report["final_rollout"] = last_good
        self.say(f"\n🎉 [{now_kst()}] 롤아웃 완료 — {self.flag} {last_good:g}%")
        return 0

    def rollback(self, to: float) -> int:
        cfg = stage_config(self.read_config(), self.flag, to, chaos=False)
        self.say(f"\n⏪ [{now_kst()}] 자동 롤백 → {to:g}% "
                 f"(flags v{cfg['version']}, 장애 주입 해제)")
        self.publish(cfg, f"canary({self.flag}): 롤백 → {to:g}% (v{cfg['version']})")
        recovered = self.wait_applied(cfg["version"])
        after = decide(self.sample(), GatePolicy(**self.plan["gate"])) if recovered else None
        ok = bool(after and after.proceed)
        self.say(f"   ↳ 롤백 후 헬스체크: {'✅ 정상 복구' if ok else '❌ 복구 확인 실패'}"
                 + (f" (오류율 {after.metrics['error_rate']:.0%})" if after else ""))
        self.report.update({"result": "rolled_back", "final_rollout": to, "recovered": ok,
                            "rollback_version": cfg["version"]})
        return 1


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--api", required=True)
    ap.add_argument("--pages-dir", required=True, help="gh-pages 브랜치 체크아웃 경로")
    ap.add_argument("--plan", default="config/rollout.json")
    ap.add_argument("--flag", default="")
    ap.add_argument("--inject-failure-at", default="none")
    ap.add_argument("--report", default="canary-report.json")
    ap.add_argument("--log", default="canary-log.md")
    ap.add_argument("--dry-run", action="store_true", help="push 없이 설정 파일만 바꿈 (테스트용)")
    args = ap.parse_args()

    plan = json.loads(Path(args.plan).read_text(encoding="utf-8"))
    rollout = Rollout(args, plan)
    try:
        code = rollout.run()
    finally:
        rollout.report["finished_at"] = now_kst()
        Path(args.report).write_text(json.dumps(rollout.report, ensure_ascii=False, indent=2),
                                     encoding="utf-8")
        Path(args.log).write_text("\n".join(rollout.log) + "\n", encoding="utf-8")
    return code


if __name__ == "__main__":
    raise SystemExit(main())
