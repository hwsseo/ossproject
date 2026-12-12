#!/usr/bin/env bash
# ─────────────────────────────────────────────────────────────
# TDD 한 단계 기록: 테스트를 돌리고 결과를 docs/tdd-log.md 에 남긴 뒤 커밋한다.
#   사용법: bash scripts/tdd_step.sh <RED|GREEN|REFACTOR> "<기능 이름>" "<커밋 메시지>" [pytest 대상]
#   RED   단계는 테스트가 실패해야 정상, GREEN/REFACTOR 는 통과해야 정상
# ─────────────────────────────────────────────────────────────
set -uo pipefail
PHASE="$1"; FEATURE="$2"; MSG="$3"; TARGET="${4:-tests}"
PY="${PYTHON:-python}"
OUT=$($PY -m pytest -q -p no:cacheprovider "$TARGET" 2>&1 | tail -1)
RC=${PIPESTATUS[0]}
case "$PHASE" in
  RED)   [ "$RC" -ne 0 ] && OK="✅ 의도대로 실패" || OK="⚠️ 실패해야 하는데 통과" ;;
  *)     [ "$RC" -eq 0 ] && OK="✅ 통과" || OK="❌ 실패" ;;
esac
ICON=$([ "$PHASE" = RED ] && echo 🔴 || ([ "$PHASE" = GREEN ] && echo 🟢 || echo 🔵))
printf '| %s | %s %s | %s | `%s` | %s |\n' "$(date '+%H:%M')" "$ICON" "$PHASE" "$FEATURE" "$OUT" "$OK" >> docs/tdd-log.md
git add -A
git commit -qm "$(printf '%s %s: %s\n\n테스트 결과: %s\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01Lm5SvLGaSs1yV6T8NZf3Du' "$ICON" "$PHASE" "$MSG" "$OUT")"
echo "$ICON $PHASE | $FEATURE | $OUT | $OK"
