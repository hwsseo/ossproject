/* 위기 판정 결과 화면
 * - detectOffline: 서버에 닿지 못할 때 쓰는 브라우저 내 판정 (서버와 같은 규칙)
 * - renderResult : A/B 변형별 결과 화면
 *     control   = 기존 화면 (도움 기관 번호 목록)
 *     treatment = 공감 문구 + 큰 '지금 109에 전화하기' 버튼 + 말하기 어려울 때 대안
 *   도움 기관 링크(tel:) 클릭 → onHelpClick(번호) 로 전환 이벤트를 알린다.
 */
(function (root, factory) {
  var api = factory();
  if (typeof module === 'object' && module.exports) module.exports = api;
  root.MaeumiCrisis = api;
})(typeof window !== 'undefined' ? window : globalThis, function () {
  'use strict';

  var KEYWORDS = ['죽고싶', '자살', '자해', '사라지고싶', '살기싫'];
  var HELP = { 자살예방상담전화: '109', 정신건강위기상담: '1577-0199' };
  var INVISIBLE = /[​-‍⁠﻿­]/g;

  function detectOffline(message) {
    var text = String(message || '').replace(INVISIBLE, '').replace(/\s+/g, '');
    var matched = KEYWORDS.filter(function (k) { return text.indexOf(k) !== -1; });
    return { is_crisis: matched.length > 0, matched: matched, help_lines: matched.length ? HELP : {} };
  }

  function el(tag, text, className) {
    var node = document.createElement(tag);
    if (text) node.textContent = text;
    if (className) node.className = className;
    return node;
  }

  function telLink(number, label, className, onHelpClick) {
    var a = el('a', label || number, className);
    a.href = 'tel:' + number;
    a.addEventListener('click', function () { if (onHelpClick) onHelpClick(number); });
    return a;
  }

  function helpList(helpLines, onHelpClick) {
    var ul = document.createElement('ul');
    Object.keys(helpLines).forEach(function (name) {
      var li = document.createElement('li');
      li.appendChild(document.createTextNode(name + ' '));
      li.appendChild(telLink(helpLines[name], helpLines[name], '', onHelpClick));
      ul.appendChild(li);
    });
    return ul;
  }

  function renderCrisisControl(box, result, onHelpClick) {
    box.appendChild(el('h3', '🆘 도움이 필요할 수 있는 표현이 보여요'));
    box.appendChild(el('p', '마으미는 이럴 때 일반 대화보다 아래 도움 기관 안내를 먼저 보여 줍니다.'));
    box.appendChild(helpList(result.help_lines, onHelpClick));
  }

  function renderCrisisTreatment(box, result, onHelpClick) {
    box.appendChild(el('h3', '💛 많이 힘드셨겠어요. 혼자 견디지 않아도 괜찮아요'));
    box.appendChild(el('p', '지금 바로 이야기를 들어 줄 사람이 있어요. 24시간, 무료로 연결돼요.'));
    var first = Object.keys(result.help_lines)[0];
    if (first) {
      box.appendChild(telLink(result.help_lines[first], '📞 지금 ' + result.help_lines[first] + '에 전화하기', 'btn btn-call', onHelpClick));
    }
    box.appendChild(el('p', '말로 하기 어렵다면 다른 번호도 있어요.', 'muted small'));
    box.appendChild(helpList(result.help_lines, onHelpClick));
  }

  function renderResult(box, result, source, options) {
    options = options || {};
    var variant = options.variant || 'control';
    box.hidden = false;
    box.className = 'result ' + (result.is_crisis ? 'crisis' : 'ok') + (result.is_crisis ? ' variant-' + variant : '');
    box.textContent = '';
    if (result.is_crisis) {
      if (variant === 'treatment') renderCrisisTreatment(box, result, options.onHelpClick);
      else renderCrisisControl(box, result, options.onHelpClick);
    } else {
      box.appendChild(el('h3', '🌿 위기 신호는 보이지 않아요'));
    }
    var meta = el('p', '판단: ' + source + (result.matched.length ? ' · 감지된 표현: ' + result.matched.join(', ') : ''), 'meta');
    box.appendChild(meta);
    return box;
  }

  return { detectOffline: detectOffline, renderResult: renderResult, KEYWORDS: KEYWORDS, HELP: HELP };
});
