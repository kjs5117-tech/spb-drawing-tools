// screws drawn with the tool are counted on the hardware takeoff, TF20 (editor v11)
const { JSDOM } = require('jsdom'); const fs = require('fs'); const path = require('path');
const D = path.resolve(process.argv[2] || path.join(__dirname, '..'));
const html = '<!doctype html><html><head><meta charset=utf8></head><body>' + fs.readFileSync(D + '/index.html', 'utf8') + '</body></html>';
const writes = []; const store = {}; const H = {}; let started = 0;
const DICT = { start: async () => { started++; H.s && H.s({ state: 'listening' }); }, stop: async () => { H.s && H.s({ state: 'idle', reason: 'stopped' }); }, onState: f => H.s = f, onPartial: f => H.p = f, onFinal: f => H.f = f };
const seed = JSON.parse(process.argv[3] || '[]'); for (const e of seed) store[e.id] = e;
const dom = new JSDOM(html, { runScripts: 'dangerously', pretendToBeVisual: true, url: 'https://x.test/', beforeParse(w) {
  w.fetch = async u => { const f = D + '/' + u; if (!fs.existsSync(f)) return { ok: false, status: 404 }; const t = fs.readFileSync(f, 'utf8'); return { ok: true, text: async () => t, json: async () => JSON.parse(t) }; };
  w.HTMLCanvasElement.prototype.getContext = () => ({ font: '', measureText: s => ({ width: s.length * 62 }) });
  w.Element.prototype.getBoundingClientRect = function () { return { left: 0, top: 0, width: 1200, height: 800, right: 1200, bottom: 800 }; };
  w.ResizeObserver = class { observe() {} };
  w.document.fonts = { load: async () => {}, ready: Promise.resolve() };
  w.Element.prototype.setPointerCapture = () => {};
  if (!w.PointerEvent) w.PointerEvent = class extends w.MouseEvent { constructor(t, o = {}) { super(t, o); this.pointerId = o.pointerId || 1; } };
  w.claude = { use: async n => n === 'db' ? { collection: c => ({ doc: id => ({ set: async v => { writes.push(['set', id, v]); store[id] = v; }, delete: async () => { writes.push(['del', id]); delete store[id]; } }),
      onSnapshot: (cb) => { setTimeout(() => cb({ docs: Object.values(store).map(v => ({ data: () => v })), metadata: { fromCache: false } }), 10); return () => {}; } }) }
    : n === 'user' ? { can: async () => true, id: async () => 'u1' } : n === 'dictation' ? DICT : null };
}});
const w = dom.window, d = w.document; const sleep = ms => new Promise(r => setTimeout(r, ms));
const errs = []; w.addEventListener('error', e => errs.push(e.message));
w.console.error = (...a) => errs.push(a.join(' '));
// the hardware tool (v13): place one item from several folders, check each draws to scale and is counted on TF20, then delete them
(async () => {
  await sleep(1200);
  const go = async n => { const sel = d.getElementById('sheetSel'); sel.value = n; sel.dispatchEvent(new w.Event('change')); await sleep(500); };
  const stage = d.getElementById('stage');
  const P = (t, x, y, o = {}, el = stage) => el.dispatchEvent(new w.PointerEvent(t, Object.assign({ bubbles: true, clientX: x, clientY: y, button: 0, pointerId: 1 }, o)));
  const key = k => d.dispatchEvent(new w.KeyboardEvent('keydown', { key: k, bubbles: true }));
  const byId = id => Object.values(store).find(e => e.id === id);
  const hws = () => Object.values(store).filter(e => e.item && e.item.kind === 'hw' && !e.deleted);
  const tally = async () => { await go('TF20'); return [[...d.querySelector('#screwtally').querySelectorAll('text')].map(x => x.textContent).join(' / '), d.querySelector('#screwgrand').textContent]; };
  console.log('TF20 before:', JSON.stringify(await tally()));
  const placed = [];
  const place = async (sheet, how, lenTxt, x0, y0, x1, y1) => {
    await go(sheet);
    d.getElementById('mHw').click(); await sleep(60);
    if (how.search) { const q = d.getElementById('hwq'); q.value = how.search; q.dispatchEvent(new w.Event('input')); await sleep(30);
      const b = [...d.querySelectorAll('#hwres [data-hid]')].find(b => b.firstChild.textContent.trim() === how.name); if (!b) { console.log('NOT FOUND', how); return; } b.click(); await sleep(30); }
    else if (how.tree) { const [tn, fn] = how.tree;
      { const q = d.getElementById('hwq'); if (q.value) { q.value = ''; q.dispatchEvent(new w.Event('input')); await sleep(20); } }
      const T = [...d.querySelectorAll('#hwres details.hwt')].find(x => x.querySelector('summary').textContent.startsWith(tn)); T.open = true; T.dispatchEvent(new w.Event('toggle'));
      const Fo = [...T.querySelectorAll('details.hwf')].find(x => x.querySelector('summary').textContent.startsWith(fn)); Fo.open = true; Fo.dispatchEvent(new w.Event('toggle')); await sleep(20);
      const b = [...Fo.querySelectorAll('[data-hid]')].find(b => b.firstChild.textContent.trim() === how.name); if (!b) { console.log('NOT IN FOLDER', how); return; } b.click(); await sleep(30); }
    else if (how.fav) { [...d.querySelectorAll('#hwres [data-hid]')].find(b => b.textContent.startsWith('★')).click(); await sleep(30); }
    const cur = d.querySelector('.hwcur b').textContent;
    if (lenTxt) { const s = d.getElementById('nmmSel'); const o = [...s.options].find(o => o.textContent === lenTxt); s.value = o.value; s.dispatchEvent(new w.Event('change')); await sleep(30); }
    P('pointerdown', x0, y0); P('pointerup', x0, y0); await sleep(20); P('pointermove', x1, y1); await sleep(20); P('pointerdown', x1, y1); P('pointerup', x1, y1); await sleep(300);
    key('Escape'); await sleep(30);
    const e = hws().find(e => !placed.some(p => p.id === e.id)); if (!e) { console.log('NOT PLACED', cur); return; }
    placed.push({ id: e.id, sheet });
    // to scale: the drawn shank or thickness, back in mm through the item's own scale, against its length
    const g = d.querySelector(`#anno g[data-id="${e.id}"]`), it = e.item;
    const pts = [...g.querySelectorAll('path:not(.hitL)')].flatMap(p => [...p.getAttribute('d').matchAll(/[ML]([-\d.]+) ([-\d.]+)/g)].map(m => [+m[1], +m[2]]));
    const t = it.ang * Math.PI / 180, ux = Math.cos(t), uy = Math.sin(t), vx = -uy, vy = ux;
    const us = pts.map(p => ((p[0] - it.at[0]) * ux + (p[1] - it.at[1]) * uy) * it.ipu * 25.4), vs = pts.map(p => ((p[0] - it.at[0]) * vx + (p[1] - it.at[1]) * vy) * it.ipu * 25.4);
    const r1 = v => Math.round(v * 10) / 10;
    console.log(`${sheet} ${cur}: saved ${JSON.stringify({ c: it.c, mm: it.mm, d: it.d, h: it.h, th: it.th, ang: it.ang })}, at ${r1(12 / it.ipu / 50 * 100) / 100}" = 1'-0"`);
    console.log(`   drawn along ${r1(Math.min(...us))} to ${r1(Math.max(...us))} mm, across ${r1(Math.max(...vs) - Math.min(...vs))} mm | label "${(d.getElementById('hint') || {}).textContent}"`);
  };
  await place('TF8', { fav: 1 }, '12"', 400, 300, 400, 420);
  await place('TF8', { tree: ['Nuts', 'Heavy Hex'], name: 'Heavy Hex Nut 3/4"' }, null, 520, 300, 520, 420);
  await place('TF10', { search: 'f436 3/4', name: 'F436 Washer 3/4"' }, null, 450, 330, 570, 330);
  await place('TF10', { search: 'faz 8/30', name: 'FAZ II 8/30' }, null, 600, 330, 690, 420);
  await place('TF17', { tree: ['Timber connectors', 'Bulldog two-sided'], name: 'Bulldog 26/75' }, null, 500, 300, 500, 420);
  await place('TF17', { search: 'bolt 5/8', name: 'Bolt ø5/8"' }, '6"', 640, 300, 760, 300);
  await place('TF17', { search: 'vgs 11 hex', name: 'Rothoblaas VGS Ø11 Hexagonal Head' }, null, 700, 450, 820, 330);
  console.log('placed', placed.length, '| in store', hws().length);
  fs.writeFileSync(path.join(require('os').tmpdir(), 'edits_hwtest.json'), JSON.stringify(Object.values(store)));
  console.log('TF20 with them:', JSON.stringify(await tally()));
  // pick one, change its length and turn it
  await go('TF17'); const b5 = placed.find(p => p.sheet === 'TF17' && /Bolt/.test(byId(p.id).item.name));
  const hit = d.querySelector(`#anno g[data-id="${b5.id}"] .hit`); P('pointerdown', 700, 300, {}, hit); P('pointerup', 700, 300, {}, hit); await sleep(60);
  console.log('picked panel:', d.querySelector('#panel h3').textContent, '|', d.querySelector('.hwcur b').textContent);
  const ss = d.getElementById('smmSel'); ss.value = [...ss.options].find(o => o.textContent === '8"').value; ss.dispatchEvent(new w.Event('change')); await sleep(30);
  key('r'); await sleep(2500);
  console.log('after 8" and R:', JSON.stringify({ mm: byId(b5.id).item.mm, ang: byId(b5.id).item.ang }));
  console.log('TF20 after the change:', JSON.stringify(await tally()));
  // delete them all
  for (const p of placed) {
    await go(p.sheet); const h = d.querySelector(`#anno g[data-id="${p.id}"] .hit`); P('pointerdown', 10, 10, {}, h); P('pointerup', 10, 10, {}, h); await sleep(40);
    key('Delete'); await sleep(250);
  }
  await sleep(2500); console.log('left after deleting:', hws().length, '| writes', writes.length);
  console.log('TF20 after:', JSON.stringify(await tally()));
  console.log('errors', errs.length ? errs.join(' | ') : 'none'); process.exit(0);
})();
