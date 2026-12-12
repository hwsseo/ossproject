# 📊 DORA 주간 보고서 — 2026년 50주차

> 기간: 2026-12-07 ~ 2026-12-13 · 생성: 2026-12-13 06:00 KST · 계산 범위: 최근 30일 · 자동 생성 (GitHub Actions)

![DORA dashboard](../metrics/dora-dashboard.png)

## 1. 핵심 지표

| 지표 | 값 | 성과 등급 | 지난 측정 대비 |
|---|---|---|---|
| 🚀 배포 빈도 (Deployment Frequency) | **5.8회 / 주** | 🔵 High | ▲ 0.2회 (개선) |
| ⏱️ 변경 리드타임 (Lead Time for Changes) | **27 min** (중앙값) | 🟢 Elite | ▼ 0.0h (개선) |
| 💥 변경 실패율 (Change Failure Rate) | **0.0%** | 🟢 Elite | 변화 없음 |
| 🛠️ 평균 복구 시간 (MTTR) | **N/A** | ⚪ N/A | — |

- 전체 배포 **23회** (성공 23 · 실패 0), 복구 0회

## 2. 이번 주 배포 기록

| # | 완료 시각 (KST) | 결과 | 커밋 | 리드타임 |
|---|---|---|---|---|
| [30](https://github.com/hwsseo/ossproject/actions/runs/49025629307) | 12-13 06:00 | ✅ 성공 | `6e39605` Merge pull request #37 from hwsseo/exp/week13-ab-experiment | 11 min |
| [29](https://github.com/hwsseo/ossproject/actions/runs/49025598552) | 12-13 06:00 | ✅ 성공 | `f2c5e0d` Merge pull request #29 from hwsseo/feat/feature-flags-tdd | 44 min |
| [28](https://github.com/hwsseo/ossproject/actions/runs/49020031636) | 12-13 05:05 | ✅ 성공 | `059682a` docs: add week10 Render 자동 배포 캡처 | 5 min |
| [27](https://github.com/hwsseo/ossproject/actions/runs/49018868660) | 12-13 04:53 | ✅ 성공 | `6002d8e` docs: add week10 screenshots (Pages 자동 배포·PR 프리뷰·Render 배포·모 | 2 min |
| [26](https://github.com/hwsseo/ossproject/actions/runs/49018510928) | 12-13 04:50 | ✅ 성공 | `9804d76` feat(web): 모바일 테마 색상과 배포 구조 문서 링크 추가 (#28) | 14 min |
| [25](https://github.com/hwsseo/ossproject/actions/runs/49015559533) | 12-13 04:21 | ✅ 성공 | `125c698` fix(web): PR 프리뷰에 PR head 커밋이 표시되도록 BUILD_COMMIT 변수 사용 | 4 min |
| [24](https://github.com/hwsseo/ossproject/actions/runs/49014827602) | 12-13 04:14 | ✅ 성공 | `469a855` feat(web): 마으미 웹 데모와 GitHub Pages 자동 배포·PR 프리뷰 추가 | 11.7 h |
| [23](https://github.com/hwsseo/ossproject/actions/runs/48862747309) | 12-12 04:52 | ✅ 성공 | `815a824` feat(deploy): Render 컨테이너 배포 자동화와 헬스체크·모니터링 추가 | 14 min |
| [22](https://github.com/hwsseo/ossproject/actions/runs/48857750610) | 12-12 04:24 | ✅ 성공 | `39aa134` docs: add week9 screenshots (패키지 배포·Docker·Dependabot·보안 스캔) | 44 min |
| [21](https://github.com/hwsseo/ossproject/actions/runs/48848285140) | 12-12 03:32 | ✅ 성공 | `886ed19` chore(packages): 검증용으로 되돌렸던 prettier를 3.10.2로 복구 | 23 min |
| [20](https://github.com/hwsseo/ossproject/actions/runs/48843997659) | 12-12 03:08 | ✅ 성공 | `7aa142f` test(ci): 자동머지 수정 검증을 위해 prettier를 3.10.1로 되돌림 | 0 min |
| [19](https://github.com/hwsseo/ossproject/actions/runs/48843968630) | 12-12 03:08 | ✅ 성공 | `c24bc37` fix(ci): 보호 규칙이 없을 때 auto-merge가 CI를 기다리지 않고 즉시 병합하던 문제 수정 | 1 min |
| [18](https://github.com/hwsseo/ossproject/actions/runs/48843618114) | 12-12 03:06 | ✅ 성공 | `28d62a5` build(packages): 코드 스타일 검사용 prettier 추가 및 Package CI에 포맷 검사  | 3 min |
| [17](https://github.com/hwsseo/ossproject/actions/runs/48842979482) | 12-12 03:03 | ✅ 성공 | `d0c9720` docs: 제출 체크리스트의 태그 항목 정정 | 0 min |
| [16](https://github.com/hwsseo/ossproject/actions/runs/48842951560) | 12-12 03:02 | ✅ 성공 | `48efea7` ci(npm): 첫 배포(bump=none)에도 태그를 남기고, 기록용 태그 push 시 중복 배포를 건너뛰 | 1 min |
| [15](https://github.com/hwsseo/ossproject/actions/runs/48842644616) | 12-12 03:01 | ✅ 성공 | `e617a42` fix(safety): 보이지 않는 문자로 위기 감지를 우회하는 문제 수정 (#25) | 2 min |
| [14](https://github.com/hwsseo/ossproject/actions/runs/48841757665) | 12-12 02:56 | ✅ 성공 | `2b76932` ci(deps): 버전 범위 요구사항 PR의 자동머지 판단 사유를 명확히 표시 | 3 min |
| [13](https://github.com/hwsseo/ossproject/actions/runs/48841167126) | 12-12 02:53 | ✅ 성공 | `3fa94ac` ci(deps): 보호 규칙이 없어도 다른 CI 체크 통과를 기다린 뒤 자동머지하도록 보완 | 4.4 d |

## 3. 해석 및 다음 주 액션

- 모든 지표가 양호합니다 → 현재 흐름을 유지하며 기능 개발 속도를 높이기

---
<sub>이 보고서는 `scripts/dora_metrics.py`가 Deploy 워크플로우 기록을 분석해 자동으로 생성했습니다.</sub>
