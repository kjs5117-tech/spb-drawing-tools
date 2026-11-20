"""v13 as a PDF at 24x36 and proof PNGs, from kbuild13's sheets.
    python3 pdf13.py <out dir> [tf7,tf12]     only those sheets when named"""
import sys, os, json, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kbuild13 as K, cairosvg
from pypdf import PdfWriter, PdfReader
out = sys.argv[1]; os.makedirs(out, exist_ok=True)
only = set(sys.argv[2].split(',')) if len(sys.argv) > 2 else None
def standalone(v):
    s = v[v.index('<svg class="sheet"'):]; s = s[:s.rindex('</svg>') + 6]
    s = s.replace('var(--sheet)', '#ffffff').replace('var(--serif)', 'Newsreader').replace('var(--sans)', 'Hanken Grotesk').replace('var(--cad)', 'osifont')
    # the editor's words (between the ANNO marks) are already in final sheet numbers; shift only the rest
    s = ''.join(part if part.startswith('<!--ANNO-->') else K.SHIFT(part) for part in re.split(r'(<!--ANNO-->.*?<!--/ANNO-->)', s, flags=re.S))
    return s.replace('<svg class="sheet"', '<svg width="36in" height="24in"', 1)
if only:
    B = {'tf1': K.cover_page, 'tf12': K.int_details_page, 'tf18': K.ext_details_page, 'tf21': K.timber_page,
         'tf15': lambda: K.porch_page()[0], 'tf19': lambda: K.joinery_pages()[0], 'tf20': lambda: K.joinery_pages()[1],
         'tf2': lambda: K.plan_page('all_plan_posts', 'TF2', 'Post layout', 'Every post'),
         'tf3': lambda: K.plan_page('plan_floor', 'TF3', 'Floor framing plan', 'Second floor, looking down'),
         'tf4': lambda: K.plan_page('plan_roof', 'TF4', 'Roof framing plan', 'Looking down on the roof framing'),
         'tf14': lambda: K.plan_page('ext_plan_frame', 'TF14', 'Exterior framing plan', K.EXT_NOTE)}
    for fn, num, t in (('bent_1', 'TF5', 'Section at bent 1'), ('bent_2', 'TF6', 'Section at bent 2'), ('bent_3', 'TF7', 'Section at bent 3'),
                       ('bent_4', 'TF8', 'Section at bent 4'), ('wall_B', 'TF9', 'Section at wall B'),
                       ('wall_C', 'TF10', 'Section at the ridge, grid C'), ('wall_D', 'TF11', 'Section at wall D')):
        B[fn.replace('_', '-')] = (lambda fn=fn, num=num, t=t: K.section_page(fn, num, t, field_note=K.BAND_NOTE if fn.startswith('bent') else None))   # as the full build
    if only & {'tf16', 'tf17'}:
        sh, _ = K.build(); B.update({i: (lambda v=v: v) for i, _, _, v in sh if i in ('tf16', 'tf17')})
    sheets = [(k, k, '', B[k]()) for k in sorted(only)]
else:
    sheets, f = K.build()
w = PdfWriter()
for i, n, c, v in sheets:
    s = standalone(v)
    fn = os.path.join(out, i)
    cairosvg.svg2pdf(bytestring=s.encode(), write_to=fn + '.pdf')
    cairosvg.svg2png(bytestring=s.encode(), write_to=fn + '.png', output_width=int(os.environ.get('PW', 1800)))
    for pg in PdfReader(fn + '.pdf').pages: w.add_page(pg)
    print('sheet', i, flush=True)
w.write(os.path.join(out, 'set.pdf')); print('ok', len(sheets))
