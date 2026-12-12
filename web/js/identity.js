/* 익명 사용자 ID — A/B 할당 일관성의 기준
 * - 처음 방문 시 무작위 ID를 만들어 localStorage 에 저장 → 다시 와도 같은 변형
 * - QA: ?as=qa-treatment 처럼 주소에 붙이면 그 ID 로 동작 (변형 확인용)
 * - 베타 그룹: ?groups=beta → 저장해 두고 계속 사용
 * 개인정보는 저장하지 않는다 (무작위 문자열만).
 */
(function (root, factory) {
  var api = factory();
  if (typeof module === 'object' && module.exports) module.exports = api;
  root.MaeumiIdentity = api;
})(typeof window !== 'undefined' ? window : globalThis, function () {
  'use strict';

  var UID_KEY = 'maeumi_uid';
  var GROUPS_KEY = 'maeumi_groups';
  var VALID = /^[A-Za-z0-9_-]{1,64}$/;

  function safeStorage(storage) {
    return {
      get: function (k) { try { return storage.getItem(k); } catch (e) { return null; } },
      set: function (k, v) { try { storage.setItem(k, v); } catch (e) { /* 저장 불가(사파리 비공개 등) */ } }
    };
  }

  function randomId() {
    var c = typeof crypto !== 'undefined' ? crypto : null;
    if (c && c.randomUUID) return c.randomUUID();
    return 'u-' + Date.now().toString(36) + '-' + Math.random().toString(36).slice(2, 10);
  }

  function getUserId(storage, search) {
    var s = safeStorage(storage);
    var params = new URLSearchParams(search || '');
    var forced = params.get('as');
    if (forced && VALID.test(forced)) return forced;
    var saved = s.get(UID_KEY);
    if (saved && VALID.test(saved)) return saved;
    var id = randomId();
    s.set(UID_KEY, id);
    return id;
  }

  function getGroups(storage, search) {
    var s = safeStorage(storage);
    var params = new URLSearchParams(search || '');
    var fromUrl = params.get('groups');
    if (fromUrl !== null) s.set(GROUPS_KEY, fromUrl);
    var raw = fromUrl !== null ? fromUrl : s.get(GROUPS_KEY) || '';
    return raw.split(',').map(function (g) { return g.trim(); }).filter(function (g) { return VALID.test(g); });
  }

  return { getUserId: getUserId, getGroups: getGroups, randomId: randomId, UID_KEY: UID_KEY };
});
