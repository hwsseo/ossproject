# ─────────────────────────────────────────────────────────────
# 마으미 API 서버 이미지 (FastAPI + uvicorn)
#   빌드:  docker build -t maeumi-api .
#   실행:  docker run --rm -p 8000:8000 maeumi-api
#   확인:  curl http://localhost:8000/health
# ─────────────────────────────────────────────────────────────
FROM python:3.12-slim

ARG APP_VERSION=dev
ARG GIT_SHA=local
ENV APP_VERSION=${APP_VERSION} \
    GIT_SHA=${GIT_SHA} \
    PORT=8000 \
    MAEUMI_ENV=production \
    FLAGS_URL=https://hwsseo.github.io/ossproject/flags.json \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

LABEL org.opencontainers.image.source="https://github.com/hwsseo/ossproject" \
      org.opencontainers.image.description="Maeumi API server" \
      org.opencontainers.image.licenses="MIT"

WORKDIR /app

# 의존성 먼저 설치 → 코드만 바뀌면 이 레이어는 캐시 재사용
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY server ./server
COPY config ./config

# root 가 아닌 사용자로 실행 (보안)
RUN useradd --create-home --uid 10001 appuser
USER appuser

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
  CMD python -c "import os,urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:%s/health' % os.environ.get('PORT','8000')).status == 200 else 1)"

# 클라우드(Render 등)는 PORT 환경변수로 포트를 지정하므로 그 값을 따른다 (기본 8000)
CMD ["sh", "-c", "exec uvicorn server.main:app --host 0.0.0.0 --port ${PORT}"]
