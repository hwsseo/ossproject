# 🌱 마으미 (Maeumi)

> **AI 기반 마음 돌봄 & 감정 기록 앱** — 하루의 마음을 AI와 대화하며 털어놓고, 감정 변화를 스스로 돌아볼 수 있게 돕습니다.

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](CONTRIBUTING.md)
[![Wiki](https://img.shields.io/badge/docs-Wiki-blue.svg)](https://github.com/hwsseo/ossproject/wiki)
[![Docker Image](https://github.com/hwsseo/ossproject/actions/workflows/docker.yml/badge.svg)](https://github.com/hwsseo/ossproject/actions/workflows/docker.yml)
[![npm Publish](https://github.com/hwsseo/ossproject/actions/workflows/npm-publish.yml/badge.svg)](https://github.com/hwsseo/ossproject/actions/workflows/npm-publish.yml)
[![Web Pages](https://github.com/hwsseo/ossproject/actions/workflows/web-pages.yml/badge.svg)](https://hwsseo.github.io/ossproject/)
[![Uptime](https://github.com/hwsseo/ossproject/actions/workflows/uptime-monitor.yml/badge.svg)](https://github.com/hwsseo/ossproject/actions/workflows/uptime-monitor.yml)
[![Security Scan](https://github.com/hwsseo/ossproject/actions/workflows/security-scan.yml/badge.svg)](https://github.com/hwsseo/ossproject/actions/workflows/security-scan.yml)

## ✨ 핵심 기능
| 기능 | 설명 |
|---|---|
| 🗣️ AI 마음 대화 | Gemini Flash 기반 공감 대화, 실패 시 기본 응답으로 자동 대체 |
| 📊 감정 기록 & 주간 리포트 | 감정 분포·변화 그래프, 고민 키워드, 한 줄 회고 |
| 🆘 위기 신호 감지 | 위험 표현 감지 시 109·1577-0199 등 도움 기관 안내를 우선 표시 |

## 🌐 라이브
- **웹 데모**: https://hwsseo.github.io/ossproject/ (PR마다 `pr-preview/pr-<번호>/` 프리뷰 자동 생성)
- **API**: https://maeumi-api.onrender.com/docs (Render 컨테이너, 헬스체크 `/health`)
- 배포 구조·롤백·모니터링: [docs/deployment-strategy.md](docs/deployment-strategy.md)

## 🧰 기술 스택
Flutter · FastAPI · SQLite · Google Gemini API · GitHub Actions · Docker

## 🚀 빠른 시작
```bash
git clone https://github.com/hwsseo/ossproject.git
cd ossproject
python -m pip install pytest
python -m pytest -q
```
자세한 안내는 Wiki의 [Getting Started](https://github.com/hwsseo/ossproject/wiki/Getting-Started)를 참고하세요.

### 🐳 Docker로 실행
```bash
docker run --rm -p 8000:8000 ghcr.io/hwsseo/ossproject:latest
curl http://localhost:8000/health
```

### 📦 npm 패키지 (GitHub Packages)
```bash
npm install @hwsseo/maeumi-safety   # .npmrc 설정은 packages/maeumi-safety/README.md 참고
```
배포·컨테이너·보안 자동화 전체 설명: [docs/package-container-security.md](docs/package-container-security.md)

## 📁 프로젝트 구조
```
web/        웹 데모 프런트엔드 (GitHub Pages)
server/     FastAPI 서버 (main.py: API 진입점, safety/: 위기 감지)
packages/   npm 패키지 (maeumi-safety: 위기 감지 JS 버전)
tests/      pytest 테스트
scripts/    지표 수집 · 보안 리포트 · Docker 스모크 테스트 스크립트
reports/    자동 생성 주간 보고서 · 보안 스캔 리포트
.github/    워크플로우 · Dependabot · 이슈/PR 템플릿
Dockerfile  API 서버 이미지 (GHCR → Render 배포)
render.yaml Render Blueprint (인프라 정의)
```

## 🤝 기여하기
- 작업 흐름·커밋 규칙·리뷰 태그: [CONTRIBUTING.md](CONTRIBUTING.md)
- 모두가 지키는 약속: [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md)
- 문서: [Wiki](https://github.com/hwsseo/ossproject/wiki) · 버그/제안: [Issues](https://github.com/hwsseo/ossproject/issues)

## 📄 라이선스
[MIT License](LICENSE) © 2026 Seohyeon Hwang

---


<!-- DORA:START -->
## 📊 DORA 지표 (자동 갱신)

> 최근 갱신: 2026-12-14 03:19 KST · [최신 주간 보고서](reports/weekly-2026-W51.md) · [원본 JSON](metrics/dora-latest.json)

![DORA dashboard](metrics/dora-dashboard.png)

| 지표 | 값 | 성과 등급 | 지난 측정 대비 |
|---|---|---|---|
| 🚀 배포 빈도 (Deployment Frequency) | **7.2회 / 주** | 🟢 Elite | ▲ 0.2회 (개선) |
| ⏱️ 변경 리드타임 (Lead Time for Changes) | **19 min** (중앙값) | 🟢 Elite | ▼ 0.0h (개선) |
| 💥 변경 실패율 (Change Failure Rate) | **0.0%** | 🟢 Elite | 변화 없음 |
| 🛠️ 평균 복구 시간 (MTTR) | **N/A** | ⚪ N/A | — |
<!-- DORA:END -->

<!-- AGILE:START -->
## 🏃 애자일 지표 (자동 갱신)

> 최근 갱신: 2026-12-13 06:21 KST · [최신 애자일 보고서](reports/agile-2026-W50.md) · [원본 JSON](metrics/agile-latest.json)

![Agile dashboard](metrics/agile-dashboard.png?v=1797110489)

| 지표 | 값 | 설명 |
|---|---|---|
| ⏱️ Cycle Time | **1 min** (중앙값) · 평균 7 min | 이슈 생성 → 완료까지 걸린 시간 |
| 🏃 Velocity | **스프린트 5: 4pt** (진행 중) · 평균 2.5pt | 2주 스프린트마다 끝낸 Story Point |
| 🔥 Burndown · M1 · 기반 구축 + AI 대화 | **29%** 완료 (10/34pt, D--28) | — |
| 🔥 Burndown · M2 · 감정 기록 + 위기 감지 + 배포 | **0%** 완료 (0/21pt, D-0) | 🔴 계획보다 21pt 뒤처짐 |
<!-- AGILE:END -->
