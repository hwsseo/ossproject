# 🚢 마으미 배포 전략 — Docker 기반 파이프라인 · 프런트 자동 배포 · 클라우드 운영

| 구성 요소 | 배포 대상 | 주소 | 워크플로우 |
|---|---|---|---|
| 웹 데모 (프런트엔드) | GitHub Pages | https://hwsseo.github.io/ossproject/ | `web-pages.yml` |
| PR 프리뷰 | GitHub Pages 하위 경로 | `https://hwsseo.github.io/ossproject/pr-preview/pr-<번호>/` | `web-pages.yml` |
| API 서버 (FastAPI 컨테이너) | Render (image-backed Web Service, 싱가포르 리전) | `MAEUMI_API_URL` 변수 | `docker.yml` → `render-deploy.yml` |
| 컨테이너 레지스트리 | GHCR | `ghcr.io/hwsseo/ossproject` | `docker.yml` |
| 모니터링 | GitHub Actions 정기 점검 + Render 헬스체크 | — | `uptime-monitor.yml` |

---

## 1. 전체 흐름

```mermaid
flowchart LR
  dev[개발자 push / PR] --> ci[CI<br/>lint · test]
  subgraph WEB[프런트엔드]
    dev -->|PR| prev[web-pages: preview<br/>pr-preview/pr-N/]
    dev -->|main| prod[web-pages: production<br/>gh-pages 루트]
  end
  subgraph IMG[컨테이너]
    dev -->|main| build[docker.yml<br/>build → GHCR push<br/>태그: latest · sha-xxxx]
    build --> verify[Pull & Run 검증<br/>digest 고정]
    verify --> deploy[render-deploy.yml<br/>Deploy Hook + imgURL=@digest]
    deploy --> render[(Render<br/>maeumi-api)]
    deploy --> smoke[/health commit 확인<br/>스모크 · CORS 테스트/]
  end
  render -. healthCheckPath /health .-> render
  mon[uptime-monitor<br/>30분마다] --> render
  mon --> prod
  mon -->|장애| issue[incident 이슈 자동 생성/종료]
```

## 2. Docker 파이프라인 설계 원칙

### 2.1 Build once, deploy many — "한 번 빌드, digest로 승격"
- 이미지는 **GitHub Actions에서 딱 한 번** 빌드한다. Render는 이미지를 다시 빌드하지 않고 GHCR에서 받아 실행만 한다 (`runtime: image`).
- 검증(Pull & Run)한 **바로 그 이미지**를 배포하기 위해 태그(`latest`) 대신 **digest(`@sha256:…`)** 로 배포한다.
  - 태그는 나중에 다른 이미지를 가리키도록 바뀔 수 있지만 digest는 내용이 같으면 절대 바뀌지 않는다.
  - 그래서 "테스트한 것"과 "배포된 것"이 다를 위험이 없다.
- 이미지 안에 `GIT_SHA`를 넣고 `/health`가 그 값을 돌려준다. 배포 후 `commit`이 기대한 SHA와 같아야 성공으로 본다. **"배포 요청 성공"이 아니라 "새 버전이 실제로 떠 있음"을 확인**하는 것이다.

### 2.2 이미지 태그 규칙
| 태그 | 언제 | 용도 |
|---|---|---|
| `latest` | main 빌드 | 사람이 쓰기 편한 최신 버전 (Render 기본 참조) |
| `sha-<7자리>` | 모든 push | 커밋과 1:1로 대응, 롤백 대상 찾기 |
| `1.2.3`, `1.2` | `v*` 태그 | 릴리스 버전 |
| `pr-<번호>` | PR (푸시 안 함) | PR 빌드·실행 검증용 |
| `@sha256:…` | 배포 시 | **실제 배포·롤백 단위** |

### 2.3 이미지 품질 기준
- `python:3.12-slim` 기반, 런타임 의존성(`requirements.txt`)만 설치 → 이미지 경량화
- **non-root 사용자(appuser)** 로 실행 → 컨테이너 탈출 시 피해 최소화
- 의존성 레이어를 코드보다 먼저 복사 → 코드만 바뀌면 캐시 재사용 (`cache-from: type=gha`)
- `PORT` 환경변수를 따른다 → 로컬(8000)과 클라우드(Render가 지정)에서 같은 이미지를 수정 없이 사용
- `HEALTHCHECK` 내장 → Docker / 오케스트레이터가 상태를 스스로 판단

### 2.4 환경 구성
| 환경 | 프런트 | API | 만들어지는 때 | 사라지는 때 |
|---|---|---|---|---|
| **Local** | `scripts/build_web.sh` | `docker run` / `uvicorn` | 개발자가 직접 | — |
| **PR Preview** | Pages `pr-preview/pr-N/` | 프로덕션 API 공유 (읽기 전용 판정 API라 안전) | PR 열림·갱신 | PR 닫힘 (자동 삭제) |
| **Production** | Pages 루트 | Render `maeumi-api` | main push | — |

PR 프리뷰에는 상단에 **"PR #N 프리뷰 환경"** 배너가 표시되고, 화면 하단에 빌드 커밋이 찍혀 어떤 코드인지 바로 알 수 있다.

> API 프리뷰를 따로 만들지 않은 이유: 현재 API는 상태(DB)가 없는 판정 API라 프로덕션을 공유해도 데이터가 섞일 위험이 없다. DB가 붙는 시점(감정 기록 기능)에는 Render Preview Environment 또는 PR별 서비스를 API로 생성하는 방식으로 확장한다(§6).

## 3. 배포 절차

### 3.1 프런트엔드 (GitHub Pages)
1. `scripts/build_web.sh`가 `web/`을 `dist/`로 복사하고 환경별 `config.js`(API 주소·환경·커밋·PR 번호)를 만든다.
2. main → `gh-pages` 브랜치 루트에 커밋 (`pr-preview/` 폴더는 지우지 않음)
3. PR → `gh-pages/pr-preview/pr-N/`에 커밋 + PR에 프리뷰 주소 댓글, PR이 닫히면 폴더 삭제
4. 배포 후 실제 주소의 `config.js`에 이번 커밋 SHA가 보일 때까지 확인 (최대 5분)

### 3.2 API (Render)
1. `docker.yml`: 빌드 → GHCR 푸시 → 같은 digest를 받아 컨테이너 실행 검증
2. `render-deploy.yml`: Deploy Hook에 `imgURL=ghcr.io/hwsseo/ossproject@sha256:…` 를 붙여 호출
3. Render가 이미지를 받아 새 인스턴스를 띄우고 **`/health`가 200을 줄 때만 트래픽을 전환**(무중단). 실패하면 이전 버전 유지
4. 워크플로우가 `/health`의 `commit`이 이번 SHA가 될 때까지 대기 (최대 10분)
5. 스모크 테스트: 위기 문장 → `is_crisis:true`, 일반 문장 → `false`, Pages 출처로 CORS 허용 확인
6. GitHub **Deployments**(`render-production` 환경)에 라이브 URL과 함께 기록 → DORA 지표와 연결

### 3.3 롤백
- Actions → **Render Deploy** → Run workflow → `image_ref`에 이전 digest(또는 `sha-xxxxxxx`) 입력
- 이전 digest는 GHCR 패키지 페이지나 이전 Docker Image 실행 요약에서 찾는다
- 프런트 롤백은 main에서 `git revert` 후 push (Pages는 커밋 단위로 재배포)

## 4. 헬스체크 · 모니터링

| 계층 | 무엇이 | 무엇을 | 실패 시 |
|---|---|---|---|
| 컨테이너 | Docker `HEALTHCHECK` | 30초마다 `/health` | 컨테이너 `unhealthy` 표시 |
| 플랫폼 | Render `healthCheckPath: /health` | 배포 시·운영 중 계속 | 새 배포 중단·이전 버전 유지, 인스턴스 재시작 |
| 배포 | `render-deploy.yml` | 커밋 일치 + 기능 스모크 + CORS | 워크플로우 실패 → 롤백 판단 |
| 외부 감시 | `uptime-monitor.yml` (30분 주기) | API `/health`, `/safety/check`(기능), 웹 페이지 | `incident` 이슈 자동 생성, 복구 시 자동 종료 |
| 사용자 화면 | 웹 데모 "서버 상태" 카드 | 응답 시간·커밋·가동 시간 실시간 표시 | 화면에 "응답 없음" + 브라우저 내 판정으로 대체 |

`/health` 응답 예:
```json
{"status": "ok", "version": "latest", "commit": "e617a42…", "uptime_seconds": 1834}
```
`uptime_seconds`로 최근 재시작(=장애 또는 잠듦에서 깨어남)을 알 수 있다.

### 무료 플랜 제약과 대응
- Render Free는 **15분 동안 요청이 없으면 잠들고**, 다음 요청 때 깨어나는 데 최대 1분 정도 걸린다.
- 그래서 모니터링·배포 확인 스크립트는 첫 요청 타임아웃을 90초로 주고 최대 3회 재시도하며, 3초 넘게 걸리면 "느림(콜드 스타트 가능)"으로 구분해 기록한다.
- 웹 화면에도 "첫 요청은 최대 1분 걸릴 수 있다"고 안내하고, 서버가 응답하지 않으면 브라우저 안의 같은 규칙으로 판정해 사용자가 빈 화면을 보지 않게 했다.

## 5. 보안 · 비밀값
| 항목 | 위치 | 비고 |
|---|---|---|
| Render Deploy Hook URL | Secret `RENDER_DEPLOY_HOOK_URL` | 노출 시 Render에서 Regenerate |
| API 주소 | Variable `MAEUMI_API_URL` | 공개 값이라 변수로 관리 |
| GHCR | `GITHUB_TOKEN` (`packages: write`) | 별도 토큰 없음, 이미지는 공개 |
| CORS | `ALLOWED_ORIGINS` (기본 `https://hwsseo.github.io`) | 허용하지 않은 출처는 브라우저에서 차단 |
| 워크플로우 권한 | 파일마다 최소 권한 `permissions` 명시 | |

## 6. 다음 단계 (지금은 하지 않는 것)
- **DB 붙은 PR 프리뷰 API**: 감정 기록 기능이 생기면 Render Preview Environments(유료) 또는 PR별 서비스 생성
- **유료 플랜 전환**: 콜드 스타트 제거가 필요할 때 (사용자 피드백으로 판단)
- **외부 모니터링/알림**: UptimeRobot·Better Stack 같은 1분 주기 외부 감시 + 슬랙/메일 알림
- **멀티 리전·오토스케일**: 트래픽 근거가 생기기 전에는 과투자
