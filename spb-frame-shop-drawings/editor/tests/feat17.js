// v17 new tools, fake store seeded with Kayle's edits (never the live store)
const { JSDOM } = require('jsdom'); const fs = require('fs'); const path = require('path');
const D = path.resolve(process.argv[2]);
const html = '<!doctype html><html><head><meta charset=utf8></head><body>' + fs.readFileSync(D + '/index.html', 'utf8').replace('(async function start() {', 'window.__T = s => eval(s);\n(async function start() {') + '</body></html>';
const store = {}, writes = [];
for (const e of JSON.parse(fs.readFileSync(process.argv[3], 'utf8'))) store[e.id] = e;
const dom = new JSDOM(html, { runScripts: 'dangerously', pretendToBeVisual: true, url: 'https://x.test/', beforeParse(w) {
  w.fetch = async u => { const f = D + '/' + u; if (!fs.existsSync(f)) return { ok: false, status: 404 }; const t = fs.readFileSync(f, 'utf8'); return { ok: true, text: async () => t, json: async () => JSON.parse(t) }; };
  w.HTMLCanvasElement.prototype.getContext = () => ({ font: '', measureText: s => ({ width: s.length * 62 }) });
  w.Element.prototype.getBoundingClientRect = function () { return { left: 0, top: 0, width: 1200, height: 800, right: 1200, bottom: 800 }; };
  w.ResizeObserver = class { observe() {} };
  w.document.fonts = { load: async () => {}, ready: Promise.resolve() };
  w.Element.prototype.setPointerCapture = () => {};
  if (!w.PointerEvent) w.PointerEvent = class extends w.MouseEvent { constructor(t, o = {}) { super(t, o); this.pointerId = o.pointerId || 1; } };
  w.claude = { use: async n => n === 'db' ? { collection: c => ({ doc: id => ({ set: async v => { writes.push(['set', id]); }, delete: async () => { writes.push(['del', id]); } }),
      onSnapshot: (cb) => { setTimeout(() => cb({ docs: Object.values(store).map(v => ({ data: () => v })), metadata: { fromCache: false } }), 10); return () => {}; } }) }
    : n === 'user' ? { can: async () => true, id: async () => 'u1' } : null };
}});
const w = dom.window, d = w.document, sleep = ms => new Promise(r => setTimeout(r, ms));
const errs = []; w.addEventListener('error', e => errs.push(e.message + ' @' + e.lineno));
const E = s => w.__T(s);
const key = (k, o = {}) => d.body.dispatchEvent(new w.KeyboardEvent('keydown', Object.assign({ key: k, bubbles: true }, o)));
const scr = P => { const v = d.getElementById('view').getAttribute('viewBox').split(' ').map(Number), sc = Math.max(v[2] / 1200, v[3] / 800); return [(P[0] - v[0] + (sc * 1200 - v[2]) / 2) / sc, (P[1] - v[1] + (sc * 800 - v[3]) / 2) / sc]; };
const ptr = (el, ty, P, o = {}) => { const q = scr(P); el.dispatchEvent(new w.PointerEvent(ty, Object.assign({ bubbles: true, clientX: q[0], clientY: q[1], button: 0, pointerId: 1 }, o))); };
const hitOf = id => d.querySelector(`#anno [data-id="${CSS(id)}"] .hit`) || d.querySelector(`#anno [data-id="${CSS(id)}"] .hitL`) || d.querySelector(`#anno [data-id="${CSS(id)}"]`);
const CSS = s => s.replace(/["\\]/g, '\\$&');
const ok = (t, c) => console.log((c ? 'PASS ' : 'FAIL ') + t);
(async () => {
  await sleep(1500);
  const S = d.getElementById('sheetSel'); S.value = 'TF5'; S.dispatchEvent(new w.Event('change')); await sleep(600);
  ok('panel has no visible how-to lists', !d.querySelector('#panel ol.help:not(.tip), #panel ul.help:not(.tip)'));
  ok('tips moved to headings', d.querySelectorAll('#panel .has-tip').length > 0);
  // texts on sheet
  const T = E("drawn().filter(isText).map(a => a.id)"); ok('texts on TF5: ' + T.length, T.length > 3);
  // Shift-click two
  for (const id of T.slice(0, 2)) { const h = hitOf(id); const g = E(`itemBox(itemOf(${JSON.stringify(id)}))`); ptr(h, 'pointerdown', [g.x0 + 1, g.y0 + 1], { shiftKey: true }); ptr(h, 'pointerup', [g.x0 + 1, g.y0 + 1], { shiftKey: true }); }
  await sleep(50);
  ok('shift-click picks two: ' + E('msel.size'), E('msel.size') === 2);
  ok('multi panel shows', /2 selected/.test(d.getElementById('panel').textContent));
  // drag them together
  const a0 = T.slice(0, 2).map(id => E(`itemOf(${JSON.stringify(id)}).at.slice()`));
  { const id = T[0], h = hitOf(id), g = E(`itemBox(itemOf(${JSON.stringify(id)}))`), P = [g.x0 + 1, g.y0 + 1];
    ptr(h, 'pointerdown', P); ptr(d.getElementById('stage'), 'pointermove', [P[0] + 30, P[1] + 4], { shiftKey: true }); ptr(d.getElementById('stage'), 'pointerup', [P[0] + 30, P[1] + 4]); }
  await sleep(50);
  const a1 = T.slice(0, 2).map(id => E(`itemOf(${JSON.stringify(id)}).at.slice()`));
  ok('both moved 30 across, Shift kept them level', a1.every((p, i) => Math.abs(p[0] - a0[i][0] - 30) < 0.01 && Math.abs(p[1] - a0[i][1]) < 0.01));
  ok('one undo step', E('hist.length') === 1 && !!E('hist[0].multi'));
  key('z', { ctrlKey: true }); await sleep(30);
  ok('undo puts both back', T.slice(0, 2).every((id, i) => { const p = E(`itemOf(${JSON.stringify(id)}).at`); return Math.abs(p[0] - a0[i][0]) < 0.01; }));
  // select all, align left, undo
  key('a', { ctrlKey: true }); await sleep(30);
  const n = E('msel.size'); ok('Ctrl+A picks the sheet: ' + n, n === E('drawn().length'));
  E("setMulti(" + JSON.stringify(T.slice(0, 3)) + ")"); E("alignIds([...msel], 'left')");
  const xs = T.slice(0, 3).map(id => E(`itemBox(itemOf(${JSON.stringify(id)})).x0`)); ok('align left lines up x0', Math.max(...xs) - Math.min(...xs) < 0.6);
  key('z', { ctrlKey: true });
  // duplicate
  const before = E('drawn().length'); E("setMulti(" + JSON.stringify(T.slice(0, 2)) + ")"); key('d', { ctrlKey: true }); await sleep(30);
  ok('Ctrl+D duplicates two', E('drawn().length') === before + 2 && E('msel.size') === 2);
  key('Delete'); await sleep(30); ok('Delete removes both copies', E('drawn().length') === before);
  ok('toast with undo shows', !d.getElementById('toast').hidden && !d.getElementById('toastU').hidden);
  d.getElementById('toastU').click(); await sleep(30); ok('toast Undo brings them back', E('drawn().length') === before + 2);
  key('z', { ctrlKey: true }); key('z', { ctrlKey: true }); await sleep(30); ok('back to start', E('drawn().length') === before);
  // copy several and paste
  E("setMulti(" + JSON.stringify(T.slice(0, 2)) + ")"); key('c', { ctrlKey: true }); E('lastPtr = null'); key('v', { ctrlKey: true }); await sleep(30);
  ok('copy/paste several', E('drawn().length') === before + 2); key('z', { ctrlKey: true }); await sleep(30);
  // box select (window)
  E('select(null)'); const B = E(`itemBox(itemOf(${JSON.stringify(T[0])}))`), st = d.getElementById('stage');
  ptr(st, 'pointerdown', [B.x0 - 2, B.y0 - 2], { shiftKey: true }); ptr(st, 'pointermove', [B.x1 + 2, B.y1 + 2], { shiftKey: true }); ptr(st, 'pointerup', [B.x1 + 2, B.y1 + 2], { shiftKey: true }); await sleep(30);
  ok('box picks what is inside: ' + (E('sel') || E('msel.size')), E('sel') === T[0] || E('msel.has(' + JSON.stringify(T[0]) + ')'));
  // measure
  key('Escape'); key('m'); await sleep(30); ok('M is measure', E('mode') === 'measure');
  E('measureClick([100,100]); measureClick([100 + 50 * 3, 100])'); E('renderPanel()'); ok('measure panel reads: ' + d.getElementById('measOut').textContent.replace(/\s+/g, ' ').slice(0, 80), /On paper/.test(d.getElementById('measOut').textContent) && /3\.000"/.test(d.getElementById('measOut').textContent));
  E('measTool={pts:[]}'); { const V = E("sheet && drawn().filter(isDim)[0]"); if (V) { const p = V.at || [V.pos[0], V.line]; E(`measureClick([${p[0]},${p[1]}]); measureClick([${p[0]}+50,${p[1]}])`); E('renderPanel()'); console.log('  measure in a view:', d.getElementById('measOut').textContent.replace(/\s+/g,' ')); } }
  key('Escape'); ok('Esc leaves measure', E('mode') === 'select');
  // match
  E(`select(${JSON.stringify(T[0])})`); E(`startMatch(${JSON.stringify(T[0])})`); ok('match mode', E('mode') === 'match');
  const sz0 = E(`itemOf(${JSON.stringify(T[1])}).size`); E(`setItem(${JSON.stringify(T[0])}, {size: itemOf(${JSON.stringify(T[0])}).size*1.5}); matchSrc.size = itemOf(${JSON.stringify(T[0])}).size`);
  E(`applyMatch(${JSON.stringify(T[1])})`); ok('match copies size', Math.abs(E(`itemOf(${JSON.stringify(T[1])}).size`) - E(`itemOf(${JSON.stringify(T[0])}).size`)) < 1e-6 && E(`itemOf(${JSON.stringify(T[1])}).size`) !== sz0);
  key('z', { ctrlKey: true }); key('Escape');
  // hide kinds: dims hidden while working, never in PDF
  const nd = d.querySelectorAll('#anno text').length; E("setHidden('dim', true)"); const nh = d.querySelectorAll('#anno text').length;
  ok('hiding dimensions takes them off the screen', nh < nd); E("pdfBusy = true; render()"); ok('but the print still has them', d.querySelectorAll('#anno text').length === nd); E("pdfBusy = false; setHidden('dim', false)");
  ok('shown again', d.querySelectorAll('#anno text').length === nd);
  // context menu
  E('select(null)'); { const h = hitOf(T[0]), g = E(`itemBox(itemOf(${JSON.stringify(T[0])}))`); ptr(h, 'pointerdown', [g.x0 + 1, g.y0 + 1], { button: 2 }); }
  await sleep(20); const m = d.querySelector('.menu'); ok('right-click menu: ' + (m ? [...m.querySelectorAll('button span')].map(x => x.textContent).join(', ') : 'none'), !!m);
  key('Escape'); ok('Esc closes it', !d.querySelector('.menu'));
  // find and replace across sheets
  key('f', { ctrlKey: true }); await sleep(20); const fq = d.getElementById('fq'); fq.value = 'TBS'; E('runFind()'); await sleep(1500);
  ok('find across sheets: ' + d.getElementById('fcount').textContent, /on \d+ sheet/.test(d.getElementById('fcount').textContent));
  const hits = E('findHits.length'), sheets0 = E('new Set(findHits.map(h=>h.sheet)).size');
  d.getElementById('fr').value = 'TBS-X'; E('replaceAll(true)'); await sleep(1500);
  const nEd = E("Object.values(edits).filter(e => (e.lines||(e.item&&e.item.lines)||[]).join(' ').includes('TBS-X')).length");
  ok(`replace on every sheet: ${hits} on ${sheets0} sheets -> ${nEd} edits carry the new words`, nEd > 0);
  key('z', { ctrlKey: true }); await sleep(30);
  ok('one undo takes them all back', E("Object.values(edits).filter(e => (e.lines||(e.item&&e.item.lines)||[]).join(' ').includes('TBS-X')).length") === 0);
  E('closeFind()');
  // shortcuts sheet
  key('?'); ok('? opens the shortcuts', !!d.getElementById('keysDlg')); d.getElementById('keysX').click();
  // zoom remembered per sheet
  E('setZoom(200)'); await sleep(500); const v5 = d.getElementById('view').getAttribute('viewBox');
  S.value = 'TF6'; S.dispatchEvent(new w.Event('change')); await sleep(600); S.value = 'TF5'; S.dispatchEvent(new w.Event('change')); await sleep(800);
  { const a = v5.split(' ').map(Number), b = d.getElementById('view').getAttribute('viewBox').split(' ').map(Number); ok('TF5 comes back where it was: ' + v5 + ' / ' + b.join(' '), a.every((x, i) => Math.abs(x - b[i]) < 0.2)); }
  ok('zoom % in status bar: ' + d.getElementById('zpct').textContent, /%$/.test(d.getElementById('zpct').textContent));
  // justify a note
  const nt = E("drawn().filter(a => isText(a) && !a.leader && a.ha === 'left' && !(Math.abs(a.rot||0)>0.01)).map(a=>a.id)[0]");
  if (nt) { const g0 = E(`itemBox(itemOf(${JSON.stringify(nt)}))`); E(`select(${JSON.stringify(nt)})`); ok('justify buttons on a note', !!d.querySelector('[data-ha="right"]')); d.querySelector('[data-ha="right"]').click();
    const g1 = E(`itemBox(itemOf(${JSON.stringify(nt)}))`); ok('right-justified without moving', Math.abs(g1.x0 - g0.x0) < 0.5 && E(`itemOf(${JSON.stringify(nt)}).ha`) === 'right'); key('z', { ctrlKey: true }); }
  console.log('store writes', writes.length, '(fake store)');
  console.log('errors', errs.length ? errs.join(' | ') : 'none'); process.exit(0);
})();
