/* 테스트 공용: index.html 을 jsdom 에 올리고 스크립트를 순서대로 실행한다. */
const fs = require('fs');
const path = require('path');

const WEB = path.resolve(__dirname, '..');

function loadPage(config, fetchImpl, scripts) {
  const html = fs.readFileSync(path.join(WEB, 'index.html'), 'utf8');
  const body = html.split('<body>')[1].split('</body>')[0].replace(/<script[\s\S]*?<\/script>/g, '');
  document.body.innerHTML = body;
  // 첫 화면 인트로는 기본으로 끄고, 인트로 테스트에서만 켠다
  window.MAEUMI_CONFIG = Object.assign({ intro: false }, config);
  global.fetch = fetchImpl;
  window.fetch = fetchImpl;
  const list = scripts || pageScripts(html);
  // require 로 실행해야 Jest 가 커버리지를 잰다. isolateModules 로 테스트마다 새로 실행.
  jest.isolateModules(() => {
    list.forEach((file) => require(path.join(WEB, file)));
  });
}

/** index.html 의 <script src="…"> 중 config.js 를 뺀 목록 (페이지와 같은 순서) */
function pageScripts(html) {
  return [...html.matchAll(/<script src="([^"]+)"><\/script>/g)]
    .map((m) => m[1])
    .filter((src) => src !== 'config.js');
}

function jsonResponse(body, status = 200) {
  return Promise.resolve({ ok: status < 400, status, json: () => Promise.resolve(body) });
}

const flush = () => new Promise((r) => setTimeout(r, 0));
async function settle(times = 5) {
  for (let i = 0; i < times; i += 1) await flush();
}

module.exports = { loadPage, jsonResponse, settle, WEB };
