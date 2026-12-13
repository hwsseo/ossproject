/* 마으미 웹 데모 — 화면 조립
 * 기능 모듈: js/flags.js(플래그·A/B), js/identity.js(익명 ID), js/tracker.js(이벤트), js/crisis.js(판정 화면),
 *           js/character.js(감정별 캐릭터 표정), js/auth.js(로그인), js/diary.js·js/drawpad.js(일기)
 * 설정: 배포 시 생성되는 config.js(window.MAEUMI_CONFIG)
 */
(function () {
  'use strict';

  var Flags = window.MaeumiFlags;
  var Identity = window.MaeumiIdentity;
  var Tracker = window.MaeumiTracker;
  var Crisis = window.MaeumiCrisis;
  var Character = window.MaeumiCharacter;
  var Auth = window.MaeumiAuth;
  var Drawpad = window.MaeumiDrawpad;
  var Diary = window.MaeumiDiary;

  var cfg = window.MAEUMI_CONFIG || {};
  var API = (cfg.apiBase || '').replace(/\/+$/, '');
  var ENV = cfg.env || 'local';
  var EXPERIMENT = 'crisis_ui_v2';
  var $ = function (id) { return document.getElementById(id); };

  var storage = (function () { try { return window.localStorage; } catch (e) { return null; } })();
  var noStorage = { getItem: function () { return null; }, setItem: function () {} };
  var userId = Identity.getUserId(storage || noStorage, window.location.search);
  var groups = Identity.getGroups(storage || noStorage, window.location.search);
  var tracker = Tracker.create({ apiBase: API, userId: userId, fetch: window.fetch && window.fetch.bind(window) });
  var state = { flags: {}, variant: null, source: 'default', version: null };

  function fetchJSON(url, options, timeoutMs) {
    var ctrl = typeof AbortController !== 'undefined' ? new AbortController() : null;
    var timer = setTimeout(function () { if (ctrl) ctrl.abort(); }, timeoutMs);
    var started = performance.now();
    return Promise.resolve()
      .then(function () { return fetch(url, Object.assign(ctrl ? { signal: ctrl.signal } : {}, options)); })
      .then(function (res) {
        if (!res || !res.ok) throw new Error('HTTP ' + (res && res.status));
        return res.json().then(function (body) { return { body: body, ms: Math.round(performance.now() - started) }; });
      })
      .finally(function () { clearTimeout(timer); });
  }

  // ── 빌드 정보 / 환경 배너 ────────────────────────────────────────────────
  $('build-info').textContent = 'build: ' + (cfg.commit || 'local').slice(0, 7) + ' · ' + ENV;
  if (ENV === 'preview') {
    var banner = $('env-banner');
    banner.textContent = 'PR #' + cfg.pr + ' 프리뷰 환경입니다 — 머지 전 미리보기 (커밋 ' + (cfg.commit || '').slice(0, 7) + ')';
    banner.hidden = false;
  }

  // ── Feature Flag 로드 (서버 → 실패 시 브라우저에서 같은 규칙으로 계산) ──
  function clientFlags() {
    return fetchJSON('flags.json', {}, 5000).then(function (r) {
      return Flags.snapshot(r.body, { userId: userId, groups: groups, env: ENV });
    });
  }

  function serverFlags() {
    var url = API + '/flags?user_id=' + encodeURIComponent(userId) + '&groups=' + encodeURIComponent(groups.join(','));
    return fetchJSON(url, {}, 8000).then(function (r) { return r.body; });
  }

  function applyFlags(snap) {
    if (!snap || typeof snap !== 'object') return;
    state.flags = snap.flags || {};
    state.variant = (snap.experiments || {})[EXPERIMENT] || null;
    state.source = snap.config_source || 'server';
    state.version = snap.config_version;
    $('maint-banner').hidden = !state.flags.maintenance_banner;
    $('checkin').hidden = !state.flags.daily_checkin;
    $('flag-info').textContent = '실험 ' + EXPERIMENT + ': ' + (state.variant || '대상 아님') +
      ' · flags v' + (state.version == null ? '-' : state.version) + ' (' + state.source + ')';
  }

  var flagsReady = (API ? serverFlags().catch(clientFlags) : clientFlags())
    .then(applyFlags)
    .catch(function () { /* 플래그를 못 받아도 기본(기존) 화면으로 동작 */ });

  tracker.track('page_view', { props: { env: ENV } });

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

  // ── 셀프케어 팁 (self_care_tips 플래그) ─────────────────────────────────
  var TIPS = ['천천히 4초 들이쉬고 6초 내쉬기를 3번 해 보세요.', '물 한 잔 마시고 창밖을 1분만 바라봐요.', '오늘 잘한 일 한 가지를 적어 보세요.'];
  function showTips(box) {
    var card = document.createElement('div');
    card.className = 'tips';
    var title = document.createElement('strong');
    title.textContent = '🌱 오늘의 셀프케어';
    card.appendChild(title);
    var tip = document.createElement('p');
    tip.textContent = TIPS[Math.floor(Math.random() * TIPS.length)];
    card.appendChild(tip);
    var more = document.createElement('button');
    more.type = 'button';
    more.className = 'chip';
    more.textContent = '다른 팁 보기';
    more.addEventListener('click', function () {
      tip.textContent = TIPS[(TIPS.indexOf(tip.textContent) + 1) % TIPS.length];
      tracker.track('tips_click');
    });
    card.appendChild(more);
    box.appendChild(card);
    tracker.track('tips_view');
  }

  // ── 마음 체크인 (daily_checkin 플래그) ──────────────────────────────────
  Array.prototype.forEach.call(document.querySelectorAll('[data-mood]'), function (btn) {
    btn.addEventListener('click', function () {
      var mood = btn.getAttribute('data-mood');
      tracker.track('checkin_submit', { props: { mood: mood } });
      $('checkin-msg').textContent = '기록했어요. 오늘 마음은 "' + btn.textContent.trim() + '"이네요.';
      Character.set($('checkin-mascot'), Character.forMood(mood));
    });
  });

  // ── 위기 감지 체험 ──────────────────────────────────────────────────────
  Array.prototype.forEach.call(document.querySelectorAll('[data-sample]'), function (btn) {
    btn.addEventListener('click', function () { $('message').value = btn.getAttribute('data-sample'); });
  });

  function render(result, source, message) {
    var variant = state.variant;
    var exp = variant ? { experiment: EXPERIMENT, variant: variant } : {};
    Crisis.renderResult($('result'), result, source, {
      variant: variant || 'control',
      onHelpClick: function (number) {
        tracker.track('help_click', Object.assign({ props: { number: number } }, exp));
      }
    });
    Character.set($('try-mascot'), Character.forResult(result, message));
    tracker.track('check_submit', { props: { crisis: !!result.is_crisis } });
    if (result.is_crisis && variant) tracker.exposureOnce(EXPERIMENT, variant);
    if (!result.is_crisis && state.flags.self_care_tips) showTips($('result'));
  }

  $('check-form').addEventListener('submit', function (e) {
    e.preventDefault();
    var message = $('message').value.trim();
    if (!message) return;
    var btn = $('check-btn');
    btn.disabled = true;
    btn.textContent = '판단 중…';
    Character.set($('try-mascot'), 'thinking');
    var done = function () { btn.disabled = false; btn.textContent = '판단하기'; };

    flagsReady.then(function () {
      if (!API) { render(Crisis.detectOffline(message), '브라우저(오프라인 모드)', message); done(); return; }
      fetchJSON(API + '/safety/check', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message: message })
      }, 70000)
        .then(function (r) { render(r.body, '마으미 서버 (' + r.ms + ' ms)', message); })
        .catch(function () { render(Crisis.detectOffline(message), '서버 응답이 없어 브라우저에서 판단', message); })
        .finally(done);
    });
  });

  // ── 로그인 (브라우저 데모) ───────────────────────────────────────────────
  var auth = Auth.create({ storage: storage || noStorage });
  var authMode = 'login';
  var lastFocus = null;

  function setAuthMode(mode) {
    authMode = mode;
    Array.prototype.forEach.call(document.querySelectorAll('[data-auth-mode]'), function (t) {
      t.setAttribute('aria-selected', String(t.getAttribute('data-auth-mode') === mode));
    });
    var signup = mode === 'signup';
    $('auth-title').textContent = signup ? '마으미 회원가입' : '마으미에 로그인';
    $('auth-submit').textContent = signup ? '가입하고 시작하기' : '로그인';
    $('auth-pw2-field').hidden = !signup;
    $('auth-pw').setAttribute('autocomplete', signup ? 'new-password' : 'current-password');
    $('auth-pw').placeholder = signup ? Auth.MIN_PW + '자 이상' : '';
    $('auth-msg').textContent = '';
  }

  function openAuth(mode) {
    lastFocus = document.activeElement;
    setAuthMode(mode || 'login');
    $('auth-form').reset();
    $('auth-dialog').hidden = false;
    document.body.classList.add('modal-open');
    $('auth-name').focus();
  }

  function closeAuth() {
    $('auth-dialog').hidden = true;
    document.body.classList.remove('modal-open');
    if (lastFocus && lastFocus.focus) lastFocus.focus();
  }

  function updateAccount() {
    var user = auth.current();
    $('auth-user').hidden = !user;
    $('auth-user').textContent = user ? '🌷 ' + user + '님' : '';
    $('login-open').hidden = !!user;
    $('logout-btn').hidden = !user;
    $('diary-locked').hidden = !!user;
    $('diary-app').hidden = !user;
    if (user) openDiary(user);
  }

  $('login-open').addEventListener('click', function () { openAuth('login'); });
  $('diary-login').addEventListener('click', function () { openAuth('login'); });
  $('auth-close').addEventListener('click', closeAuth);
  $('auth-dialog').addEventListener('click', function (e) { if (e.target === $('auth-dialog')) closeAuth(); });
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape' && !$('auth-dialog').hidden) closeAuth();
  });
  Array.prototype.forEach.call(document.querySelectorAll('[data-auth-mode]'), function (t) {
    t.addEventListener('click', function () { setAuthMode(t.getAttribute('data-auth-mode')); });
  });
  $('logout-btn').addEventListener('click', function () {
    auth.logOut();
    updateAccount();
  });

  $('auth-form').addEventListener('submit', function (e) {
    e.preventDefault();
    var name = $('auth-name').value;
    var pw = $('auth-pw').value;
    var submit = $('auth-submit');
    submit.disabled = true;
    var job = authMode === 'signup' ? auth.signUp(name, pw, $('auth-pw2').value) : auth.logIn(name, pw);
    return job.then(function (r) {
      submit.disabled = false;
      $('auth-pw').value = '';
      $('auth-pw2').value = '';
      if (!r.ok) { $('auth-msg').textContent = r.error; return; }
      closeAuth();
      updateAccount();
      document.getElementById('diary').scrollIntoView && document.getElementById('diary').scrollIntoView({ behavior: 'smooth' });
    });
  });

  // ── 마음 일기장 (글 일기 · 그림일기) ─────────────────────────────────────
  var diaryStore = null;
  var diaryTab = 'text';
  var diaryMood = null;
  var pad = Drawpad.create($('draw-canvas'));
  var PEN_COLORS = [['#e0507f', '진분홍'], ['#f59ab8', '연분홍'], ['#ffb547', '노랑'], ['#6cc58c', '초록'],
    ['#5aa9e6', '하늘'], ['#9b7be0', '보라'], ['#6b4f5c', '갈색'], ['#2b2b2b', '검정']];

  PEN_COLORS.forEach(function (c, i) {
    var b = document.createElement('button');
    b.type = 'button';
    b.className = 'swatch';
    b.style.background = c[0];
    b.setAttribute('aria-label', c[1] + ' 펜');
    b.setAttribute('aria-pressed', String(i === 0));
    b.addEventListener('click', function () {
      pad.setColor(c[0]);
      $('pen-eraser').setAttribute('aria-pressed', 'false');
      Array.prototype.forEach.call(document.querySelectorAll('.swatch'), function (s) { s.setAttribute('aria-pressed', String(s === b)); });
    });
    $('pen-colors').appendChild(b);
  });
  $('pen-size').addEventListener('input', function () { pad.setSize($('pen-size').value); });
  $('pen-eraser').addEventListener('click', function () {
    var on = $('pen-eraser').getAttribute('aria-pressed') !== 'true';
    pad.setEraser(on);
    $('pen-eraser').setAttribute('aria-pressed', String(on));
  });
  $('pen-undo').addEventListener('click', function () { pad.undo(); });
  $('pen-clear').addEventListener('click', function () { pad.clear(); });

  Diary.MOODS.forEach(function (m) {
    var b = document.createElement('button');
    b.type = 'button';
    b.className = 'chip';
    b.textContent = m.label;
    b.setAttribute('data-diary-mood', m.key);
    b.setAttribute('aria-pressed', 'false');
    b.addEventListener('click', function () {
      diaryMood = diaryMood === m.key ? null : m.key; // 한 번 더 누르면 선택 해제
      Array.prototype.forEach.call(document.querySelectorAll('[data-diary-mood]'), function (c) {
        c.setAttribute('aria-pressed', String(c.getAttribute('data-diary-mood') === diaryMood));
      });
      if (diaryMood) Character.set($('diary-mascot'), diaryMood);
    });
    $('diary-moods').appendChild(b);
  });

  function setDiaryTab(tab) {
    diaryTab = tab;
    Array.prototype.forEach.call(document.querySelectorAll('[data-diary-tab]'), function (t) {
      t.setAttribute('aria-selected', String(t.getAttribute('data-diary-tab') === tab));
    });
    $('diary-form').setAttribute('aria-labelledby', 'tab-' + tab);
    $('draw-area').hidden = tab !== 'drawing';
    $('diary-text-label').textContent = tab === 'drawing' ? '그림 설명 (선택)' : '오늘 이야기';
    $('diary-text').rows = tab === 'drawing' ? 3 : 5;
    $('diary-text').placeholder = tab === 'drawing'
      ? '그림에 담긴 이야기를 짧게 적어 보세요.'
      : '오늘 있었던 일, 느낀 마음을 편하게 적어 보세요.';
    $('diary-msg').textContent = '';
    if (tab === 'drawing' && !pad.supported()) $('diary-msg').textContent = '이 브라우저에서는 그림판을 쓸 수 없어요.';
  }
  Array.prototype.forEach.call(document.querySelectorAll('[data-diary-tab]'), function (t) {
    t.addEventListener('click', function () { setDiaryTab(t.getAttribute('data-diary-tab')); });
  });

  function refreshDiary() {
    var entries = diaryStore.list();
    $('diary-count').textContent = String(entries.length);
    Diary.renderList($('diary-list'), entries, {
      characterSrc: Character.src,
      onDelete: function (id) { diaryStore.remove(id); refreshDiary(); }
    });
  }

  function resetDiaryForm() {
    $('diary-title-input').value = '';
    $('diary-text').value = '';
    $('diary-date').value = Diary.today();
    diaryMood = null;
    Array.prototype.forEach.call(document.querySelectorAll('[data-diary-mood]'), function (c) { c.setAttribute('aria-pressed', 'false'); });
    pad.reset();
  }

  function openDiary(user) {
    diaryStore = Diary.createStore(storage || noStorage, user);
    resetDiaryForm();
    setDiaryTab(diaryTab);
    $('diary-help').hidden = true;
    Character.set($('diary-mascot'), 'idle', user + '님, 오늘은 어떤 하루였어요?');
    refreshDiary();
  }

  $('diary-form').addEventListener('submit', function (e) {
    e.preventDefault();
    if (!diaryStore) return;
    var title = $('diary-title-input').value;
    var text = $('diary-text').value;
    if (diaryTab === 'drawing' && pad.isEmpty()) { $('diary-msg').textContent = '그림을 먼저 그려 주세요.'; return; }
    var check = Crisis.detectOffline(title + ' ' + text);
    var mood = diaryMood || (check.is_crisis ? 'worried' : Character.detectEmotion(text || title));
    var r = diaryStore.add({
      type: diaryTab,
      date: $('diary-date').value,
      mood: mood,
      title: title,
      text: text,
      image: diaryTab === 'drawing' ? pad.toDataURL() : null
    });
    if (!r.ok) { $('diary-msg').textContent = r.error; return; }
    $('diary-msg').textContent = Diary.prettyDate(r.entry.date) + ' 일기를 저장했어요.';
    // 일기에 위험 표현이 있으면 저장은 하되 도움 기관 안내를 먼저 보여 준다
    if (check.is_crisis) {
      Crisis.renderResult($('diary-help'), check, '일기 내용', { variant: 'treatment' });
      Character.set($('diary-mascot'), 'crisis');
      if ($('diary-help').scrollIntoView) $('diary-help').scrollIntoView({ behavior: 'smooth', block: 'center' });
    } else {
      $('diary-help').hidden = true;
      Character.set($('diary-mascot'), mood, '오늘 일기 고마워요. 마으미가 잘 간직할게요!');
    }
    resetDiaryForm();
    refreshDiary();
  });

  updateAccount();

  // 테스트·디버깅용 노출
  window.MaeumiApp = { state: state, tracker: tracker, userId: userId, ready: flagsReady, auth: auth, drawpad: pad };
})();
