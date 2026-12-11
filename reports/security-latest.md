# 🔐 보안 스캔 리포트

> 생성: 2026-12-12 03:07 KST · [실행 로그](https://github.com/hwsseo/ossproject/actions/runs/48843641921)

## 요약

| 심각도 | 개수 |
|---|---|
| 🟣 critical | 1 |
| 🔴 high | 3 |
| 🟠 moderate | 2 |
| 🟡 low | 0 |
| ⚪ unrated | 0 |
| **합계** | **6** |

## 스캐너별 결과

| 스캐너 | 대상 | 상태 | 발견 |
|---|---|---|---|
| npm audit | npm (packages/maeumi-safety) | ✅ 실행 | 6 |
| pip-audit | Python (requirements.txt) | ✅ 실행 | 0 |
| Snyk | npm (packages/maeumi-safety) | ⏭️ 건너뜀 | - |
| Snyk | Python (requirements.txt) | ⏭️ 건너뜀 | - |

## 취약점 목록

| 심각도 | 스캐너 | 패키지 | 버전 | ID | 내용 | 수정 |
|---|---|---|---|---|---|---|
| 🟣 critical | npm audit | `lodash` | <4.17.12 | [GHSA-jf85-cpcp-j695](https://github.com/advisories/GHSA-jf85-cpcp-j695) | Prototype Pollution in lodash | lodash@4.18.1 |
| 🔴 high | npm audit | `lodash` | <4.17.21 | [GHSA-35jh-r3h4-6jhm](https://github.com/advisories/GHSA-35jh-r3h4-6jhm) | Command Injection in lodash | lodash@4.18.1 |
| 🔴 high | npm audit | `lodash` | >=3.7.0 <4.17.19 | [GHSA-p6mc-m468-83gw](https://github.com/advisories/GHSA-p6mc-m468-83gw) | Prototype Pollution in lodash | lodash@4.18.1 |
| 🔴 high | npm audit | `lodash` | >=4.0.0 <=4.17.23 | [GHSA-r5fr-rjxr-66jc](https://github.com/advisories/GHSA-r5fr-rjxr-66jc) | lodash vulnerable to Code Injection via `_.template` imports key names | lodash@4.18.1 |
| 🟠 moderate | npm audit | `lodash` | >=4.0.0 <4.17.21 | [GHSA-29mw-wpgm-hmr9](https://github.com/advisories/GHSA-29mw-wpgm-hmr9) | Regular Expression Denial of Service (ReDoS) in lodash | lodash@4.18.1 |
| 🟠 moderate | npm audit | `lodash` | >=4.0.0 <=4.17.22 | [GHSA-xxjr-mmjv-4gpg](https://github.com/advisories/GHSA-xxjr-mmjv-4gpg) | Lodash has Prototype Pollution Vulnerability in `_.unset`, `_.omit`, and `_.pullAt` functions | lodash@4.18.1 |

## 조치 방법

- npm: `cd packages/maeumi-safety && npm audit fix`
- Python: `requirements.txt` 의 버전을 수정 버전 이상으로 올린 뒤 PR
- Dependabot 보안 업데이트 PR이 열려 있다면 먼저 확인하세요.
