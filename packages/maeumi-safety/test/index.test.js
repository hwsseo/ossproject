'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const { detectCrisis } = require('../src/index.js');

test('위기 키워드를 감지한다', () => {
  assert.equal(detectCrisis('요즘 너무 힘들어서 죽고 싶어').isCrisis, true);
});

for (const message of ['죽고싶어', '죽고  싶다', '그냥 사라지고 싶어']) {
  test(`띄어쓰기와 상관없이 감지한다: "${message}"`, () => {
    assert.equal(detectCrisis(message).isCrisis, true);
  });
}

test('일반 메시지는 위기가 아니다', () => {
  const result = detectCrisis('오늘 시험 끝나서 기분 좋아!');
  assert.equal(result.isCrisis, false);
  assert.deepEqual(result.helpLines, {});
});

for (const message of ['', null, undefined]) {
  test(`빈 메시지는 안전하게 처리한다: ${JSON.stringify(message)}`, () => {
    assert.equal(detectCrisis(message).isCrisis, false);
  });
}

test('위기 결과에는 도움 기관 번호가 포함된다', () => {
  const result = detectCrisis('자해하고 싶은 생각이 들어');
  assert.equal(result.helpLines['자살예방상담전화'], '109');
});

test('반환된 helpLines를 수정해도 원본 상수는 바뀌지 않는다', () => {
  const result = detectCrisis('자살');
  result.helpLines['자살예방상담전화'] = '000';
  assert.equal(detectCrisis('자살').helpLines['자살예방상담전화'], '109');
});

for (const ch of ['\u200B', '\u200C', '\u200D', '\u2060', '\uFEFF', '\u00AD']) {
  test(`보이지 않는 문자 U+${ch.charCodeAt(0).toString(16).toUpperCase().padStart(4, '0')}로 우회해도 감지한다`, () => {
    assert.equal(detectCrisis(`죽고${ch}싶어`).isCrisis, true);
  });
}
