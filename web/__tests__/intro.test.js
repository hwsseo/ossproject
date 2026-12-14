/** 첫 화면 인트로: 인사 문장 순서 → 회원가입 창 */
const { webcrypto } = require('crypto');
const { loadPage } = require('./helpers');

const $ = (id) => document.getElementById(id);
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
const LINES = [
  '안녕하세요, 저는 마으미예요!',
  '기쁜 일, 슬픈 일, 고민 다 저에게 털어놓을 준비 되셨나요?',
  '마으미에게 오신 것을 환영해요!',
];

beforeEach(() => {
  window.sessionStorage.clear();
  window.localStorage.clear();
  Object.defineProperty(window, 'crypto', { value: webcrypto, configurable: true });
});

const page = (extra) => loadPage(Object.assign({ apiBase: '', env: 'local', intro: true, introMs: 30 }, extra), jest.fn());

test('세 문장이 표정과 함께 차례로 나오고, 끝나면 회원가입 창', async () => {
  page();
  expect($('intro').hidden).toBe(false);
  expect(document.body.classList.contains('modal-open')).toBe(true);
  expect(document.activeElement).toBe($('intro-skip'));

  const seen = [$('intro-line').textContent];
  const faces = [$('intro-face').getAttribute('src')];
  expect(document.querySelectorAll('.intro-dots span.on')).toHaveLength(1);
  await wait(40);
  seen.push($('intro-line').textContent);
  faces.push($('intro-face').getAttribute('src'));
  await wait(30);
  seen.push($('intro-line').textContent);
  faces.push($('intro-face').getAttribute('src'));
  expect(seen).toEqual(LINES);
  expect(faces).toEqual(['assets/character/happy.png', 'assets/character/curious.png', 'assets/character/love.png']);
  expect(document.querySelectorAll('.intro-dots span')[2].classList.contains('on')).toBe(true);

  await wait(40);
  expect($('intro').hidden).toBe(true);
  expect($('auth-dialog').hidden).toBe(false);
  expect($('auth-title').textContent).toBe('마으미 회원가입');
  expect($('auth-pw2-field').hidden).toBe(false);
  expect(window.sessionStorage.getItem('maeumi_intro_seen')).toBe('1');
});

test('건너뛰기 → 바로 회원가입 창, 남은 문장은 더 넘어가지 않음', async () => {
  page({ introMs: 1000 });
  $('intro-skip').click();
  expect($('intro').hidden).toBe(true);
  expect($('auth-dialog').hidden).toBe(false);
  expect($('auth-title').textContent).toBe('마으미 회원가입');
  $('intro-skip').click(); // 이미 끝났으면 아무 일도 없음
  expect($('auth-dialog').hidden).toBe(false);
});

test('Esc 로 인트로를 건너뛰면 회원가입 창은 닫히지 않고 남는다', () => {
  page({ introMs: 1000 });
  document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true }));
  expect($('intro').hidden).toBe(true);
  expect($('auth-dialog').hidden).toBe(false);
  document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true }));
  expect($('auth-dialog').hidden).toBe(true); // 두 번째 Esc 는 회원가입 창 닫기
});

test('같은 세션에서 이미 봤으면 다시 안 보여 준다', () => {
  window.sessionStorage.setItem('maeumi_intro_seen', '1');
  page();
  expect($('intro').hidden).toBe(true);
  expect($('auth-dialog').hidden).toBe(true);
});

test('이미 로그인한 사용자에게는 안 보여 준다', () => {
  window.localStorage.setItem('maeumi_users', JSON.stringify({ 서현: { salt: '00', hash: 'x' } }));
  window.localStorage.setItem('maeumi_session', '서현');
  page();
  expect($('intro').hidden).toBe(true);
  expect($('auth-dialog').hidden).toBe(true);
});

test('설정으로 끌 수 있다 (intro: false)', () => {
  page({ intro: false });
  expect($('intro').hidden).toBe(true);
});
