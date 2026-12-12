/* 마으미 Feature Flag 평가기 (브라우저용)
 * 서버(server/features/*.py)와 같은 규칙·같은 해시를 쓴다 → 서버가 잠들어 있어도 같은 결과.
 * 같은지 여부는 config/hash-vectors.json 공용 벡터로 양쪽 테스트에서 검증한다.
 */
(function (root, factory) {
  var api = factory();
  if (typeof module === 'object' && module.exports) module.exports = api;
  root.MaeumiFlags = api;
})(typeof window !== 'undefined' ? window : globalThis, function () {
  'use strict';

  var BUCKETS = 10000;
  var DEFAULT_ENVS = ['production', 'preview', 'local'];

  /** 문자열 → UTF-8 바이트 (TextEncoder 가 없는 환경도 지원) */
  function utf8Bytes(text) {
    var out = [];
    for (var i = 0; i < text.length; i += 1) {
      var cp = text.codePointAt(i);
      if (cp > 0xffff) i += 1; // 서로게이트 쌍은 한 글자
      if (cp < 0x80) out.push(cp);
      else if (cp < 0x800) out.push(0xc0 | (cp >> 6), 0x80 | (cp & 63));
      else if (cp < 0x10000) out.push(0xe0 | (cp >> 12), 0x80 | ((cp >> 6) & 63), 0x80 | (cp & 63));
      else out.push(0xf0 | (cp >> 18), 0x80 | ((cp >> 12) & 63), 0x80 | ((cp >> 6) & 63), 0x80 | (cp & 63));
    }
    return out;
  }

  /** FNV-1a 32bit (UTF-8 바이트 기준) */
  function fnv1a32(text) {
    var bytes = utf8Bytes(text);
    var h = 0x811c9dc5;
    for (var i = 0; i < bytes.length; i += 1) {
      h ^= bytes[i];
      h = Math.imul(h, 0x01000193) >>> 0;
    }
    return h >>> 0;
  }

  function bucket(salt, user) {
    return fnv1a32(salt + ':' + user) % BUCKETS;
  }

  function threshold(percent) {
    var p = Math.max(0, Math.min(100, Number(percent) || 0));
    return Math.round((p * BUCKETS) / 100);
  }

  /** 우선순위: override > disabled > envs > 대상 사용자 > 대상 그룹 > rollout */
  function evaluate(name, flag, ctx, overrides) {
    if (overrides && Object.prototype.hasOwnProperty.call(overrides, name)) {
      return { enabled: !!overrides[name], reason: 'override' };
    }
    if (!flag || !flag.enabled) return { enabled: false, reason: 'disabled' };
    if ((flag.envs || DEFAULT_ENVS).indexOf(ctx.env) === -1) return { enabled: false, reason: 'env_excluded' };
    if ((flag.allow_users || []).indexOf(ctx.userId) !== -1) return { enabled: true, reason: 'target_user' };
    var groups = ctx.groups || [];
    if ((flag.allow_groups || []).some(function (g) { return groups.indexOf(g) !== -1; })) {
      return { enabled: true, reason: 'target_group' };
    }
    if (bucket(name, ctx.userId) < threshold(flag.rollout)) return { enabled: true, reason: 'rollout' };
    return { enabled: false, reason: 'rollout_excluded' };
  }

  function pickVariant(name, variants, userId) {
    var position = bucket(name + ':variant', userId);
    var keys = Object.keys(variants);
    var upper = 0;
    for (var i = 0; i < keys.length; i += 1) {
      upper += (variants[keys[i]] * BUCKETS) / 100;
      if (position < upper) return keys[i];
    }
    return keys[keys.length - 1];
  }

  /** 실험 변형 할당 — 대상이 아니면 variant=null */
  function assign(name, exp, ctx, overrides) {
    if (overrides && overrides[name] === false) return { variant: null, reason: 'override' };
    var forced = (exp && exp.force_variants) || {};
    if (Object.prototype.hasOwnProperty.call(forced, ctx.userId)) {
      return { variant: forced[ctx.userId], reason: 'forced' };
    }
    var d = evaluate(name, exp, ctx, overrides);
    if (!d.enabled) return { variant: null, reason: d.reason };
    return { variant: pickVariant(name, exp.variants || {}, ctx.userId), reason: 'bucketed' };
  }

  /** 설정 전체를 사용자 한 명 기준으로 평가 (서버 /flags 응답과 같은 모양) */
  function snapshot(config, ctx, overrides) {
    var flags = {};
    var experiments = {};
    Object.keys(config.flags || {}).forEach(function (name) {
      var flag = config.flags[name];
      if (flag.type === 'experiment') {
        var a = assign(name, flag, ctx, overrides);
        experiments[name] = a.variant;
        flags[name] = a.variant !== null;
      } else {
        flags[name] = evaluate(name, flag, ctx, overrides).enabled;
      }
    });
    return { config_version: config.version, config_source: 'client', flags: flags, experiments: experiments };
  }

  return { BUCKETS: BUCKETS, utf8Bytes: utf8Bytes, fnv1a32: fnv1a32, bucket: bucket, evaluate: evaluate, assign: assign, snapshot: snapshot };
});
