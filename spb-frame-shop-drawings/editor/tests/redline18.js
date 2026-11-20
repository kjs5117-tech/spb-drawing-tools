// v18: drawing markups and redlining a PDF. Fake store, fake assets, fake downloads (never Kayle's live store).
// The real pdf.js, pdf-lib, jsPDF and svg2pdf builds run in the page. Page pictures are stubbed (no canvas in jsdom).
const { JSDOM } = require('jsdom'); const fs = require('fs'); const path = require('path');
const D = path.resolve(process.argv[2]), SEED = process.argv[3], OUTD = path.resolve(process.argv[4] || path.join(require('os').tmpdir(), 'rltest'));
const NM = path.resolve(__dirname, 'node_modules'), RL = path.resolve(__dirname, 'node_modules');
const html = '<!doctype html><html><head><meta charset=utf8></head><body>' + fs.readFileSync(D + '/index.html', 'utf8').replace('(async function start() {', 'window.__T = s => eval(s);\n(async function start() {') + '</body></html>';
const stores = {}, writes = [], subs = {}, blobs = {}, saves = [];
const coll = c => (stores[c] = stores[c] || {});
for (const e of JSON.parse(fs.readFileSync(SEED, 'utf8'))) coll('edits')[e.id] = e;
const snapOf = c => ({ docs: Object.values(coll(c)).map(v => ({ data: () => JSON.parse(JSON.stringify(v)) })), metadata: { fromCache: false } });
const { VirtualConsole } = require('jsdom'); const vc = new VirtualConsole(); vc.on('error', (...a) => console.log('[page error]', ...a.map(x => x && x.stack ? x.stack.split('\n').slice(0,4).join(' / ') : x))); vc.on('warn', (...a) => { if (process.env.RLV) console.log('[page warn]', ...a); });
const dom = new JSDOM(html, { virtualConsole: vc, runScripts: 'dangerously', pretendToBeVisual: true, url: 'https://x.test/', beforeParse(w) {
  w.fetch = async u => {
    if (blobs[u]) { const b = blobs[u]; return { ok: true, arrayBuffer: async () => b.buffer.slice(b.byteOffset, b.byteOffset + b.length) }; }
    const f = D + '/' + u; if (!fs.existsSync(f)) return { ok: false, status: 404 };
    const b = fs.readFileSync(f); return { ok: true, text: async () => b.toString('utf8'), json: async () => JSON.parse(b.toString('utf8')), arrayBuffer: async () => b.buffer.slice(b.byteOffset, b.byteOffset + b.length) };
  };
  w.HTMLCanvasElement.prototype.getContext = () => ({ font: '', measureText: s => ({ width: s.length * 62 }) });
  w.SVGElement.prototype.getBBox = function () { return { x: 0, y: 0, width: 0, height: 0 }; };
  w.Element.prototype.getBoundingClientRect = function () { return { left: 0, top: 0, width: 1200, height: 800, right: 1200, bottom: 800 }; };
  w.ResizeObserver = class { observe() {} };
  w.document.fonts = { load: async () => {}, ready: Promise.resolve() };
  w.Element.prototype.setPointerCapture = () => {};
  if (!w.PointerEvent) w.PointerEvent = class extends w.MouseEvent { constructor(t, o = {}) { super(t, o); this.pointerId = o.pointerId || 1; } };
  w.structuredClone = (v, o) => structuredClone(v, o);      // browsers have it; jsdom doesn't
  w.URL.createObjectURL = () => 'blob:fake'; w.URL.revokeObjectURL = () => {};
  const db = { collection: c => ({
    doc: id => ({ set: async v => { writes.push([c, 'set', id]); coll(c)[id] = JSON.parse(JSON.stringify(v)); (subs[c] || []).forEach(cb => setTimeout(() => cb(snapOf(c)), 5)); },
      delete: async () => { writes.push([c, 'del', id]); delete coll(c)[id]; (subs[c] || []).forEach(cb => setTimeout(() => cb(snapOf(c)), 5)); } }),
    onSnapshot: cb => { (subs[c] = subs[c] || []).push(cb); setTimeout(() => cb(snapOf(c)), 10); return () => { subs[c] = subs[c].filter(x => x !== cb); }; } }) };
  const assets = { upload: async b => { const id = 'a' + Object.keys(blobs).length.toString().padStart(31, '0'); const buf = Buffer.from(await new Promise(r => { const fr = new w.FileReader(); fr.onload = () => r(fr.result); fr.readAsArrayBuffer(b); })); blobs['/_blob/' + id] = buf; writes.push(['assets', 'upload', id]); return { id, url: '/_blob/' + id, sizeBytes: buf.length, contentType: 'application/pdf' }; },
    delete: async id => { writes.push(['assets', 'del', id]); delete blobs['/_blob/' + id]; } };
  w.claude = { use: async n => n === 'db' ? db : n === 'user' ? { can: async () => true, id: async () => 'u1' } : n === 'assets' ? assets
    : n === 'downloads' ? { save: async ({ filename, data }) => { const buf = Buffer.from(await new Promise(r => { const fr = new w.FileReader(); fr.onload = () => r(fr.result); fr.readAsArrayBuffer(data); })); saves.push(filename); fs.writeFileSync(OUTD + '/' + filename, buf); } } : null };
}});
const w = dom.window, d = w.document, sleep = ms => new Promise(r => setTimeout(r, ms));
for (const f of [NM + '/jspdf/dist/jspdf.umd.min.js', NM + '/svg2pdf.js/dist/svg2pdf.umd.min.js', RL + '/pdfjs-dist/build/pdf.min.js', RL + '/pdfjs-dist/build/pdf.worker.min.js', RL + '/pdf-lib/dist/pdf-lib.min.js']) w.eval(fs.readFileSync(f, 'utf8'));
const errs = []; w.addEventListener('error', e => errs.push(e.message + ' @' + e.lineno));
const E = s => w.__T(s);
const key = (k, o = {}) => d.body.dispatchEvent(new w.KeyboardEvent('keydown', Object.assign({ key: k, bubbles: true }, o)));
const scr = P => { const v = d.getElementById('view').getAttribute('viewBox').split(' ').map(Number), sc = Math.max(v[2] / 1200, v[3] / 800); return [(P[0] - v[0] + (sc * 1200 - v[2]) / 2) / sc, (P[1] - v[1] + (sc * 800 - v[3]) / 2) / sc]; };
const ptr = (el, ty, P, o = {}) => { const q = scr(P); el.dispatchEvent(new w.PointerEvent(ty, Object.assign({ bubbles: true, clientX: q[0], clientY: q[1], button: 0, pointerId: 1 }, o))); };
const drag = (A, B, o = {}) => { const st = d.getElementById('stage'); ptr(st, 'pointerdown', A, o); ptr(st, 'pointermove', [(A[0] + B[0]) / 2, (A[1] + B[1]) / 2], o); ptr(st, 'pointermove', B, o); ptr(st, 'pointerup', B, o); };
let fails = 0; const ok = (t, c) => { if (!c) fails++; console.log((c ? 'PASS ' : 'FAIL ') + t); };
const fileOf = (p, name) => { const b = fs.readFileSync(p); return { name, type: 'application/pdf', size: b.length, arrayBuffer: async () => b.buffer.slice(b.byteOffset, b.byteOffset + b.length) }; };
(async () => {
  await sleep(1500);
  E("pageImage = async (pid, n) => ({ url: 'blob:fake', w: 1, h: 1 })");     // no canvas here
  const S = d.getElementById('sheetSel'); S.value = 'TF5'; S.dispatchEvent(new w.Event('change')); await sleep(500);
  ok('Draw on the rail, PDF-only tools marked', !!d.getElementById('mDraw') && d.querySelectorAll('.rail .nopdf').length === 6);
  ok('Add PDF button in the header', !!d.getElementById('addPdf'));
  // ---- markups on a drawing sheet ----
  key('b'); await sleep(20); ok('B is Draw', E('mode') === 'draw' && /Shape/.test(d.getElementById('panel').textContent));
  key('3'); ok('3 picks Box', E('drawOpt.sub') === 'rect');
  const n0 = E('drawn().filter(isMark).length');
  drag([300, 300], [400, 360]); await sleep(20);
  const m1 = E('drawn().filter(isMark).slice(-1)[0]');
  ok('dragged a box on TF5: ' + JSON.stringify(m1 && m1.pts), m1 && m1.sub === 'rect' && Math.abs(m1.pts[1][0] - 400) < 0.6 && Math.abs(m1.pts[1][1] - 360) < 0.6);
  ok('black on the drawings', m1 && m1.color === E('INK'));
  ok('still drawing after one', E('mode') === 'draw');
  key('2'); drag([500, 500], [600, 530], { shiftKey: true }); await sleep(20);
  const m2 = E('drawn().filter(isMark).slice(-1)[0]');
  ok('Shift keeps an arrow at 45°: ' + JSON.stringify(m2.pts), m2.sub === 'arrow' && Math.abs(m2.pts[1][1] - 500) < 0.6);
  key('8'); E("drawOpt.stamp = 'REVISE AND RESUBMIT'"); { const st = d.getElementById('stage'); ptr(st, 'pointerdown', [700, 200]); ptr(st, 'pointerup', [700, 200]); } await sleep(20);
  const m3 = E('drawn().filter(isMark).slice(-1)[0]');
  ok('a click puts a stamp, dated: ' + (m3.label + ' ' + m3.date), m3.sub === 'stamp' && m3.label === 'REVISE AND RESUBMIT' && /\d{4}/.test(m3.date));
  { const b = E(`markBox(drawn().filter(isMark).slice(-1)[0])`); ok('stamp centred on the click', Math.abs((b.x0 + b.x1) / 2 - 700) < 0.6 && Math.abs((b.y0 + b.y1) / 2 - 200) < 0.6); }
  key('6'); { const st = d.getElementById('stage'); ptr(st, 'pointerdown', [100, 100]); for (let i = 1; i <= 30; i++) ptr(st, 'pointermove', [100 + i * 5, 100 + 20 * Math.sin(i / 4)]); ptr(st, 'pointerup', [250, 100 + 20 * Math.sin(7.5)]); } await sleep(20);
  const m4 = E('drawn().filter(isMark).slice(-1)[0]');
  ok('pen stroke kept in a few points: ' + m4.pts.length, m4.sub === 'pen' && m4.pts.length >= 4 && m4.pts.length < 30);
  ok('four markups added, four undo steps', E('drawn().filter(isMark).length') === n0 + 4 && E('hist.length') >= 4);
  key('Escape'); ok('Esc leaves Draw', E('mode') === 'select');
  // pick, move, handle, colour, delete
  { const id = m1.id, h = d.querySelector(`#anno [data-id="${id}"] .hitL`); ok('a box is pickable', !!h);
    ptr(h, 'pointerdown', [300, 330]); ptr(d.getElementById('stage'), 'pointermove', [320, 330]); ptr(d.getElementById('stage'), 'pointerup', [320, 330]); await sleep(20);
    const a = E(`itemOf(${JSON.stringify(id)})`); ok('dragged it 20 across', E('sel') === id && Math.abs(a.pts[0][0] - 320) < 0.6 && Math.abs(a.pts[1][0] - 420) < 0.6);
    ok('box panel shows', /Box/.test(d.getElementById('panel').textContent) && /Colour/.test(d.getElementById('panel').textContent));
    const hd = d.querySelector('#ui [data-mi="1"]'); ok('two handles', d.querySelectorAll('#ui [data-mi]').length === 2);
    ptr(hd, 'pointerdown', [420, 360]); ptr(d.getElementById('stage'), 'pointermove', [450, 380]); ptr(d.getElementById('stage'), 'pointerup', [450, 380]); await sleep(20);
    ok('handle stretches it', Math.abs(E(`itemOf(${JSON.stringify(id)}).pts[1][0]`) - 450) < 0.6);
    d.querySelector('#colS [data-c="blue"]').click(); ok('blue for a question', E(`itemOf(${JSON.stringify(id)}).color`) === E('BLUE'));
    key('ArrowRight'); ok('arrow key nudges it', E(`itemOf(${JSON.stringify(id)}).pts[0][0]`) > 320);
    key('c', { ctrlKey: true }); E('lastPtr = null'); key('v', { ctrlKey: true }); await sleep(20);
    ok('copy and paste a markup', E('drawn().filter(isMark).length') === n0 + 5);
    key('z', { ctrlKey: true }); await sleep(1000);
    for (let i = 0; i < 4; i++) key('z', { ctrlKey: true });
    ok('undo walks it back', E(`itemOf(${JSON.stringify(id)}).pts[0][0]`) === 300 && E(`itemOf(${JSON.stringify(id)}).color`) === E('INK'));
    E(`select(${JSON.stringify(id)})`); key('Delete'); ok('Delete removes it', !E(`itemOf(${JSON.stringify(id)})`)); key('z', { ctrlKey: true }); }
  // markups print with the set: the overlay SVG has them, no hit shapes
  { const svg = E('pdfSheetSvg()'); ok('markups go in the print', svg.querySelectorAll('.mk').length === E('drawn().filter(isMark).length') && !svg.querySelector('.mk .hit, .mk .hitL')); }
  ok('PDF-only tools refused nowhere on a drawing', (E("setMode('pitch')"), E('mode')) === 'pitch'); key('Escape');
  // ---- a PDF ----
  await E(`addPdfFile(${'x'}) `.replace('x', 'null'));
  w.__f = fileOf(OUTD + '/test6.pdf', 'Shop review set.pdf');
  await E('addPdfFile(window.__f)'); await sleep(300);
  ok('PDF opened on page 1: ' + E('sheet.id'), /^pdf:[0-9a-f]{16}:1$/.test(E('sheet.id')));
  const pid = E('sheet.pdf.pid');
  ok('kept: file in assets, record in the store', writes.some(x => x[0] === 'assets' && x[1] === 'upload') && writes.some(x => x[0] === 'edits_pdfs' && x[1] === 'set'));
  ok('6 pages with their sizes', JSON.stringify(E('pdfRec(sheet.pdf.pid).pages')) === JSON.stringify([[612, 792], [1224, 792], [792, 612], [612, 792], [792, 612], [600, 780]]));
  ok('sheet list has a PDFs group with 6 pages', d.querySelectorAll('#sheetSel optgroup[label="PDFs"] option').length === 6);
  ok('rail hides drawing-only tools', d.querySelector('.rail').classList.contains('onpdf'));
  ok('header button says Save redlined PDF', /Save redlined PDF/.test(d.getElementById('savePdf').textContent));
  ok('PDF panel: name, page, scale not set', /Shop review set/.test(d.getElementById('panel').textContent) && /Page 1 of 6/.test(d.getElementById('panel').textContent) && /Not set/.test(d.getElementById('panel').textContent));
  E("setMode('screw')"); ok('screw tool refused on a PDF', E('mode') === 'select');
  key('Page Down'.replace(' ', '')); await sleep(100); ok('Page Down steps to page 2', E('sheet.id') === `pdf:${pid}:2`);
  key('PageUp'); await sleep(100);
  // the scale: pick one, then measure off a length
  E(`setMode('calib')`); E(`document.getElementById('calS').value = '4'; document.getElementById('calS').dispatchEvent(new Event('change'))`);
  ok('scale set to 1/2": ' + E('pdfCal()'), Math.abs(E('pdfCal()') - 0.48) < 1e-9 && /1\/2" = 1'-0"/.test(d.getElementById('panel').textContent));
  E(`setMode('measure'); measureClick([100,100]); measureClick([100 + 50, 100]); renderPanel()`);
  ok('measure reads at the PDF scale: ' + d.getElementById('measOut').textContent.replace(/\s+/g, ' ').slice(0, 40), /2'-0"/.test(d.getElementById('measOut').textContent));
  key('Escape');
  E(`setMode('calib')`); E('place([100,100]); place([100 + 50 * 2, 100])'); await sleep(10);
  { const L = d.getElementById('calL'); L.value = `10'-0"`; L.dispatchEvent(new w.Event('input')); d.getElementById('calOk').click(); }
  ok('measured scale: 10 ft over 2 in = ' + E('pdfCal()').toFixed(3), Math.abs(E('pdfCal()') - 1.2) < 1e-9 && E('mode') === 'select');
  key('z', { ctrlKey: true }); ok('undo puts the scale back', Math.abs(E('pdfCal()') - 0.48) < 1e-9);
  // markups on each page, around the black square (found with pdf.js, in what you see on screen)
  const boxes = {};
  for (let n = 1; n <= 6; n++) {
    await E(`loadSheet('pdf:${pid}:${n}')`); await sleep(30);
    const r = await E(`(async () => { const pg = await (await pdfDoc(sheet.pdf.pid)).getPage(${n}), v = pg.getViewport({ scale: 1 }); const a = v.convertToViewportPoint(200, 300), b = v.convertToViewportPoint(260, 340); return [Math.min(a[0], b[0]), Math.min(a[1], b[1]), Math.max(a[0], b[0]), Math.max(a[1], b[1])]; })()`);
    boxes[n] = r; const k = 50 / 72, A = [(r[0] - 12) * k, (r[1] - 12) * k], B = [(r[2] + 12) * k, (r[3] + 12) * k];
    E(`setMode('draw'); drawOpt.sub = 'rect'; drawOpt.w = 3`); drag(A, B); await sleep(10);
    if (n === 1) { E(`drawOpt.sub = 'stamp'; drawOpt.stamp = 'APPROVED AS NOTED'`); const st = d.getElementById('stage'); ptr(st, 'pointerdown', [250, 150]); ptr(st, 'pointerup', [250, 150]); }
    key('Escape');
  }
  ok('red by default on PDFs', E(`Object.values(edits).filter(e => e.added && e.item && e.item.kind === 'mark' && e.sheet.startsWith('pdf:')).every(e => e.item.color === RED)`));
  await E(`loadSheet('pdf:${pid}:1')`); await sleep(20);
  E(`setMode('text'); place([300, 420])`); await sleep(10);
  ok('text on a PDF is red', E('itemOf(sel).color') === E('RED') && /Colour/.test(d.getElementById('panel').textContent));
  E(`setItem(sel, { lines: ['CHECK THIS'] })`); E(`commit(sel, null)`); key('Escape');
  E(`setMode('callout'); place([150, 380]); place([300, 380])`); await sleep(10);
  ok('callout leader is red too', d.querySelector(`#anno [data-id="${E('sel')}"] polyline`).getAttribute('stroke') === E('RED'));
  key('Escape');
  ok('PDF panel lists 4 markups on page 1: ' + d.querySelectorAll('#panel .change').length, E('select(null), renderPanel(), document.querySelectorAll("#panel .change").length') === 4);
  // the redlined PDF
  await E('saveRedline()'); await sleep(50);
  const out = saves.find(f => /_REDLINE_\d{4}-\d\d-\d\d\.pdf$/.test(f));
  ok('saved ' + out, !!out && /^Shop_review_set_REDLINE_/.test(out));
  if (out) fs.copyFileSync(OUTD + '/' + out, OUTD + '/merged.pdf');
  fs.writeFileSync(OUTD + '/boxes.json', JSON.stringify({ file: 'merged.pdf', boxes }));

  // a second PDF; and the same one again brings its markups back
  w.__g = fileOf(OUTD + '/other.pdf', 'other.pdf'); await E('addPdfFile(window.__g)'); await sleep(200);
  ok('second PDF added: ' + E('allPdfs().length'), E('allPdfs().length') === 2);
  await E('addPdfFile(window.__f)'); await sleep(200);
  ok('adding the same file again opens it, no copy', E('allPdfs().length') === 2 && E('sheet.id') === `pdf:${pid}:1` && E('drawn().length') === 4);
  // remove: two clicks; markups kept in the store
  await E(`loadSheet(sheetOrder().find(id => id.startsWith('pdf:') && !id.includes('${pid}')))`); await sleep(50);
  d.getElementById('rlRm').click(); ok('first click arms it', /Click again/.test(d.getElementById('rlRm').textContent)); d.getElementById('rlRm').click(); await sleep(300);
  ok('removed: one PDF left, back on a drawing', E('allPdfs().length') === 1 && !E('isPdfSheet()') && writes.some(x => x[0] === 'assets' && x[1] === 'del'));
  // locked file: falls back to pictures of the pages
  E(`window.__L = PDFLib.PDFDocument.load; PDFLib.PDFDocument.load = async () => { throw new Error('encrypted'); }`);
  E(`renderPageCanvas = async (pid, n, dpi) => { const r = pdfRec(pid), [w, h] = r.pages[n - 1]; return { cv: { width: 1, height: 1, toDataURL: () => 'data:image/jpeg;base64,/9j/4AAQSkZJRgABAQEASABIAAD/2wBDAP//////////////////////////////////////////////////////////////////////////////////////wgALCAABAAEBAREA/8QAFBABAAAAAAAAAAAAAAAAAAAAAP/aAAgBAQABPxA=' }, w, h }; }`);
  await E(`loadSheet('pdf:${pid}:1')`); await sleep(20); await E('saveRedline()'); await sleep(50);
  ok('locked PDF still saves, from pictures: ' + d.getElementById('save').textContent, saves.length === 2 && /pictures/.test(d.getElementById('save').textContent));
  fs.copyFileSync(OUTD + '/' + saves[1], OUTD + '/pictures.pdf');
  E('PDFLib.PDFDocument.load = window.__L');
  // view only: no drawing, no adding
  E(`goReadOnly('test')`); key('b'); ok('view only: no Draw', E('mode') === 'select'); await E('addPdfFile(window.__g)'); ok('view only: no PDF added', E('allPdfs().length') === 1);
  console.log('store writes', writes.length, '(fake store) |', 'errors', errs.length ? errs.join(' | ') : 'none');
  console.log(fails ? fails + ' FAILED' : 'ALL PASS');
  process.exit(0);
})().catch(e => { console.error('TEST CRASH', e); process.exit(1); });
