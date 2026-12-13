/* 그림일기 그림판
 * create(canvas) → { setColor, setSize, setEraser, undo, clear, isEmpty, toDataURL }
 * - 마우스·터치·펜을 Pointer Events 하나로 처리
 * - 배경을 흰색으로 칠해 두어 JPEG 로 저장해도 검게 나오지 않게 한다
 * - 되돌리기는 최근 20획까지
 */
(function (root, factory) {
  var api = factory();
  if (typeof module === 'object' && module.exports) module.exports = api;
  root.MaeumiDrawpad = api;
})(typeof window !== 'undefined' ? window : globalThis, function () {
  'use strict';

  var BG = '#ffffff';
  var MAX_UNDO = 20;

  function create(canvas) {
    var ctx = canvas && canvas.getContext ? canvas.getContext('2d') : null;
    var pen = { color: '#e0507f', size: 6, eraser: false };
    var history = [];
    var drawing = false;
    var strokes = 0;
    var last = null;

    function paintBackground() {
      if (!ctx) return;
      ctx.save();
      ctx.globalCompositeOperation = 'source-over';
      ctx.fillStyle = BG;
      ctx.fillRect(0, 0, canvas.width, canvas.height);
      ctx.restore();
    }

    function snapshot() {
      if (!ctx) return;
      history.push({ data: ctx.getImageData(0, 0, canvas.width, canvas.height), strokes: strokes });
      if (history.length > MAX_UNDO) history.shift();
    }

    // 화면에 보이는 크기와 캔버스 픽셀 크기가 달라도 정확한 위치에 그리기
    function point(e) {
      var r = canvas.getBoundingClientRect();
      var sx = r.width ? canvas.width / r.width : 1;
      var sy = r.height ? canvas.height / r.height : 1;
      return { x: (e.clientX - r.left) * sx, y: (e.clientY - r.top) * sy };
    }

    function line(from, to) {
      ctx.globalCompositeOperation = 'source-over';
      ctx.strokeStyle = pen.eraser ? BG : pen.color;
      ctx.lineWidth = pen.eraser ? pen.size * 3 : pen.size;
      ctx.lineCap = 'round';
      ctx.lineJoin = 'round';
      ctx.beginPath();
      ctx.moveTo(from.x, from.y);
      ctx.lineTo(to.x, to.y);
      ctx.stroke();
    }

    function down(e) {
      if (!ctx) return;
      e.preventDefault();
      snapshot();
      drawing = true;
      last = point(e);
      line(last, { x: last.x + 0.01, y: last.y + 0.01 }); // 점 하나도 찍히게
      if (canvas.setPointerCapture && e.pointerId !== undefined) {
        try { canvas.setPointerCapture(e.pointerId); } catch (err) { /* 무시 */ }
      }
    }
    function move(e) {
      if (!drawing) return;
      e.preventDefault();
      var p = point(e);
      line(last, p);
      last = p;
    }
    function up() {
      if (!drawing) return;
      drawing = false;
      if (!pen.eraser) strokes += 1;
    }

    if (canvas) {
      canvas.addEventListener('pointerdown', down);
      canvas.addEventListener('pointermove', move);
      canvas.addEventListener('pointerup', up);
      canvas.addEventListener('pointerleave', up);
      canvas.addEventListener('pointercancel', up);
    }
    paintBackground();

    return {
      setColor: function (c) { pen.color = c; pen.eraser = false; },
      setSize: function (s) { pen.size = Math.max(1, Math.min(40, Number(s) || 6)); },
      setEraser: function (on) { pen.eraser = !!on; },
      pen: function () { return { color: pen.color, size: pen.size, eraser: pen.eraser }; },
      undo: function () {
        var prev = history.pop();
        if (!prev || !ctx) return false;
        ctx.putImageData(prev.data, 0, 0);
        strokes = prev.strokes;
        return true;
      },
      clear: function () { snapshot(); paintBackground(); strokes = 0; },
      reset: function () { history = []; paintBackground(); strokes = 0; },
      isEmpty: function () { return strokes === 0; },
      supported: function () { return !!ctx; },
      toDataURL: function () {
        if (!ctx) return null;
        return canvas.toDataURL('image/jpeg', 0.82); // 일기 여러 장을 저장할 수 있게 JPEG 로 용량 절약
      }
    };
  }

  return { create: create };
});
