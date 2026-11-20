// Save PDF button (editor v15): fake store seeded with Kayle's edits, fake downloads; the real jsPDF and svg2pdf builds run in the page
const { JSDOM } = require('jsdom'); const fs = require('fs'); const path = require('path');
const D = path.resolve(process.argv[2] || path.join(__dirname, '..')), OUT = process.argv[4] || 'btn.pdf';
const NM = path.resolve(__dirname, 'node_modules');
const html = '<!doctype html><html><head><meta charset=utf8></head><body>' + fs.readFileSync(D + '/index.html', 'utf8') + '</body></html>';
const store = {}; const writes = [];
const seed = JSON.parse(fs.readFileSync(process.argv[3] || path.join(__dirname, 'empty.json'), 'utf8')); for (const e of seed) store[e.id] = e;
let saved = null, saveCalls = 0;
const dom = new JSDOM(html, { runScripts: 'dangerously', pretendToBeVisual: true, url: 'https://x.test/', beforeParse(w) {
  w.fetch = async u => { const f = D + '/' + u; if (!fs.existsSync(f)) return { ok: false, status: 404 }; const b = fs.readFileSync(f); return { ok: true, text: async () => b.toString('utf8'), json: async () => JSON.parse(b.toString('utf8')), arrayBuffer: async () => b.buffer.slice(b.byteOffset, b.byteOffset + b.length) }; };
  w.HTMLCanvasElement.prototype.getContext = () => ({ font: '', measureText: s => ({ width: s.length * 62 }) });
  w.SVGElement.prototype.getBBox = function () { return { x: 0, y: 0, width: 0, height: 0 }; };
  w.Element.prototype.getBoundingClientRect = function () { return { left: 0, top: 0, width: 1200, height: 800, right: 1200, bottom: 800 }; };
  w.ResizeObserver = class { observe() {} };
  w.document.fonts = { load: async () => {}, ready: Promise.resolve() };
  w.Element.prototype.setPointerCapture = () => {};
  w.eval(fs.readFileSync(NM + '/jspdf/dist/jspdf.umd.min.js', 'utf8'));
  w.eval(fs.readFileSync(NM + '/svg2pdf.js/dist/svg2pdf.umd.min.js', 'utf8'));
  w.claude = { use: async n => n === 'db' ? { collection: c => ({ doc: id => ({ set: async v => { writes.push(['set', id]); }, delete: async () => { writes.push(['del', id]); } }),
      onSnapshot: (cb) => { setTimeout(() => cb({ docs: Object.values(store).map(v => ({ data: () => v })), metadata: { fromCache: false } }), 10); return () => {}; } }) }
    : n === 'user' ? { can: async () => true, id: async () => 'u1' } : n === 'downloads' ? { save: async o => { saveCalls++; saved = o; return 'saved'; } } : null };
}});
const w = dom.window, d = w.document; const sleep = ms => new Promise(r => setTimeout(r, ms));
const errs = []; w.addEventListener('error', e => errs.push(e.message));
(async () => {
  await sleep(1500);
  const b = d.getElementById('savePdf');
  console.log('button shown:', !b.hidden, '| on sheet', d.getElementById('sheetSel').value);
  const t0 = Date.now(); b.click();
  while (!saved && Date.now() - t0 < 600000) { await sleep(500); if (!b.disabled && !saved) break; }
  console.log('took', Date.now() - t0, 'ms; save calls', saveCalls, '; chip', d.getElementById('save').textContent, '; back on', d.getElementById('sheetSel').value);
  if (saved) {
    const buf = Buffer.from(await new Promise(r => { const fr = new w.FileReader(); fr.onload = () => r(fr.result); fr.readAsArrayBuffer(saved.data); }));
    fs.writeFileSync(OUT, buf); console.log('file', saved.filename, buf.length, 'bytes');
  }
  console.log('store writes', writes.length, '| errors', errs.length ? errs.join(' | ') : 'none'); process.exit(0);
})();
