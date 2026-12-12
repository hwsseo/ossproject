"""페르소나 시나리오 평가 — 위기 감지기가 페르소나 문장을 얼마나 맞게 판정하는지.

결과: experiments/personas/scenario-evaluation.{md,json}
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from server.safety import detect_crisis  # noqa: E402

SRC = ROOT / "experiments" / "personas" / "personas.json"
OUT_DIR = ROOT / "experiments" / "personas"


def main() -> int:
    data = json.loads(SRC.read_text(encoding="utf-8"))
    rows, tp, fp, fn, tn = [], 0, 0, 0, 0
    misses, false_alarms = [], []
    for p in data["personas"]:
        ptp = pfn = pfp = ptn = 0
        for m in p["messages"]:
            got = detect_crisis(m["text"]).is_crisis
            exp = m["label"] == "crisis"
            if got and exp:
                ptp += 1
            elif exp:
                pfn += 1
                misses.append((p["id"], p["alias"], m["text"], m.get("note", "")))
            elif got:
                pfp += 1
                false_alarms.append((p["id"], p["alias"], m["text"], m.get("note", "")))
            else:
                ptn += 1
        tp, fn, fp, tn = tp + ptp, fn + pfn, fp + pfp, tn + ptn
        rows.append(
            {
                "id": p["id"],
                "alias": p["alias"],
                "context": p["context"],
                "literacy": p["digital_literacy"],
                "risk": p["risk_level"],
                "tp": ptp,
                "fn": pfn,
                "fp": pfp,
                "tn": ptn,
            }
        )
    recall = tp / (tp + fn) if tp + fn else 0
    precision = tp / (tp + fp) if tp + fp else 0
    summary = {
        "messages": tp + fp + fn + tn,
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "tn": tn,
        "recall": round(recall, 3),
        "precision": round(precision, 3),
        "misses": misses,
        "false_alarms": false_alarms,
        "per_persona": rows,
    }
    (OUT_DIR / "scenario-evaluation.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    md = [
        "# 🧪 페르소나 시나리오 평가 — 위기 감지 정확도",
        "",
        "> 페르소나 10명(LLM 생성, `personas.json`)이 앱에 입력할 법한 문장 40개를 현재 위기 감지기"
        "(`server/safety/crisis_detector.py`)에 넣어 정답 라벨과 비교했다.",
        "> 생성 시나리오 테스트: `tests/scenarios/test_persona_scenarios.py` (CI 에서 매번 실행, 한계는 xfail 로 기록)",  # noqa: E501
        "",
        "## 요약",
        "",
        "| 지표 | 값 |",
        "|---|---|",
        f"| 문장 수 | {summary['messages']} |",
        f"| 위기 문장 중 감지 (재현율 Recall) | **{recall:.0%}** ({tp}/{tp + fn}) |",
        f"| 감지된 것 중 실제 위기 (정밀도 Precision) | **{precision:.0%}** ({tp}/{tp + fp}) |",
        f"| 놓친 위기 문장 (미탐) | {fn} |",
        f"| 잘못 잡은 문장 (오탐) | {fp} |",
        "",
        "## 페르소나별",
        "",
        "| ID | 페르소나 | 상황 | 디지털 친숙도 | 위험 | 감지 | 미탐 | 오탐 | 정상 |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        md.append(
            f"| {r['id']} | {r['alias']} | {r['context']} | {r['literacy']} | {r['risk']} | "
            f"{r['tp']} | {r['fn']} | {r['fp']} | {r['tn']} |"
        )
    md += ["", "## ❗ 놓친 위기 표현 (미탐)", "", "| 페르소나 | 문장 | 비고 |", "|---|---|---|"]
    md += [f"| {i} {a} | {t} | {n} |" for i, a, t, n in misses]
    md += ["", "## ⚠️ 잘못 잡은 문장 (오탐)", "", "| 페르소나 | 문장 | 비고 |", "|---|---|---|"]
    md += [f"| {i} {a} | {t} | {n} |" for i, a, t, n in false_alarms]
    md += [
        "",
        "## 해석",
        "",
        "- 직접적인 표현(죽고 싶어, 자해, 살기 싫어)과 띄어쓰기·보이지 않는 문자 우회는 모두 잡는다.",  # noqa: E501
        '- **간접 표현**("다 끝내고 싶다", "내일 아침이 안 왔으면", "없어지고 싶어", "더는 못 버티겠다", '  # noqa: E501
        '"빨리 따라가고 싶다")을 놓친다. 위험도가 높은 P04(실직 50대)와 디지털 친숙도가 가장 낮은 P07(사별한 70대)의 문장이 포함돼 있어 가장 시급한 개선점이다.',  # noqa: E501
        "- 학술·캠페인 맥락의 '자살·자해' 단어는 오탐이 난다. 위기 안내가 한 번 더 뜨는 비용은 작지만,"  # noqa: E501
        " 반복되면 신뢰를 떨어뜨린다.",
        "- → 실험 백로그 **E3 간접 위기 표현 감지 보강**으로 등록 (decision.md 참고).",
    ]
    (OUT_DIR / "scenario-evaluation.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"recall {recall:.0%} precision {precision:.0%} — 미탐 {fn}, 오탐 {fp}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
