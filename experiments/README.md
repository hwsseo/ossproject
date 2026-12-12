# 🧪 실험 (Experiments)

| 폴더 / 파일 | 내용 |
|---|---|
| [`crisis-ui-v2/`](crisis-ui-v2/) | 실험 #1: 위기 화면 A/B (2주). [보고서](crisis-ui-v2/report.md) · [결정 기록](crisis-ui-v2/decision.md) · [결과 JSON](crisis-ui-v2/results.json) · [데이터](crisis-ui-v2/data/) |
| [`personas/`](personas/) | LLM 페르소나 10명 · [시나리오 평가](personas/scenario-evaluation.md) · [피드백 요약](personas/feedback-summary.md) |
| [`rollout-log.md`](rollout-log.md) | Canary 단계적 출시 기록 (11주차, `canary-rollout.yml` 이 자동 추가) |

## 파이프라인

```
personas.json ──▶ generate_persona_scenarios.py ──▶ tests/scenarios/ (CI)
      │                └▶ evaluate_personas.py ──▶ scenario-evaluation.md
      ▼
simulate_ab.py (assign() 그대로 사용) ─┐
운영 서버 /events/export ─ collect_events.py ─┤──▶ analyze_ab.py ──▶ report.md · charts · results.json
   (experiment-collect.yml, 매일)          ┘            └▶ weekly-experiment-report.yml (매주 이슈)
```

## 다시 실행하기

```bash
python scripts/generate_persona_scenarios.py   # 시나리오 테스트 생성
python scripts/evaluate_personas.py            # 감지기 평가
python scripts/simulate_ab.py                  # 14일 시뮬레이션 (seed 고정 → 같은 결과)
python scripts/analyze_ab.py                   # 분석·차트·보고서
```

> ⚠️ 페르소나·피드백·시뮬레이션 사용자는 모두 LLM 이 만든 가상 데이터다. 실제 수집 데이터는 `crisis-ui-v2/data/real/` 에만 있다.
