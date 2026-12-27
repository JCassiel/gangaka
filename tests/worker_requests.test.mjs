import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { runInNewContext } from 'node:vm';
import worker from '../src/worker/_worker.js';

const js = readFileSync(new URL('../src/templates/main.js', import.meta.url), 'utf8');
const vitals = js.slice(js.indexOf('function initWebVitals()'), js.indexOf('// 5) Recomendador'));

test('vitals decide una vez y agrupa las métricas por página', () => {
  for (const roll of [0.09, 0.10]) {
    let draws = 0, sent = 0;
    const sessionStorage = new Map();
    sessionStorage.getItem = key => sessionStorage.get(key) ?? null;
    sessionStorage.setItem = sessionStorage.set;
    for (let i = 0; i < 2; i++) {
      class PerformanceObserver {
        constructor(cb) { cb({getEntries: () => [{startTime: 123, value: 0}]}); }
        observe() {}
      }
      runInNewContext(vitals + '\ninitWebVitals()', {
        sessionStorage, PerformanceObserver, location: {pathname: '/'},
        Math: {round: Math.round, random() { draws++; return roll; }},
        navigator: {sendBeacon() { sent++; }},
        window: {PerformanceObserver, addEventListener(_, send) { send(); send(); }},
      });
    }
    assert.equal(draws, 1);
    assert.equal(sent, roll < 0.10 ? 2 : 0);
  }
});

test('migración privada, estáticos intactos y cierre de sesión', async () => {
  const env = {
    ASSETS: {fetch: () => new Response('html', {headers: {'Cache-Control': 'public'}})},
    CLICS_KV: {get: async () => null},
  };
  const fetchPath = (path, cookie = '', method = 'GET') =>
    worker.fetch(new Request('https://gangaka.test' + path, {method, headers: {cookie}}), env);
  const sid = 'gangaka_cuenta=legacy';
  for (const [path, cookie] of [['/cazadores/', ''], ['/main.js', sid]]) {
    const response = await fetchPath(path, cookie);
    assert.equal(response.headers.get('cache-control'), 'public');
    assert.equal(response.headers.has('set-cookie'), false);
  }
  const migrated = await fetchPath('/cazadores/', sid);
  assert.equal(migrated.headers.get('cache-control'), 'private, no-store');
  assert.match(migrated.headers.get('set-cookie'), /^__Host-gangaka_hint=1;/);
  const hintOnly = await fetchPath('/api/cuenta', '__Host-gangaka_hint=1');
  assert.equal((await hintOnly.json()).conectado, false);
  const logout = await fetchPath('/api/cuenta/salir', sid, 'POST');
  const cookies = logout.headers.getSetCookie();
  assert.equal(cookies.length, 2);
  for (const cookie of cookies) assert.match(cookie, /Max-Age=0/);
});

test('la consulta requiere indicio, el callback de Google siempre está disponible', () => {
  const start = js.indexOf('/* Cuenta con Google');
  const account = js.slice(start, js.indexOf('\n})();', start) + 6);
  for (const cookie of ['', 'otra=1; __Host-gangaka_hint=1']) {
    const calls = [];
    const window = {};
    const document = {
      cookie, getElementById: () => ({}), createElement: () => ({}),
      head: {appendChild() {}},
    };
    runInNewContext(account, {window, document, fetch(url) {
      calls.push(url);
      return Promise.resolve({json: () => ({})});
    }});
    assert.deepEqual(calls, cookie ? ['/api/cuenta'] : []);
    window.onGoogleCredential({credential: 'test'});
    assert.equal(calls.at(-1), '/api/cuenta/google');
  }
});
