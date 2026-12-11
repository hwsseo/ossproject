# 📦🐳🔐 패키지 배포 · 컨테이너 · 의존성 보안 자동화

마으미 저장소에 추가한 세 가지 자동화를 정리한 문서입니다.

| 목표 | 구현 | 파일 |
|---|---|---|
| npm 패키지를 GitHub Packages에 배포하고 버전 업데이트(1.0.0 → 1.0.1) | `@hwsseo/maeumi-safety` + 배포 워크플로우 | `packages/maeumi-safety/`, `.github/workflows/npm-publish.yml`, `package-ci.yml` |
| Docker 이미지 자동 빌드/푸시 + 로컬 실행 검증 | FastAPI 서버 이미지 → GHCR | `Dockerfile`, `server/main.py`, `.github/workflows/docker.yml`, `scripts/docker_smoke_test.sh` |
| Dependabot 정책 + npm audit/Snyk 보안 스캔 리포트·이슈 자동화 | 스케줄·그룹·자동머지 조건 + 주간 스캔 | `.github/dependabot.yml`, `dependabot-automerge.yml`, `security-scan.yml`, `scripts/security_report.py` |

```mermaid
flowchart LR
  subgraph PKG[npm 패키지]
    A[packages/maeumi-safety] -->|PR| B[Package CI<br/>Node 18·20·22]
    A -->|Run workflow<br/>bump=patch| C[npm Publish]
    C -->|npm version patch<br/>commit + tag| D[(GitHub Packages<br/>npm.pkg.github.com)]
  end
  subgraph IMG[Docker]
    E[server/ + Dockerfile] -->|push main| F[Docker Image<br/>build → push]
    F --> G[(GHCR<br/>ghcr.io/hwsseo/ossproject)]
    G -->|pull & run| H[스모크 테스트<br/>/health · /safety/check]
  end
  subgraph SEC[의존성 보안]
    I[Dependabot<br/>월 09:00 KST] -->|PR| J{자동머지 정책}
    J -->|patch·dev minor·보안| K[CI 통과 후 자동 병합]
    J -->|major·런타임 minor| L[needs-review]
    M[Security Scan<br/>월 10:00 KST] --> N[npm audit · pip-audit · Snyk]
    N --> O[reports/security-*.md]
    N -->|moderate 이상| P[security-scan 이슈 생성/갱신]
    N -->|0건| Q[이슈 자동 종료]
  end
```

---

## 1. npm 패키지 → GitHub Packages

### 패키지
- 이름: `@hwsseo/maeumi-safety` (GitHub Packages는 **`@소유자명/` 스코프가 필수**)
- 내용: 서버의 위기 신호 감지(`server/safety/crisis_detector.py`)를 JS로 옮긴 것
- `package.json`의 `publishConfig.registry`가 `https://npm.pkg.github.com`이라서 `npm publish`가 npmjs.com이 아니라 GitHub Packages로 갑니다.
- 인증은 워크플로우의 `GITHUB_TOKEN`(`packages: write`)으로 처리하므로 **따로 토큰을 만들 필요가 없습니다.**

### 배포 방법 (Actions 탭 → **npm Publish** → Run workflow)
| bump | 결과 | 언제 |
|---|---|---|
| `none` | package.json 버전 그대로 배포 | **첫 배포(1.0.0)** |
| `patch` | 1.0.0 → **1.0.1** | 버그 수정 |
| `minor` | 1.0.1 → 1.1.0 | 하위 호환 기능 추가 |
| `major` | 1.1.0 → 2.0.0 | 호환성이 깨지는 변경 |

`bump`가 `none`이 아니면 워크플로우가 `npm version`으로 버전을 올리고 → `chore(release)` 커밋 + `safety-vX.Y.Z` 태그를 main에 push → 테스트 → 배포까지 한 번에 합니다.
이미 배포된 버전으로 다시 배포하려 하면 `npm view`로 미리 감지해서 실패 처리합니다.

### 버전 기록
| 버전 | 변경 |
|---|---|
| 1.0.0 | 첫 배포 |
| 1.0.1 | 🐛 제로폭 공백(U+200B 등)을 끼워 넣어 감지를 피하는 우회 차단 |

### 설치해서 써 보기
```ini
# .npmrc  (read:packages 권한 토큰 필요)
@hwsseo:registry=https://npm.pkg.github.com
//npm.pkg.github.com/:_authToken=${GITHUB_TOKEN}
```
```bash
npm install @hwsseo/maeumi-safety@1.0.1
node -e "console.log(require('@hwsseo/maeumi-safety').detectCrisis('죽고 싶어'))"
```

---

## 2. Docker 이미지 → GHCR

### 이미지
- `python:3.12-slim` 기반, `requirements.txt`(fastapi, uvicorn)만 설치
- **root가 아닌 사용자(appuser)** 로 실행, `HEALTHCHECK`로 `/health` 확인
- 의존성 레이어를 코드보다 먼저 복사해서 코드만 바뀌면 캐시 재사용
- 엔드포인트: `GET /health`, `POST /safety/check`

### 자동 빌드/푸시 (`docker.yml`)
| 이벤트 | 동작 | 태그 |
|---|---|---|
| PR | 빌드 + 컨테이너 실행 검증 (푸시 X) | `pr-N` |
| main push | 빌드 → GHCR 푸시 → **푸시한 digest를 다시 pull 해서 실행 검증** | `latest`, `sha-xxxxxxx` |
| `v1.2.3` 태그 | 위 + 버전 태그 | `1.2.3`, `1.2` |

빌드 캐시는 `type=gha`(GitHub Actions 캐시)를 써서 두 번째 빌드부터 빨라집니다.

### 로컬 실행 검증
```bash
# 1) 직접 빌드해서 검증
bash scripts/docker_smoke_test.sh

# 2) GHCR에 올라간 이미지로 검증 (패키지가 private이면 먼저 docker login ghcr.io)
bash scripts/docker_smoke_test.sh ghcr.io/hwsseo/ossproject:latest

# 수동으로 해 보기
docker run --rm -p 8000:8000 ghcr.io/hwsseo/ossproject:latest
curl http://localhost:8000/health
curl -X POST http://localhost:8000/safety/check -H "Content-Type: application/json" -d "{\"message\":\"죽고 싶어\"}"
```
스크립트는 컨테이너를 띄운 뒤 `/health`, 위기 메시지, 일반 메시지를 차례로 확인하고, 실행 사용자가 root가 아닌지 출력합니다.

---

## 3. Dependabot 정책

| 생태계 | 위치 | 스케줄 | 그룹 |
|---|---|---|---|
| npm | `/packages/maeumi-safety` | 매주 월 09:00 KST | 보안 / minor+patch |
| pip | `/` (requirements*.txt) | 매주 월 09:00 KST | 보안 / 개발도구 minor+patch / 런타임 minor+patch |
| docker | `/` (Dockerfile) | 매주 월 09:00 KST | — (python 3.12 → 3.13 같은 minor·major 는 무시) |
| github-actions | `/` | 매주 월 09:00 KST | 전부 1개 PR |

- **보안 업데이트**는 스케줄과 상관없이 즉시 열리고, `*-security` 그룹으로 묶입니다.
- **major 업데이트**는 그룹에 넣지 않아 하나씩 따로 PR이 열립니다.

### 자동 머지 조건 (`dependabot-automerge.yml`)
| 업데이트 | 런타임 의존성 | 개발용 의존성 | GitHub Actions |
|---|---|---|---|
| patch | ✅ 자동 | ✅ 자동 | ✅ 자동 |
| minor | 🙋 검토 | ✅ 자동 | ✅ 자동 |
| major | 🙋 검토 | 🙋 검토 | 🙋 검토 |
| 보안 그룹 (major 제외) | ✅ 자동 | ✅ 자동 | ✅ 자동 |

"자동"은 바로 병합이 아니라 **CI 통과 후 병합**입니다.
- main 보호 규칙(필수 체크)이 있으면 GitHub auto-merge를 예약해서 체크 통과 시 병합
- 보호 규칙이 없으면 워크플로우가 다른 CI 체크가 모두 끝날 때까지 기다렸다가, 전부 성공했을 때만 squash 병합 (실패하면 병합하지 않고 `needs-review`)
판단 결과는 PR 코멘트와 `automerge` / `needs-review` 라벨, 실행 Summary 표로 남습니다.

---

## 4. 보안 스캔 → 리포트 + 이슈 (`security-scan.yml`)

| 스캐너 | 대상 | 조건 |
|---|---|---|
| `npm audit` | packages/maeumi-safety | 항상 |
| `pip-audit` | requirements.txt | 항상 (서버가 Python이라 함께 검사) |
| Snyk | 위 두 대상 | `SNYK_TOKEN` 시크릿이 있을 때만 |

실행 시점: 매주 월 10:00 KST(Dependabot 다음), 의존성 파일이 바뀐 main push, 수동 실행.

`scripts/security_report.py`가 세 스캐너의 JSON을 하나로 합쳐서:
1. `reports/security-latest.md`, `reports/security-YYYY-Www.md` 커밋
2. Actions 실행 Summary에 리포트 표시, JSON 원본은 아티팩트로 30일 보관
3. 기준(기본 moderate) 이상 취약점이 있으면 `security-scan` 라벨 이슈를 **새로 만들거나, 열린 이슈가 있으면 내용을 갱신**
4. 취약점이 모두 사라지면 열린 이슈를 **자동으로 닫음**

같은 취약점을 여러 경로로 반복 보고하는 Snyk 결과는 중복을 제거하고, Snyk의 `medium`은 npm 기준 `moderate`로 맞춥니다.

---

## 5. 처음 한 번 해야 하는 저장소 설정

1. **Settings → Actions → General → Workflow permissions** → "Read and write permissions" 선택
2. **Settings → General → Pull Requests** → "Allow auto-merge" 체크
3. (선택) main 보호 규칙 — 없어도 자동머지는 CI 결과를 기다렸다가 병합합니다. 켤 경우 npm Publish·Security Scan이 main에 직접 커밋을 push하므로 그 push가 막히지 않게 설정해야 합니다.
4. **Settings → Code security** → "Dependabot alerts", "Dependabot security updates" 켜기
5. Actions 탭 → **Repo Labels** 수동 실행 1회 (라벨 생성)
6. (선택) Snyk 가입 → Auth Token → **Settings → Secrets and variables → Actions → `SNYK_TOKEN`** 등록
7. 첫 배포 후 **Packages → maeumi-safety / ossproject → Package settings** 에서 저장소 연결·공개 여부 확인

## 6. 제출용 확인 체크리스트
- [ ] Packages 탭에 `@hwsseo/maeumi-safety` 1.0.0, 1.0.1 두 버전
- [ ] npm Publish 실행 Summary (버전·전체 버전 목록)
- [ ] `safety-v1.0.1` 태그 / `chore(release)` 커밋 (1.0.0은 npm Publish 실행 기록으로 확인)
- [ ] Packages 탭에 `ossproject` 컨테이너 이미지 (`latest`, `sha-…` 태그)
- [ ] Docker Image 워크플로우의 **Pull & Run 검증** 성공 로그
- [ ] 내 PC에서 `docker run` + `curl /health` 결과
- [ ] Insights → Dependency graph → Dependabot 탭 (4개 생태계)
- [ ] Dependabot PR + 자동머지 판단 코멘트/라벨
- [ ] Security Scan 실행 Summary, `reports/security-latest.md`, `security-scan` 이슈
