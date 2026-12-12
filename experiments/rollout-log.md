# 🚦 Canary 롤아웃 로그

`.github/workflows/canary-rollout.yml` 이 실행될 때마다 자동으로 아래에 기록한다.
계획: [config/rollout.json](../config/rollout.json) — 1% → 10% → 50% → 100%, 단계마다 헬스 게이트(표본 ≥6, 오류율 ≤20%, p95 ≤3000ms).
실패 시 직전 정상 단계로 자동 롤백하고 `rollout-incident` 이슈를 만든다.

## 2026-12-13 06:08 — completed (최종 100%, 장애 주입: none)
[실행 로그](https://github.com/hwsseo/ossproject/actions/runs/49026020862)
```
🚦 Canary 시작 — self_care_tips: 현재 0% → 계획 [1, 10, 50, 100]

▶ [2026-12-13 06:04:00] 1% 단계 배포 (flags v3)
   ↳ 서버 반영 확인: flags v3 (HTTP 200)
   ↳ 게이트: 표본 8 · 오류율 0% · p95 753ms → ✅ 통과

▶ [2026-12-13 06:05:00] 10% 단계 배포 (flags v4)
   ↳ 서버 반영 확인: flags v4 (HTTP 200)
   ↳ 게이트: 표본 8 · 오류율 0% · p95 770ms → ✅ 통과

▶ [2026-12-13 06:06:00] 50% 단계 배포 (flags v5)
   ↳ 서버 반영 확인: flags v5 (HTTP 200)
   ↳ 게이트: 표본 8 · 오류율 0% · p95 285ms → ✅ 통과

▶ [2026-12-13 06:07:09] 100% 단계 배포 (flags v6)
   ↳ 서버 반영 확인: flags v6 (HTTP 200)
   ↳ 게이트: 표본 8 · 오류율 0% · p95 720ms → ✅ 통과

🎉 [2026-12-13 06:08:08] 롤아웃 완료 — self_care_tips 100%
```
