// rod sets and guide lines (editor v13): guides, deleting one guide, a rod set between two guide crossings, TF20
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
(async () => {
  await sleep(1200);
  const go = async n => { const sel = d.getElementById('sheetSel'); sel.value = n; sel.dispatchEvent(new w.Event('change')); await sleep(500); };
  const stage = d.getElementById('stage');
  const P = (t, x, y, o = {}, el = stage) => el.dispatchEvent(new w.PointerEvent(t, Object.assign({ bubbles: true, clientX: x, clientY: y, button: 0, pointerId: 1 }, o)));
  const key = k => d.dispatchEvent(new w.KeyboardEvent('keydown', { key: k, bubbles: true }));
  const byId = id => Object.values(store).find(e => e.id === id);
  const scr = p => { const v = d.getElementById('view').getAttribute('viewBox').split(' ').map(Number), s = Math.max(v[2] / 1200, v[3] / 800); return [(p[0] - v[0] + (s * 1200 - v[2]) / 2) / s, (p[1] - v[1] + (s * 800 - v[3]) / 2) / s]; };
  const click = (p, el) => { const q = scr(p); P('pointermove', q[0], q[1], {}, el); P('pointerdown', q[0], q[1], {}, el); P('pointerup', q[0], q[1], {}, el); };
  const G = () => [...d.querySelectorAll('#ui line.guide')].map(l => { const x1 = +l.getAttribute('x1'), y1 = +l.getAttribute('y1'), x2 = +l.getAttribute('x2'), y2 = +l.getAttribute('y2'), L = Math.hypot(x2 - x1, y2 - y1); return { id: [x1, y1, x2, y2].join(), p: [x1, y1], d: [(x2 - x1) / L, (y2 - y1) / L], on: l.classList.contains('on') }; });
  const tally = async () => { await go('TF20'); return [[...d.querySelector('#screwtally').querySelectorAll('text')].map(x => x.textContent).join(' / '), d.querySelector('#screwgrand').textContent]; };
  const r1 = v => Math.round(v * 10) / 10;
  console.log('TF20 before:', JSON.stringify(await tally()));
  await go('TF10');
  // guides: a level one, two plumb ones, and a spare level one to delete
  d.getElementById('mGuide').click(); await sleep(30);
  const sub = k => { d.querySelector(`[data-gs="${k}"]`).click(); };
  sub('level'); click([700, 520]); await sleep(30);
  sub('plumb'); click([660, 300]); await sleep(30); click([760, 300]); await sleep(30);
  sub('level'); click([700, 640]); await sleep(30);
  let g = G(); console.log('guides drawn:', g.length, g.map(x => `${x.d[0] ? 'level' : 'plumb'} at ${r1(x.d[0] ? x.p[1] : x.p[0])}`).join(', '), '| on screen:', d.querySelectorAll('#ui line.guide').length);
  // a parallel guide at an offset from the first level one: 6" at the view's scale
  sub('par'); click([500, g[0].p[1]]); await sleep(30); d.getElementById('goff').value = '6'; d.getElementById('goff').dispatchEvent(new w.Event('input')); click([500, g[0].p[1] + 30]); await sleep(30);
  g = G(); const par = g.find(x => x.d[0] && Math.abs(x.p[1] - g[0].p[1]) > 0.5 && Math.abs(x.p[1] - g[0].p[1]) < 29); const parOff = par.p[1] - g[0].p[1];
  // delete one guide on its own: Done, click the spare guide on clear paper, Delete
  key('Escape'); await sleep(30); key('Escape'); await sleep(30);
  const spare = g[3]; click([1000, spare.p[1]]); await sleep(40);
  console.log('clicked a guide, panel:', d.querySelector('#panel h2').textContent, '| highlighted:', d.querySelectorAll('#ui line.guide.on').length);
  key('Delete'); await sleep(40);
  g = G(); console.log('after Delete:', g.length, 'guides left; the spare one gone:', !g.some(x => x.id === spare.id));
  // the parallel one too, with the panel's button
  click([1000, par.p[1]]); await sleep(40); d.getElementById('gDel').click(); await sleep(40);
  g = G(); console.log('after "Delete this guide":', g.length, 'left');
  const A = [g[1].p[0], g[0].p[1]], B = [g[2].p[0], g[0].p[1]];
  // a rod set between the two guide crossings
  d.getElementById('mAxis').click(); await sleep(400);
  console.log('rod set panel:', d.querySelector('#panel h2').textContent, '| rod', d.getElementById('naxRod').selectedOptions[0].textContent,
    '| washer', d.querySelector('select[data-ax="w"]').selectedOptions[0].textContent, '| nut', d.querySelector('select[data-ax="n"]').selectedOptions[0].textContent);
  const cs = d.querySelector('input[data-ax="cs"]'); cs.value = '2'; cs.dispatchEvent(new w.Event('change')); await sleep(30);
  // save the combination as a set
  d.getElementById('naxName').value = '3/4 rod, 2" countersink'; d.getElementById('naxSave').click(); await sleep(400);
  const ps = Object.values(store).find(e => e.id === '~presets/rodsets');
  console.log('saved sets:', ps ? ps.sets.map(x => x.name).join(', ') : 'none', '| chips', [...d.querySelectorAll('[data-axp]')].map(b => b.textContent).join(', '));
  { const q = scr(A); P('pointermove', q[0], q[1]); await sleep(20); console.log('hover word at the first crossing:', (d.querySelector('#ui .snapw') || {}).textContent); }
  click(A); await sleep(30); { const q = scr(B); P('pointermove', q[0], q[1]); await sleep(20); } click(B); await sleep(300);
  key('Escape'); await sleep(30);
  const ax = Object.values(store).find(e => e.item && e.item.kind === 'axis'); const it = ax.item;
  const Dexp = Math.hypot(B[0] - A[0], B[1] - A[1]) * it.ipu * 25.4;
  console.log(`rod set saved: from ${JSON.stringify(it.at.map(r1))} (crossing ${JSON.stringify(A.map(r1))}), ${r1(it.D)} mm between the faces (crossings ${r1(Dexp)} mm apart), angle ${it.ang}`);
  console.log(`parallel guide was ${r1(parOff * it.ipu)}" below the first (asked for 6") at ${r1(12 / it.ipu / 50 * 100) / 100}" = 1'-0"`);
  const e0 = it.ends[0], stack = e0.w.th + e0.n.th + it.proj, need = it.D - 2 * (50.8 - stack), u0 = 50.8 - stack - (it.rodmm - need) / 2;
  console.log(`  ${it.rod.name}, ${r1(it.rodmm)} mm (${r1(it.rodmm / 25.4)}") from the library's lengths; needs ${r1(need)} mm; each end ${e0.w.name} (${e0.w.th} thick) + ${e0.n.name} (${e0.n.th}) + ${r1(it.proj)} past the nut, countersunk 50.8 mm`);
  // to scale: every drawn point back to mm along and across the rod
  const gEl = d.querySelector(`#anno g[data-id="${ax.id}"]`), pts = [...gEl.querySelectorAll('path:not(.hitL)')].flatMap(p => [...p.getAttribute('d').matchAll(/[ML]([-\d.]+) ([-\d.]+)/g)].map(m => [+m[1], +m[2]]));
  const t = it.ang * Math.PI / 180, us = pts.map(p => ((p[0] - it.at[0]) * Math.cos(t) + (p[1] - it.at[1]) * Math.sin(t)) * it.ipu * 25.4), vs = pts.map(p => (-(p[0] - it.at[0]) * Math.sin(t) + (p[1] - it.at[1]) * Math.cos(t)) * it.ipu * 25.4);
  const has = u => us.some(x => Math.abs(x - u) < 0.2);
  const boreW = Math.max(e0.w.h, e0.n.h) + 6.35;
  console.log(`  drawn along ${r1(Math.min(...us))} to ${r1(Math.max(...us))} mm (rod ends expected ${r1(u0)} and ${r1(u0 + it.rodmm)}); across ${r1(Math.max(...vs) - Math.min(...vs))} mm (bore ${r1(boreW)})`);
  console.log(`  lines where expected: faces ${has(0) && has(it.D)}, countersink bottoms ${has(50.8) && has(it.D - 50.8)}, rod ends ${has(u0) && has(u0 + it.rodmm)}, washer and nut faces ${has(50.8 - e0.w.th) && has(50.8 - e0.w.th - e0.n.th) && has(it.D - 50.8 + e0.w.th + e0.n.th)}`);
  fs.writeFileSync(path.join(require('os').tmpdir(), 'edits_axtest.json'), JSON.stringify(Object.values(store)));
  // pick it and drag its second end to the other crossing on the guide
  P('pointerdown', ...scr([(A[0] + B[0]) / 2, A[1]]), {}, gEl.querySelector('.hit')); P('pointerup', ...scr([(A[0] + B[0]) / 2, A[1]]), {}, gEl.querySelector('.hit')); await sleep(60);
  console.log('picked panel:', d.querySelector('#panel h2').textContent, '|', [...d.querySelectorAll('#panel ul li')].map(x => x.textContent).join('; '));
  { const h = d.querySelector('#ui [data-handle]'), q0 = scr(B), q1 = scr([710, A[1] + 3]);
    P('pointerdown', q0[0], q0[1], {}, h); P('pointermove', (q0[0] + q1[0]) / 2, q1[1]); P('pointermove', q1[0], q1[1]); const wd = (d.querySelector('#ui .snapw') || {}).textContent, sq = d.querySelector('#ui .snap'), sp = sq && [+sq.getAttribute('x') + +sq.getAttribute('width') / 2, +sq.getAttribute('y') + +sq.getAttribute('height') / 2]; P('pointerup', q1[0], q1[1]); await sleep(2500);
    const n = byId(ax.id).item; console.log(`dragged its second end to [710, ${r1(A[1] + 3)}]: it snapped to "${wd}" at ${JSON.stringify(sp && sp.map(r1))}; now ${r1(n.D)} mm (${r1(sp ? Math.hypot(sp[0] - A[0], sp[1] - A[1]) * it.ipu * 25.4 : 0)} mm to that point), angle ${r1(n.ang)}, rod ${r1(n.rodmm / 25.4)}"`); }
  console.log('TF20 with it:', JSON.stringify(await tally()));
  // delete it
  await go('TF10'); const g2 = d.querySelector(`#anno g[data-id="${ax.id}"] .hit`); P('pointerdown', ...scr(A), {}, g2); P('pointerup', ...scr(A), {}, g2); await sleep(60);
  key('Delete'); await sleep(2500);
  console.log('rod sets left:', Object.values(store).filter(e => e.item && e.item.kind === 'axis' && !e.deleted).length, '| guides on TF10 kept:', G().length);
  // the saved set: remove it from the panel
  d.getElementById('mAxis').click(); await sleep(60); d.querySelector('[data-axd]').click(); await sleep(400);
  console.log('saved sets after removing:', (Object.values(store).find(e => e.id === '~presets/rodsets') || { sets: [] }).sets.length);
  console.log('TF20 after:', JSON.stringify(await tally()));
  console.log('errors', errs.length ? errs.join(' | ') : 'none');
  process.exit(0);
})();
