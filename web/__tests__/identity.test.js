const Identity = require('../js/identity');

function memoryStorage() {
  const m = {};
  return { getItem: (k) => (k in m ? m[k] : null), setItem: (k, v) => { m[k] = String(v); }, m };
}

test('처음 방문하면 ID를 만들고 다음에도 같은 ID', () => {
  const s = memoryStorage();
  const a = Identity.getUserId(s, '');
  expect(a).toMatch(/^[A-Za-z0-9_-]{1,64}$/);
  expect(Identity.getUserId(s, '')).toBe(a);
});

test('?as= 로 QA 계정 지정 (저장된 ID보다 우선)', () => {
  const s = memoryStorage();
  Identity.getUserId(s, '');
  expect(Identity.getUserId(s, '?as=qa-treatment')).toBe('qa-treatment');
});

test('잘못된 ?as= 값은 무시', () => {
  const s = memoryStorage();
  expect(Identity.getUserId(s, '?as=<script>')).not.toBe('<script>');
});

test('저장소가 망가져도 동작 (사파리 비공개 모드 등)', () => {
  const broken = { getItem: () => { throw new Error('denied'); }, setItem: () => { throw new Error('denied'); } };
  expect(Identity.getUserId(broken, '')).toMatch(/^[A-Za-z0-9_-]+$/);
});

test('crypto.randomUUID 가 없으면 대체 ID', () => {
  const orig = global.crypto;
  Object.defineProperty(global, 'crypto', { value: undefined, configurable: true });
  expect(Identity.randomId()).toMatch(/^u-/);
  Object.defineProperty(global, 'crypto', { value: orig, configurable: true });
});

test('그룹: 주소로 받으면 저장해 두고 계속 사용, 이상한 값은 버림', () => {
  const s = memoryStorage();
  expect(Identity.getGroups(s, '?groups=beta,<x>,ops')).toEqual(['beta', 'ops']);
  expect(Identity.getGroups(s, '')).toEqual(['beta', 'ops']);
  expect(Identity.getGroups(memoryStorage(), '')).toEqual([]);
});
