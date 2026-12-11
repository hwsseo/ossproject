# 9주차 — 패키지 배포 · 컨테이너 · 의존성 보안 자동화

자세한 설명: [docs/package-container-security.md](../../docs/package-container-security.md)

## 1. npm 패키지 → GitHub Packages 배포 + 버전 업데이트 (1.0.0 → 1.0.1)
| 사진 | 내용 |
|---|---|
| [1.png](1.png) | GitHub Packages의 `@hwsseo/maeumi-safety` — 1.0.0, 1.0.1 두 버전 배포 |
| [2.png](2.png) | npm Publish 워크플로우 실행 요약 — 1.0.1 배포, 전체 버전 `["1.0.0","1.0.1"]` |
| [3.png](3.png) | 버전 올리기 자동 커밋 `chore(release)` — `"version": "1.0.0"` → `"1.0.1"`, `safety-v1.0.1` 태그 |

1.0.1 변경 내용: 제로폭 공백(U+200B 등)을 끼워 위기 감지를 우회하던 문제 수정 (PR #25)

## 2. Docker 이미지 자동 빌드/푸시 + 로컬 실행 검증
| 사진 | 내용 |
|---|---|
| [4.png](4.png) | GHCR 컨테이너 이미지 `ghcr.io/hwsseo/ossproject` (`latest`, `sha-…` 태그) |
| [5.png](5.png) | Docker Image 워크플로우 — Build & Push → Pull & Run 검증 성공 |
| [6.png](6.png) | 푸시한 이미지(digest)를 다시 받아 실행: `/health` ok, 위기/일반 메시지 판정, 실행 사용자 `appuser` |
| [7.png](7.png) | 로컬 PC Docker Desktop — `maeumi` 컨테이너 실행 중 (포트 8000) |
| [8.png](8.png) | 로컬 PC 터미널 — `Up (healthy)`, `/health` 응답, `appuser`(root 아님) |
| [9.png](9.png) | 로컬 PC 브라우저 `http://localhost:8000/docs` — `/safety/check` 호출 결과 `is_crisis: true` |

## 3. Dependabot 정책 (스케줄 · 그룹 · 자동머지 조건)
| 사진 | 내용 |
|---|---|
| [10.png](10.png) | Dependabot 대상 4개 생태계 — npm, pip, Docker, GitHub Actions |
| [11.png](11.png) | 자동머지 사례 PR #27 — patch 업데이트(prettier 3.10.1 → 3.10.2), `automerge` 라벨, 자동 병합 |
| [12.png](12.png) | 자동머지 제외 PR #21~#24 — major/범위 요구사항이라 `needs-review` 라벨 |

정책: 매주 월 09:00 KST · minor+patch 그룹 묶음 · major 개별 PR · 보안 업데이트 별도 그룹
자동머지: patch 전부 + 개발용/Actions minor + 보안(major 제외), CI 통과 후 병합

## 4. 보안 스캔(npm audit · pip-audit · Snyk) → 리포트 · 이슈 자동화
| 사진 | 내용 |
|---|---|
| [13.png](13.png) | Snyk 토큰을 GitHub Secrets(`SNYK_TOKEN`)로 등록 |
| [14.png](14.png) | Security Scan 리포트 — npm audit, pip-audit, Snyk(npm·Python) 모두 실행, 취약점 0건 |
| [15.png](15.png) | 취약점 발견 시 이슈 자동 생성 (#26, 시연 브랜치의 취약한 lodash → 6건, critical) |
| [16.png](16.png) | 취약점이 사라지자 이슈 자동 종료 |
