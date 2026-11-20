"""render a PDF page (or a region of it, in inches from the bottom left) to PNG
    python render_page.py <pdf> <page 1-based> <out.png> <dpi> [x0 y0 x1 y1]"""
import sys
import pypdfium2 as pdfium
pdf, page, out, dpi = sys.argv[1], int(sys.argv[2]), sys.argv[3], float(sys.argv[4])
doc = pdfium.PdfDocument(pdf)
pg = doc[page - 1]
img = pg.render(scale=dpi / 72).to_pil()
if len(sys.argv) > 5:
    x0, y0, x1, y1 = (float(v) for v in sys.argv[5:9])
    H = img.height
    img = img.crop((int(x0 * dpi), int(H - y1 * dpi), int(x1 * dpi), int(H - y0 * dpi)))
img.save(out); print(out, img.size)
