# 13주차: 사용자 시나리오 평가 · LLM 페르소나 피드백 · 2주 A/B 실험 · Pivot/Persevere

> 프로젝트: 마으미(AI 마음 돌봄) 고도화 · PR [#37](https://github.com/hwsseo/ossproject/pull/37) · 실험 이슈 [#30](https://github.com/hwsseo/ossproject/issues/30)
>
> ⚠️ 페르소나·피드백·시뮬레이션 사용자는 모두 **LLM(Claude)이 생성한 가상 데이터**이며 문서마다 그렇게 표시했습니다. 실제 수집 데이터는 따로 저장·표시합니다.

## ✅ 요구사항 체크

| 요구사항 | 결과 | 위치 |
|---|---|---|
| 사용자 시나리오 기반 **코드 생성** | 페르소나 문장 40개·사용자 여정 10개 → pytest 시나리오 테스트 자동 생성 (CI 에서 매번 실행) | [generate_persona_scenarios.py](../../scripts/generate_persona_scenarios.py) → [test_persona_scenarios.py](../../tests/scenarios/test_persona_scenarios.py) |
| 시나리오 기반 **평가** | 위기 감지 재현율 **67%**, 정밀도 **86%**. 놓친 간접 표현 6건·오탐 2건은 `xfail(strict)` 로 기록 | [scenario-evaluation.md](../../experiments/personas/scenario-evaluation.md) |
| **10명 이상** 사용자 피드백 (LLM 페르소나, **서로 다른 패턴**) | 20대 재수생 ~ 70대 사별 노인. 디지털 친숙도(very_low~high), 위험 수준, 표현 방식(단답·이모지·맞춤법 오류·전문 용어)이 모두 다름. B 선호 8명, 평균 2.3점 → 3.8점 | [personas.json](../../experiments/personas/personas.json) · [feedback.json](../../experiments/personas/feedback.json) · [feedback-summary.md](../../experiments/personas/feedback-summary.md) |
| Feature Flag A/B **2주 운영**, 핵심 지표 변화 측정 | 2026-11-30 ~ 12-13 (14일). 노출 사용자 중 109 클릭 비율: A 15.6% → B 23.3%, **+7.7%p** (95% CI +4.1 ~ +11.3%p, p < 0.001), SRM 정상 | [report.md](../../experiments/crisis-ui-v2/report.md) · [results.json](../../experiments/crisis-ui-v2/results.json) |
| 시뮬레이션 + 실제 수집 병행 | 시뮬레이션은 앱과 같은 `assign()` 사용(seed 고정, 재현 가능). 운영 서버 이벤트는 매일 저장소로 수집 | [simulate_ab.py](../../scripts/simulate_ab.py) · [collect_events.py](../../scripts/collect_events.py) · [data/](../../experiments/crisis-ui-v2/data/) |
| (선택) GitHub **Issues / Actions** 자동화: 실험 백로그 · 지표 수집 · 주간 보고 | 백로그 이슈 6개(라벨 `experiment`) · 매일 수집 워크플로우 · 매주 월요일 보고 이슈 자동 생성 | [이슈 목록](https://github.com/hwsseo/ossproject/issues?q=label%3Aexperiment) · [experiment-collect.yml](../../.github/workflows/experiment-collect.yml) · [weekly-experiment-report.yml](../../.github/workflows/weekly-experiment-report.yml) |
| (선택) **Pivot or Persevere** 결정 문서화 | ✅ **Persevere**: 미리 정한 기준 5개 모두 충족. 한계(시뮬레이션 기반)와 다음 실험 기록 | [decision.md](../../experiments/crisis-ui-v2/decision.md) |

## 🧪 실험 백로그 (페르소나 피드백에서 도출)

| 이슈 | 내용 | 근거 페르소나 |
|---|---|---|
| [#31](https://github.com/hwsseo/ossproject/issues/31) E3 | 간접 위기 표현 감지 보강 (xfail 6건 통과가 완료 조건) | P01, P03, P04, P07, P09 |
| [#32](https://github.com/hwsseo/ossproject/issues/32) E1 | 문자 상담 버튼 A/B | P01, P05, P06, P09 |
| [#33](https://github.com/hwsseo/ossproject/issues/33) E2 | '익명·무료·24시간' 문구 A/B | P09 |
| [#34](https://github.com/hwsseo/ossproject/issues/34) E4 | 위기 강도별 화면 + 오탐 신고 | P02, P08 |
| [#35](https://github.com/hwsseo/ossproject/issues/35) E5 | 큰 글씨·음성 안내 | P04, P07 |
| [#36](https://github.com/hwsseo/ossproject/issues/36) E6 | 상황별 기관 추천 | P06, P10 |

## 📁 제출물

| 항목 | 링크 |
|---|---|
| 실험 문서 | [experiments/README.md](../../experiments/README.md) · [report.md](../../experiments/crisis-ui-v2/report.md) |
| 데이터 | [simulated-events.jsonl](../../experiments/crisis-ui-v2/data/simulated-events.jsonl) (34,808개) · [simulation-meta.json](../../experiments/crisis-ui-v2/data/simulation-meta.json) · [real/](../../experiments/crisis-ui-v2/data/) (매일 자동 수집) · [results.json](../../experiments/crisis-ui-v2/results.json) |
| 결정 기록 | [decision.md](../../experiments/crisis-ui-v2/decision.md) · 이슈 [#30](https://github.com/hwsseo/ossproject/issues/30) |
| 분석 코드 | [analyze_ab.py](../../scripts/analyze_ab.py) (z-검정, 95% CI, SRM, 1·2주차, 세그먼트) · 테스트 [test_ab_analysis.py](../../tests/experiments/test_ab_analysis.py) |

## 📸 캡처

| 사진 | 내용 |
|---|---|
| [1.png](1.png) | 일별 전환율: 14일 중 13일 B가 A보다 높음 (12-09 하루만 역전, 1주차/2주차 구분선) |
| [2.png](2.png) | 페르소나 세그먼트별 효과 + 95% 신뢰구간: 실직 50대(P04)·사별한 70대(P07)에서 효과가 가장 큼 |

## 결론 한 줄

공감 문구와 하나의 큰 행동 버튼이라는 방향을 **유지(Persevere)** 하고, B를 Canary 로 단계적 출시합니다. 그다음 실험으로는 놓친 간접 표현을 잡는 **E3**과, 전화를 할 수 없는 사용자를 위한 **E1**을 진행합니다.
