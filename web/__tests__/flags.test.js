/** 브라우저 플래그 평가기 — 서버(Python)와 같은 결과를 내는지 */
const path = require('path');
const fs = require('fs');
const Flags = require('../js/flags');

const vectors = JSON.parse(
  fs.readFileSync(path.resolve(__dirname, '../../config/hash-vectors.json'), 'utf8'),
).vectors;
const repoFlags = JSON.parse(fs.readFileSync(path.resolve(__dirname, '../../config/flags.json'), 'utf8'));

const ctx = (userId, extra) => Object.assign({ userId, groups: [], env: 'production' }, extra);

describe('해시 (서버와 동일)', () => {
  test('FNV-1a 표준값', () => {
    expect(Flags.fnv1a32('')).toBe(0x811c9dc5);
    expect(Flags.fnv1a32('a')).toBe(0xe40c292c);
    expect(Flags.fnv1a32('foobar')).toBe(0xbf9cf968);
  });
  test.each(vectors)('공용 벡터 $salt / $user → $bucket', (v) => {
    expect(Flags.bucket(v.salt, v.user)).toBe(v.bucket);
  });
});

describe('플래그 평가 우선순위', () => {
  const flag = { enabled: true, rollout: 0, allow_users: ['beta-01'], allow_groups: ['beta'] };
  test('대상 사용자', () => expect(Flags.evaluate('f', flag, ctx('beta-01')).reason).toBe('target_user'));
  test('대상 그룹', () => expect(Flags.evaluate('f', flag, ctx('x', { groups: ['beta'] })).reason).toBe('target_group'));
  test('비대상', () => expect(Flags.evaluate('f', flag, ctx('x')).enabled).toBe(false));
  test('꺼짐', () => expect(Flags.evaluate('f', Object.assign({}, flag, { enabled: false }), ctx('beta-01')).reason).toBe('disabled'));
  test('환경 제외', () => expect(Flags.evaluate('f', Object.assign({}, flag, { envs: ['preview'] }), ctx('beta-01')).reason).toBe('env_excluded'));
  test('override 우선', () => expect(Flags.evaluate('f', flag, ctx('beta-01'), { f: false })).toEqual({ enabled: false, reason: 'override' }));
  test('rollout 100% / 비율 범위 보정', () => {
    expect(Flags.evaluate('f', { enabled: true, rollout: 100 }, ctx('anyone')).enabled).toBe(true);
    expect(Flags.evaluate('f', { enabled: true, rollout: 500 }, ctx('anyone')).enabled).toBe(true);
    expect(Flags.evaluate('f', { enabled: true, rollout: -3 }, ctx('anyone')).enabled).toBe(false);
  });
  test('비율을 올려도 기존 사용자 유지 (Canary 전제)', () => {
    const users = Array.from({ length: 2000 }, (_, i) => 'u' + i);
    let prev = new Set();
    [1, 10, 50, 100].forEach((pct) => {
      const now = new Set(users.filter((u) => Flags.evaluate('canary', { enabled: true, rollout: pct }, ctx(u)).enabled));
      prev.forEach((u) => expect(now.has(u)).toBe(true));
      prev = now;
    });
  });
});

describe('A/B 할당', () => {
  const exp = repoFlags.flags.crisis_ui_v2;
  test('같은 사용자는 항상 같은 변형', () => {
    const v = Flags.assign('crisis_ui_v2', exp, ctx('user-abc')).variant;
    for (let i = 0; i < 20; i += 1) expect(Flags.assign('crisis_ui_v2', exp, ctx('user-abc')).variant).toBe(v);
  });
  test('대략 50:50', () => {
    let t = 0;
    for (let i = 0; i < 10000; i += 1) if (Flags.assign('crisis_ui_v2', exp, ctx('u' + i)).variant === 'treatment') t += 1;
    expect(t).toBeGreaterThan(4700);
    expect(t).toBeLessThan(5300);
  });
  test('QA 강제 변형 / kill switch / 대상 아님', () => {
    expect(Flags.assign('crisis_ui_v2', exp, ctx('qa-treatment'))).toEqual({ variant: 'treatment', reason: 'forced' });
    expect(Flags.assign('crisis_ui_v2', exp, ctx('x'), { crisis_ui_v2: false }).variant).toBeNull();
    expect(Flags.assign('crisis_ui_v2', Object.assign({}, exp, { enabled: false }), ctx('x')).variant).toBeNull();
  });
});

test('snapshot: 저장소 flags.json 전체 평가 (플래그 3개 이상)', () => {
  const snap = Flags.snapshot(repoFlags, ctx('qa-control'));
  expect(Object.keys(snap.flags).length).toBeGreaterThanOrEqual(3);
  expect(snap.experiments.crisis_ui_v2).toBe('control');
  expect(snap.flags.daily_checkin).toBe(true); // qa 계정은 대상 사용자
  expect(snap.flags.maintenance_banner).toBe(false);
  expect(snap.config_source).toBe('client');
});

test('UTF-8 인코딩: 한글·이모지(서로게이트 쌍)', () => {
  expect(Flags.utf8Bytes('A')).toEqual([0x41]);
  expect(Flags.utf8Bytes('é')).toEqual([0xc3, 0xa9]);
  expect(Flags.utf8Bytes('마')).toEqual([0xeb, 0xa7, 0x88]);
  expect(Flags.utf8Bytes('😀')).toEqual([0xf0, 0x9f, 0x98, 0x80]);
});
