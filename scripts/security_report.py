"""보안 스캔 결과(npm audit / pip-audit / Snyk JSON)를 하나의 Markdown 리포트로 합친다.

사용 예:
    python scripts/security_report.py \
        --npm npm-audit.json --pip pip-audit.json \
        --snyk snyk-npm.json --snyk snyk-pip.json \
        --out reports/security-latest.md --summary summary.json

없는 파일은 "실행 안 함"으로 표시하고 건너뛴다.
"""

from __future__ import annotations

import argparse
import json
import os
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import List, Optional

KST = timezone(timedelta(hours=9))
NPM_TARGET = "npm (packages/maeumi-safety)"
PY_TARGET = "Python (requirements.txt)"
SEVERITY_ORDER = ["critical", "high", "moderate", "low", "unrated"]
SEVERITY_ICON = {
    "critical": "🟣",
    "high": "🔴",
    "moderate": "🟠",
    "low": "🟡",
    "unrated": "⚪",
}


@dataclass
class Finding:
    tool: str
    target: str
    package: str
    version: str
    severity: str
    vuln_id: str
    title: str
    fix: str
    url: str


def _norm_sev(sev: Optional[str]) -> str:
    sev = (sev or "").lower()
    if sev == "medium":
        return "moderate"
    return sev if sev in SEVERITY_ORDER else "unrated"


def _first_line(text: Optional[str], limit: int = 100) -> str:
    """OSV 설명은 Markdown 이므로 제목(#)을 빼고 첫 문장만 쓴다."""
    for line in (text or "").splitlines():
        line = line.strip().lstrip("#").strip()
        if line.lower().startswith("summary "):
            line = line[len("summary ") :].strip()
        if line and line.lower() not in {"summary", "impact", "details", "description"}:
            return line[:limit] + ("…" if len(line) > limit else "")
    return ""


def _load(path: Optional[str]):
    if not path or not Path(path).is_file() or Path(path).stat().st_size == 0:
        return None
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return None


def parse_npm(data) -> List[Finding]:
    findings: List[Finding] = []
    for name, v in (data or {}).get("vulnerabilities", {}).items():
        fix = v.get("fixAvailable")
        if isinstance(fix, dict):
            fix_text = f"{fix.get('name')}@{fix.get('version')}"
        else:
            fix_text = "npm audit fix" if fix else "수정 버전 없음"
        advisories = [x for x in v.get("via", []) if isinstance(x, dict)]
        if not advisories:  # 다른 취약 패키지를 거쳐서 영향받는 경우
            via = ", ".join(x for x in v.get("via", []) if isinstance(x, str))
            findings.append(
                Finding(
                    "npm audit",
                    NPM_TARGET,
                    name,
                    v.get("range", ""),
                    _norm_sev(v.get("severity")),
                    "-",
                    f"취약한 의존성 경유: {via}",
                    fix_text,
                    "",
                )
            )
        for adv in advisories:
            url = adv.get("url", "")
            findings.append(
                Finding(
                    "npm audit",
                    NPM_TARGET,
                    name,
                    adv.get("range", v.get("range", "")),
                    _norm_sev(adv.get("severity")),
                    url.rsplit("/", 1)[-1] if url else str(adv.get("source", "-")),
                    adv.get("title", ""),
                    fix_text,
                    url,
                )
            )
    return findings


def parse_pip(data) -> List[Finding]:
    findings: List[Finding] = []
    for dep in (data or {}).get("dependencies", []):
        for vuln in dep.get("vulns", []):
            fixes = vuln.get("fix_versions") or []
            vid = vuln.get("id", "")
            findings.append(
                Finding(
                    "pip-audit",
                    PY_TARGET,
                    dep.get("name", ""),
                    dep.get("version", ""),
                    "unrated",
                    vid,
                    _first_line(vuln.get("description")),
                    ", ".join(fixes) if fixes else "수정 버전 없음",
                    f"https://osv.dev/vulnerability/{vid}" if vid else "",
                )
            )
    return findings


def parse_snyk(data, target: str) -> List[Finding]:
    findings: List[Finding] = []
    projects = data if isinstance(data, list) else [data]
    for proj in projects:
        if not isinstance(proj, dict):
            continue
        seen = set()
        for v in proj.get("vulnerabilities", []):
            key = (v.get("id"), v.get("packageName"), v.get("version"))
            if key in seen:  # Snyk 은 경로마다 같은 취약점을 반복해서 보고함
                continue
            seen.add(key)
            fixed = v.get("fixedIn") or []
            findings.append(
                Finding(
                    "Snyk",
                    target,
                    v.get("packageName", ""),
                    v.get("version", ""),
                    _norm_sev(v.get("severity")),
                    v.get("id", ""),
                    v.get("title", ""),
                    ", ".join(fixed) if fixed else "수정 버전 없음",
                    f"https://security.snyk.io/vuln/{v.get('id')}" if v.get("id") else "",
                )
            )
    return findings


def build_report(sections, findings: List[Finding], now: datetime, run_url: str) -> str:
    counts = {s: sum(1 for f in findings if f.severity == s) for s in SEVERITY_ORDER}
    total = len(findings)
    lines = [
        "# 🔐 보안 스캔 리포트",
        "",
        f"> 생성: {now:%Y-%m-%d %H:%M} KST" + (f" · [실행 로그]({run_url})" if run_url else ""),
        "",
        "## 요약",
        "",
        "| 심각도 | 개수 |",
        "|---|---|",
    ]
    lines += [f"| {SEVERITY_ICON[s]} {s} | {counts[s]} |" for s in SEVERITY_ORDER]
    lines += [
        f"| **합계** | **{total}** |",
        "",
        "## 스캐너별 결과",
        "",
        "| 스캐너 | 대상 | 상태 | 발견 |",
        "|---|---|---|---|",
    ]
    for tool, target, ran in sections:
        n = sum(1 for f in findings if f.tool == tool and f.target == target)
        status = {True: "✅ 실행", False: "⏭️ 건너뜀", None: "⚠️ 오류"}[ran]
        lines.append(f"| {tool} | {target} | {status} | {n if ran else '-'} |")
    lines.append("")
    if total == 0:
        lines += ["## 결과", "", "🎉 알려진 취약점이 없습니다.", ""]
    else:
        lines += [
            "## 취약점 목록",
            "",
            "| 심각도 | 스캐너 | 패키지 | 버전 | ID | 내용 | 수정 |",
            "|---|---|---|---|---|---|---|",
        ]
        for f in sorted(findings, key=lambda x: SEVERITY_ORDER.index(x.severity)):
            vid = f"[{f.vuln_id}]({f.url})" if f.url else f.vuln_id
            title = f.title.replace("|", "\\|")
            sev = f"{SEVERITY_ICON[f.severity]} {f.severity}"
            cells = [sev, f.tool, f"`{f.package}`", f.version, vid, title, f.fix]
            lines.append("| " + " | ".join(cells) + " |")
        lines.append("")
    lines += [
        "## 조치 방법",
        "",
        "- npm: `cd packages/maeumi-safety && npm audit fix`",
        "- Python: `requirements.txt` 의 버전을 수정 버전 이상으로 올린 뒤 PR",
        "- Dependabot 보안 업데이트 PR이 열려 있다면 먼저 확인하세요.",
        "",
    ]
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--npm")
    ap.add_argument("--pip")
    ap.add_argument("--snyk-npm")
    ap.add_argument("--snyk-pip")
    ap.add_argument("--out", required=True)
    ap.add_argument("--summary", help="요약 JSON 저장 경로")
    ap.add_argument(
        "--fail-on",
        default="moderate",
        choices=SEVERITY_ORDER,
        help="이 심각도 이상이 있으면 summary.alert=true (pip-audit 의 unrated 는 항상 포함)",
    )
    args = ap.parse_args()

    npm_data, pip_data = _load(args.npm), _load(args.pip)
    snyk_npm, snyk_pip = _load(args.snyk_npm), _load(args.snyk_pip)

    findings: List[Finding] = []
    findings += parse_npm(npm_data)
    findings += parse_pip(pip_data)
    findings += parse_snyk(snyk_npm, NPM_TARGET) if snyk_npm else []
    findings += parse_snyk(snyk_pip, PY_TARGET) if snyk_pip else []

    def state(data):
        """None=파일 없음(건너뜀), 실행 오류 JSON 이면 None 대신 'error'."""
        if data is None:
            return False
        if isinstance(data, dict) and data.get("error") and not data.get("vulnerabilities"):
            return None
        return True

    sections = [
        ("npm audit", NPM_TARGET, state(npm_data)),
        ("pip-audit", PY_TARGET, state(pip_data)),
        ("Snyk", NPM_TARGET, state(snyk_npm)),
        ("Snyk", PY_TARGET, state(snyk_pip)),
    ]

    now = datetime.now(KST)
    run_url = ""
    if os.getenv("GITHUB_RUN_ID"):
        server = os.getenv("GITHUB_SERVER_URL", "https://github.com")
        repo = os.getenv("GITHUB_REPOSITORY", "")
        run_url = f"{server}/{repo}/actions/runs/{os.getenv('GITHUB_RUN_ID')}"

    report = build_report(sections, findings, now, run_url)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(report, encoding="utf-8")

    threshold = SEVERITY_ORDER.index(args.fail_on)
    alert_items = [
        f
        for f in findings
        if f.severity == "unrated" or SEVERITY_ORDER.index(f.severity) <= threshold
    ]
    highest = next((s for s in SEVERITY_ORDER if any(f.severity == s for f in findings)), "none")
    summary = {
        "total": len(findings),
        "highest": highest,
        "alert": bool(alert_items),
        "counts": {s: sum(1 for f in findings if f.severity == s) for s in SEVERITY_ORDER},
        "generated_at": now.isoformat(timespec="seconds"),
        "findings": [asdict(f) for f in findings],
    }
    if args.summary:
        Path(args.summary).write_text(
            json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
        )
    print(f"총 {summary['total']}건 (최고 심각도: {highest}) → {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
