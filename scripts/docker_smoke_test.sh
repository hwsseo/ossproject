#!/usr/bin/env bash
# ─────────────────────────────────────────────────────────────
# Docker 이미지 로컬 실행 검증
#   사용법:
#     bash scripts/docker_smoke_test.sh                       # 로컬에서 빌드 후 검증
#     bash scripts/docker_smoke_test.sh ghcr.io/hwsseo/ossproject:latest   # GHCR 이미지 검증
#     SKIP_PULL=1 bash scripts/docker_smoke_test.sh my-image:tag           # 이미 로컬에 있는 이미지 검증
# ─────────────────────────────────────────────────────────────
set -euo pipefail

IMAGE="${1:-maeumi-api:local}"
NAME="maeumi-smoke-$$"
PORT="${PORT:-8000}"

if [ "$IMAGE" = "maeumi-api:local" ]; then
  echo "🔨 로컬 이미지 빌드: $IMAGE"
  docker build -t "$IMAGE" --build-arg APP_VERSION=local .
elif [ "${SKIP_PULL:-0}" != "1" ]; then
  echo "📥 이미지 받기: $IMAGE"
  docker pull "$IMAGE"
fi

cleanup() { docker rm -f "$NAME" >/dev/null 2>&1 || true; }
trap cleanup EXIT

echo "▶️  컨테이너 실행 (포트 $PORT)"
docker run -d --name "$NAME" -p "$PORT:8000" "$IMAGE" >/dev/null

echo "⏳ 서버 준비 대기..."
for i in $(seq 1 30); do
  if curl -fsS "http://localhost:$PORT/health" >/dev/null 2>&1; then break; fi
  sleep 1
  if [ "$i" = 30 ]; then echo "❌ 30초 안에 서버가 뜨지 않았습니다"; docker logs "$NAME"; exit 1; fi
done

echo "✅ GET /health"
curl -fsS "http://localhost:$PORT/health"; echo

echo "✅ POST /safety/check (위기 메시지)"
BODY=$(curl -fsS -X POST "http://localhost:$PORT/safety/check" \
  -H 'Content-Type: application/json' -d '{"message":"죽고 싶어"}')
echo "$BODY"
echo "$BODY" | grep -q '"is_crisis":true' || { echo "❌ 위기 감지 실패"; exit 1; }

echo "✅ POST /safety/check (일반 메시지)"
BODY=$(curl -fsS -X POST "http://localhost:$PORT/safety/check" \
  -H 'Content-Type: application/json' -d '{"message":"오늘 기분 좋아"}')
echo "$BODY"
echo "$BODY" | grep -q '"is_crisis":false' || { echo "❌ 일반 메시지 오판"; exit 1; }

echo "👤 실행 사용자: $(docker exec "$NAME" whoami)"
echo "🎉 스모크 테스트 통과: $IMAGE"
