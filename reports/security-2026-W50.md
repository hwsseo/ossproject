# 🔐 보안 스캔 리포트

> 생성: 2026-12-12 03:09 KST · [실행 로그](https://github.com/hwsseo/ossproject/actions/runs/48844057410)

## 요약

| 심각도 | 개수 |
|---|---|
| 🟣 critical | 0 |
| 🔴 high | 0 |
| 🟠 moderate | 0 |
| 🟡 low | 0 |
| ⚪ unrated | 0 |
| **합계** | **0** |

## 스캐너별 결과

| 스캐너 | 대상 | 상태 | 발견 |
|---|---|---|---|
| npm audit | npm (packages/maeumi-safety) | ✅ 실행 | 0 |
| pip-audit | Python (requirements.txt) | ✅ 실행 | 0 |
| Snyk | npm (packages/maeumi-safety) | ⏭️ 건너뜀 | - |
| Snyk | Python (requirements.txt) | ⏭️ 건너뜀 | - |

## 결과

🎉 알려진 취약점이 없습니다.

## 조치 방법

- npm: `cd packages/maeumi-safety && npm audit fix`
- Python: `requirements.txt` 의 버전을 수정 버전 이상으로 올린 뒤 PR
- Dependabot 보안 업데이트 PR이 열려 있다면 먼저 확인하세요.
