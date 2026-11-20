// usage: node mk.js [out dir]  (then node redline18.js <editor dir> <edits.json> [same out dir])
// test PDFs: plain, landscape, turned 90/180/270, and a cropped page; a black square on each at a known spot
const { PDFDocument, rgb, StandardFonts, degrees } = require('pdf-lib');
const fs = require('fs'), path = require('path'); const OUT = path.resolve(process.argv[2] || path.join(require('os').tmpdir(), 'rltest')); fs.mkdirSync(OUT, { recursive: true });
(async () => {
  const d = await PDFDocument.create(), f = await d.embedFont(StandardFonts.Helvetica);
  const add = (w, h, rot, crop, n) => {
    const p = d.addPage([w, h]); if (rot) p.setRotation(degrees(rot)); if (crop) p.setCropBox(...crop);
    p.drawRectangle({ x: 200, y: 300, width: 60, height: 40, color: rgb(0, 0, 0) });
    p.drawText('PAGE ' + n, { x: 220, y: 500, size: 24, font: f });
  };
  add(612, 792, 0, null, 1); add(1224, 792, 0, null, 2); add(612, 792, 90, null, 3); add(612, 792, 180, null, 4); add(612, 792, 270, null, 5); add(700, 900, 0, [50, 60, 600, 780], 6);
  fs.writeFileSync(OUT + '/test6.pdf', await d.save());
  const e = await PDFDocument.create(); const p = e.addPage([612, 792]); p.drawText('OTHER', { x: 100, y: 700, size: 30, font: await e.embedFont(StandardFonts.Helvetica) });
  fs.writeFileSync(OUT + '/other.pdf', await e.save());
})();
