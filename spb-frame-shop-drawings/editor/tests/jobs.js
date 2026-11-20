// one editor, several jobs: job list, each job's sheets and its own saved changes
const { JSDOM } = require('jsdom'); const fs = require('fs'); const path = require('path');
const D = path.resolve(process.argv[2]);
const html = '<!doctype html><html><head><meta charset=utf8></head><body>' + fs.readFileSync(D + '/index.html', 'utf8') + '</body></html>';
const stores = { edits: {}, edits_tj: {} }, writes = [], subs = [];
for (const e of JSON.parse(fs.readFileSync(process.argv[3], 'utf8'))) stores.edits[e.id] = e;
const LS = {};
const dom = new JSDOM(html, { runScripts: 'dangerously', pretendToBeVisual: true, url: 'https://x.test/', beforeParse(w) {
  w.fetch = async u => { const f = D + '/' + u; if (!fs.existsSync(f)) return { ok: false, status: 404 }; const t = fs.readFileSync(f, 'utf8'); return { ok: true, text: async () => t, json: async () => JSON.parse(t) }; };
  w.HTMLCanvasElement.prototype.getContext = () => ({ font: '', measureText: s => ({ width: s.length * 62 }) });
  w.Element.prototype.getBoundingClientRect = function () { return { left: 0, top: 0, width: 1200, height: 800, right: 1200, bottom: 800 }; };
  w.ResizeObserver = class { observe() {} };
  w.document.fonts = { load: async () => {}, ready: Promise.resolve() };
  w.Element.prototype.setPointerCapture = () => {};
  if (!w.PointerEvent) w.PointerEvent = class extends w.MouseEvent { constructor(t, o = {}) { super(t, o); this.pointerId = o.pointerId || 1; } };
  w.claude = { use: async n => n === 'db' ? { collection: c => ({ doc: id => ({ set: async v => { writes.push([c, 'set', id]); stores[c][v.id] = v; }, delete: async () => { writes.push([c, 'del', id]); } }),
      onSnapshot: (cb) => { const s = { c, live: true }; subs.push(s); setTimeout(() => s.live && cb({ docs: Object.values(stores[c] || {}).map(v => ({ data: () => v })), metadata: { fromCache: false } }), 10); return () => { s.live = false; }; } }) }
    : n === 'user' ? { can: async () => true, id: async () => 'u1' } : null };
}});
const w = dom.window, d = w.document; const sleep = ms => new Promise(r => setTimeout(r, ms));
const errs = []; w.addEventListener('error', e => errs.push(e.message));
(async () => {
  await sleep(1500);
  const J = d.getElementById('jobSel'), S = d.getElementById('sheetSel');
  const state = t => console.log(t, '| job list shown:', !J.hidden, J.value, '| name:', d.getElementById('jobName').textContent, '| sheets:', S.options.length, S.value, '| notes drawn:', d.querySelectorAll('#anno [data-id]').length, '| chip:', d.getElementById('save').textContent);
  state('start');
  S.value = 'TF5'; S.dispatchEvent(new w.Event('change')); await sleep(500); state('debach TF5'); const txt = () => [...d.querySelectorAll('#anno text')].map(x => x.textContent).join('|'); const debTxt = txt();
  const debTF5 = d.querySelectorAll('#anno [data-id]').length;
  J.value = 'tj'; J.dispatchEvent(new w.Event('change')); await sleep(1200); state('switched');
  console.log('live subscriptions:', subs.filter(s => s.live).map(s => s.c).join(','));
  S.value = 'TF5'; S.dispatchEvent(new w.Event('change')); await sleep(500); state('tj TF5'); console.log('tj TF5 text differs from debach (Kayle edits not carried over):', txt() !== debTxt, '| retyped J-note shows on debach only:', /LOCATOR/i.test(debTxt), /LOCATOR/i.test(txt()));
  // retype nothing; delete the first note: select it by keyboard Tab? click its text
  const t = [...d.querySelectorAll('#anno g[data-id] text')].find(x => !/DIM|PITCH/i.test(x.closest('g[data-id]').getAttribute('data-id')) && x.textContent.length > 4); const id = t.closest('g[data-id]').getAttribute('data-id');
  const v = d.getElementById('view').getAttribute('viewBox').split(' ').map(Number), sc = Math.max(v[2] / 1200, v[3] / 800);
  const X = +t.getAttribute('x'), Y = +t.getAttribute('y') - 3;
  const q = [(X - v[0] + (sc * 1200 - v[2]) / 2) / sc, (Y - v[1] + (sc * 800 - v[3]) / 2) / sc];
  const hit = t.closest('g[data-id]').querySelector('.hit'); const hx = +hit.getAttribute('x') + 5, hy = +hit.getAttribute('y') + 3;
  const q2 = [(hx - v[0]) / sc, (hy - v[1]) / sc];
  for (const ty of ['pointerdown', 'pointerup']) hit.dispatchEvent(new w.PointerEvent(ty, { bubbles: true, clientX: q2[0], clientY: q2[1], button: 0, pointerId: 1 }));
  await sleep(100); d.body.dispatchEvent(new w.KeyboardEvent('keydown', { key: 'Delete', bubbles: true })); await sleep(1200);
  console.log('deleted', id, '| writes:', JSON.stringify(writes));
  state('tj after delete');
  J.value = 'debach'; J.dispatchEvent(new w.Event('change')); await sleep(1200); state('back to debach');
  console.log('debach TF5 text same as before:', txt() === debTxt, '|'); console.log('debach TF5 notes same as before:', d.querySelectorAll('#anno [data-id]').length === debTF5, '| live subscriptions:', subs.filter(s => s.live).map(s => s.c).join(','));
  console.log('errors', errs.length ? errs.join(' | ') : 'none'); process.exit(0);
})();
