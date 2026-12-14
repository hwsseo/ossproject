/** 마음 대화 · 메인 탭 */
const Talk = require('../js/talk');
const { loadPage, settle } = require('./helpers');

const $ = (id) => document.getElementById(id);

describe('답변 만들기', () => {
  test('감정에 맞는 공감 답변', () => {
    const t = Talk.create();
    const r = t.respond('친구랑 싸워서 속상해');
    expect(r.emotion).toBe('gloomy');
    expect(Talk.REPLIES.gloomy).toContain(r.text);
    expect(r.crisis).toBe(false);
    expect(t.respond('팀플 때문에 짜증나').emotion).toBe('angry');
  });

  test('같은 감정이 이어지면 다른 답을 차례로', () => {
    const t = Talk.create();
    const a = t.respond('오늘 정말 행복해').text;
    const b = t.respond('진짜 행복해').text;
    const c = t.respond('너무 행복해').text;
    expect(a).not.toBe(b);
    expect(c).toBe(a); // 두 개짜리 목록이면 한 바퀴 돌아온다
  });

  test('감정을 모르겠으면 기본 답변', () => {
    const r = Talk.create().respond('오늘 학교 갔다 왔어');
    expect(r.emotion).toBe('neutral');
    expect(Talk.REPLIES.neutral).toContain(r.text);
  });

  test('위험 표현이면 일반 답변 대신 도움 기관 안내', () => {
    const r = Talk.create().respond('요즘 너무 힘들어서 죽고 싶어');
    expect(r.crisis).toBe(true);
    expect(r.emotion).toBe('crisis');
    expect(r.text).toBe(Talk.CRISIS_REPLY);
    expect(r.help_lines).toMatchObject({ 자살예방상담전화: '109' });
  });
});

describe('화면', () => {
  const page = () => loadPage({ apiBase: '', env: 'local', talkDelayMs: 0 }, jest.fn());
  beforeEach(() => window.history.replaceState(null, '', '/'));

  test('처음엔 마음 대화 탭 + 인사말, 다른 탭은 숨김', () => {
    page();
    expect($('talk').hidden).toBe(false);
    expect($('diary').hidden).toBe(true);
    expect($('try').hidden).toBe(true);
    expect($('main-tab-talk').getAttribute('aria-selected')).toBe('true');
    expect($('talk-log').textContent).toContain(Talk.GREETING);
    expect(document.querySelectorAll('[role="tab"][data-main-tab]')).toHaveLength(3);
  });

  test('위기 신호 감지 탭', () => {
    page();
    $('main-tab-try').click();
    expect($('try').hidden).toBe(false);
    expect($('talk').hidden).toBe(true);
    expect($('diary').hidden).toBe(true);
    expect(window.location.hash).toBe('#try');
  });

  test('탭 클릭 · 방향키 · 주소(#diary) 로 전환', () => {
    page();
    $('main-tab-diary').click();
    expect($('diary').hidden).toBe(false);
    expect($('talk').hidden).toBe(true);
    expect(window.location.hash).toBe('#diary');
    expect($('main-tab-talk').tabIndex).toBe(-1);
    $('main-tab-diary').dispatchEvent(new KeyboardEvent('keydown', { key: 'ArrowRight' }));
    expect($('try').hidden).toBe(false);
    $('main-tab-try').dispatchEvent(new KeyboardEvent('keydown', { key: 'ArrowRight' }));
    expect($('talk').hidden).toBe(false); // 끝에서 처음으로
    $('main-tab-talk').dispatchEvent(new KeyboardEvent('keydown', { key: 'ArrowLeft' }));
    expect($('try').hidden).toBe(false); // 처음에서 끝으로
    $('main-tab-try').dispatchEvent(new KeyboardEvent('keydown', { key: 'ArrowLeft' }));
    expect($('diary').hidden).toBe(false);
    $('main-tab-diary').dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter' }));
    expect($('diary').hidden).toBe(false);

    window.history.replaceState(null, '', '/#talk');
    window.dispatchEvent(new HashChangeEvent('hashchange'));
    expect($('talk').hidden).toBe(false);
    window.history.replaceState(null, '', '/#없는탭');
    window.dispatchEvent(new HashChangeEvent('hashchange'));
    expect($('talk').hidden).toBe(false);
  });

  test('주소가 #diary 면 일기 탭으로 열린다 (?as= 유지)', () => {
    window.history.replaceState(null, '', '/?as=qa-user#diary');
    page();
    expect($('diary').hidden).toBe(false);
    $('main-tab-talk').click();
    expect(window.location.search).toBe('?as=qa-user');
    expect(window.location.hash).toBe('#talk');
  });

  test('보내기 → 내 말풍선 + 입력 중 표시 → 마으미 답변', async () => {
    page();
    $('talk-input').value = '친구랑 싸워서 속상해';
    $('talk-form').dispatchEvent(new Event('submit', { cancelable: true }));
    expect($('talk-log').querySelector('.msg-user').textContent).toBe('친구랑 싸워서 속상해');
    expect($('talk-log').querySelector('.msg-typing')).not.toBeNull();
    expect($('talk-send').disabled).toBe(true);
    expect($('talk-input').value).toBe('');
    await settle();
    expect($('talk-log').querySelector('.msg-typing')).toBeNull();
    const bots = $('talk-log').querySelectorAll('.msg-bot');
    const last = bots[bots.length - 1];
    expect(Talk.REPLIES.gloomy).toContain(last.textContent);
    expect(last.querySelector('img').getAttribute('src')).toBe('assets/character/gloomy.png');
    expect($('talk-send').disabled).toBe(false);
  });

  test('빈 말은 보내지 않는다', () => {
    page();
    const before = $('talk-log').children.length;
    $('talk-input').value = '   ';
    $('talk-form').dispatchEvent(new Event('submit', { cancelable: true }));
    expect($('talk-log').children.length).toBe(before);
  });

  test('Enter 로 보내기, Shift+Enter·한글 조합 중 Enter 는 보내지 않음', async () => {
    page();
    const users = () => $('talk-log').querySelectorAll('.msg-user').length;
    $('talk-input').value = '안녕';
    $('talk-input').dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', shiftKey: true, cancelable: true }));
    $('talk-input').dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', isComposing: true, cancelable: true }));
    $('talk-input').dispatchEvent(new KeyboardEvent('keydown', { key: 'a' }));
    expect(users()).toBe(0);
    $('talk-input').dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', cancelable: true }));
    expect(users()).toBe(1);
    // 답을 기다리는 동안엔 Enter·예시 버튼으로 또 보내지 않는다
    $('talk-input').value = '또';
    $('talk-input').dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', cancelable: true }));
    document.querySelector('[data-talk-sample]').click();
    expect(users()).toBe(1);
    await settle();
  });

  test('예시 버튼으로 바로 대화 · 대화 지우기', async () => {
    page();
    document.querySelector('[data-talk-sample="과제 때문에 너무 피곤해"]').click();
    await settle();
    expect($('talk-log').textContent).toContain('과제 때문에 너무 피곤해');
    expect($('talk-log').querySelectorAll('.msg').length).toBe(3);
    $('talk-clear').click();
    expect($('talk-log').querySelectorAll('.msg').length).toBe(1);
  });

  test('위험 표현 → 걱정하는 표정 + 전화 버튼, 누르면 help_click 기록', async () => {
    const fetch = jest.fn(() => Promise.resolve({ ok: true, status: 201, json: () => Promise.resolve({}) }));
    loadPage({ apiBase: 'https://api.test', env: 'production', talkDelayMs: 0 }, fetch);
    $('talk-input').value = '그냥 사라지고 싶어';
    $('talk-form').dispatchEvent(new Event('submit', { cancelable: true }));
    await settle();
    const crisis = $('talk-log').querySelector('.msg-crisis');
    expect(crisis).not.toBeNull();
    const calls = crisis.querySelectorAll('a[href^="tel:"]');
    expect([...calls].map((a) => a.getAttribute('href'))).toEqual(['tel:109', 'tel:1577-0199']);
    expect(crisis.parentElement.querySelector('img').getAttribute('src')).toBe('assets/character/worried.png');
    calls[0].dispatchEvent(new MouseEvent('click', { cancelable: true }));
    await settle();
    const sent = fetch.mock.calls.filter(([url]) => String(url).endsWith('/events')).map(([, o]) => JSON.parse(o.body));
    expect(sent.find((e) => e.event === 'help_click').props).toEqual({ number: '109', from: 'talk' });
  });
});

test('메인 탭 아이콘 이미지가 실제로 있다', () => {
  const fs = require('fs');
  const path = require('path');
  loadPage({ apiBase: '', env: 'local' }, jest.fn());
  const imgs = document.querySelectorAll('.main-tab-circle img');
  expect(imgs).toHaveLength(3);
  imgs.forEach((img) => {
    expect(img.alt).toBe(''); // 탭 이름은 글자로 읽히므로 아이콘은 장식
    expect(fs.existsSync(path.join(__dirname, '..', img.getAttribute('src')))).toBe(true);
  });
});
