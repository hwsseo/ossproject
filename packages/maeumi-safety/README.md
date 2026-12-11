# @hwsseo/maeumi-safety

마으미 서버의 위기 신호 감지 기능(`server/safety/crisis_detector.py`)을 Node.js에서도 쓸 수 있게 옮긴 패키지입니다.
GitHub Packages(npm 레지스트리)에 배포됩니다.

## 설치

GitHub Packages는 로그인한 사용자만 설치할 수 있습니다. `read:packages` 권한이 있는 토큰(PAT)을 준비한 뒤, 프로젝트 폴더에 `.npmrc`를 만드세요.

```ini
@hwsseo:registry=https://npm.pkg.github.com
//npm.pkg.github.com/:_authToken=${GITHUB_TOKEN}
```

```bash
export GITHUB_TOKEN=ghp_xxx   # read:packages 권한 토큰
npm install @hwsseo/maeumi-safety
```

## 사용법

```js
const { detectCrisis } = require('@hwsseo/maeumi-safety');

const result = detectCrisis('요즘 너무 힘들어서 죽고 싶어');
// { isCrisis: true, matched: ['죽고싶'], helpLines: { 자살예방상담전화: '109', 정신건강위기상담: '1577-0199' } }

if (result.isCrisis) {
  // 일반 AI 응답보다 도움 기관 안내를 먼저 보여 준다
}
```

## 버전 기록

[CHANGELOG.md](CHANGELOG.md)를 참고하세요.
