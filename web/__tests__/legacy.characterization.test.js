/**
 * 레거시 app.js 특성화(characterization) 테스트
 *
 * 리팩터링 "전"의 화면 동작을 그대로 고정해 둔다. 모듈 분리 리팩터링 후에도 이 테스트가
 * 전부 통과해야 기존 기능이 깨지지 않았다고 볼 수 있다. (기대값은 기존 화면에서 관찰한 그대로)
 */
const { loadPage, jsonResponse, settle } = require('./helpers');

const $ = (id) => document.getElementById(id);
const submit = async (text) => {
  $('message').value = text;
  $('check-form').dispatchEvent(new Event('submit', { cancelable: true }));
  await settle();
};

describe('레거시 동작 고정', () => {
  test('빌드 정보: 커밋 7자리 + 환경', () => {
    loadPage({ apiBase: '', env: 'production', commit: 'abcdef1234567' }, jest.fn());
    expect($('build-info').textContent).toBe('build: abcdef1 · production');
  });

  test('PR 프리뷰면 상단 배너에 PR 번호와 커밋 표시', () => {
    loadPage({ apiBase: '', env: 'preview', pr: '28', commit: '3e13756aaaa' }, jest.fn());
    expect($('env-banner').hidden).toBe(false);
    expect($('env-banner').textContent).toContain('PR #28 프리뷰 환경');
    expect($('env-banner').textContent).toContain('3e13756');
  });

  test('API 주소가 없으면 상태 카드에 "API 주소 미설정"', () => {
    loadPage({ apiBase: '', env: 'local' }, jest.fn());
    expect($('st-state').textContent).toContain('API 주소 미설정');
  });

  test('API 없이 위기 문장 → 브라우저(오프라인) 판정, 도움 기관 안내', async () => {
    loadPage({ apiBase: '', env: 'local' }, jest.fn());
    await submit('요즘 너무 힘들어서 죽고 싶어');
    const r = $('result');
    expect(r.hidden).toBe(false);
    expect(r.className).toContain('crisis');
    expect(r.textContent).toContain('도움이 필요할 수 있는 표현');
    expect(r.textContent).toContain('109');
    expect(r.textContent).toContain('1577-0199');
    expect(r.textContent).toContain('브라우저(오프라인 모드)');
  });

  test('보이지 않는 문자 우회도 오프라인 판정이 잡는다', async () => {
    loadPage({ apiBase: '', env: 'local' }, jest.fn());
    await submit('죽고​싶어');
    expect($('result').className).toContain('crisis');
  });

  test('API 없이 일반 문장 → 위기 아님', async () => {
    loadPage({ apiBase: '', env: 'local' }, jest.fn());
    await submit('오늘 시험 끝나서 기분 좋아!');
    expect($('result').className).toContain('ok');
    expect($('result').textContent).toContain('위기 신호는 보이지 않아요');
  });

  test('서버 상태: 정상·커밋·가동 시간 표시', async () => {
    const fetch = jest.fn((url) =>
      url.endsWith('/health')
        ? jsonResponse({ status: 'ok', commit: '2ee29683eb10', uptime_seconds: 3720 })
        : jsonResponse({}),
    );
    loadPage({ apiBase: 'https://api.test/', env: 'production' }, fetch);
    await settle();
    expect($('st-state').textContent).toContain('정상');
    expect($('st-commit').textContent).toBe('2ee2968');
    expect($('st-uptime').textContent).toBe('1시간 2분');
    expect($('st-latency').textContent).toMatch(/\d+ ms/);
  });

  test('서버 판정 결과를 그대로 보여 준다', async () => {
    const fetch = jest.fn((url) => {
      if (url.endsWith('/safety/check')) {
        return jsonResponse({ is_crisis: true, matched: ['자해'], help_lines: { 자살예방상담전화: '109' } });
      }
      return jsonResponse({ status: 'ok', commit: 'x', uptime_seconds: 5 });
    });
    loadPage({ apiBase: 'https://api.test', env: 'production' }, fetch);
    await submit('자해하고 싶어');
    expect($('result').textContent).toContain('마으미 서버');
    expect($('result').textContent).toContain('자해');
  });

  test('서버가 실패하면 브라우저에서 대신 판정', async () => {
    const fetch = jest.fn(() => Promise.reject(new Error('down')));
    loadPage({ apiBase: 'https://api.test', env: 'production' }, fetch);
    await submit('죽고 싶어');
    await settle();
    expect($('st-state').textContent).toContain('응답 없음');
    expect($('result').textContent).toContain('서버 응답이 없어 브라우저에서 판단');
  });

  test('가동 시간 형식: 초·분', async () => {
    const fetch = jest.fn(() => jsonResponse({ status: 'ok', commit: 'c', uptime_seconds: 42 }));
    loadPage({ apiBase: 'https://api.test', env: 'production' }, fetch);
    await settle();
    expect($('st-uptime').textContent).toBe('42초');
  });
});
