# 🧪 TDD 로그 — Feature Flag · A/B 테스트 엔진

Red(실패하는 테스트 먼저) → Green(통과하는 최소 구현) → Refactor(동작 유지하며 구조 개선) 순서로
핵심 기능을 하나씩 만들었다. 각 줄은 `scripts/tdd_step.sh`가 테스트를 실제로 실행한 결과를 자동 기록한 것이고,
같은 내용이 커밋 메시지(🔴/🟢/🔵 접두어)에도 남아 있다.

| 시각 | 단계 | 기능 | pytest 결과 | 판정 |
|---|---|---|---|---|
| 05:12 | 🔴 RED | 1. 해시 버킷팅 | `1 error in 0.10s` | ✅ 의도대로 실패 |
| 05:12 | 🟢 GREEN | 1. 해시 버킷팅 | `11 passed in 0.05s` | ✅ 통과 |
| 05:12 | 🔵 REFACTOR | 1. 해시 버킷팅 | `11 passed in 0.05s` | ✅ 통과 |
| 05:13 | 🔴 RED | 2. 플래그 평가 엔진 | `1 error in 0.08s` | ✅ 의도대로 실패 |
| 05:13 | 🟢 GREEN | 2. 플래그 평가 엔진 | `18 passed in 0.11s` | ✅ 통과 |
| 05:13 | 🔵 REFACTOR | 2. 플래그 평가 엔진 | `18 passed in 0.14s` | ✅ 통과 |
| 05:14 | 🔴 RED | 3. A/B 변형 할당 | `1 error in 0.08s` | ✅ 의도대로 실패 |
| 05:14 | 🟢 GREEN | 3. A/B 변형 할당 | `13 passed in 0.44s` | ✅ 통과 |
| 05:14 | 🔵 REFACTOR | 3. A/B 변형 할당 | `13 passed in 0.30s` | ✅ 통과 |
| 05:14 | 🔴 RED | 4. 이벤트 추적·집계 | `1 error in 0.08s` | ✅ 의도대로 실패 |
| 05:15 | 🟢 GREEN | 4. 이벤트 추적·집계 | `16 passed in 0.03s` | ✅ 통과 |
| 05:15 | 🔵 REFACTOR | 4. 이벤트 추적·집계 | `16 passed in 0.04s` | ✅ 통과 |
| 05:15 | 🔴 RED | 5. 원격 설정 로더 | `1 error in 0.08s` | ✅ 의도대로 실패 |
| 05:16 | 🟢 GREEN | 5. 원격 설정 로더 | `13 passed in 0.04s` | ✅ 통과 |
| 05:16 | 🔵 REFACTOR | 5. 원격 설정 로더 | `13 passed in 0.04s` | ✅ 통과 |
| 05:16 | 🔴 RED | 6. Canary 헬스 게이트 | `1 error in 0.07s` | ✅ 의도대로 실패 |
| 05:16 | 🟢 GREEN | 6. Canary 헬스 게이트 | `8 passed in 0.01s` | ✅ 통과 |
| 05:17 | 🔵 REFACTOR | 6. Canary 헬스 게이트 | `8 passed in 0.01s` | ✅ 통과 |
