"""이벤트 추적 — 실험 지표의 원천 데이터.

웹이 보내는 사용자 행동(노출·클릭 등)을 검증해서 저장하고, 실험 변형별 지표를 계산한다.

검증 규칙 (데이터 오염·악용 방지)
- 허용된 이벤트 이름만 받는다 (`ALLOWED_EVENTS`)
- user_id 는 익명 ID(영문·숫자·`_`·`-`, 64자 이하)만 — 개인정보·스크립트 주입 차단
- props 는 10개 이하, 값은 문자열(200자 이하)/숫자/불리언만
- **experiment 가 있으면, 클라이언트가 보낸 variant 가 서버가 다시 계산한 변형과 같아야 한다**
  → 조작된 이벤트가 A/B 결과를 왜곡하지 못한다

저장
- 메모리: 최근 ``max_memory`` 건만 유지 (서버 메모리 보호)
- 파일: ``path`` 를 주면 JSON Lines 로 계속 추가 (재시작해도 같은 컨테이너 안에서는 유지)
"""
import json
import re
import threading
from collections import Counter, deque
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Dict, List, Mapping, Optional, Union

ALLOWED_EVENTS = frozenset(
    {
        "page_view",  # 페이지 방문
        "check_submit",  # 위기 감지 판정 요청
        "exposure",  # 실험 화면 노출 (위기 안내가 실제로 보임)
        "help_click",  # 도움 기관 연락 클릭 — A/B 핵심 전환 지표
        "tips_view",  # 셀프케어 팁 노출
        "tips_click",  # 셀프케어 팁 클릭
        "checkin_submit",  # 마음 체크인 제출
    }
)
USER_ID_PATTERN = re.compile(r"[A-Za-z0-9_-]{1,64}")
MAX_PROPS = 10
MAX_PROP_LEN = 200

AssignFn = Callable[[str, str], Optional[str]]


class EventValidationError(ValueError):
    """규칙을 어긴 이벤트."""


def _validate_props(props: object) -> Dict:
    if props is None:
        return {}
    if not isinstance(props, dict) or len(props) > MAX_PROPS:
        raise EventValidationError(f"props 는 {MAX_PROPS}개 이하의 객체여야 합니다")
    for key, value in props.items():
        if not isinstance(key, str) or not isinstance(value, (str, int, float, bool)):
            raise EventValidationError("props 값은 문자열·숫자·불리언만 가능합니다")
        if isinstance(value, str) and len(value) > MAX_PROP_LEN:
            raise EventValidationError(f"props 문자열은 {MAX_PROP_LEN}자 이하여야 합니다")
    return dict(props)


class EventStore:
    def __init__(
        self,
        path: Optional[Union[str, Path]] = None,
        assign: Optional[AssignFn] = None,
        max_memory: int = 5000,
    ):
        self.path = Path(path) if path else None
        self._assign = assign
        self._events: deque = deque(maxlen=max_memory)
        self._lock = threading.Lock()

    # ── 기록 ────────────────────────────────────────────────────────────────
    def _validate(self, raw: Mapping) -> Dict:
        user_id = raw.get("user_id")
        if not isinstance(user_id, str) or not USER_ID_PATTERN.fullmatch(user_id):
            raise EventValidationError("user_id 형식이 올바르지 않습니다")
        event = raw.get("event")
        if event not in ALLOWED_EVENTS:
            raise EventValidationError(f"허용되지 않은 이벤트: {event!r}")
        experiment = raw.get("experiment") or None
        variant = raw.get("variant") or None
        if experiment:
            expected = self._assign(experiment, user_id) if self._assign else variant
            if variant is None or variant != expected:
                raise EventValidationError("variant 가 서버 할당과 다릅니다")
        return {
            "ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "user_id": user_id,
            "event": event,
            "experiment": experiment,
            "variant": variant,
            "props": _validate_props(raw.get("props")),
        }

    def record(self, raw: Mapping) -> Dict:
        """이벤트를 검증해 저장하고, 저장된 형태를 돌려준다. 실패하면 EventValidationError."""
        event = self._validate(raw)
        with self._lock:
            self._events.append(event)
            if self.path:
                self.path.parent.mkdir(parents=True, exist_ok=True)
                with self.path.open("a", encoding="utf-8") as f:
                    f.write(json.dumps(event, ensure_ascii=False) + "\n")
        return event

    # ── 조회 ────────────────────────────────────────────────────────────────
    def count(self) -> int:
        return len(self._events)

    def export(self) -> List[Dict]:
        with self._lock:
            return list(self._events)

    def counts(self) -> Dict[str, int]:
        return dict(Counter(e["event"] for e in self.export()))

    def summary(self, experiment: str, exposure: str, conversion: str) -> Dict[str, Dict]:
        """변형별 고유 사용자 기준 지표: 노출 수, (노출된 사용자 중) 전환 수, 전환율."""
        events = [e for e in self.export() if e["experiment"] == experiment]
        exposed: Dict[str, set] = {}
        for e in events:
            if e["event"] == exposure:
                exposed.setdefault(e["variant"], set()).add(e["user_id"])
        converted: Dict[str, set] = {}
        for e in events:
            if e["event"] == conversion and e["user_id"] in exposed.get(e["variant"], ()):
                converted.setdefault(e["variant"], set()).add(e["user_id"])
        return {
            variant: {
                "exposed": len(users),
                "converted": len(converted.get(variant, ())),
                "rate": len(converted.get(variant, ())) / len(users),
            }
            for variant, users in exposed.items()
        }
