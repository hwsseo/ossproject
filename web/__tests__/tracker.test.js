const Tracker = require('../js/tracker');

const okFetch = () => jest.fn(() => Promise.resolve({ ok: true }));

test('이벤트를 /events 로 보낸다', async () => {
  const fetch = okFetch();
  const t = Tracker.create({ apiBase: 'https://api.test/', userId: 'u1', fetch });
  const entry = await t.track('help_click', { experiment: 'crisis_ui_v2', variant: 'treatment', props: { number: '109' } });
  expect(entry.status).toBe('sent');
  const [url, opts] = fetch.mock.calls[0];
  expect(url).toBe('https://api.test/events');
  expect(JSON.parse(opts.body)).toEqual({ user_id: 'u1', event: 'help_click', experiment: 'crisis_ui_v2', variant: 'treatment', props: { number: '109' } });
  expect(opts.keepalive).toBe(true);
});

test('노출 이벤트는 한 페이지에서 한 번만', async () => {
  const fetch = okFetch();
  const t = Tracker.create({ apiBase: 'https://api.test', userId: 'u1', fetch });
  await t.exposureOnce('crisis_ui_v2', 'control');
  await t.exposureOnce('crisis_ui_v2', 'control');
  expect(fetch).toHaveBeenCalledTimes(1);
  expect(await t.exposureOnce(null, 'control')).toBeNull();
});

test('API 없으면 보내지 않고 기록만', async () => {
  const t = Tracker.create({ apiBase: '', userId: 'u1', fetch: okFetch() });
  expect((await t.track('page_view')).status).toBe('skipped');
  expect(t.log).toHaveLength(1);
});

test('서버 거부 / 네트워크 실패도 화면을 멈추지 않음', async () => {
  const rejected = Tracker.create({ apiBase: 'x', userId: 'u', fetch: jest.fn(() => Promise.resolve({ ok: false })) });
  expect((await rejected.track('page_view')).status).toBe('rejected');
  const failed = Tracker.create({ apiBase: 'x', userId: 'u', fetch: jest.fn(() => Promise.reject(new Error('down'))) });
  expect((await failed.track('page_view')).status).toBe('failed');
});
