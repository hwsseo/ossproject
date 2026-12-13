/** 마으미 캐릭터: 감정 판별 · 상태 매핑 · 화면 연결 */
const fs = require('fs');
const path = require('path');
const Character = require('../js/character');
const { loadPage, jsonResponse, settle, WEB } = require('./helpers');

const $ = (id) => document.getElementById(id);

describe('detectEmotion', () => {
  test.each([
    ['오늘 시험 끝나서 기분 좋아!', 'happy'],
    ['내일 여행 가서 너무 설레', 'excited'],
    ['엄마한테 고마워', 'love'],
    ['헐 진짜 깜짝 놀랐어', 'surprised'],
    ['친구랑 싸워서 슬퍼', 'crying'],
    ['요즘 좀 우울해', 'gloomy'],
    ['오늘 기분 안 좋아', 'gloomy'], // "좋아"보다 부정 표현이 먼저
    ['팀플 때문에 짜증나', 'angry'],
    ['시험 결과가 걱정돼', 'worried'],
    ['발표 앞두고 너무 긴장돼', 'nervous'],
    ['과제하느라 피곤해', 'sleepy'],
    ['그냥 그래', 'sulky'],
    ['이거 궁금한데', 'curious'],
    ['오늘 점심 뭐 먹지?', 'curious'],
    ['오늘 학교 갔다 왔어', 'neutral'],
    ['', 'neutral'],
  ])('%s → %s', (text, key) => {
    expect(Character.detectEmotion(text)).toBe(key);
  });

  test('띄어쓰기·보이지 않는 문자로 쪼개도 감정을 잡는다', () => {
    expect(Character.detectEmotion('너무 슬​퍼')).toBe('crying');
  });
});

test('위기 판정이면 문장 감정과 상관없이 crisis', () => {
  expect(Character.forResult({ is_crisis: true }, '기분 좋아')).toBe('crisis');
  expect(Character.forResult({ is_crisis: false }, '기분 좋아')).toBe('happy');
  expect(Character.forResult(null, '')).toBe('neutral');
});

test('체크인 선택값 매핑', () => {
  expect(Character.forMood('good')).toBe('happy');
  expect(Character.forMood('soso')).toBe('sulky');
  expect(Character.forMood('tired')).toBe('sleepy');
  expect(Character.forMood('sad')).toBe('crying');
  expect(Character.forMood('unknown')).toBe('neutral');
});

test('모든 상태의 이미지 파일이 실제로 있다', () => {
  Object.keys(Character.STATES).forEach((key) => {
    expect(fs.existsSync(path.join(WEB, Character.src(key)))).toBe(true);
  });
  expect(Character.src('없는키')).toBe('assets/character/happy.png');
});

test('set: 이미지·대체 텍스트·말풍선·data-emotion 갱신', () => {
  document.body.innerHTML = '<figure class="mascot"><img><figcaption class="bubble"></figcaption></figure>';
  const fig = document.querySelector('figure');
  expect(Character.set(fig, 'angry')).toBe('angry');
  expect(fig.querySelector('img').getAttribute('src')).toBe('assets/character/angry.png');
  expect(fig.querySelector('img').alt).toBe('화난 마으미');
  expect(fig.querySelector('.bubble').textContent).toContain('화날 만해요');
  expect(fig.dataset.emotion).toBe('angry');
  expect(fig.classList.contains('pop')).toBe(true);
  expect(Character.set(fig, '없는키', '직접 쓴 대사')).toBe('neutral');
  expect(fig.querySelector('.bubble').textContent).toBe('직접 쓴 대사');
  expect(Character.set(null, 'happy')).toBeNull();
});

describe('화면 연결', () => {
  const submit = async (text) => {
    $('message').value = text;
    $('check-form').dispatchEvent(new Event('submit', { cancelable: true }));
    await settle();
  };

  test('처음엔 궁금한 표정으로 기다린다', () => {
    loadPage({ apiBase: '', env: 'local' }, jest.fn());
    expect($('try-mascot').dataset.emotion).toBe('idle');
  });

  test('일반 문장 → 문장 감정에 맞는 표정', async () => {
    loadPage({ apiBase: '', env: 'local' }, jest.fn());
    await submit('오늘 시험 끝나서 기분 좋아!');
    expect($('try-mascot').dataset.emotion).toBe('happy');
    await submit('팀플 때문에 너무 짜증나');
    expect($('try-mascot').dataset.emotion).toBe('angry');
  });

  test('위기 문장 → 걱정하는 표정 + 도움 안내는 그대로', async () => {
    loadPage({ apiBase: '', env: 'local' }, jest.fn());
    await submit('요즘 너무 힘들어서 죽고 싶어');
    expect($('try-mascot').dataset.emotion).toBe('crisis');
    expect($('try-mascot').querySelector('img').getAttribute('src')).toBe('assets/character/worried.png');
    expect($('result').textContent).toContain('109');
  });

  test('서버 판정 결과도 표정에 반영된다', async () => {
    const fetch = jest.fn((url) => {
      if (url.endsWith('/safety/check')) return jsonResponse({ is_crisis: false, matched: [], help_lines: {} });
      if (url.includes('/flags?')) return jsonResponse({ flags: {}, experiments: {} });
      return jsonResponse({ status: 'ok', commit: 'c', uptime_seconds: 1 });
    });
    loadPage({ apiBase: 'https://api.test', env: 'production' }, fetch);
    await settle();
    $('message').value = '내일 여행 가서 너무 설레';
    $('check-form').dispatchEvent(new Event('submit', { cancelable: true }));
    expect($('try-mascot').dataset.emotion).toBe('thinking');
    await settle(8);
    expect($('try-mascot').dataset.emotion).toBe('excited');
  });

  test('마음 체크인 → 고른 마음에 맞는 표정', async () => {
    loadPage({ apiBase: '', env: 'local' }, jest.fn());
    document.querySelector('[data-mood="tired"]').click();
    expect($('checkin-mascot').dataset.emotion).toBe('sleepy');
    document.querySelector('[data-mood="good"]').click();
    expect($('checkin-mascot').dataset.emotion).toBe('happy');
  });
});
