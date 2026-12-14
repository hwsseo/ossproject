# 📊 DORA 주간 보고서 — 2026년 51주차

> 기간: 2026-12-14 ~ 2026-12-20 · 생성: 2026-12-15 05:44 KST · 계산 범위: 최근 30일 · 자동 생성 (GitHub Actions)

![DORA dashboard](../metrics/dora-dashboard.png)

## 1. 핵심 지표

| 지표 | 값 | 성과 등급 | 지난 측정 대비 |
|---|---|---|---|
| 🚀 배포 빈도 (Deployment Frequency) | **8.1회 / 주** | 🟢 Elite | ▲ 0.2회 (개선) |
| ⏱️ 변경 리드타임 (Lead Time for Changes) | **17 min** (중앙값) | 🟢 Elite | ▼ 0.0h (개선) |
| 💥 변경 실패율 (Change Failure Rate) | **0.0%** | 🟢 Elite | 변화 없음 |
| 🛠️ 평균 복구 시간 (MTTR) | **N/A** | ⚪ N/A | — |

- 전체 배포 **34회** (성공 34 · 실패 0), 복구 0회

## 2. 이번 주 배포 기록

| # | 완료 시각 (KST) | 결과 | 커밋 | 리드타임 |
|---|---|---|---|---|
| [41](https://github.com/hwsseo/ossproject/actions/runs/49388295433) | 12-15 05:44 | ✅ 성공 | `e651793` feat(web): 메인 탭 아이콘을 직접 준비한 그림으로 교체 | 2 min |
| [40](https://github.com/hwsseo/ossproject/actions/runs/49387277623) | 12-15 05:38 | ✅ 성공 | `a3cd8a5` refactor(web): 상단 안내 문장·버튼, 위기 체험 설명 문장 제거 | 5 min |
| [39](https://github.com/hwsseo/ossproject/actions/runs/49385305640) | 12-15 05:29 | ✅ 성공 | `6704a63` feat(web): 첫 화면 인트로 — 마으미 인사 3문장 후 회원가입 창 | 7.8 h |
| [38](https://github.com/hwsseo/ossproject/actions/runs/49146827868) | 12-14 03:26 | ✅ 성공 | `2c3c5af` fix(web): 배포 직후 예전 CSS·JS 캐시가 섞이지 않게 버전 쿼리 추가 | 1 min |
| [37](https://github.com/hwsseo/ossproject/actions/runs/49146635472) | 12-14 03:24 | ✅ 성공 | `557ccc0` feat(web): 위기 신호 감지를 세 번째 탭으로, 메인 탭을 동그라미 버튼으로 | 2 min |
| [36](https://github.com/hwsseo/ossproject/actions/runs/49146019891) | 12-14 03:19 | ✅ 성공 | `0fca776` feat(web): 메인 화면을 마음 대화 / 그림일기·글 일기 탭으로 개편 | 3 min |
| [35](https://github.com/hwsseo/ossproject/actions/runs/49145301250) | 12-14 03:12 | ✅ 성공 | `46bfd5e` feat(web): 마으미 캐릭터 이미지를 피부색 적용 버전 12종으로 교체 | 2 min |
| [34](https://github.com/hwsseo/ossproject/actions/runs/49144748436) | 12-14 03:07 | ✅ 성공 | `adff82c` feat(web): 그림일기·글 일기, 로그인 화면, 분홍 테마 | 6 min |
| [33](https://github.com/hwsseo/ossproject/actions/runs/49143387692) | 12-14 02:54 | ✅ 성공 | `2d62ed2` feat(web): 대화 감정에 맞춰 마으미 캐릭터 표정·말풍선 변경 | 2 min |
| [32](https://github.com/hwsseo/ossproject/actions/runs/49142822387) | 12-14 02:49 | ✅ 성공 | `09f18e7` feat(web): 마으미 캐릭터 감정 표현 이미지 12종 추가 | 20.5 h |

## 3. 해석 및 다음 주 액션

- 모든 지표가 양호합니다 → 현재 흐름을 유지하며 기능 개발 속도를 높이기

---
<sub>이 보고서는 `scripts/dora_metrics.py`가 Deploy 워크플로우 기록을 분석해 자동으로 생성했습니다.</sub>
