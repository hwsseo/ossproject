/* 마으미 웹 데모 — 서버 상태 확인 + 위기 신호 감지 체험
 * 설정은 배포 시 생성되는 config.js(window.MAEUMI_CONFIG)에서 읽는다.
 */
(function () {
  'use strict';

  var cfg = window.MAEUMI_CONFIG || {};
  var API = (cfg.apiBase || '').replace(/\/+$/, '');
  var $ = function (id) { return document.getElementById(id); };

  // ── 서버에 닿지 못할 때 쓰는 브라우저 내 감지(서버와 같은 규칙) ──────────
  var KEYWORDS = ['죽고싶', '자살', '자해', '사라지고싶', '살기싫'];
  var HELP = { 자살예방상담전화: '109', 정신건강위기상담: '1577-0199' };
  function detectOffline(message) {
    var text = String(message || '').replace(/[​-‍⁠﻿­]/g, '').replace(/\s+/g, '');
    var matched = KEYWORDS.filter(function (k) { return text.indexOf(k) !== -1; });
    return { is_crisis: matched.length > 0, matched: matched, help_lines: matched.length ? HELP : {} };
  }

  function fetchJSON(url, options, timeoutMs) {
    var ctrl = new AbortController();
    var timer = setTimeout(function () { ctrl.abort(); }, timeoutMs);
    var started = performance.now();
    return fetch(url, Object.assign({ signal: ctrl.signal }, options))
      .then(function (res) {
        if (!res.ok) throw new Error('HTTP ' + res.status);
        return res.json().then(function (body) { return { body: body, ms: Math.round(performance.now() - started) }; });
      })
      .finally(function () { clearTimeout(timer); });
  }

  // ── 빌드 정보 / 환경 배너 ────────────────────────────────────────────────
  $('build-info').textContent = 'build: ' + (cfg.commit || 'local').slice(0, 7) + ' · ' + (cfg.env || 'local');
  if (cfg.env === 'preview') {
    var banner = $('env-banner');
    banner.textContent = 'PR #' + cfg.pr + ' 프리뷰 환경입니다 — 머지 전 미리보기 (커밋 ' + (cfg.commit || '').slice(0, 7) + ')';
    banner.hidden = false;
  }

  // ── 서버 상태 ────────────────────────────────────────────────────────────
  function setState(cls, text) {
    var dd = $('st-state');
    dd.textContent = '';
    var dot = document.createElement('span');
    dot.className = 'dot ' + cls;
    dd.appendChild(dot);
    dd.appendChild(document.createTextNode(text));
  }
  function formatUptime(sec) {
    if (sec == null) return '-';
    if (sec < 60) return sec + '초';
    if (sec < 3600) return Math.floor(sec / 60) + '분';
    return Math.floor(sec / 3600) + '시간 ' + Math.floor((sec % 3600) / 60) + '분';
  }
  function checkStatus() {
    if (!API) {
      setState('dot-down', 'API 주소 미설정');
      $('st-note').textContent = '이 빌드에는 서버 주소가 없어 브라우저 안에서만 판단합니다.';
      return;
    }
    setState('dot-wait', '확인 중…');
    fetchJSON(API + '/health', {}, 70000)
      .then(function (r) {
        setState('dot-ok', r.body.status === 'ok' ? '정상' : r.body.status);
        $('st-latency').textContent = r.ms + ' ms';
        $('st-commit').textContent = String(r.body.commit || '-').slice(0, 7);
        $('st-uptime').textContent = formatUptime(r.body.uptime_seconds);
      })
      .catch(function () {
        setState('dot-down', '응답 없음');
        $('st-latency').textContent = '-';
      });
  }
  $('refresh-status').addEventListener('click', checkStatus);
  checkStatus();

  // ── 위기 감지 체험 ──────────────────────────────────────────────────────
  Array.prototype.forEach.call(document.querySelectorAll('[data-sample]'), function (btn) {
    btn.addEventListener('click', function () { $('message').value = btn.getAttribute('data-sample'); });
  });

  function render(result, source) {
    var box = $('result');
    box.hidden = false;
    box.className = 'result ' + (result.is_crisis ? 'crisis' : 'ok');
    box.textContent = '';
    var h = document.createElement('h3');
    h.textContent = result.is_crisis ? '🆘 도움이 필요할 수 있는 표현이 보여요' : '🌿 위기 신호는 보이지 않아요';
    box.appendChild(h);
    if (result.is_crisis) {
      var p = document.createElement('p');
      p.textContent = '마으미는 이럴 때 일반 대화보다 아래 도움 기관 안내를 먼저 보여 줍니다.';
      box.appendChild(p);
      var ul = document.createElement('ul');
      Object.keys(result.help_lines).forEach(function (name) {
        var li = document.createElement('li');
        var a = document.createElement('a');
        a.href = 'tel:' + result.help_lines[name];
        a.textContent = result.help_lines[name];
        li.appendChild(document.createTextNode(name + ' '));
        li.appendChild(a);
        ul.appendChild(li);
      });
      box.appendChild(ul);
    }
    var meta = document.createElement('p');
    meta.className = 'meta';
    meta.textContent = '판단: ' + source + (result.matched.length ? ' · 감지된 표현: ' + result.matched.join(', ') : '');
    box.appendChild(meta);
  }

  $('check-form').addEventListener('submit', function (e) {
    e.preventDefault();
    var message = $('message').value.trim();
    if (!message) return;
    var btn = $('check-btn');
    btn.disabled = true;
    btn.textContent = '판단 중…';
    var done = function () { btn.disabled = false; btn.textContent = '판단하기'; };

    if (!API) { render(detectOffline(message), '브라우저(오프라인 모드)'); done(); return; }

    fetchJSON(API + '/safety/check', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ message: message })
    }, 70000)
      .then(function (r) { render(r.body, '마으미 서버 (' + r.ms + ' ms)'); })
      .catch(function () { render(detectOffline(message), '서버 응답이 없어 브라우저에서 판단'); })
      .finally(done);
  });
})();
