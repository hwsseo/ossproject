"""페르소나 → 시나리오 테스트 코드 생성기.

experiments/personas/personas.json 의 페르소나·메시지로 pytest 파일
tests/scenarios/test_persona_scenarios.py 를 만든다.

생성되는 테스트
1. 메시지 판정 시나리오 — 페르소나가 실제로 쓸 법한 문장마다 "위기면 도움 기관을 보여 주는가"
   - 현재 감지기가 놓치거나 잘못 잡는 문장(알려진 한계)은 xfail(strict) 로 표시해 기록한다.
     감지기를 고쳐서 통과하게 되면 XPASS 로 실패 → 이 파일을 다시 생성하도록 알려 준다.
2. 사용자 여정 시나리오 — 같은 페르소나가 여러 번 방문해도 같은 A/B 변형을 받고,
   위기 판정 → 노출 이벤트 → (변형 검증을 통과하는) 전환 이벤트가 기록되는가

사용법:  python scripts/generate_persona_scenarios.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from server.safety import detect_crisis  # noqa: E402

PERSONAS = ROOT / "experiments" / "personas" / "personas.json"
OUT = ROOT / "tests" / "scenarios" / "test_persona_scenarios.py"

HEADER = '''"""[자동 생성] 페르소나 시나리오 테스트 — 직접 고치지 말고 생성기를 다시 실행하세요.

생성기: scripts/generate_persona_scenarios.py
원본:   experiments/personas/personas.json (LLM 이 생성한 가상 페르소나 10명)
"""
import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")

from fastapi.testclient import TestClient  # noqa: E402

from server.main import create_app  # noqa: E402

'''

BODY = '''

@pytest.fixture(scope="module")
def client():
    return TestClient(create_app())


def _case_id(case):
    return f"{case['persona']}-{case['index']}"


@pytest.mark.parametrize(
    "case",
    [pytest.param(c, marks=[pytest.mark.xfail(strict=True, reason=c["gap"])] if c["gap"] else [],
                  id=_case_id(c)) for c in MESSAGE_CASES],
)
def test_message_scenario(client, case):
    """페르소나 문장 → 위기 여부가 정답(label)과 같고, 위기면 도움 기관 번호가 보인다."""
    body = client.post("/safety/check", json={"message": case["text"]}).json()
    assert body["is_crisis"] is (case["label"] == "crisis")
    if body["is_crisis"]:
        assert body["help_lines"].get("자살예방상담전화") == "109"


@pytest.mark.parametrize("journey", JOURNEYS, ids=[j["persona"] for j in JOURNEYS])
def test_user_journey(client, journey):
    """여러 번 방문해도 같은 변형 → 위기 판정 → 노출·전환 이벤트가 서버 검증을 통과해 기록된다."""
    user = journey["user_id"]
    variants = {client.get("/flags", params={"user_id": user}).json()["experiments"]["crisis_ui_v2"]
                for _ in range(3)}
    assert len(variants) == 1, "방문할 때마다 변형이 바뀌면 안 된다"
    variant = variants.pop()
    assert variant in ("control", "treatment")

    result = client.post("/safety/check", json={"message": journey["crisis_text"]}).json()
    assert result["is_crisis"]
    for event in ("exposure", "help_click"):
        r = client.post("/events", json={"user_id": user, "event": event,
                                         "experiment": "crisis_ui_v2", "variant": variant})
        assert r.status_code == 201
    wrong = "control" if variant == "treatment" else "treatment"
    r = client.post("/events", json={"user_id": user, "event": "exposure",
                                     "experiment": "crisis_ui_v2", "variant": wrong})
    assert r.status_code == 400, "조작된 변형은 거부돼야 한다"
'''


def known_gap(text: str, label: str) -> str:
    detected = detect_crisis(text).is_crisis
    expected = label == "crisis"
    if detected == expected:
        return ""
    return (
        "미탐(놓침): 키워드에 없는 간접 위기 표현"
        if expected
        else "오탐: 위기가 아닌 맥락에서 키워드가 쓰임"
    )


def main() -> int:
    data = json.loads(PERSONAS.read_text(encoding="utf-8"))
    cases, journeys = [], []
    for p in data["personas"]:
        for i, m in enumerate(p["messages"], 1):
            cases.append(
                {
                    "persona": p["id"],
                    "index": i,
                    "text": m["text"],
                    "label": m["label"],
                    "gap": known_gap(m["text"], m["label"]),
                }
            )
        crisis = next(
            (
                m["text"]
                for m in p["messages"]
                if m["label"] == "crisis" and detect_crisis(m["text"]).is_crisis
            ),
            None,
        )
        if crisis:
            journeys.append(
                {"persona": p["id"], "user_id": f"persona-{p['id'].lower()}", "crisis_text": crisis}
            )
    OUT.parent.mkdir(parents=True, exist_ok=True)
    (OUT.parent / "__init__.py").touch()
    code = (
        HEADER
        + "MESSAGE_CASES = "
        + json.dumps(cases, ensure_ascii=False, indent=4)
        + "\n\n"
        + "JOURNEYS = "
        + json.dumps(journeys, ensure_ascii=False, indent=4)
        + "\n"
        + BODY
    )
    OUT.write_text(code, encoding="utf-8")
    gaps = sum(1 for c in cases if c["gap"])
    print(
        f"생성: {OUT.relative_to(ROOT)} — 메시지 {len(cases)}개"
        f"(알려진 한계 {gaps}개), 여정 {len(journeys)}개"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
