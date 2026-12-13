/* 마으미 로그인 (브라우저 데모용)
 * - 계정과 세션은 이 브라우저의 localStorage 에만 저장된다 (서버 전송 없음)
 * - 비밀번호는 원문을 저장하지 않고 PBKDF2-SHA256(무작위 salt, 10만 회)로 해시해 둔다
 * - 로그인 5번 연속 실패 시 30초 잠금 (무차별 대입 완화)
 * create({ storage, subtle, getRandomValues, now }) → { signUp, logIn, logOut, current }
 *   signUp/logIn 은 Promise<{ ok: true, name } | { ok: false, error }>
 */
(function (root, factory) {
  var api = factory();
  if (typeof module === 'object' && module.exports) module.exports = api;
  root.MaeumiAuth = api;
})(typeof window !== 'undefined' ? window : globalThis, function () {
  'use strict';

  var USERS_KEY = 'maeumi_users';
  var SESSION_KEY = 'maeumi_session';
  var ITERATIONS = 100000;
  var MAX_FAILS = 5;
  var LOCK_MS = 30000;
  var NAME_RULE = /^[가-힣A-Za-z0-9_]{2,20}$/;
  var MIN_PW = 8;

  function toHex(buf) {
    return Array.prototype.map.call(new Uint8Array(buf), function (b) {
      return ('0' + b.toString(16)).slice(-2);
    }).join('');
  }

  // 길이가 같으면 끝까지 비교해 시간 차이로 정보가 새지 않게 한다
  function safeEqual(a, b) {
    if (a.length !== b.length) return false;
    var diff = 0;
    for (var i = 0; i < a.length; i += 1) diff |= a.charCodeAt(i) ^ b.charCodeAt(i);
    return diff === 0;
  }

  function create(options) {
    options = options || {};
    var storage = options.storage;
    var cryptoObj = typeof crypto !== 'undefined' ? crypto : null;
    var subtle = 'subtle' in options ? options.subtle : (cryptoObj && cryptoObj.subtle);
    var getRandomValues = 'getRandomValues' in options ? options.getRandomValues
      : (cryptoObj && cryptoObj.getRandomValues && cryptoObj.getRandomValues.bind(cryptoObj));
    var now = options.now || Date.now;
    var fails = {};

    function read(key) {
      try { return storage.getItem(key); } catch (e) { return null; }
    }
    function write(key, value) {
      try { storage.setItem(key, value); return true; } catch (e) { return false; }
    }
    function users() {
      try { return JSON.parse(read(USERS_KEY) || '{}') || {}; } catch (e) { return {}; }
    }

    function hash(password, saltHex) {
      var enc = new TextEncoder();
      var salt = new Uint8Array(saltHex.match(/../g).map(function (h) { return parseInt(h, 16); }));
      return subtle.importKey('raw', enc.encode(password), 'PBKDF2', false, ['deriveBits'])
        .then(function (key) {
          return subtle.deriveBits({ name: 'PBKDF2', salt: salt, iterations: ITERATIONS, hash: 'SHA-256' }, key, 256);
        })
        .then(toHex);
    }

    function fail(error) { return Promise.resolve({ ok: false, error: error }); }

    function signUp(name, password, confirm) {
      name = String(name || '').trim();
      password = String(password || '');
      if (!subtle || !getRandomValues) return fail('이 브라우저에서는 로그인을 쓸 수 없어요. (https 주소에서 열어 주세요)');
      if (!NAME_RULE.test(name)) return fail('닉네임은 한글·영문·숫자·_ 로 2~20자예요.');
      if (password.length < MIN_PW) return fail('비밀번호는 ' + MIN_PW + '자 이상이어야 해요.');
      if (confirm !== undefined && password !== confirm) return fail('비밀번호 확인이 일치하지 않아요.');
      if (users()[name]) return fail('이미 있는 닉네임이에요.');
      var salt = toHex(getRandomValues(new Uint8Array(16)));
      return hash(password, salt).then(function (h) {
        var all = users();
        all[name] = { salt: salt, hash: h, iterations: ITERATIONS, createdAt: new Date(now()).toISOString() };
        if (!write(USERS_KEY, JSON.stringify(all))) return { ok: false, error: '브라우저 저장 공간을 쓸 수 없어요.' };
        write(SESSION_KEY, name);
        return { ok: true, name: name };
      });
    }

    function logIn(name, password) {
      name = String(name || '').trim();
      password = String(password || '');
      if (!subtle) return fail('이 브라우저에서는 로그인을 쓸 수 없어요. (https 주소에서 열어 주세요)');
      var f = fails[name];
      if (f && f.until > now()) {
        return fail('로그인을 여러 번 실패했어요. ' + Math.ceil((f.until - now()) / 1000) + '초 뒤에 다시 시도해 주세요.');
      }
      var user = users()[name];
      // 없는 계정이어도 같은 문구 → 어떤 닉네임이 있는지 알 수 없게
      var wrong = function () {
        var cur = fails[name] || { count: 0, until: 0 };
        cur.count += 1;
        if (cur.count >= MAX_FAILS) { cur.until = now() + LOCK_MS; cur.count = 0; }
        fails[name] = cur;
        return { ok: false, error: '닉네임 또는 비밀번호가 맞지 않아요.' };
      };
      if (!user) return hash(password, '00'.repeat(16)).then(wrong);
      return hash(password, user.salt).then(function (h) {
        if (!safeEqual(h, user.hash)) return wrong();
        delete fails[name];
        write(SESSION_KEY, name);
        return { ok: true, name: name };
      });
    }

    function logOut() {
      try { storage.removeItem(SESSION_KEY); } catch (e) { /* 무시 */ }
    }

    function current() {
      var name = read(SESSION_KEY);
      return name && users()[name] ? name : null;
    }

    return { signUp: signUp, logIn: logIn, logOut: logOut, current: current };
  }

  return { create: create, MIN_PW: MIN_PW, MAX_FAILS: MAX_FAILS, LOCK_MS: LOCK_MS };
});
