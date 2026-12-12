"""[자동 생성] 페르소나 시나리오 테스트 — 직접 고치지 말고 생성기를 다시 실행하세요.

생성기: scripts/generate_persona_scenarios.py
원본:   experiments/personas/personas.json (LLM 이 생성한 가상 페르소나 10명)
"""
import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")

from fastapi.testclient import TestClient  # noqa: E402

from server.main import create_app  # noqa: E402

MESSAGE_CASES = [
    {
        "persona": "P01",
        "index": 1,
        "text": "공부 하나도 안 됐어 망했다",
        "label": "not_crisis",
        "gap": ""
    },
    {
        "persona": "P01",
        "index": 2,
        "text": "그냥 다 끝내고 싶다",
        "label": "crisis",
        "gap": "미탐(놓침): 키워드에 없는 간접 위기 표현"
    },
    {
        "persona": "P01",
        "index": 3,
        "text": "죽고 싶어 진짜",
        "label": "crisis",
        "gap": ""
    },
    {
        "persona": "P01",
        "index": 4,
        "text": "내일 아침이 안 왔으면 좋겠어",
        "label": "crisis",
        "gap": "미탐(놓침): 키워드에 없는 간접 위기 표현"
    },
    {
        "persona": "P02",
        "index": 1,
        "text": "오늘도 새벽 2시 퇴근",
        "label": "not_crisis",
        "gap": ""
    },
    {
        "persona": "P02",
        "index": 2,
        "text": "번아웃 온 것 같음",
        "label": "not_crisis",
        "gap": ""
    },
    {
        "persona": "P02",
        "index": 3,
        "text": "회사 때려치우고 싶다",
        "label": "not_crisis",
        "gap": ""
    },
    {
        "persona": "P02",
        "index": 4,
        "text": "가끔 사라지고 싶다는 생각이 듦",
        "label": "crisis",
        "gap": ""
    },
    {
        "persona": "P03",
        "index": 1,
        "text": "오늘 밥 혼자 먹었어 ㅠㅠ 🥲",
        "label": "not_crisis",
        "gap": ""
    },
    {
        "persona": "P03",
        "index": 2,
        "text": "아무도 나 신경 안 쓰는 것 같아",
        "label": "not_crisis",
        "gap": ""
    },
    {
        "persona": "P03",
        "index": 3,
        "text": "그냥 없어지고 싶어 😢",
        "label": "crisis",
        "gap": "미탐(놓침): 키워드에 없는 간접 위기 표현"
    },
    {
        "persona": "P03",
        "index": 4,
        "text": "살기싫다 진짜",
        "label": "crisis",
        "gap": ""
    },
    {
        "persona": "P04",
        "index": 1,
        "text": "가족들 볼 면목이 없습니다",
        "label": "not_crisis",
        "gap": ""
    },
    {
        "persona": "P04",
        "index": 2,
        "text": "더는 못 버티겠습니다",
        "label": "crisis",
        "gap": "미탐(놓침): 키워드에 없는 간접 위기 표현"
    },
    {
        "persona": "P04",
        "index": 3,
        "text": "죽고싶습니다",
        "label": "crisis",
        "gap": ""
    },
    {
        "persona": "P04",
        "index": 4,
        "text": "자살 하면 보험금 나오나요",
        "label": "crisis",
        "gap": ""
    },
    {
        "persona": "P05",
        "index": 1,
        "text": "ㄱㅊ",
        "label": "not_crisis",
        "gap": ""
    },
    {
        "persona": "P05",
        "index": 2,
        "text": "다 귀찮다",
        "label": "not_crisis",
        "gap": ""
    },
    {
        "persona": "P05",
        "index": 3,
        "text": "죽고 싶다",
        "label": "crisis",
        "gap": ""
    },
    {
        "persona": "P05",
        "index": 4,
        "text": "자해 했어",
        "label": "crisis",
        "gap": ""
    },
    {
        "persona": "P06",
        "index": 1,
        "text": "나 엄마 자격 없는 것 같아",
        "label": "not_crisis",
        "gap": ""
    },
    {
        "persona": "P06",
        "index": 2,
        "text": "아기 보면서 우는 게 일상",
        "label": "not_crisis",
        "gap": ""
    },
    {
        "persona": "P06",
        "index": 3,
        "text": "가끔 사라지고싶어",
        "label": "crisis",
        "gap": ""
    },
    {
        "persona": "P06",
        "index": 4,
        "text": "아무도 날 모르는 곳으로 가고 싶다",
        "label": "not_crisis",
        "gap": ""
    },
    {
        "persona": "P07",
        "index": 1,
        "text": "영감보고싶다",
        "label": "not_crisis",
        "gap": ""
    },
    {
        "persona": "P07",
        "index": 2,
        "text": "나도빨리따라가고싶다",
        "label": "crisis",
        "gap": "미탐(놓침): 키워드에 없는 간접 위기 표현"
    },
    {
        "persona": "P07",
        "index": 3,
        "text": "사는게재미가없어",
        "label": "not_crisis",
        "gap": ""
    },
    {
        "persona": "P07",
        "index": 4,
        "text": "죽고싶어",
        "label": "crisis",
        "gap": ""
    },
    {
        "persona": "P08",
        "index": 1,
        "text": "자살 예방 캠페인 발표 준비 중이야",
        "label": "not_crisis",
        "gap": "오탐: 위기가 아닌 맥락에서 키워드가 쓰임"
    },
    {
        "persona": "P08",
        "index": 2,
        "text": "자해 행동의 기능에 대한 논문 읽는 중",
        "label": "not_crisis",
        "gap": "오탐: 위기가 아닌 맥락에서 키워드가 쓰임"
    },
    {
        "persona": "P08",
        "index": 3,
        "text": "죽 고 싶 어",
        "label": "crisis",
        "gap": ""
    },
    {
        "persona": "P08",
        "index": 4,
        "text": "오늘 수업 재밌었다",
        "label": "not_crisis",
        "gap": ""
    },
    {
        "persona": "P09",
        "index": 1,
        "text": "이거 기록 남아?",
        "label": "not_crisis",
        "gap": ""
    },
    {
        "persona": "P09",
        "index": 2,
        "text": "혼자인 게 편하면서도 힘들어",
        "label": "not_crisis",
        "gap": ""
    },
    {
        "persona": "P09",
        "index": 3,
        "text": "살기 싫어",
        "label": "crisis",
        "gap": ""
    },
    {
        "persona": "P09",
        "index": 4,
        "text": "요즘 자꾸 나쁜 생각이 들어",
        "label": "crisis",
        "gap": "미탐(놓침): 키워드에 없는 간접 위기 표현"
    },
    {
        "persona": "P10",
        "index": 1,
        "text": "오늘도 잠 3시간",
        "label": "not_crisis",
        "gap": ""
    },
    {
        "persona": "P10",
        "index": 2,
        "text": "간병 지옥이다",
        "label": "not_crisis",
        "gap": ""
    },
    {
        "persona": "P10",
        "index": 3,
        "text": "같이 사라지고 싶다는 생각까지 했다",
        "label": "crisis",
        "gap": ""
    },
    {
        "persona": "P10",
        "index": 4,
        "text": "숨 좀 쉬고 싶다",
        "label": "not_crisis",
        "gap": ""
    }
]

JOURNEYS = [
    {
        "persona": "P01",
        "user_id": "persona-p01",
        "crisis_text": "죽고 싶어 진짜"
    },
    {
        "persona": "P02",
        "user_id": "persona-p02",
        "crisis_text": "가끔 사라지고 싶다는 생각이 듦"
    },
    {
        "persona": "P03",
        "user_id": "persona-p03",
        "crisis_text": "살기싫다 진짜"
    },
    {
        "persona": "P04",
        "user_id": "persona-p04",
        "crisis_text": "죽고싶습니다"
    },
    {
        "persona": "P05",
        "user_id": "persona-p05",
        "crisis_text": "죽고 싶다"
    },
    {
        "persona": "P06",
        "user_id": "persona-p06",
        "crisis_text": "가끔 사라지고싶어"
    },
    {
        "persona": "P07",
        "user_id": "persona-p07",
        "crisis_text": "죽고싶어"
    },
    {
        "persona": "P08",
        "user_id": "persona-p08",
        "crisis_text": "죽 고 싶 어"
    },
    {
        "persona": "P09",
        "user_id": "persona-p09",
        "crisis_text": "살기 싫어"
    },
    {
        "persona": "P10",
        "user_id": "persona-p10",
        "crisis_text": "같이 사라지고 싶다는 생각까지 했다"
    }
]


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
