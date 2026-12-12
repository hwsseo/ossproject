/** 화면 통합: Feature Flag 토글 · A/B 변형 화면 · 이벤트 추적 */
const fs = require('fs');
const path = require('path');
const { loadPage, jsonResponse, settle } = require('./helpers');

const repoFlags = JSON.parse(fs.readFileSync(path.resolve(__dirname, '../../config/flags.json'), 'utf8'));
const $ = (id) => document.getElementById(id);

function serverFetch(snapshot, calls) {
  return jest.fn((url, opts) => {
    calls.push({ url, body: opts && opts.body ? JSON.parse(opts.body) : null });
    if (url.includes('/flags?')) return jsonResponse(snapshot);
    if (url.endsWith('/safety/check')) {
      const msg = JSON.parse(opts.body).message;
      const crisis = msg.includes('죽고');
      return jsonResponse({ is_crisis: crisis, matched: crisis ? ['죽고싶'] : [], help_lines: crisis ? { 자살예방상담전화: '109' } : {} });
    }
    if (url.endsWith('/events')) return jsonResponse({}, 201);
    return jsonResponse({ status: 'ok', commit: 'abc', uptime_seconds: 1 });
  });
}

const snap = (over) => Object.assign({
  config_version: 3, config_source: 'remote',
  flags: { crisis_ui_v2: true, self_care_tips: false, daily_checkin: false, maintenance_banner: false },
  experiments: { crisis_ui_v2: 'treatment' },
}, over);

async function submit(text) {
  $('message').value = text;
  $('check-form').dispatchEvent(new Event('submit', { cancelable: true }));
  await settle(8);
}
const events = (calls) => calls.filter((c) => c.url.endsWith('/events')).map((c) => c.body);

beforeEach(() => window.history.replaceState(null, '', '/'));

test('treatment 사용자: 새 위기 화면 + 노출·전환 이벤트(변형 포함)', async () => {
  const calls = [];
  loadPage({ apiBase: 'https://api.test', env: 'production' }, serverFetch(snap(), calls));
  await settle();
  await submit('죽고 싶어');
  expect($('result').querySelector('.btn-call')).not.toBeNull();
  $('result').querySelector('.btn-call').dispatchEvent(new MouseEvent('click', { cancelable: true }));
  await settle();
  const ev = events(calls);
  expect(ev.map((e) => e.event)).toEqual(expect.arrayContaining(['page_view', 'check_submit', 'exposure', 'help_click']));
  const exposure = ev.find((e) => e.event === 'exposure');
  expect(exposure).toMatchObject({ experiment: 'crisis_ui_v2', variant: 'treatment' });
  expect(ev.find((e) => e.event === 'help_click')).toMatchObject({ experiment: 'crisis_ui_v2', variant: 'treatment', props: { number: '109' } });
  expect($('flag-info').textContent).toContain('treatment');
});

test('control 사용자: 기존 화면, 노출은 1번만', async () => {
  const calls = [];
  loadPage({ apiBase: 'https://api.test', env: 'production' }, serverFetch(snap({ experiments: { crisis_ui_v2: 'control' } }), calls));
  await settle();
  await submit('죽고 싶어');
  await submit('죽고 싶어');
  expect($('result').querySelector('.btn-call')).toBeNull();
  expect(events(calls).filter((e) => e.event === 'exposure')).toHaveLength(1);
});

test('self_care_tips 켜짐: 위기 아닐 때 팁 카드 + tips_view/tips_click', async () => {
  const calls = [];
  loadPage({ apiBase: 'https://api.test', env: 'production' },
    serverFetch(snap({ flags: { self_care_tips: true } }), calls));
  await settle();
  await submit('오늘 기분 좋아');
  const card = $('result').querySelector('.tips');
  expect(card).not.toBeNull();
  const before = card.querySelector('p').textContent;
  card.querySelector('button').click();
  await settle();
  expect(card.querySelector('p').textContent).not.toBe(before);
  expect(events(calls).map((e) => e.event)).toEqual(expect.arrayContaining(['tips_view', 'tips_click']));
});

test('self_care_tips 꺼짐: 팁 카드 없음', async () => {
  loadPage({ apiBase: 'https://api.test', env: 'production' }, serverFetch(snap(), []));
  await settle();
  await submit('오늘 기분 좋아');
  expect($('result').querySelector('.tips')).toBeNull();
});

test('daily_checkin·maintenance_banner 토글', async () => {
  const calls = [];
  loadPage({ apiBase: 'https://api.test', env: 'production' },
    serverFetch(snap({ flags: { daily_checkin: true, maintenance_banner: true } }), calls));
  await settle();
  expect($('checkin').hidden).toBe(false);
  expect($('maint-banner').hidden).toBe(false);
  document.querySelector('[data-mood="tired"]').click();
  await settle();
  expect($('checkin-msg').textContent).toContain('지쳤어요');
  expect(events(calls).find((e) => e.event === 'checkin_submit').props).toEqual({ mood: 'tired' });
});

test('서버 /flags 실패 → flags.json 으로 브라우저에서 같은 규칙 계산 (QA 계정 ?as=)', async () => {
  window.history.replaceState(null, '', '/?as=qa-treatment');
  const fetch = jest.fn((url) => {
    if (url.includes('/flags?')) return Promise.reject(new Error('cold start'));
    if (url === 'flags.json') return jsonResponse(repoFlags);
    return jsonResponse({ status: 'ok', commit: 'c', uptime_seconds: 1 });
  });
  loadPage({ apiBase: 'https://api.test', env: 'production' }, fetch);
  await settle(8);
  expect(window.MaeumiApp.userId).toBe('qa-treatment');
  expect(window.MaeumiApp.state.variant).toBe('treatment');
  expect(window.MaeumiApp.state.source).toBe('client');
  expect($('checkin').hidden).toBe(false); // qa 계정은 daily_checkin 대상 사용자
});

test('플래그를 전혀 못 받아도 기본(control) 화면', async () => {
  loadPage({ apiBase: '', env: 'local' }, jest.fn(() => Promise.reject(new Error('x'))));
  await settle();
  await submit('죽고 싶어');
  expect($('result').className).toContain('variant-control');
  expect($('flag-info').textContent).toBe('flags: -');
});

test('샘플 문장 버튼과 새로고침', async () => {
  const fetch = serverFetch(snap(), []);
  loadPage({ apiBase: 'https://api.test', env: 'production' }, fetch);
  document.querySelector('[data-sample]').click();
  expect($('message').value.length).toBeGreaterThan(0);
  $('refresh-status').click();
  await settle();
  expect($('st-state').textContent).toContain('정상');
});
