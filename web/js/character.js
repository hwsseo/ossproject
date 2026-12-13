/* 마으미 캐릭터 — 대화 감정에 맞춰 표정과 말풍선을 바꾼다
 * - detectEmotion(text) : 문장에서 감정 키 추출 (키워드 기반, 위기 판정과 같은 정규화)
 * - forResult(result,text): 위기 판정 결과 + 문장 → 상태 키 (위기면 항상 'crisis')
 * - forMood(mood)       : 마음 체크인 선택값 → 상태 키
 * - set(figure, key)    : <figure class="mascot"> 의 이미지·대사·data-emotion 갱신
 * 이미지: assets/character/<감정>.png
 */
(function (root, factory) {
  var api = factory();
  if (typeof module === 'object' && module.exports) module.exports = api;
  root.MaeumiCharacter = api;
})(typeof window !== 'undefined' ? window : globalThis, function () {
  'use strict';

  var BASE = 'assets/character/';

  // 상태 키 → 사용할 이미지 · 대체 텍스트 · 말풍선
  var STATES = {
    idle:      { img: 'curious',   alt: '궁금해하는 마으미',   line: '오늘 마음은 어때요? 한 문장만 들려줘요.' },
    thinking:  { img: 'curious',   alt: '생각 중인 마으미',    line: '음… 마음을 읽고 있어요.' },
    neutral:   { img: 'happy',     alt: '웃고 있는 마으미',    line: '이야기해 줘서 고마워요.' },
    crisis:    { img: 'worried',   alt: '걱정하는 마으미',     line: '많이 힘들었죠. 지금 바로 이야기를 들어 줄 사람이 있어요.' },
    happy:     { img: 'happy',     alt: '기뻐하는 마으미',     line: '좋은 일이 있었군요! 저도 덩달아 기뻐요.' },
    excited:   { img: 'excited',   alt: '설레는 마으미',       line: '와, 두근두근! 더 들려줘요.' },
    love:      { img: 'love',      alt: '하트 눈의 마으미',    line: '마음이 따뜻해지는 이야기예요.' },
    surprised: { img: 'surprised', alt: '깜짝 놀란 마으미',    line: '헉, 정말 놀랐겠어요!' },
    curious:   { img: 'curious',   alt: '궁금해하는 마으미',   line: '궁금한 게 있군요? 같이 생각해 봐요.' },
    crying:    { img: 'crying',    alt: '울고 있는 마으미',    line: '많이 속상했겠어요. 울어도 괜찮아요.' },
    gloomy:    { img: 'gloomy',    alt: '시무룩한 마으미',     line: '마음이 무거운 날이네요. 천천히 얘기해 줘요.' },
    angry:     { img: 'angry',     alt: '화난 마으미',         line: '그건 화날 만해요! 무슨 일이었어요?' },
    sulky:     { img: 'sulky',     alt: '시큰둥한 마으미',     line: '그냥 그런 날도 있죠. 같이 쉬어 가요.' },
    worried:   { img: 'worried',   alt: '걱정하는 마으미',     line: '걱정이 많았군요. 하나씩 같이 정리해 봐요.' },
    nervous:   { img: 'nervous',   alt: '긴장한 마으미',       line: '긴장되죠? 숨 한 번 크게 쉬어 봐요.' },
    sleepy:    { img: 'sleepy',    alt: '졸린 마으미',         line: '오늘 정말 애썼어요. 푹 쉬어요.' }
  };

  // 위에서부터 먼저 맞는 감정을 쓴다. 부정 표현("안 좋아")이 "좋아"보다 먼저 잡히도록 순서를 둔다.
  var RULES = [
    ['crying',    ['슬퍼', '슬프', '눈물', '울었', '울고', '서러']],
    ['gloomy',    ['우울', '외로', '허무', '힘들', '안좋', '기분나빠', '속상']],
    ['angry',     ['화나', '화가', '열받', '빡치', '짜증']],
    ['worried',   ['걱정', '불안', '무서', '두려', '겁나']],
    ['nervous',   ['긴장', '떨려', '떨리', '당황', '망했']],
    ['sleepy',    ['졸려', '졸리', '피곤', '지쳤', '지쳐', '자고싶']],
    ['sulky',     ['귀찮', '별로', '그냥그래', '그저그래', '심심', '노잼']],
    ['surprised', ['놀랐', '놀라', '깜짝', '대박', '헐']],
    ['love',      ['사랑', '좋아해', '고마워', '고맙', '감사']],
    ['excited',   ['설레', '기대돼', '기대된', '신나', '두근']],
    ['happy',     ['기뻐', '기쁘', '행복', '좋아', '좋았', '좋다', '최고', '신난']],
    ['curious',   ['궁금', '왜그런', '어떻게']]
  ];

  var MOODS = { good: 'happy', soso: 'sulky', tired: 'sleepy', sad: 'crying' };
  var INVISIBLE = /[​-‍⁠﻿­]/g;

  function normalize(text) {
    return String(text || '').replace(INVISIBLE, '').replace(/\s+/g, '');
  }

  function detectEmotion(text) {
    var t = normalize(text);
    if (!t) return 'neutral';
    for (var i = 0; i < RULES.length; i += 1) {
      var words = RULES[i][1];
      for (var j = 0; j < words.length; j += 1) {
        if (t.indexOf(words[j]) !== -1) return RULES[i][0];
      }
    }
    return /[?？]$/.test(t) ? 'curious' : 'neutral';
  }

  function forResult(result, text) {
    if (result && result.is_crisis) return 'crisis';
    return detectEmotion(text);
  }

  function forMood(mood) {
    return MOODS[mood] || 'neutral';
  }

  function src(key) {
    return BASE + (STATES[key] || STATES.neutral).img + '.png';
  }

  function set(figure, key, line) {
    if (!figure) return null;
    var s = STATES[key] ? key : 'neutral';
    var state = STATES[s];
    var img = figure.querySelector('img');
    var bubble = figure.querySelector('.bubble');
    if (img) {
      img.src = src(s);
      img.alt = state.alt;
    }
    if (bubble) bubble.textContent = line || state.line;
    figure.setAttribute('data-emotion', s);
    // 표정이 바뀔 때 살짝 튀어 오르는 애니메이션 (CSS .pop)
    figure.classList.remove('pop');
    void figure.offsetWidth;
    figure.classList.add('pop');
    return s;
  }

  return {
    STATES: STATES,
    MOODS: MOODS,
    detectEmotion: detectEmotion,
    forResult: forResult,
    forMood: forMood,
    src: src,
    set: set
  };
});
