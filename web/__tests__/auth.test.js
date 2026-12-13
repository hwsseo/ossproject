/** 로그인 (브라우저 데모): 가입·로그인·잠금·저장 형식 */
const { webcrypto } = require('crypto');
const Auth = require('../js/auth');

function memoryStorage() {
  const data = {};
  return {
    data,
    getItem: (k) => (k in data ? data[k] : null),
    setItem: (k, v) => { data[k] = String(v); },
    removeItem: (k) => { delete data[k]; },
  };
}

function make(extra) {
  const storage = memoryStorage();
  let t = 1_000_000;
  const clock = { now: () => t, tick: (ms) => { t += ms; } };
  const auth = Auth.create(Object.assign({
    storage,
    subtle: webcrypto.subtle,
    getRandomValues: (a) => webcrypto.getRandomValues(a),
    now: clock.now,
  }, extra));
  return { auth, storage, clock };
}

test('가입하면 바로 로그인 상태, 비밀번호 원문은 저장하지 않는다', async () => {
  const { auth, storage } = make();
  const r = await auth.signUp('서현', 'maeumi1234', 'maeumi1234');
  expect(r).toEqual({ ok: true, name: '서현' });
  expect(auth.current()).toBe('서현');
  const saved = storage.data.maeumi_users;
  expect(saved).not.toContain('maeumi1234');
  const user = JSON.parse(saved)['서현'];
  expect(user.hash).toMatch(/^[0-9a-f]{64}$/);
  expect(user.salt).toMatch(/^[0-9a-f]{32}$/);
});

test('같은 비밀번호라도 사용자마다 salt 가 달라 해시가 다르다', async () => {
  const { auth, storage } = make();
  await auth.signUp('aa', 'samepassword');
  await auth.signUp('bb', 'samepassword');
  const users = JSON.parse(storage.data.maeumi_users);
  expect(users.aa.hash).not.toBe(users.bb.hash);
});

test.each([
  ['a', 'maeumi1234', undefined, '2~20자'],
  ['bad name!', 'maeumi1234', undefined, '2~20자'],
  ['서현', 'short', undefined, '8자 이상'],
  ['서현', 'maeumi1234', 'different1', '일치하지 않아요'],
])('가입 검증: %s / %s', async (name, pw, confirm, msg) => {
  const { auth } = make();
  const r = await auth.signUp(name, pw, confirm);
  expect(r.ok).toBe(false);
  expect(r.error).toContain(msg);
});

test('중복 닉네임 가입 불가', async () => {
  const { auth } = make();
  await auth.signUp('서현', 'maeumi1234');
  expect((await auth.signUp('서현', 'other12345')).error).toContain('이미 있는');
});

test('로그인 성공·실패, 없는 계정도 같은 문구', async () => {
  const { auth } = make();
  await auth.signUp('서현', 'maeumi1234');
  auth.logOut();
  expect(auth.current()).toBeNull();
  const wrong = await auth.logIn('서현', 'nope12345');
  const ghost = await auth.logIn('없는사람', 'nope12345');
  expect(wrong.error).toBe(ghost.error);
  expect((await auth.logIn(' 서현 ', 'maeumi1234')).ok).toBe(true);
  expect(auth.current()).toBe('서현');
});

test('5번 연속 실패하면 30초 잠금, 시간이 지나면 풀린다', async () => {
  const { auth, clock } = make();
  await auth.signUp('서현', 'maeumi1234');
  for (let i = 0; i < Auth.MAX_FAILS; i += 1) await auth.logIn('서현', 'wrongpass');
  const locked = await auth.logIn('서현', 'maeumi1234');
  expect(locked.ok).toBe(false);
  expect(locked.error).toMatch(/30초 뒤/);
  clock.tick(Auth.LOCK_MS + 1);
  expect((await auth.logIn('서현', 'maeumi1234')).ok).toBe(true);
});

test('세션에 있는 사용자가 지워졌으면 로그아웃 상태로 본다', async () => {
  const { auth, storage } = make();
  await auth.signUp('서현', 'maeumi1234');
  storage.data.maeumi_users = '{}';
  expect(auth.current()).toBeNull();
  storage.data.maeumi_users = '깨진 JSON';
  expect(auth.current()).toBeNull();
});

test('Web Crypto 가 없으면(https 아님) 가입·로그인 대신 안내 문구', async () => {
  const { auth } = make({ subtle: null, getRandomValues: null });
  expect((await auth.signUp('서현', 'maeumi1234')).error).toContain('https');
  expect((await auth.logIn('서현', 'maeumi1234')).error).toContain('https');
});

test('저장 공간을 못 쓰면 가입 실패', async () => {
  const storage = memoryStorage();
  storage.setItem = () => { throw new Error('QuotaExceeded'); };
  const auth = Auth.create({ storage, subtle: webcrypto.subtle, getRandomValues: (a) => webcrypto.getRandomValues(a) });
  expect((await auth.signUp('서현', 'maeumi1234')).error).toContain('저장 공간');
});
