const Crisis = require('../js/crisis');

const crisis = { is_crisis: true, matched: ['죽고싶'], help_lines: { 자살예방상담전화: '109', 정신건강위기상담: '1577-0199' } };

test('오프라인 판정 규칙', () => {
  expect(Crisis.detectOffline('죽고 싶어').is_crisis).toBe(true);
  expect(Crisis.detectOffline('사라지고⁠싶다').is_crisis).toBe(true);
  expect(Crisis.detectOffline('').is_crisis).toBe(false);
  expect(Crisis.detectOffline(null).help_lines).toEqual({});
});

test('control: 기존 번호 목록 화면', () => {
  const box = document.createElement('div');
  Crisis.renderResult(box, crisis, '테스트', { variant: 'control' });
  expect(box.className).toBe('result crisis variant-control');
  expect(box.querySelector('.btn-call')).toBeNull();
  expect(box.querySelectorAll('a[href^="tel:"]')).toHaveLength(2);
});

test('treatment: 공감 문구 + 큰 전화 버튼', () => {
  const box = document.createElement('div');
  Crisis.renderResult(box, crisis, '테스트', { variant: 'treatment' });
  expect(box.textContent).toContain('혼자 견디지 않아도 괜찮아요');
  const call = box.querySelector('.btn-call');
  expect(call.getAttribute('href')).toBe('tel:109');
  expect(call.textContent).toContain('지금 109에 전화하기');
});

test('도움 기관 링크 클릭 → onHelpClick(번호)', () => {
  const box = document.createElement('div');
  const onHelpClick = jest.fn();
  Crisis.renderResult(box, crisis, '테스트', { variant: 'treatment', onHelpClick });
  box.querySelector('.btn-call').dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true }));
  box.querySelectorAll('li a')[1].dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true }));
  expect(onHelpClick.mock.calls).toEqual([['109'], ['1577-0199']]);
});

test('위기 아님: 변형 클래스 없이 안내', () => {
  const box = document.createElement('div');
  Crisis.renderResult(box, { is_crisis: false, matched: [], help_lines: {} }, '테스트');
  expect(box.className).toBe('result ok');
  expect(box.textContent).toContain('위기 신호는 보이지 않아요');
});
