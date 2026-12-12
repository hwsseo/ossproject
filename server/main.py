"""마으미 FastAPI 서버 진입점.

Docker 이미지가 실행하는 앱이다.
    uvicorn server.main:app --host 0.0.0.0 --port 8000

환경 변수
- MAEUMI_ENV       : production | preview | local (플래그 envs 판단, 기본 production)
- FLAGS_URL        : 원격 플래그 설정 주소 (비우면 저장소의 config/flags.json 만 사용)
- FLAGS_TTL        : 원격 설정 캐시 초 (기본 30)
- FF_<플래그>       : on/off 강제 (kill switch). 예) FF_SELF_CARE_TIPS=off
- EVENTS_PATH      : 이벤트 JSONL 저장 경로 (기본 /tmp/maeumi-events.jsonl)
- ALLOWED_ORIGINS  : CORS 허용 출처 (쉼표 구분)
"""
import os
import time
from pathlib import Path
from typing import Dict, List, Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from server.events import EventStore, EventValidationError
from server.features import FeatureService
from server.features.config_loader import FlagConfigLoader
from server.safety import detect_crisis

APP_VERSION = os.getenv("APP_VERSION", "dev")
GIT_SHA = os.getenv("GIT_SHA", "local")
STARTED_AT = time.time()
ROOT = Path(__file__).resolve().parents[1]
LOCAL_FLAGS = Path(os.getenv("FLAGS_PATH", ROOT / "config" / "flags.json"))

# 웹 데모(GitHub Pages)와 로컬 개발 서버에서 API 를 호출할 수 있게 허용한다.
ALLOWED_ORIGINS = [
    o.strip()
    for o in os.getenv(
        "ALLOWED_ORIGINS",
        "https://hwsseo.github.io,http://localhost:5500,http://127.0.0.1:5500",
    ).split(",")
    if o.strip()
]


class CheckRequest(BaseModel):
    message: str


class CheckResponse(BaseModel):
    is_crisis: bool
    matched: List[str]
    help_lines: Dict[str, str]


class EventIn(BaseModel):
    user_id: str
    event: str
    experiment: Optional[str] = None
    variant: Optional[str] = None
    props: Dict = Field(default_factory=dict)


def default_features() -> FeatureService:
    loader = FlagConfigLoader(
        LOCAL_FLAGS,
        remote_url=os.getenv("FLAGS_URL") or None,
        ttl=float(os.getenv("FLAGS_TTL", "30")),
    )
    return FeatureService(loader, env=os.getenv("MAEUMI_ENV", "production"))


def create_app(
    features: Optional[FeatureService] = None,
    store: Optional[EventStore] = None,
) -> FastAPI:
    features = features or default_features()
    store = store or EventStore(
        path=os.getenv("EVENTS_PATH", "/tmp/maeumi-events.jsonl"),
        assign=features.variant_of,
    )

    app = FastAPI(title="Maeumi API", version=APP_VERSION)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=ALLOWED_ORIGINS,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type"],
    )
    app.state.features = features
    app.state.store = store

    @app.get("/health")
    def health():
        """컨테이너·클라우드 헬스체크.

        - commit: 지금 떠 있는 이미지의 커밋 (배포 검증)
        - flags_version: 적용 중인 플래그 설정 버전 (Canary 단계 반영 확인)
        - chaos_health_fail 플래그가 켜지면 503 (Canary 자동 롤백 검증용 장애 주입)
        """
        body = {
            "status": "ok",
            "version": APP_VERSION,
            "commit": GIT_SHA,
            "uptime_seconds": int(time.time() - STARTED_AT),
            "flags_version": features.loader.get()["version"],
            "flags_source": features.loader.source,
        }
        if features.server_flag("chaos_health_fail"):
            body["status"] = "degraded"
            body["reason"] = "chaos_health_fail 플래그로 장애가 주입됨"
            return JSONResponse(body, status_code=503)
        return body

    @app.post("/safety/check", response_model=CheckResponse)
    def safety_check(req: CheckRequest) -> CheckResponse:
        """메시지의 위기 신호 여부와 도움 기관 정보를 돌려준다."""
        result = detect_crisis(req.message)
        return CheckResponse(
            is_crisis=result.is_crisis,
            matched=result.matched,
            help_lines=result.help_lines,
        )

    @app.get("/flags")
    def get_flags(
        user_id: str = Query(..., min_length=1, max_length=64),
        groups: str = Query("", max_length=200),
    ):
        """사용자 기준 플래그·실험 변형. 웹이 화면을 그리기 전에 호출한다."""
        group_list = [g for g in groups.split(",") if g]
        return features.snapshot(user_id, group_list)

    @app.post("/events", status_code=201)
    def post_event(evt: EventIn):
        """사용자 행동 이벤트 기록 (노출·클릭 등). 변형이 서버 할당과 다르면 400."""
        try:
            return store.record(evt.model_dump())
        except EventValidationError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/events/export")
    def export_events(limit: int = Query(5000, ge=1, le=5000)):
        """수집된 이벤트(익명 ID만 포함) — 실험 데이터 수집 워크플로우가 가져간다."""
        events = store.export()[-limit:]
        return {"count": len(events), "events": events}

    @app.get("/experiments/{name}/summary")
    def experiment_summary(name: str):
        """실험 변형별 노출·전환 고유 사용자 수와 전환율."""
        metrics = features.experiment_metrics(name)
        if metrics is None:
            raise HTTPException(status_code=404, detail="실험이 아닙니다")
        return {
            "experiment": name,
            "metrics": metrics,
            "variants": store.summary(name, metrics["exposure"], metrics["conversion"]),
            "event_counts": store.counts(),
        }

    return app


app = create_app()
