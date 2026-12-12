# 11주차: Feature Flag · A/B 테스트 · Canary 단계적 출시

> 프로젝트: 마으미(AI 마음 돌봄) 고도화 · PR [#29](https://github.com/hwsseo/ossproject/pull/29)

## ✅ 요구사항 체크

| 요구사항 | 구현 | 위치 |
|---|---|---|
| Feature Flag **3개 이상** | 5개: `crisis_ui_v2`(실험), `self_care_tips`(출시), `daily_checkin`(권한), `maintenance_banner`·`chaos_health_fail`(운영) | [config/flags.json](../../config/flags.json) |
| **환경 변수**별 토글 | `FF_<플래그>=on/off` 강제(킬 스위치) + 플래그마다 `envs`(development/production) 제한 | [evaluator.py](../../server/features/evaluator.py) · 사진 5 |
| **대상 사용자**별 토글 | `allow_users` · `allow_groups`(예: beta) · 해시 기반 `rollout` 퍼센트 | 사진 3·4 |
| A/B 테스트 **2개 변형** | `crisis_ui_v2`: control(번호 목록) vs treatment(공감 문구 + 큰 109 전화 버튼) | [crisis.js](../../web/js/crisis.js) · 사진 1·2 |
| 사용자 **일관 할당** | FNV-1a 32bit 해시(`salt:user_id` → 0~9999 버킷). 서버(Python)와 웹(JS)이 같은 결과를 내는지 공용 벡터로 테스트 | [hashing.py](../../server/features/hashing.py) · [flags.js](../../web/js/flags.js) · [hash-vectors.json](../../config/hash-vectors.json) |
| **이벤트 추적** | `page_view`·`check_submit`·`exposure`·`help_click` 등 → `POST /events` (서버가 변형을 다시 계산해 조작된 이벤트 거부) → `GET /experiments/{name}/summary` | [events.py](../../server/events.py) · [tracker.js](../../web/js/tracker.js) · 사진 6 |
| (선택) **Canary** 1%→10%→50%→100% | gh-pages 의 `flags.json` 만 바꿔 서버 재배포 없이 단계 확대 → 서버 반영 확인 → 헬스 게이트(표본 ≥6, 오류율 ≤20%, p95 ≤3000ms) | [canary-rollout.yml](../../.github/workflows/canary-rollout.yml) · [canary_rollout.py](../../scripts/canary_rollout.py) · [rollout.json](../../config/rollout.json) |
| (선택) **헬스체크 자동 롤백** | 게이트 실패 → 직전 단계로 자동 롤백 + `rollout-incident` 이슈 생성. `chaos_health_fail` 플래그로 장애 주입 테스트 | 사진 7·8 |

## 📁 제출물

| 항목 | 링크 |
|---|---|
| 플래그 코드 | [server/features/](../../server/features/) · [web/js/flags.js](../../web/js/flags.js) · [server/main.py](../../server/main.py) (`/flags`, `/events`, `/experiments/*/summary`) |
| 플래그 설정 | [config/flags.json](../../config/flags.json) |
| 실험 로그 | [experiments/crisis-ui-v2/report.md](../../experiments/crisis-ui-v2/report.md) · [data/](../../experiments/crisis-ui-v2/data/) (13주차에서 2주 분석) |
| 롤아웃 설정 | [config/rollout.json](../../config/rollout.json) · [canary-rollout.yml](../../.github/workflows/canary-rollout.yml) |
| 롤아웃 기록 | [experiments/rollout-log.md](../../experiments/rollout-log.md) (워크플로우가 자동 추가) · 로컬 재현 로그 [성공](canary-local-success.log) / [롤백](canary-local-rollback.log) |
| 테스트 | [tests/features/](../../tests/features/) · [tests/test_api_features.py](../../tests/test_api_features.py) |

## ☁️ 운영 환경 Canary 실행 (GitHub Actions → GitHub Pages `flags.json` → Render 서버)

| 실행 | 결과 | 링크 |
|---|---|---|
| 정상 롤아웃 | ✅ 1% → 10% → 50% → 100% 모든 단계 헬스 게이트 통과 (p95 285~770ms) | [실행 로그](https://github.com/hwsseo/ossproject/actions/runs/49026020862) |
| 50% 단계 장애 주입 | ❌ 503 · 오류율 100% → 게이트 실패 → **10%로 자동 롤백** → 정상 복구 · 사고 이슈 자동 생성 | [실행 로그](https://github.com/hwsseo/ossproject/actions/runs/49027189615) · [rollout-incident 이슈](https://github.com/hwsseo/ossproject/issues?q=label%3Arollout-incident) |
| (참고) 첫 장애 주입 시도 | 1% 단계에서 Pages 반영이 240초를 넘어 게이트 실패 → 0%로 롤백. 의도한 시나리오는 아니었지만 "반영 지연도 실패로 보고 되돌린다"는 안전장치가 동작한 사례 | [실행 로그](https://github.com/hwsseo/ossproject/actions/runs/49026488396) |

전체 기록: [experiments/rollout-log.md](../../experiments/rollout-log.md)

## 플래그 평가 순서

```
FF_<FLAG> 환경 변수 강제  >  enabled=false  >  envs(환경 제한)  >  allow_users / allow_groups  >  rollout % (해시 버킷)
```

QA는 `?as=qa-control` / `?as=qa-treatment` 로 변형을 고정해 확인할 수 있습니다 (`force_variants`).

## 📸 캡처

| 사진 | 내용 |
|---|---|
| [1.png](1.png) | A(control): 기존 번호 목록 화면 (`?as=qa-control`) |
| [2.png](2.png) | B(treatment): 공감 문구 + 큰 "📞 지금 109에 전화하기" 버튼, 하단에 `실험 crisis_ui_v2: treatment` |
| [3.png](3.png) | 일반 사용자: `daily_checkin` 꺼짐, 해시로 `control` 할당 |
| [4.png](4.png) | 같은 사용자 + `beta` 그룹: `daily_checkin` 켜짐 (`target_group`) |
| [5.png](5.png) | 환경 변수 `FF_CRISIS_UI_V2=off`, `FF_SELF_CARE_TIPS=on` → 이유 `override` (킬 스위치) |
| [6.png](6.png) | 실험 집계 API: 변형별 노출·전환 고유 사용자 수와 전환율 |
| [7.png](7.png) | Canary 1→10→50→100% 단계마다 서버 반영 확인 + 헬스 게이트 통과 |
| [8.png](8.png) | 50% 단계 장애 주입 → 오류율 100% → 게이트 실패 → 10%로 자동 롤백, 정상 복구 |

> 사진 3~8은 서버를 로컬에서 실행해 찍었습니다. 사진 7·8의 Canary 는 같은 구조를 로컬에 재현한 것이고, 운영 실행은 위 '운영 환경 Canary 실행' 표에 있습니다.
