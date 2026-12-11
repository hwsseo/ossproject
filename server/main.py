"""마으미 FastAPI 서버 진입점.

Docker 이미지가 실행하는 앱이다.
    uvicorn server.main:app --host 0.0.0.0 --port 8000
"""
import os
import time
from typing import Dict, List

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from server.safety import detect_crisis

APP_VERSION = os.getenv("APP_VERSION", "dev")
GIT_SHA = os.getenv("GIT_SHA", "local")
STARTED_AT = time.time()

# 웹 데모(GitHub Pages)와 로컬 개발 서버에서 API 를 호출할 수 있게 허용한다.
# 쉼표로 구분해 ALLOWED_ORIGINS 환경변수로 바꿀 수 있다.
ALLOWED_ORIGINS = [
    o.strip()
    for o in os.getenv(
        "ALLOWED_ORIGINS",
        "https://hwsseo.github.io,http://localhost:5500,http://127.0.0.1:5500",
    ).split(",")
    if o.strip()
]

app = FastAPI(title="Maeumi API", version=APP_VERSION)
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


class CheckRequest(BaseModel):
    message: str


class CheckResponse(BaseModel):
    is_crisis: bool
    matched: List[str]
    help_lines: Dict[str, str]


@app.get("/health")
def health() -> dict:
    """컨테이너·클라우드 헬스체크용 엔드포인트.

    commit 으로 지금 떠 있는 이미지가 어느 커밋에서 빌드됐는지 확인한다(배포 검증에 사용).
    """
    return {
        "status": "ok",
        "version": APP_VERSION,
        "commit": GIT_SHA,
        "uptime_seconds": int(time.time() - STARTED_AT),
    }


@app.post("/safety/check", response_model=CheckResponse)
def safety_check(req: CheckRequest) -> CheckResponse:
    """메시지의 위기 신호 여부와 도움 기관 정보를 돌려준다."""
    result = detect_crisis(req.message)
    return CheckResponse(
        is_crisis=result.is_crisis,
        matched=result.matched,
        help_lines=result.help_lines,
    )
