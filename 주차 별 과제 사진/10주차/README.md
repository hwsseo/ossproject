# 10주차 — 프런트 자동 배포 · PR 프리뷰 · Docker 배포 전략 · 클라우드 배포/모니터링

## 🔗 라이브 URL
| 구분 | 주소 |
|---|---|
| 웹 데모 (GitHub Pages, 자동 배포) | https://hwsseo.github.io/ossproject/ |
| API (Render 컨테이너, 싱가포르) | https://maeumi-api.onrender.com/docs · 헬스체크 https://maeumi-api.onrender.com/health |
| PR 프리뷰 사례 | https://github.com/hwsseo/ossproject/pull/28 (`/pr-preview/pr-28/`, 머지 후 자동 삭제) |
| Docker 배포 파이프라인 전략 | [docs/deployment-strategy.md](../../docs/deployment-strategy.md) |

## ⚙️ 배포 워크플로우
| 파일 | 역할 |
|---|---|
| [web-pages.yml](../../.github/workflows/web-pages.yml) | main → Pages 프로덕션 배포, PR → 프리뷰 배포·댓글, PR 닫힘 → 프리뷰 삭제, 배포 후 실제 주소에서 커밋 확인 |
| [docker.yml](../../.github/workflows/docker.yml) | 이미지 빌드 → GHCR 푸시 → 같은 digest 로 실행 검증 → Render 배포 호출 |
| [render-deploy.yml](../../.github/workflows/render-deploy.yml) | Deploy Hook + `imgURL=@digest` 고정 배포, `/health` 커밋 일치·스모크·CORS 확인, 수동 롤백 |
| [uptime-monitor.yml](../../.github/workflows/uptime-monitor.yml) | 30분마다 API·웹 점검, 장애 시 `incident` 이슈 자동 생성 / 복구 시 자동 종료 |
| [render.yaml](../../render.yaml) | Render Blueprint (이미지·리전·무료 플랜·`healthCheckPath`) |

## 📸 캡처
### 1. 프런트엔드 자동 배포 (GitHub Pages)
| 사진 | 내용 |
|---|---|
| [1.png](1.png) | 라이브 웹 데모 `https://hwsseo.github.io/ossproject/` |
| [2.png](2.png) | 웹에서 Render API 호출 — "죽고 싶어" → 서버 판정(402 ms), 도움 기관 안내 |
| [3.png](3.png) | 서버 상태 카드 — 정상, 응답 시간, 서버 커밋, 가동 시간 / 하단 빌드 커밋 |

### 2. PR 프리뷰 환경
| 사진 | 내용 |
|---|---|
| [4.png](4.png) | PR #28 에 프리뷰 주소 댓글 자동 작성 |
| [5.png](5.png) | 프리뷰 페이지 — 상단 "PR #28 프리뷰 환경" 배너, PR 커밋 `3e13756` 표시 |
| [6.png](6.png) | PR 머지 후 "Preview removed" — 프리뷰 자동 삭제 |

### 3. 클라우드 컨테이너 배포 + 헬스체크/모니터링 (Render)
| 사진 | 내용 |
|---|---|
| [7.png](7.png) | Render 배포 로그 — GHCR 이미지로 기동, `GET /health 200` 헬스체크 통과 후 "Your service is live" |
| [8.png](8.png) | Uptime Monitor 실행 결과 — API `/health`, `/safety/check`, 웹 모두 정상 |

### 4. 컨테이너 배포 자동화 (GitHub Actions → GHCR → Render)
| 사진 | 내용 |
|---|---|
| [9.png](9.png) | Docker Image 워크플로우 — Build & Push → Pull & Run 검증 → Render 배포, 3단계 모두 성공 |
| [10.png](10.png) | Render 배포 결과 — 이미지 digest `sha256:0133460…` 로 배포, 라이브 커밋 `2ee2968` 확인(이전 `815a824` → 새 버전 교체), 스모크·CORS 테스트 통과 |
| [11.png](11.png) | Render Events — 같은 digest(`sha256:0133460…`)가 Live, Actions 에서 보낸 이미지가 그대로 배포됨 |

## 🧭 핵심 설계 요약
- **Build once, deploy by digest**: Actions 에서 한 번 빌드한 이미지를 검증하고, 같은 digest 를 Render 에 배포 (Render 는 재빌드하지 않음)
- **배포 검증**: `/health` 의 `commit` 이 이번 커밋과 같아야 성공 → "요청 성공"이 아닌 "새 버전이 실제로 떠 있음"을 확인
- **헬스체크 4계층**: Docker `HEALTHCHECK` → Render `healthCheckPath` → 배포 후 스모크 테스트 → 30분 주기 외부 점검
- **롤백**: Actions → Render Deploy → 이전 digest 입력
- **무료 플랜 제약 대응**: 15분 유휴 시 잠듦 → 점검 타임아웃 90초·재시도, 웹에서 콜드 스타트 안내와 브라우저 내 판정 대체
