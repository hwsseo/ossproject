/** 그림일기 그림판: 그리기 · 지우개 · 되돌리기 · 내보내기 */
const Drawpad = require('../js/drawpad');

function fakeCanvas() {
  const calls = [];
  const ctx = new Proxy({}, {
    get: (target, prop) => {
      if (prop in target) return target[prop];
      if (prop === 'getImageData') return () => ({ snapshot: calls.length });
      return (...args) => { calls.push([prop, ...args]); };
    },
    set: (target, prop, value) => { target[prop] = value; calls.push(['set:' + String(prop), value]); return true; },
  });
  const listeners = {};
  const canvas = {
    width: 600,
    height: 400,
    getContext: () => ctx,
    getBoundingClientRect: () => ({ left: 10, top: 20, width: 300, height: 200 }),
    addEventListener: (t, fn) => { listeners[t] = fn; },
    setPointerCapture: jest.fn(),
    toDataURL: jest.fn(() => 'data:image/jpeg;base64,AAAA'),
  };
  const fire = (type, x, y) => listeners[type]({ clientX: x, clientY: y, pointerId: 1, preventDefault() {} });
  return { canvas, ctx, calls, fire };
}

test('처음엔 흰 배경 + 비어 있음', () => {
  const { canvas, calls } = fakeCanvas();
  const pad = Drawpad.create(canvas);
  expect(pad.isEmpty()).toBe(true);
  expect(pad.supported()).toBe(true);
  expect(calls).toContainEqual(['set:fillStyle', '#ffffff']);
  expect(calls.find((c) => c[0] === 'fillRect')).toEqual(['fillRect', 0, 0, 600, 400]);
});

test('화면 좌표를 캔버스 픽셀로 바꿔 그린다 (2배 축소 표시)', () => {
  const { canvas, calls, fire } = fakeCanvas();
  const pad = Drawpad.create(canvas);
  pad.setColor('#5aa9e6');
  pad.setSize(10);
  fire('pointerdown', 60, 70); // (50,50) * 2 = (100,100)
  fire('pointermove', 110, 70);
  fire('pointerup');
  expect(calls).toContainEqual(['moveTo', 100, 100]);
  expect(calls).toContainEqual(['lineTo', 200, 100]);
  expect(calls).toContainEqual(['set:strokeStyle', '#5aa9e6']);
  expect(calls).toContainEqual(['set:lineWidth', 10]);
  expect(pad.isEmpty()).toBe(false);
  expect(canvas.setPointerCapture).toHaveBeenCalledWith(1);
});

test('누르지 않고 움직이면 그리지 않는다', () => {
  const { canvas, calls, fire } = fakeCanvas();
  Drawpad.create(canvas);
  const before = calls.length;
  fire('pointermove', 50, 50);
  fire('pointerup');
  expect(calls.length).toBe(before);
});

test('지우개는 배경색으로 굵게 칠하고, 획 수에 넣지 않는다', () => {
  const { canvas, calls, fire } = fakeCanvas();
  const pad = Drawpad.create(canvas);
  pad.setSize(4);
  pad.setEraser(true);
  expect(pad.pen().eraser).toBe(true);
  fire('pointerdown', 20, 30);
  fire('pointerup');
  expect(calls).toContainEqual(['set:strokeStyle', '#ffffff']);
  expect(calls).toContainEqual(['set:lineWidth', 12]);
  expect(pad.isEmpty()).toBe(true);
  pad.setColor('#000');
  expect(pad.pen().eraser).toBe(false);
});

test('굵기는 1~40 으로 제한', () => {
  const pad = Drawpad.create(fakeCanvas().canvas);
  pad.setSize(999);
  expect(pad.pen().size).toBe(40);
  pad.setSize(-3);
  expect(pad.pen().size).toBe(1);
  pad.setSize('abc');
  expect(pad.pen().size).toBe(6);
});

test('되돌리기 · 새로 그리기 · 초기화', () => {
  const { canvas, calls, fire } = fakeCanvas();
  const pad = Drawpad.create(canvas);
  expect(pad.undo()).toBe(false);
  fire('pointerdown', 20, 30);
  fire('pointerup');
  expect(pad.isEmpty()).toBe(false);
  expect(pad.undo()).toBe(true);
  expect(calls.some((c) => c[0] === 'putImageData')).toBe(true);
  expect(pad.isEmpty()).toBe(true);
  fire('pointerdown', 20, 30);
  fire('pointerup');
  pad.clear();
  expect(pad.isEmpty()).toBe(true);
  expect(pad.undo()).toBe(true); // 새로 그리기도 되돌릴 수 있다
  expect(pad.isEmpty()).toBe(false);
  pad.reset();
  expect(pad.undo()).toBe(false);
});

test('되돌리기 기록은 최대 20개', () => {
  const { canvas, fire } = fakeCanvas();
  const pad = Drawpad.create(canvas);
  for (let i = 0; i < 25; i += 1) { fire('pointerdown', 20, 30); fire('pointerup'); }
  let n = 0;
  while (pad.undo()) n += 1;
  expect(n).toBe(20);
});

test('JPEG 로 내보내기', () => {
  const { canvas } = fakeCanvas();
  const pad = Drawpad.create(canvas);
  expect(pad.toDataURL()).toBe('data:image/jpeg;base64,AAAA');
  expect(canvas.toDataURL).toHaveBeenCalledWith('image/jpeg', 0.82);
});

test('캔버스를 못 쓰는 환경에서도 오류 없이 동작', () => {
  const pad = Drawpad.create({ getContext: () => null, addEventListener() {} });
  expect(pad.supported()).toBe(false);
  expect(pad.undo()).toBe(false);
  expect(pad.toDataURL()).toBeNull();
  pad.clear();
  const none = Drawpad.create(null);
  expect(none.supported()).toBe(false);
});
