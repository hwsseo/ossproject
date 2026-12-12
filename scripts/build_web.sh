#!/usr/bin/env bash
# ─────────────────────────────────────────────────────────────
# 웹 데모 빌드: web/ 을 dist/ 로 복사하고 환경별 config.js 를 만든다.
#   사용법: bash scripts/build_web.sh <출력폴더> <env> [pr번호]
#   env  : production | preview | local
#   API 주소는 MAEUMI_API_URL, 커밋은 BUILD_COMMIT(없으면 GITHUB_SHA) 환경변수로 받는다
# ─────────────────────────────────────────────────────────────
set -euo pipefail

OUT="${1:-dist}"
ENV_NAME="${2:-local}"
PR="${3:-}"
COMMIT="${BUILD_COMMIT:-${GITHUB_SHA:-$(git rev-parse HEAD 2>/dev/null || echo local)}}"
API="${MAEUMI_API_URL:-}"

rm -rf "$OUT"
mkdir -p "$OUT"
cp web/index.html web/style.css web/app.js "$OUT/"
mkdir -p "$OUT/js" && cp web/js/*.js "$OUT/js/"
# 브라우저가 서버 없이도 같은 규칙으로 플래그를 계산할 수 있게 설정 파일도 함께 배포
cp config/flags.json "$OUT/flags.json"

cat > "$OUT/config.js" <<EOF
window.MAEUMI_CONFIG = {
  apiBase: "${API}",
  env: "${ENV_NAME}",
  pr: "${PR}",
  commit: "${COMMIT}",
  builtAt: "$(date -u +%FT%TZ)"
};
EOF

# 최소 검사: 필요한 파일이 모두 있는지
for f in index.html style.css app.js config.js flags.json js/flags.js js/identity.js js/tracker.js js/crisis.js; do
  test -s "$OUT/$f" || { echo "❌ $f 없음"; exit 1; }
done
echo "✅ 웹 빌드 완료 → $OUT (env=$ENV_NAME, api=${API:-없음}, commit=${COMMIT:0:7})"
