/* 마으미 일기 — 글 일기 · 그림일기
 * - createStore(storage, user): 사용자별로 이 브라우저에 저장 { list, add, remove }
 * - renderList(container, entries, { onDelete, characterSrc }): 일기 카드 목록 그리기
 * 일기 형식: { id, type: 'text'|'drawing', date: 'YYYY-MM-DD', mood, title, text, image, createdAt }
 */
(function (root, factory) {
  var api = factory();
  if (typeof module === 'object' && module.exports) module.exports = api;
  root.MaeumiDiary = api;
})(typeof window !== 'undefined' ? window : globalThis, function () {
  'use strict';

  var PREFIX = 'maeumi_diary_';
  var MAX_TITLE = 40;
  var MAX_TEXT = 2000;

  // 일기 기분 선택지 (캐릭터 감정 키와 같은 이름)
  var MOODS = [
    { key: 'happy', label: '😊 기뻐요' },
    { key: 'excited', label: '🤩 설레요' },
    { key: 'love', label: '🥰 고마워요' },
    { key: 'sulky', label: '😑 그저 그래요' },
    { key: 'sleepy', label: '😪 지쳤어요' },
    { key: 'worried', label: '😟 불안해요' },
    { key: 'gloomy', label: '🌧️ 우울해요' },
    { key: 'crying', label: '😢 슬퍼요' },
    { key: 'angry', label: '😠 화나요' }
  ];

  function today(now) {
    var d = new Date(now || Date.now());
    var pad = function (n) { return (n < 10 ? '0' : '') + n; };
    return d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate());
  }

  function newId() {
    return Date.now().toString(36) + Math.random().toString(36).slice(2, 8);
  }

  function validate(entry) {
    var e = entry || {};
    var type = e.type === 'drawing' ? 'drawing' : 'text';
    var title = String(e.title || '').trim().slice(0, MAX_TITLE);
    var text = String(e.text || '').trim().slice(0, MAX_TEXT);
    var image = type === 'drawing' ? e.image : null;
    if (type === 'text' && !text) return { error: '오늘 이야기를 한 줄이라도 적어 주세요.' };
    if (type === 'drawing' && !image) return { error: '그림을 그려 주세요.' };
    if (image && !/^data:image\/(png|jpeg);base64,/.test(image)) return { error: '그림 형식이 올바르지 않아요.' };
    return {
      entry: {
        id: e.id || newId(),
        type: type,
        date: /^\d{4}-\d{2}-\d{2}$/.test(e.date || '') ? e.date : today(),
        mood: e.mood || 'neutral',
        title: title,
        text: text,
        image: image || null,
        createdAt: e.createdAt || new Date().toISOString()
      }
    };
  }

  function createStore(storage, user) {
    var key = PREFIX + user;
    function list() {
      try {
        var arr = JSON.parse(storage.getItem(key) || '[]');
        return Array.isArray(arr) ? arr : [];
      } catch (e) { return []; }
    }
    function save(arr) {
      try { storage.setItem(key, JSON.stringify(arr)); return true; } catch (e) { return false; }
    }
    function sorted(arr) {
      return arr.slice().sort(function (a, b) {
        return a.date === b.date ? (a.createdAt < b.createdAt ? 1 : -1) : (a.date < b.date ? 1 : -1);
      });
    }
    return {
      list: function () { return sorted(list()); },
      add: function (entry) {
        var v = validate(entry);
        if (v.error) return { ok: false, error: v.error };
        var arr = list();
        arr.push(v.entry);
        if (!save(arr)) return { ok: false, error: '브라우저 저장 공간이 부족해요. 오래된 그림일기를 지워 주세요.' };
        return { ok: true, entry: v.entry };
      },
      remove: function (id) {
        var arr = list();
        var next = arr.filter(function (e) { return e.id !== id; });
        if (next.length === arr.length) return false;
        return save(next);
      }
    };
  }

  function el(tag, text, className) {
    var node = document.createElement(tag);
    if (text) node.textContent = text;
    if (className) node.className = className;
    return node;
  }

  function prettyDate(date) {
    var m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(date || '');
    if (!m) return date || '';
    var d = new Date(Number(m[1]), Number(m[2]) - 1, Number(m[3]));
    return Number(m[2]) + '월 ' + Number(m[3]) + '일 (' + '일월화수목금토'.charAt(d.getDay()) + ')';
  }

  function moodLabel(key) {
    for (var i = 0; i < MOODS.length; i += 1) if (MOODS[i].key === key) return MOODS[i].label;
    return '';
  }

  // 삭제는 한 번 더 눌러야 진행 (실수 방지, 브라우저 확인창 없이)
  function deleteButton(entry, onDelete) {
    var btn = el('button', '삭제', 'chip chip-danger');
    btn.type = 'button';
    btn.setAttribute('aria-label', prettyDate(entry.date) + ' 일기 삭제');
    btn.addEventListener('click', function () {
      if (btn.getAttribute('data-armed') === '1') { onDelete(entry.id); return; }
      btn.setAttribute('data-armed', '1');
      btn.textContent = '정말 삭제할까요?';
    });
    return btn;
  }

  function renderList(container, entries, opts) {
    opts = opts || {};
    container.textContent = '';
    if (!entries.length) {
      container.appendChild(el('p', '아직 쓴 일기가 없어요. 오늘의 첫 페이지를 채워 볼까요?', 'muted diary-empty'));
      return container;
    }
    entries.forEach(function (entry) {
      var card = el('article', '', 'diary-card diary-' + entry.type);
      var head = el('div', '', 'diary-card-head');
      if (opts.characterSrc) {
        var face = el('img', '', 'diary-face');
        face.src = opts.characterSrc(entry.mood);
        face.alt = '';
        face.width = 44;
        face.height = 44;
        head.appendChild(face);
      }
      var meta = el('div', '', 'diary-meta');
      meta.appendChild(el('span', prettyDate(entry.date), 'diary-date'));
      var kind = el('span', entry.type === 'drawing' ? '🎨 그림일기' : '✏️ 글 일기', 'diary-kind');
      if (moodLabel(entry.mood)) kind.appendChild(el('span', ' · ' + moodLabel(entry.mood), 'nowrap'));
      meta.appendChild(kind);
      head.appendChild(meta);
      if (opts.onDelete) head.appendChild(deleteButton(entry, opts.onDelete));
      card.appendChild(head);
      if (entry.title) card.appendChild(el('h3', entry.title, 'diary-title'));
      if (entry.image) {
        var img = el('img', '', 'diary-image');
        img.src = entry.image;
        img.alt = (entry.title || prettyDate(entry.date)) + ' 그림일기 그림';
        img.loading = 'lazy';
        card.appendChild(img);
      }
      if (entry.text) card.appendChild(el('p', entry.text, 'diary-text'));
      container.appendChild(card);
    });
    return container;
  }

  return {
    MOODS: MOODS,
    today: today,
    validate: validate,
    createStore: createStore,
    renderList: renderList,
    prettyDate: prettyDate
  };
});
