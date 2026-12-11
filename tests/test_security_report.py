"""scripts/security_report.py 가 스캐너 JSON 을 올바르게 합치는지 확인한다."""
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "security_report.py"
spec = importlib.util.spec_from_file_location("security_report", SCRIPT)
sr = importlib.util.module_from_spec(spec)
sys.modules["security_report"] = sr  # dataclass 가 모듈을 찾을 수 있게 등록
spec.loader.exec_module(sr)

NPM_AUDIT = {
    "vulnerabilities": {
        "lodash": {
            "severity": "high",
            "range": "<4.17.21",
            "fixAvailable": True,
            "via": [
                {
                    "title": "Command Injection in lodash",
                    "severity": "high",
                    "url": "https://github.com/advisories/GHSA-35jh-r3h4-6jhm",
                    "range": "<4.17.21",
                }
            ],
        }
    }
}
PIP_AUDIT = {
    "dependencies": [
        {
            "name": "starlette",
            "version": "0.36.3",
            "vulns": [
                {"id": "PYSEC-1", "fix_versions": ["0.40.0"], "description": "### Summary\nDoS"}
            ],
        },
        {"name": "fastapi", "version": "0.110.0", "vulns": []},
    ]
}
SNYK = {
    "vulnerabilities": [
        {"id": "SNYK-1", "title": "Bad", "severity": "medium", "packageName": "a", "version": "1"},
        {"id": "SNYK-1", "title": "Bad", "severity": "medium", "packageName": "a", "version": "1"},
    ]
}


def test_parse_npm():
    (f,) = sr.parse_npm(NPM_AUDIT)
    assert (f.package, f.severity, f.vuln_id) == ("lodash", "high", "GHSA-35jh-r3h4-6jhm")


def test_parse_pip_uses_first_meaningful_line():
    (f,) = sr.parse_pip(PIP_AUDIT)
    assert f.title == "DoS" and f.fix == "0.40.0"


def test_parse_snyk_dedupes_and_maps_medium():
    (f,) = sr.parse_snyk(SNYK, sr.NPM_TARGET)
    assert f.severity == "moderate"


def test_main_writes_report_and_summary(tmp_path, monkeypatch):
    npm = tmp_path / "npm.json"
    npm.write_text(json.dumps(NPM_AUDIT))
    out, summary = tmp_path / "r.md", tmp_path / "s.json"
    monkeypatch.setattr(
        "sys.argv",
        ["x", "--npm", str(npm), "--out", str(out), "--summary", str(summary)],
    )
    assert sr.main() == 0
    data = json.loads(summary.read_text(encoding="utf-8"))
    assert data["total"] == 1 and data["highest"] == "high" and data["alert"] is True
    assert "lodash" in out.read_text(encoding="utf-8")


def test_no_findings_means_no_alert(tmp_path, monkeypatch):
    out, summary = tmp_path / "r.md", tmp_path / "s.json"
    monkeypatch.setattr("sys.argv", ["x", "--out", str(out), "--summary", str(summary)])
    sr.main()
    assert json.loads(summary.read_text(encoding="utf-8"))["alert"] is False
    assert "알려진 취약점이 없습니다" in out.read_text(encoding="utf-8")
