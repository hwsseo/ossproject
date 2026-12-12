/* 이벤트 추적기 — A/B 지표 수집
 * track('help_click', {experiment, variant, props}) → POST {apiBase}/events
 * - exposureOnce: 같은 실험 노출은 한 페이지에서 한 번만 보낸다 (중복 집계 방지)
 * - API 가 없거나 실패해도 화면은 멈추지 않는다 (log 에만 남김)
 */
(function (root, factory) {
  var api = factory();
  if (typeof module === 'object' && module.exports) module.exports = api;
  root.MaeumiTracker = api;
})(typeof window !== 'undefined' ? window : globalThis, function () {
  'use strict';

  function create(options) {
    var apiBase = (options.apiBase || '').replace(/\/+$/, '');
    var userId = options.userId;
    var fetchImpl = options.fetch;
    var log = [];
    var exposed = {};

    function track(event, extra) {
      extra = extra || {};
      var payload = {
        user_id: userId,
        event: event,
        experiment: extra.experiment || null,
        variant: extra.variant || null,
        props: extra.props || {}
      };
      var entry = { payload: payload, status: 'pending' };
      log.push(entry);
      if (!apiBase || !fetchImpl) {
        entry.status = 'skipped';
        return Promise.resolve(entry);
      }
      return Promise.resolve()
        .then(function () {
          return fetchImpl(apiBase + '/events', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload),
            keepalive: true
          });
        })
        .then(function (res) { entry.status = res && res.ok ? 'sent' : 'rejected'; return entry; })
        .catch(function () { entry.status = 'failed'; return entry; });
    }

    function exposureOnce(experiment, variant, props) {
      if (!experiment || !variant || exposed[experiment]) return Promise.resolve(null);
      exposed[experiment] = true;
      return track('exposure', { experiment: experiment, variant: variant, props: props });
    }

    return { track: track, exposureOnce: exposureOnce, log: log };
  }

  return { create: create };
});
