"""마으미 FastAPI 서버 진입점.

Docker 이미지가 실행하는 앱이다.
    uvicorn server.main:app --host 0.0.0.0 --port 8000
"""
import os
from typing import Dict, List

from fastapi import FastAPI
from pydantic import BaseModel

from server.safety import detect_crisis

APP_VERSION = os.getenv("APP_VERSION", "dev")

app = FastAPI(title="Maeumi API", version=APP_VERSION)


class CheckRequest(BaseModel):
    message: str


class CheckResponse(BaseModel):
    is_crisis: bool
    matched: List[str]
    help_lines: Dict[str, str]


@app.get("/health")
def health() -> dict:
    """컨테이너 헬스체크용 엔드포인트."""
    return {"status": "ok", "version": APP_VERSION}


@app.post("/safety/check", response_model=CheckResponse)
def safety_check(req: CheckRequest) -> CheckResponse:
    """메시지의 위기 신호 여부와 도움 기관 정보를 돌려준다."""
    result = detect_crisis(req.message)
    return CheckResponse(
        is_crisis=result.is_crisis,
        matched=result.matched,
        help_lines=result.help_lines,
    )
