# 🚦 Canary 롤아웃 로그

`.github/workflows/canary-rollout.yml` 이 실행될 때마다 자동으로 아래에 기록한다.
계획: [config/rollout.json](../config/rollout.json) — 1% → 10% → 50% → 100%, 단계마다 헬스 게이트(표본 ≥6, 오류율 ≤20%, p95 ≤3000ms).
실패 시 직전 정상 단계로 자동 롤백하고 `rollout-incident` 이슈를 만든다.
