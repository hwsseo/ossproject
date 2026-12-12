# 12주차: 단위 테스트 80%+ · TDD · E2E · 레거시 테스트 보강

> 프로젝트: 마으미(AI 마음 돌봄) 고도화 · PR [#29](https://github.com/hwsseo/ossproject/pull/29)

## ✅ 요구사항 체크

| 요구사항 | 결과 | 위치 |
|---|---|---|
| 단위 테스트 커버리지 **80% 이상** | 서버(pytest) **98%** · 웹(Jest) Lines **99.6%** / Statements 97.0% / Branches 85.5% / Functions 96.1% | 사진 1·2·3 |
| **CI 자동 실행** | `test-coverage.yml`: PR·push 마다 pytest `--cov-fail-under=80`, Jest 커버리지 기준(80%) 미달 시 실패 | [test-coverage.yml](../../.github/workflows/test-coverage.yml) |
| **TDD Red-Green-Refactor**로 핵심 기능 **5개 이상** | 6개: 해시 버킷팅 → 플래그 평가 엔진 → A/B 변형 할당 → 이벤트 추적·집계 → 원격 설정 로더 → Canary 헬스 게이트 | [docs/tdd-log.md](../../docs/tdd-log.md) |
| (선택) **Playwright E2E** + 실패 시 스크린샷 아티팩트 | 서버·웹을 띄워 실제 사용자 흐름 검증. `screenshot: only-on-failure`, `trace: retain-on-failure`, 실패 시 `test-results` 업로드 | [e2e.yml](../../.github/workflows/e2e.yml) · [maeumi.spec.js](../../web/e2e/maeumi.spec.js) · 사진 4 |
| (선택) **레거시 코드 테스트 보강 → 리팩터링** | 테스트 0개였던 `web/app.js`(170줄)에 특성화 테스트 10개 → 리팩터링 전/후 모두 10/10 통과 → 모듈 4개로 분리 | [docs/refactoring-log.md](../../docs/refactoring-log.md) · [legacy.characterization.test.js](../../web/__tests__/legacy.characterization.test.js) |

## 🔴🟢🔵 TDD 기록 방법

`scripts/tdd_step.sh <red|green|refactor> "<기능>"` 이 테스트를 **실제로 실행**하고, 결과를 [tdd-log.md](../../docs/tdd-log.md) 에 한 줄 추가한 뒤 🔴/🟢/🔵 접두어로 커밋합니다. RED 단계에서 테스트가 통과해 버리면 기록을 거부합니다. 커밋 순서는 [PR #29 커밋 목록](https://github.com/hwsseo/ossproject/pull/29/commits)에서 볼 수 있습니다.

| 기능 | 테스트 |
|---|---|
| 1. 해시 버킷팅 | [test_hashing.py](../../tests/features/test_hashing.py) |
| 2. 플래그 평가 엔진 | [test_evaluator.py](../../tests/features/test_evaluator.py) |
| 3. A/B 변형 할당 | [test_experiments.py](../../tests/features/test_experiments.py) |
| 4. 이벤트 추적·집계 | [test_events.py](../../tests/features/test_events.py) |
| 5. 원격 설정 로더 | [test_config_loader.py](../../tests/features/test_config_loader.py) |
| 6. Canary 헬스 게이트 | [test_canary.py](../../tests/features/test_canary.py) |

## 🔗 CI 결과

| 실행 | 결과 | 링크 |
|---|---|---|
| 🔴 RED 커밋 `3fafe44` (기능 2, 구현 전 테스트만 push) | ❌ 테스트 실패 (의도) | [CI Basic](https://github.com/hwsseo/ossproject/actions/runs/49022243544) · [CI Optimized](https://github.com/hwsseo/ossproject/actions/runs/49022243550) |
| 🟢 GREEN 커밋 `ddcd0f0` | ✅ 통과 | [CI Basic](https://github.com/hwsseo/ossproject/actions/runs/49022423934) · [CI Optimized](https://github.com/hwsseo/ossproject/actions/runs/49022423995) |
| 최종 `08cfc92`: 커버리지 | ✅ pytest 98%, Jest 기준 통과 | [Test Coverage](https://github.com/hwsseo/ossproject/actions/runs/49022877551) |
| 최종 `08cfc92`: E2E | ✅ Playwright 통과 | [E2E](https://github.com/hwsseo/ossproject/actions/runs/49022877469) |

## 📁 테스트 코드

| 구분 | 위치 |
|---|---|
| 서버 단위·통합 | [tests/](../../tests/) (pytest, 162개 + 13주차 페르소나 시나리오) |
| 웹 단위 | [web/__tests__/](../../web/__tests__/) (Jest + jsdom, 53개) · 설정 [web/package.json](../../web/package.json) |
| E2E | [web/e2e/](../../web/e2e/) · [playwright.config.js](../../web/playwright.config.js) |

## 📸 캡처

| 사진 | 내용 |
|---|---|
| [1.png](1.png) | pytest 커버리지: 파일별 98% (TOTAL 417줄 중 10줄 미실행) |
| [2.png](2.png) | pytest HTML 커버리지 보고서 |
| [3.png](3.png) | Jest(istanbul) 커버리지: Statements 97.01%, Branches 85.52%, Functions 96.1%, Lines 99.63% |
| [4.png](4.png) | Playwright 가 실패 시점에 자동 저장한 스크린샷 (`E2E_FORCE_FAIL=1` 로 일부러 실패시켜 확인) |
