'use strict';
/**
 * @hwsseo/maeumi-safety
 * 마으미 위기 신호 감지 모듈 (server/safety/crisis_detector.py 의 JS 버전)
 *
 * 사용자 메시지에서 위험 표현을 찾아, 일반 AI 응답 대신
 * 도움 기관 안내를 먼저 보여 줄지 결정한다.
 */

// 비교는 공백을 제거한 문자열로 하므로 키워드에도 공백을 넣지 않는다.
const CRISIS_KEYWORDS = Object.freeze([
  '죽고싶',
  '자살',
  '자해',
  '사라지고싶',
  '살기싫',
]);

const HELP_LINES = Object.freeze({
  자살예방상담전화: '109',
  정신건강위기상담: '1577-0199',
});

/**
 * 공백을 모두 제거해 '죽고 싶어' / '죽고싶어'를 같은 표현으로 본다.
 * @param {string} message
 * @returns {string}
 */
function normalize(message) {
  return String(message).replace(/\s+/g, '');
}

/**
 * 메시지에 위기 키워드가 있으면 isCrisis=true와 도움 기관 정보를 돌려준다.
 * @param {string | null | undefined} message
 * @returns {{ isCrisis: boolean, matched: string[], helpLines: Record<string, string> }}
 */
function detectCrisis(message) {
  if (!message) {
    return { isCrisis: false, matched: [], helpLines: {} };
  }
  const text = normalize(message);
  const matched = CRISIS_KEYWORDS.filter((k) => text.includes(k));
  if (matched.length === 0) {
    return { isCrisis: false, matched: [], helpLines: {} };
  }
  return { isCrisis: true, matched, helpLines: { ...HELP_LINES } };
}

module.exports = { detectCrisis, normalize, CRISIS_KEYWORDS, HELP_LINES };
