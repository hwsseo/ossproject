/** 마음 일기장: 저장소 · 목록 · 로그인 화면과 연결 */
const { webcrypto } = require('crypto');
const Diary = require('../js/diary');
const { loadPage, settle } = require('./helpers');

const $ = (id) => document.getElementById(id);

function memoryStorage() {
  const data = {};
  return {
    data,
    getItem: (k) => (k in data ? data[k] : null),
    setItem: (k, v) => { data[k] = String(v); },
    removeItem: (k) => { delete data[k]; },
  };
}

describe('저장소', () => {
  test('사용자별로 따로 저장, 최신 날짜부터', () => {
    const s = memoryStorage();
    const a = Diary.createStore(s, '서현');
    const b = Diary.createStore(s, '친구');
    a.add({ type: 'text', date: '2026-12-01', text: '첫 일기' });
    a.add({ type: 'text', date: '2026-12-14', text: '오늘 일기' });
    b.add({ type: 'text', date: '2026-12-14', text: '친구 일기' });
    expect(a.list().map((e) => e.text)).toEqual(['오늘 일기', '첫 일기']);
    expect(b.list()).toHaveLength(1);
  });

  test('같은 날짜면 나중에 쓴 일기가 먼저', () => {
    const store = Diary.createStore(memoryStorage(), 'u');
    store.add({ type: 'text', date: '2026-12-14', text: '아침', createdAt: '2026-12-14T00:00:00Z' });
    store.add({ type: 'text', date: '2026-12-14', text: '저녁', createdAt: '2026-12-14T12:00:00Z' });
    expect(store.list()[0].text).toBe('저녁');
  });

  test('검증: 빈 글, 그림 없음, 이상한 이미지 형식', () => {
    const store = Diary.createStore(memoryStorage(), 'u');
    expect(store.add({ type: 'text', text: '   ' }).error).toContain('한 줄이라도');
    expect(store.add({ type: 'drawing' }).error).toContain('그림을 그려');
    expect(store.add({ type: 'drawing', image: 'javascript:alert(1)' }).error).toContain('형식');
    expect(store.add({ type: 'drawing', image: 'data:image/jpeg;base64,AAAA' }).ok).toBe(true);
  });

  test('제목·본문 길이 제한, 잘못된 날짜는 오늘로', () => {
    const r = Diary.validate({ type: 'text', title: 'ㄱ'.repeat(100), text: 'ㄴ'.repeat(3000), date: '어제' });
    expect(r.entry.title).toHaveLength(40);
    expect(r.entry.text).toHaveLength(2000);
    expect(r.entry.date).toBe(Diary.today());
    expect(r.entry.image).toBeNull();
  });

  test('삭제 · 깨진 데이터 · 저장 공간 부족', () => {
    const s = memoryStorage();
    const store = Diary.createStore(s, 'u');
    const { entry } = store.add({ type: 'text', text: '지울 일기' });
    expect(store.remove('없는id')).toBe(false);
    expect(store.remove(entry.id)).toBe(true);
    expect(store.list()).toEqual([]);
    s.data.maeumi_diary_u = '{깨짐';
    expect(store.list()).toEqual([]);
    s.data.maeumi_diary_u = '{"a":1}';
    expect(store.list()).toEqual([]);
    s.setItem = () => { throw new Error('QuotaExceeded'); };
    expect(store.add({ type: 'text', text: '가득' }).error).toContain('저장 공간');
  });

  test('날짜 표시', () => {
    expect(Diary.prettyDate('2026-12-14')).toBe('12월 14일 (월)');
    expect(Diary.prettyDate('엉뚱')).toBe('엉뚱');
    expect(Diary.prettyDate('')).toBe('');
    expect(Diary.today(new Date(2026, 0, 5).getTime())).toBe('2026-01-05');
  });
});

describe('목록 그리기', () => {
  test('빈 목록 안내', () => {
    const box = document.createElement('div');
    Diary.renderList(box, []);
    expect(box.textContent).toContain('아직 쓴 일기가 없어요');
  });

  test('카드 내용 + 두 번 눌러야 삭제', () => {
    const box = document.createElement('div');
    const onDelete = jest.fn();
    Diary.renderList(box, [
      { id: '1', type: 'drawing', date: '2026-12-14', mood: 'excited', title: '바다', text: '파도', image: 'data:image/jpeg;base64,AAAA' },
      { id: '2', type: 'text', date: '2026-12-13', mood: 'neutral', title: '', text: '<b>그냥</b> 하루' },
    ], { onDelete, characterSrc: (m) => 'assets/character/' + m + '.png' });
    const cards = box.querySelectorAll('.diary-card');
    expect(cards).toHaveLength(2);
    expect(cards[0].textContent).toContain('🎨 그림일기 · 🤩 설레요');
    expect(cards[0].querySelector('.diary-image').alt).toBe('바다 그림일기 그림');
    expect(cards[1].querySelector('.diary-title')).toBeNull();
    expect(cards[1].querySelector('b')).toBeNull(); // 일기 내용은 HTML 로 해석하지 않는다
    const del = cards[0].querySelector('.chip-danger');
    del.click();
    expect(onDelete).not.toHaveBeenCalled();
    expect(del.textContent).toBe('정말 삭제할까요?');
    del.click();
    expect(onDelete).toHaveBeenCalledWith('1');
  });
});

describe('화면 연결', () => {
  let ctx;
  beforeEach(() => {
    window.localStorage.clear();
    Object.defineProperty(window, 'crypto', { value: webcrypto, configurable: true });
    ctx = new Proxy({}, { get: (t, p) => (p in t ? t[p] : () => ({})), set: (t, p, v) => { t[p] = v; return true; } });
    HTMLCanvasElement.prototype.getContext = () => ctx;
    HTMLCanvasElement.prototype.toDataURL = () => 'data:image/jpeg;base64,AAAA';
  });

  const page = () => loadPage({ apiBase: '', env: 'local' }, jest.fn());
  async function signUp(name = '서현', pw = 'maeumi1234', pw2 = pw) {
    $('login-open').click();
    document.querySelector('[data-auth-mode="signup"]').click();
    $('auth-name').value = name;
    $('auth-pw').value = pw;
    $('auth-pw2').value = pw2;
    $('auth-form').dispatchEvent(new Event('submit', { cancelable: true }));
    await settle(10);
    await new Promise((r) => setTimeout(r, 300)); // PBKDF2
    await settle(5);
  }
  const save = () => $('diary-form').dispatchEvent(new Event('submit', { cancelable: true }));

  test('로그인 전: 일기장은 잠겨 있고, 위기 체험은 로그인 없이 쓸 수 있다', () => {
    page();
    expect($('diary-locked').hidden).toBe(false);
    expect($('diary-app').hidden).toBe(true);
    $('main-tab-try').click();
    expect($('try').hidden).toBe(false);
    expect($('login-open').hidden).toBe(false);
  });

  test('로그인 창 열기·닫기 (× · 바깥 클릭 · Esc)', () => {
    page();
    $('diary-login').click();
    expect($('auth-dialog').hidden).toBe(false);
    expect(document.activeElement).toBe($('auth-name'));
    $('auth-close').click();
    expect($('auth-dialog').hidden).toBe(true);
    $('login-open').click();
    $('auth-dialog').dispatchEvent(new MouseEvent('click', { bubbles: true }));
    expect($('auth-dialog').hidden).toBe(true);
    $('login-open').click();
    document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape' }));
    expect($('auth-dialog').hidden).toBe(true);
  });

  test('회원가입 탭 전환 시 비밀번호 확인 칸이 나온다', () => {
    page();
    $('login-open').click();
    expect($('auth-pw2-field').hidden).toBe(true);
    document.querySelector('[data-auth-mode="signup"]').click();
    expect($('auth-pw2-field').hidden).toBe(false);
    expect($('auth-submit').textContent).toBe('가입하고 시작하기');
  });

  test('가입 실패하면 창에 이유가 보인다', async () => {
    page();
    await signUp('서현', 'short');
    expect($('auth-dialog').hidden).toBe(false);
    expect($('auth-msg').textContent).toContain('8자 이상');
  });

  test('가입 → 글 일기 저장 → 목록 → 로그아웃 → 다시 로그인', async () => {
    page();
    await signUp();
    expect($('auth-dialog').hidden).toBe(true);
    expect($('auth-user').textContent).toContain('서현');
    expect($('diary-app').hidden).toBe(false);
    expect($('diary-date').value).toBe(Diary.today());

    save();
    expect($('diary-msg').textContent).toContain('한 줄이라도');

    $('diary-title-input').value = '시험 끝난 날';
    $('diary-text').value = '시험 끝나서 너무 행복해';
    save();
    expect($('diary-msg').textContent).toContain('저장했어요');
    expect($('diary-count').textContent).toBe('1');
    expect($('diary-list').textContent).toContain('시험 끝난 날');
    expect($('diary-mascot').dataset.emotion).toBe('happy'); // 기분을 안 고르면 글로 판단
    expect($('diary-text').value).toBe('');

    $('logout-btn').click();
    expect($('diary-app').hidden).toBe(true);
    expect($('login-open').hidden).toBe(false);

    $('login-open').click();
    $('auth-name').value = '서현';
    $('auth-pw').value = 'maeumi1234';
    $('auth-form').dispatchEvent(new Event('submit', { cancelable: true }));
    await new Promise((r) => setTimeout(r, 300));
    await settle(5);
    expect($('diary-count').textContent).toBe('1');
  });

  test('기분 직접 고르기 · 다시 누르면 해제', async () => {
    page();
    await signUp();
    const chip = document.querySelector('[data-diary-mood="angry"]');
    chip.click();
    expect(chip.getAttribute('aria-pressed')).toBe('true');
    expect($('diary-mascot').dataset.emotion).toBe('angry');
    chip.click();
    expect(chip.getAttribute('aria-pressed')).toBe('false');
    document.querySelector('[data-diary-mood="love"]').click();
    $('diary-text').value = '그냥 하루';
    save();
    expect($('diary-list').textContent).toContain('🥰 고마워요');
  });

  test('그림일기: 그리지 않으면 저장 안 됨, 그리면 그림과 함께 저장', async () => {
    page();
    await signUp();
    $('tab-drawing').click();
    expect($('draw-area').hidden).toBe(false);
    expect($('diary-text-label').textContent).toContain('그림 설명');
    save();
    expect($('diary-msg').textContent).toContain('그림을 먼저');

    document.querySelector('[aria-label="하늘 펜"]').click();
    expect(window.MaeumiApp.drawpad.pen().color).toBe('#5aa9e6');
    $('pen-size').value = '12';
    $('pen-size').dispatchEvent(new Event('input'));
    expect(window.MaeumiApp.drawpad.pen().size).toBe(12);
    $('pen-eraser').click();
    expect($('pen-eraser').getAttribute('aria-pressed')).toBe('true');
    $('pen-eraser').click();

    const canvas = $('draw-canvas');
    canvas.dispatchEvent(Object.assign(new MouseEvent('pointerdown', { clientX: 5, clientY: 5 })));
    canvas.dispatchEvent(new MouseEvent('pointerup'));
    $('pen-undo').click();
    expect(window.MaeumiApp.drawpad.isEmpty()).toBe(true);
    canvas.dispatchEvent(new MouseEvent('pointerdown', { clientX: 5, clientY: 5 }));
    canvas.dispatchEvent(new MouseEvent('pointerup'));
    $('pen-clear').click();
    $('pen-undo').click();

    $('diary-text').value = '바다 보러 간 날';
    save();
    const card = $('diary-list').querySelector('.diary-drawing');
    expect(card).not.toBeNull();
    expect(card.querySelector('.diary-image').getAttribute('src')).toBe('data:image/jpeg;base64,AAAA');
    $('tab-text').click();
    expect($('draw-area').hidden).toBe(true);
  });

  test('일기에 위험 표현이 있으면 저장하고 도움 기관 안내를 먼저 보여 준다', async () => {
    page();
    await signUp();
    $('diary-text').value = '요즘 너무 힘들어서 죽고 싶어';
    save();
    expect($('diary-count').textContent).toBe('1');
    expect($('diary-help').hidden).toBe(false);
    expect($('diary-help').querySelector('.btn-call').textContent).toContain('109');
    expect($('diary-mascot').dataset.emotion).toBe('crisis');
    $('diary-text').value = '오늘은 좀 나아졌어';
    save();
    expect($('diary-help').hidden).toBe(true);
  });

  test('목록에서 일기 삭제', async () => {
    page();
    await signUp();
    $('diary-text').value = '지울 일기';
    save();
    const del = $('diary-list').querySelector('.chip-danger');
    del.click();
    del.click();
    expect($('diary-count').textContent).toBe('0');
  });

  test('그림판을 못 쓰는 브라우저면 그림일기 탭에서 안내', () => {
    HTMLCanvasElement.prototype.getContext = () => null;
    page();
    window.localStorage.setItem('maeumi_users', JSON.stringify({ u: { salt: '00', hash: 'x' } }));
    window.localStorage.setItem('maeumi_session', 'u');
    page();
    $('tab-drawing').click();
    expect($('diary-msg').textContent).toContain('그림판을 쓸 수 없어요');
  });
});
