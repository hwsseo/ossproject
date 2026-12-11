# Changelog

이 패키지는 [Semantic Versioning](https://semver.org/lang/ko/)을 따릅니다.

## 1.0.1

- 🐛 제로폭 공백(U+200B)·결합자(U+200C/U+200D)·단어 결합자(U+2060)·BOM(U+FEFF)·소프트 하이픈(U+00AD)을
  끼워 넣으면 위기 표현 감지를 피할 수 있던 문제 수정

## 1.0.0

- 첫 배포: `detectCrisis()`, `CRISIS_KEYWORDS`, `HELP_LINES` 공개
- 띄어쓰기와 상관없이 위기 표현 감지
