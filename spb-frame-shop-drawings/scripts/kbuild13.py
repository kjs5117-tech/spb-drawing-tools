"""Debach engineering set, v11: Kinter's sheet on 11x17 (Kayle 11.18.26: "go back to the Kinter style completely",
"I do like the key plan"). One title strip along the foot, the drawing field above it, the stamp in the field's lower
right. Units 1 = 0.01 inch, sheet 1700 x 1100. Sections and plans come from engsvg_k (eng_debach_k, eng_plans_debach_k).
    KWORK=<working folder> python3 kbuild13.py     writes review.html and sheet_index.json there (pdf13.py makes the PDF)"""
import json, os, re, sys
import os as _os, sys as _sys
_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import spbpaths as _P
SP = _P.WORK
PROJ = _P.project()           # the job's title block facts (project.json in the working folder)
src = open(_P.HERE + 'build18.py').read()
exec(src[:src.index("sheets = [('cover'")])          # helpers, details and key plan from v10
ENG = _P.ENG
L = json.load(open(ENG + 'lists.json'))
# Kayle 11.19.26: "tenons that are 3 and change should be spec'd as 4\"". The relish grows with the tenon.
from fractions import Fraction as _Fr
def _num(t):
    t = t.strip().rstrip('"'); w = 0.0
    for p_ in t.split(): w += float(_Fr(p_))
    return w
def _fr(v):
    n = round(v * 16); i, r = divmod(n, 16)
    return (f'{i}' if i else '') + ((' ' if i else '') + str(_Fr(r, 16)) if r else '') or '0'
TENON4 = []
for _f in L['families']:
    for _r in _f['rows']:
        _m = re.search(r'× (3 \d+/\d+)" tenon', _r['joint'])
        if not _m: continue
        _d = 4.0 - _num(_m.group(1))
        _r['joint'] = _r['joint'].replace(f'× {_m.group(1)}" tenon', '× 4" tenon')
        if _r.get('relish'): _r['relish'] = ', '.join(_fr(_num(x) + _d) for x in _r['relish'].split(','))
        TENON4.append((_r['var'], _m.group(1), _r['n']))
# Kayle 11.19.26: "the full size logo instead of the small version without holes in the chord"
logo_svg = re.sub(r'<metadata>.*?</metadata>', '', open(BR + 'settlement-horizontal-ink.svg').read(), flags=re.S)
LOGO = 'data:image/svg+xml;base64,' + __import__('base64').b64encode(logo_svg.encode()).decode(); LOGO_AR = 4977.7 / 1219.8
COLOR = b64(_P.work(PROJ.get('cover', 'cover.png')), 'image/png'); COLOR_AR = 1800 / 1572   # the cover render (render_color13.py)
_EN = PROJ['engineer']
SLICK = b64(_P.asset(_EN['logo']), 'image/png') if _EN.get('logo') else None; SLICK_AR = _EN.get('logo_ar', 392 / 332)
_SPC = PROJ['species']; _EXT = [x for x in _SPC if x['role'].lower() == 'exterior']; _INT = [x for x in _SPC if x['role'].lower() != 'exterior']
EXT_SP = _EXT[0]['name'] if _EXT else 'Exterior'; INT_SP = _INT[0]['name'] if _INT else 'Interior'
EXT_MAT = PROJ.get('ext_material', 'Material10')
RETITLE['Section at bent G'] = 'Section at the south gable'
for _a, _b in list(RETITLE.items()): RETITLE[_a.upper()] = _b.upper()   # the drawings' titles are in CAD capitals
# Kayle 11.18.26: "I don't think I'm going to be able to see these at 11 by 17": nothing on a sheet under about 6 pt
def fz(size): return size if size >= 7.5 else max(size, min(7.5, 6.3 + (size - 3.7) * 0.25))
def fl(size): return max(size, 5.3 + (size - 3.7) * 0.3)
_t0 = S.t
def _t(self, x, y, s_, size=6, **kw): return _t0(self, x, y, s_, size=fz(size), **kw)
def _label(self, x, y, s_, anchor='start', size=4.6, fill=MUTED):
    _t0(self, x, y, s_, size=fl(size), w=500, fill=fill, anchor=anchor, ls=0.12, upper=True)
S.t, S.label = _t, _label
KEY_ = (1505, 540, 1660, 775)                     # the key plan, in the field above the stamp

INDEX = [('TF1', 'Cover, notes and index'), ('TF2', 'Post layout'), ('TF3', 'Floor framing plan'),
         ('TF4', 'Roof framing plan'), ('TF5', 'Section at bent 1'), ('TF6', 'Section at bent 2'), ('TF7', 'Section at bent 3'),
         ('TF8', 'Section at bent 4'), ('TF9', 'Section at wall B'), ('TF10', 'Section at the ridge, grid C'),
         ('TF11', 'Section at wall D'), ('TF12', 'Interior details, shop notes, legend'),
         ('TF14', 'Exterior framing plan'), ('TF15', 'Exterior porch frames'),
         ('TF16', 'Exterior gable overhang'), ('TF17', 'Exterior eaves'), ('TF18', 'Exterior details'),
         ('TF19', 'Joinery schedule, 1 of 2'), ('TF20', 'Joinery schedule, 2 of 2'),
         ('TF21', 'Timber and hardware')]
EXT_NOTE = f'Exterior  ·  {EXT_SP}, the interior frame in grey for reference'
NSHEET = len(INDEX)
# v13 (Kayle 11.19.26): 24x36, set out here at half size (1800 x 1200, 1 = 0.01" on the half size sheet, which the
# shop's 11x17 print very nearly is) and doubled on output. Title block down the right edge, revisions in it.
SW, SH = 1800, 1200
_embed0 = embed
def embed(fn, x=0, y=0, w=None, h=None, crop=None):
    return _embed0(fn, x, y, SW if w is None else w, SH if h is None else h, crop)
import cad13 as _c13
def _t13(self, x, y, s_, size=6, **kw):
    # Kayle 11.19.26, "lets do the mix": CAD lettering in the drawing, the brand's own type in the title block
    return _t(self, x, y, _c13.words(str(s_), caps=False), size=size, **kw)
S.t = _t13
BX0, BY0, BX1, BY1 = 30, 30, 1770, 1170           # the border
TB = 1505                                         # the title strip, TB..BX1
X0F, Y0F, X1F, Y1F = 35, 35, 1485, 1165           # the drawing field
ST0, ST1 = 945, 1065                              # (v12's strip, kept for pages not yet moved)
KEY_ = (TB, 560, BX1, 730)
STAMP_ = (TB, 730, BX1, 905)
CUTS = [40, 285, 625, 1065, 1275, 1490, 1660]
DATE = PROJ['date']
REVS = [tuple(r) for r in PROJ['revisions']]
PRINT_NOTE = ('Drawn for 24x36.', '11x17 prints are half size, not to scale.')

def strip(s, title, note, num, scale, hl=None, cap='whole frame'):
    """the title block, down the right edge: firm, project, engineer, species, revisions, key plan, stamp, sheet"""
    s.rect(BX0, BY0, BX1 - BX0, BY1 - BY0, sw=1.4)
    s.line(TB, BY0, TB, BY1, w=1.0)
    X = TB + 10; R = BX1 - 10; Wd = R - X
    def div(y, w=0.6): s.line(TB, y, BX1, y, w=w)
    def lab(x, y, t, **kw): s.label(x, y, t, size=3.8, **kw)
    # firm
    lw = Wd * 0.86; lh = lw / LOGO_AR
    s.img(X, BY0 + 10, lw, lh, LOGO)
    y = BY0 + 10 + lh + 13
    s.t(X, y, 'Settlement Post & Beam LLC', size=5.6, fam='serif')
    s.t(X, y + 10, '2007 Sylvania Road, Troy, PA 16947', size=4.4, fill=MUTED)
    s.t(X, y + 19.5, '570.297.0164, info@settlementpostandbeam.com', size=4.1, fill=MUTED)
    y += 28; div(y)
    # project
    lab(X, y + 12, 'Project')
    s.t(X, y + 30, PROJ['name'], size=11, fam='serif')
    s.t(X, y + 41, PROJ['site'], size=4.5, fill=MUTED)
    yy = y + 56
    for k, v in (('Owner', PROJ.get('owner', '')), ('Designer', PROJ.get('designer', '')), ('Builder', PROJ.get('builder', ''))):
        lab(X, yy, k); s.t(X + 52, yy, v, size=4.8, fam='serif'); yy += 11
    y = yy - 2; div(y)
    # engineer
    lab(X, y + 12, 'Engineer of record')
    gh = 40; gw = gh * SLICK_AR if SLICK else -6
    if SLICK: s.img(X - 2, y + 17, gw, gh, SLICK)
    tx = X + gw + 6
    for _i, _ln in enumerate(_EN.get('lines', [])[:3]):   # name, firm, contact
        if _i == 0: s.t(tx, y + 30, _ln, size=5.8, fam='serif')
        else: s.t(tx, y + 30 + 10 * _i - 1 * (_i == 2), _ln, size=4.2, fill=MUTED)
    y += 64; div(y)
    # species
    lab(X, y + 12, 'Timber')
    for i, (nm, role, gr) in enumerate((x['name'], x['role'], x['grade']) for x in _SPC[:2]):
        yy = y + 25 + i * 22
        lab(X, yy, role); s.t(X + 52, yy, nm, size=5.2, fam='serif'); s.t(X + 52, yy + 9, gr, size=4.2, fill=MUTED)
    y += 70; div(y)
    # revisions
    lab(X, y + 12, 'Revisions')
    c1, c2 = X + 26, X + 74
    hy = y + 24
    lab(X, hy, 'No.'); lab(c1, hy, 'Date'); lab(c2, hy, 'Description')
    s.line(X, hy + 4, R, hy + 4, w=0.4, c=RULE2)
    s.line(X, hy + 4 + 12, R, hy + 4 + 12, w=0.3, c=RULE2)
    ry = hy + 15
    for n_, d_, t_ in REVS:
        s.t(X + 4, ry, n_, size=4.8); s.t(c1, ry, d_, size=4.8); s.t(c2, ry, t_, size=4.8); ry += 12
    while ry + 3 < KEY_[1] - 6:                   # ruled rows down to the key plan, for the revisions to come
        s.line(X, ry + 3, R, ry + 3, w=0.3, c=RULE2); ry += 12
    s.line(c1 - 5, hy - 8, c1 - 5, ry - 6, w=0.3, c=RULE2); s.line(c2 - 5, hy - 8, c2 - 5, ry - 6, w=0.3, c=RULE2)
    div(KEY_[1])
    # key plan
    a, b, c, d = KEY_
    lab(X, b + 12, 'Key plan')
    key_plan(s, X, b + 20, Wd, d - b - 36, hl if hl else [], cap, small=True)
    div(STAMP_[1])
    # stamp
    a, b, c, d = STAMP_
    lab(X, b + 12, "Engineer's stamp")
    s.t(X, d - 9, 'Not for construction until stamped', size=4.2, fill=MUTED)
    div(d, w=1.0)
    # sheet
    y = d
    lab(X, y + 12, 'Sheet')
    s.t(X, y + 30, title, size=9.5 if len(title) < 26 else 7.6, fam='serif')
    rows = (('Scale', scale), ('Date', DATE), ('Drawn', PROJ.get('drawn', 'KJS')), ('Checked', PROJ.get('checked', '')), ('Model', PROJ['model']))
    yy = y + 46
    for k, v in rows:
        lab(X, yy, k); s.t(X + 52, yy, v, size=4.8, fam='serif'); yy += 11
    s.t(X, BY1 - 26, PRINT_NOTE[0], size=4.2, fill=MUTED); s.t(X, BY1 - 17, PRINT_NOTE[1], size=4.2, fill=MUTED)
    s.t(R, BY1 - 42, num, size=26, fam='serif', anchor='end')
    s.t(R, BY1 - 17, f'{int(num[2:]) - (int(num[2:]) >= 14)} of {NSHEET}' if num[2:].isdigit() else f'of {NSHEET}', size=5.4, fill=MUTED, anchor='end')

import html as _html
def _cadify(t):
    """the field's lettering: single stroke CAD capitals, one weight, upright"""
    t = re.sub(r'var\(--(serif|sans)\)', 'var(--cad)', t)
    t = t.replace('font-style:italic;', '').replace('letter-spacing:0.12em;', '').replace('letter-spacing:0.14em;', '')
    t = re.sub(r'font-weight:\d+;', 'font-weight:400;', t)
    def up(m): return '>' + _html.escape(_c13.words(_html.unescape(m.group(1)), caps=False).upper(), quote=False) + '<'
    return re.sub(r'(<text\b[^>]*>)(.*?)(</text>)', lambda m: m.group(1) + re.sub(r'>([^<]+)<', up, '>' + m.group(2) + '<')[1:-1] + m.group(3), t, flags=re.S)
_svg0 = S.svg
_vt0 = view_title
def view_title(s, x, y, num, title, scale, w):
    """a detail's scale as it reads on the 24x36 sheet (the sheet is laid out at half size)"""
    return _vt0(s, x, y, num, title, '   ·   '.join(_c13.full(p_.strip()) for p_ in scale.split('·')), w)
def _svg13(self, title):
    m = getattr(self, 'mark', None)
    if m is not None: self.o = self.o[:m] + [_cadify(x) if '<text' in x else x for x in self.o[m:]]
    a_, b_ = getattr(self, 'strip_range', (0, 0))   # Kayle 11.19.26: "use CAD font on the titleblock too"
    self.o = [(_cadify(x) if a_ <= i < b_ and '<text' in x else x) for i, x in enumerate(self.o)]
    return _svg0(self, title)
S.svg = _svg13

# editable annotations (Kayle 11.19.26, the editor): every word and leader of the drawings is data, placed here,
# drawn by annorender with Kayle's edits (KEDITS=<edits.json>) applied, and kept in ANNS for the editor
import annorender as AR
CUR_ANN, ANNS, CUR_SNAP, SNAPS = [], {}, {}, {}
EDITS = json.load(open(os.environ['KEDITS'])) if os.environ.get('KEDITS') else []
_embed1 = embed
def embed(fn, x=0, y=0, w=None, h=None, crop=None):
    out = _embed1(fn, x, y, w, h, crop)
    af = fn[:-4] + '.ann.json'
    if os.path.exists(af):
        ann = json.load(open(af))
        if crop:
            cx, cy, cw, ch = crop
            ann = dict(ann, items=[a for a in ann['items'] if cx <= a['at'][0] <= cx + cw and cy <= a['at'][1] <= cy + ch])
        its = AR.to_sheet(ann, x, y, SW if w is None else w, SH if h is None else h, crop)
        for a in its: a['lines'] = [RETITLE.get(t, t) for t in a['lines']]
        CUR_ANN.extend(its)
        # the drawing's corners and centers, placed on the sheet, for the editor's dimension snaps
        vx, vy, vw, vh = crop or ann['viewBox']; W, H = (SW if w is None else w), (SH if h is None else h)
        sc = min(W / vw, H / vh); ox = x + (W - vw * sc) / 2 - vx * sc; oy = y + (H - vh * sc) / 2 - vy * sc
        vname = (its[0].get('view') if its else None) or os.path.basename(fn)[:-4]
        pts = [[round(ox + p[0] * sc, 2), round(oy + p[1] * sc, 2)] for p in ann.get('snaps', [])
               if not crop or (crop[0] <= p[0] <= crop[0] + crop[2] and crop[1] <= p[1] <= crop[1] + crop[3])]
        if pts: CUR_SNAP.setdefault(vname, []).extend(pts)
    return out
_svg13a = S.svg
def _svg13b(self, title):
    v = _svg13a(self, title)
    num = getattr(self, 'num', None)
    if num and CUR_ANN:
        items = AR.name_ids([dict(a) for a in CUR_ANN], SHIFT(num))
        for a in items: a['lines'] = [SHIFT(t) for t in a['lines']]
        ANNS[SHIFT(num)] = items
        SNAPS[SHIFT(num)] = dict(CUR_SNAP)
        v = v[:v.rindex('</svg>')] + '<!--ANNO-->' + AR.svg(AR.apply(items, EDITS, SHIFT(num))) + '<!--/ANNO-->' + '</svg>'   # already in final sheet numbers: never shifted again
    CUR_ANN.clear(); CUR_SNAP.clear()
    return v
S.svg = _svg13b

def page(title, note, num, scale, hl=None, cap='whole frame', cad=True):
    CUR_ANN.clear()
    s = S(); s.num = num; strip(s, title, note, num, scale, hl, cap)
    s.strip_range = (0, len(s.o))
    if cad: s.mark = len(s.o)                     # everything after the strip is drawing, in CAD lettering
    return s

KEY = {'bent_1': (('y', BENTS_M[0]), 'bent 1'), 'bent_2': (('y', BENTS_M[1]), 'bent 2'), 'bent_3': (('y', BENTS_M[2]), 'bent 3'),
       'bent_4': (('y', BENTS_M[3]), 'bent 4'), 'wall_B': (('x', GRID_X['B']), 'grid B'),
       'wall_C': (('x', GRID_X['C']), 'grid C'), 'wall_D': (('x', GRID_X['D']), 'grid D')}

def section_page(fn, num, title, hl=None, cap=None, note=None, field_note=None):
    tb = json.load(open(ENG + fn + '.json'))
    if hl is None: hl, cap = KEY[fn]
    if note is None: note = tb.get('note', '')
    s = page(title, note, num, tb['scale'], hl, cap)
    s.add(embed(ENG + fn + '.svg'))
    if field_note:
        y = Y1F - 12 - 11 * (len(field_note) - 1)
        for i, t in enumerate(field_note): s.t(X0F + 10, y + 11 * i, t, size=5.6 if i else 6.2, fam='serif', fill=INK if i == 0 else MUTED, italic=i > 0)
    return s.svg(title)

def plan_page(fn, num, title, note):
    s = page(title, note, num, json.load(open(ENG + fn + '.json'))['scale'])
    s.add(embed(ENG + fn + '.svg'))
    if fn in ('plan_posts', 'ext_plan_posts', 'all_plan_posts'): post_schedule(s, 880, 60, fn)
    return s.svg(title)

def _ftin(x):
    n = round(x * 16); ft, rem = divmod(n, 192); inch, six = divmod(rem, 16)
    from fractions import Fraction
    t = ((f'{inch}' if inch or not six else '') + (f' {Fraction(six, 16)}' if six else '')).strip()
    return f"{ft}'-{t}\"" if ft else f'{t}"'

import pickle as _pk, numpy as _npk
TLXY = [tuple(_npk.asarray(x_['v']).mean(0)[:2]) for x_ in _pk.load(open(_P.JOB + 'extras.pkl', 'rb')) if x_['name'] == 'TL B175']
def post_schedule(s, x, y, fn='plan_posts'):
    """One schedule for every post: the interior white pine first, then the exterior Douglas fir, each under its own head."""
    P = json.load(open(ENG + fn + '.json'))['posts']
    spec = [('Mark', 64, 'start'), ('Size', 40, 'start'), ('Dressed', 74, 'start'), ('Length', 52, 'end'), ('', 10, 'start'),
            ('Base', 240, 'start')]
    colw = sum(w for _, w, _ in spec)                 # 480, clear of the key plan
    def isext(p): return p.get('ext', p['mat'] == EXT_MAT)
    n_i = sum(1 for p in P if not isext(p)); n_e = len(P) - n_i
    s.label(x, y, f'Post schedule  ·  {n_i} interior, {n_e} exterior'); cx = x
    for (h, w, a) in spec: s.label(cx + (w - 3 if a == 'end' else 0), y + 17, h, size=3.7, anchor=a); cx += w
    s.line(x, y + 22, x + colw, y + 22, w=0.6)
    def base(p):
        if p['mark'].startswith('bracket'): return 'Porch bracket, detail 3, TF18'
        if isext(p):
            if any(abs(p['x'] - a) < 3 and abs(p['y'] - b) < 3 for a, b in TLXY):
                return 'Timberlinx into the PSL beam, detail 5, TF18'
            return '1 1/2" standoff, screwed from inside'   # Kayle 11.19.26
        return '4" stub tenon, (2) TBS toed in, detail 2, TF12'
    def key(p):
        m = p['mark']; return (m.startswith('bracket'), m.split('-')[-1], m)
    yy = y + 22; RH = 14.0
    cols = []; cx = x
    for (h, w, a) in spec: cols.append((cx, w, a)); cx += w
    for grp, head in ((False, f'Interior frame, {INT_SP.lower()}'), (True, f'Exterior, {EXT_SP}  ·  solid on the plan')):
        rows = sorted([p for p in P if isext(p) == grp], key=key)
        if not rows: continue
        yy += 14; s.t(x, yy, head, size=5.8, fam='serif'); yy += 4
        sx = x + colw - 16; sy = yy - 13                # the post as it shows on the plan
        if grp: s.rect(sx, sy, 11, 11, sw=0.5, fill=INK)
        else:
            s.rect(sx, sy, 11, 11, sw=0.5); s.line(sx, sy, sx + 11, sy + 11, w=0.35); s.line(sx, sy + 11, sx + 11, sy, w=0.35)
        s.line(x, yy, x + colw, yy, w=0.4, c=RULE)
        for p in rows:
            d = p['dressed']
            cells(s, x, yy + 9, cols, [p['mark'][:1].upper() + p['mark'][1:], p['size'], f"{_ftin(d[0]).rstrip(chr(34))} × {_ftin(d[1])}",
                                       _ftin(p['len']), '', base(p)], size=5.4)
            s.line(x, yy + 13.4, x + colw, yy + 13.4, w=0.3, c=RULE); yy += RH
    yy += 16
    for i, t_ in enumerate(['Marks are by grid: B-1 stands on grids B and 1; B/C-2 between B and C on grid 2.',
                            'Lengths overall, bottom to top.'] + ([PROJ['wall_note']] if fn == 'all_plan_posts' and PROJ.get('wall_note') else [])):
        s.t(x, yy + i * 11, t_, size=4.8, fill=MUTED, italic=True, fam='serif')
    if yy + 11 > STAMP_[1] - 240 and x + colw > 1500: print('post schedule runs into the key plan', yy)

def porch_page():
    s = page('Exterior porch frames', 'West frame on grid A and the south frame  ·  ' + EXT_NOTE.split('  ·  ')[1], 'TF15',
             json.load(open(ENG + 'ext_wall_A.json'))['scale'], [('x', -6.87), ('y', -9.61)], 'porch frames')
    k = SW / 1620.0                                  # the drawings' own sheet: 22.5 x 15 in (1620 pt wide)
    boxes = [content_box(ENG + fn + '.png', ymax=0.845) for fn in ('ext_wall_A', 'ext_bent_P')]
    hs = [(b[3] - b[1]) * k for b in boxes]
    room = (Y1F - Y0F - 10) - 20
    f = min(1.0, room / sum(hs))
    y = Y0F + 5
    for fn, (x0, y0, x1, y1) in zip(('ext_wall_A', 'ext_bent_P'), boxes):
        w, h = (x1 - x0) * k * f, (y1 - y0) * k * f
        s.add(embed(ENG + fn + '.svg', (X0F + X1F) / 2 - w / 2 - 60, y, w, h, crop=(x0, y0, x1 - x0, y1 - y0)))
        y += h + 20
    return s.svg('Exterior porch frames'), f

def legend_k(s, x, y, w):
    legend(s, x, y, w)
    yy = y + 22 + 7 * 15; m = yy - 2
    s.line(x, m, x + 56, m, w=0.9, c='#c9ccc9')
    s.t(x + 68, yy, 'Interior frame, in grey for reference on the exterior sheets', size=6, fam='serif')

exec(open(_P.HERE + 'details14.py').read())       # v14 details: short direct callouts, the post base in section and plan

def int_details_page():
    s = page('Interior details', 'Threaded rod, interior post base, shop notes and legend', 'TF12', 'As noted')
    LEADERS.clear()
    rod_detail14(s, 60, 50)
    view_title(s, 50, 262, 1, 'Threaded rod, typ.', '3" = 1\'-0"', 760)
    post_base14(s, 60, 590)
    view_title(s, 50, 900, 2, 'Interior post base', '3" = 1\'-0" section   ·   plan as noted', 760)
    ZX, ZW = 880, 590
    shop_notes(s, ZX, 70, ZW)
    legend_k(s, ZX, 330, ZW)
    print('TF12 leaders crossing:', leader_crossings())
    return s.svg('Interior details')

def ext_details_page():
    s = page('Exterior details', 'Porch plate scarf, entry porch bracket at the wall and its front elevation, porch post on the PSL beam  ·  Douglas fir', 'TF18', 'As noted')
    LEADERS.clear()
    scarf14(s, 65, 150, u=12.5)
    view_title(s, 50, 470, 4, 'Porch plate scarf, opposing oak wedges', '1 1/2" = 1\'-0"', 760)
    timberlinx14(s, 260, 760, u=12.5)
    view_title(s, 50, 990, 5, 'Porch post on the PSL beam, Timberlinx', '1 1/2" = 1\'-0"   ·   section at the post centre', 760)
    BR.update(zip(('rod', 'tl', 'emb'), bracket14(s, 1180, 150, u=6.25)))
    view_title(s, 830, 672, 3, 'Entry porch bracket at the wall', '3/4" = 1\'-0"   ·   section at the rod', 640)
    # Kayle 11.19.26: "we also need an elevation from the bracketed porch", "front", with the mudroom wall it sits against
    x0, y0, x1, y1 = content_box(ENG + 'ext_wall_EG.png', ymax=0.60)
    k = SW / 1620.0; w, h = (x1 - x0) * k, (y1 - y0) * k
    s.add(embed(ENG + 'ext_wall_EG.svg', 840, 712, w, h, crop=(x0, y0, x1 - x0, y1 - y0)))
    view_title(s, 830, min(712 + h + 24, Y1F - 30), 6, 'Entry porch, front elevation', '1/4" = 1\'-0"   ·   looking east, the mudroom wall beyond', 640)
    print('TF18 elevation', round(w), round(h))
    print('TF18 leaders crossing:', leader_crossings())
    return s.svg('Exterior details')
BR = {}

def cover_page():
    # the cover is the set's front page: the brand's type, the frame in colour (Kayle 11.18.26)
    s = page('Cover, notes and index', 'General structural notes by the engineer, the frame in color, sheet index', 'TF1', 'NTS', cad=False)
    # Kayle 11.19.26: "jeff may need a little more room for his GSN's", so the notes get the wider part of the sheet
    Lx, M = 55, 935
    s.label(Lx, 62, 'General structural notes')
    s.t(M, 62, 'by the engineer of record', size=5.2, fill=MUTED, italic=True, fam='serif', anchor='end')
    s.line(Lx, 68, M, 68, w=0.7)
    top, bot, gap = 82, Y1F - 20, 22; cw = (M - Lx - 2 * gap) / 3
    for i in range(3): s.rect(Lx + i * (cw + gap), top, cw, bot - top, sw=0.45, c=RULE, dash='1 4')
    my = (top + bot) / 2
    # Kayle's cloud 11.19.26 (TF1): no placeholder note in the engineer's columns
    s.line(970, 50, 970, Y1F - 20, w=0.45, c=RULE2)
    X0, R = 1000, X1F - 15
    s.t(X0, 96, PROJ['name'], size=24, fam='serif', w=300)
    s.t(X0, 117, 'Timber frame drawings for engineering review  ·  ' + PROJ['place'], size=7.5, fam='serif', fill=MUTED, italic=True)
    iw = R - X0; ih = iw / COLOR_AR
    s.img(X0, 134, iw, ih, COLOR)
    s.label(X0 + iw / 2, 134 + ih + 14, 'The frame from the southwest', anchor='middle')
    y = 134 + ih + 50
    s.label(X0, y, 'Sheet index'); s.line(X0, y + 6, R, y + 6, w=0.7)
    half = len(INDEX); cwid = R - X0                 # one column, now the right side is narrower
    for i, (n, t) in enumerate(INDEX):
        col, row = divmod(i, half)
        xx = X0 + col * (cwid + 20); yy = y + 6 + (row + 1) * 16
        s.t(xx, yy - 4, n, size=5.6, w=500); s.t(xx + 36, yy - 4, t, size=6.2, fam='serif')
        s.line(xx, yy + 1, xx + cwid, yy + 1, w=0.35, c=RULE)
    y += 6 + (half + 1) * 16 + 18
    s.label(X0, y, 'Notes'); s.line(X0, y + 6, R, y + 6, w=0.6)
    for i, t_ in enumerate(PROJ.get('cover_notes', []) + [f'Issued for engineer review, {DATE}.']):
        s.t(X0, y + 22 + i * 12, t_, size=5.8, fam='serif')
    if y + 22 + 36 > Y1F: print('cover overflows', y)
    return s.svg('Cover')

# ---- schedules
def cells(s, x, y, cols, vals, size=4.9, fam='serif', fill=INK, w=400):
    for (cx, cw_, anchor), v in zip(cols, vals):
        if v is None: continue
        v = str(v)
        lim = cw_ - 4
        sz = fz(size)
        while tw(v, sz) * 1.1 > lim and sz > 5.2: sz -= 0.1
        if tw(v, sz) * 1.1 > lim: print('cell too narrow:', repr(v), cw_)
        _t0(s, cx + (cw_ - 3 if anchor == 'end' else 0), y, v, size=sz, fam=fam, fill=fill, anchor=anchor, w=w)

NO_SCREW = {L.get('kayle_fams', {}).get('J18', 'J18')} if L.get('tbs_fail') else set()   # the one plug no stocked TBS fits (probe_fail13: post D-4, brace foot)
def joinery_pages(nums=('TF19', 'TF20')):
    pages = []
    def newpage(i):
        sh = page('Joinery schedule', f'Every joint by type: the timber, what it goes into, the cut, pegs and screws  ·  {i + 1} of {len(nums)}', nums[i], 'NTS')
        pages.append(sh); return sh
    s = newpage(0)
    spec = [('Type', 32, 'start'), ('Into', 90, 'start'), ('No.', 20, 'end'), ('', 4, 'start'), ('Joint', 180, 'start'), ('Pegs', 50, 'start'),
            ('Edge', 69, 'end'), ('Relish', 69, 'end'), ('', 6, 'start'), ('TBS 8 mm', 68, 'start'), ('Where', 124, 'start')]
    colw = sum(w for _, w, _ in spec)                # 712, so the right column clears the key plan and stamp
    xs = [X0F + 10, X0F + 10 + colw + 14]
    rows = []
    for f in L['families']:
        if f['kind'] == 'bearing': continue
        if len(f['rows']) == 1:                    # a type with one variant: its name on a line of its own too, so it never runs into the count
            rows.append(('fam', f)); rows.append(('row', dict(f['rows'][0], var=''))); continue
        rows.append(('fam', f))
        for r in f['rows']: rows.append(('row', r))
    bear = [f for f in L['families'] if f['kind'] == 'bearing']
    if bear:
        rows.append(('head', 'Bearing only, no joinery cut'))
        for f in bear:
            for r in f['rows']: rows.append(('row', dict(r, var='', into=[r['timber'] + ' on ' + ', '.join(r['into'])], timber=r['timber'])))
    RH = 15.5
    ytop = Y0F + 38; ymax = [Y1F - 36, Y1F - 36]
    col = 0; y = ytop; last_fam = None
    def head(x):
        s.label(x, Y0F + 14, 'Joinery schedule  ·  every pegged and screwed joint', size=4.2)
        cx = x
        for (h, w, a) in spec:
            s.label(cx + (w - 3 if a == 'end' else 0), Y0F + 31, h, size=3.7, anchor=a); cx += w
        s.line(x, Y0F + 35, x + colw, Y0F + 35, w=0.6)
    head(xs[0])
    for kind, r in rows:
        need = RH * (1.35 if kind != 'row' else 1) + (RH if kind == 'fam' else 0)
        if y + need > ymax[col % 2]:
            col += 1
            if col % 2 == 0:
                if col // 2 >= len(nums): print('joinery schedule overflows'); break
                s = newpage(col // 2)
            head(xs[col % 2]); y = ytop
            if kind == 'row' and last_fam is not None:     # a type carried over: say whose it is
                s.t(xs[col % 2], y + 11, f"{last_fam['id']} continued", size=5, fill=MUTED, italic=True, fam='serif'); y += RH
        x = xs[col % 2]
        cols = []; cx = x
        for (h, w, a) in spec: cols.append((cx, w, a)); cx += w
        if kind == 'fam':
            last_fam = r
            y += RH * 0.35
            s.t(x, y + 11, r['id'], size=6, w=600)
            s.t(x + 36, y + 11, (lambda t: t.split(' ',1)[0] + ' ' + t.split(' ',1)[1].lower())(r['name']), size=5.6, fam='serif', w=500)
            s.t(x + colw, y + 11, f"{r['count']} joint{'s' if r['count'] != 1 else ''}", size=4.6, fill=MUTED, anchor='end')
            y += RH
            continue
        if kind == 'head':
            y += RH * 0.35
            s.t(x, y + 11, r, size=5.6, fam='serif', w=500, fill=MUTED); y += RH; continue
        inch = lambda v: ', '.join(x.strip() + '"' for x in v.split(',')) if v else ''
        if kind == 'one':
            y += RH * 0.35
            f = r['fam']
            vals = [None, None, r['n'], None, r['joint'], r['pegs'].replace(' oak', '" oak'), inch(r['edge']), inch(r['relish']),
                    None, r['tbs'] or ('(1) TBS 8, length to suit' if r.get('var') in NO_SCREW else ''), ', '.join(r['at'])]
            nm = (lambda t: t.split(' ',1)[0] + ' ' + t.split(' ',1)[1].lower())(f['name']); sz = 5.4
            last_fam = f; sz = fz(5.6)
            while tw(nm, sz) * 0.9 > 118 and sz > 5.0: sz -= 0.1
            s.t(x, y + 11, f['id'], size=5.4, w=600); _t0(s, x + 36, y + 11, nm, size=sz, fam='serif', w=500)
            cells(s, x, y + 11, cols, vals, size=5.8)
            s.line(x, y + 15.3, x + colw, y + 15.3, w=0.3, c=RULE)
            y += RH; continue
        vals = [r['var'] if r['var'] != r.get('id') else '', ', '.join(r['into']).lower(), r['n'], None, r['joint'], r['pegs'].replace(' oak', '" oak'),
                inch(r['edge']), inch(r['relish']), None,
                r['tbs'] if r['tbs'] else ('(1) TBS 8, length to suit' if r.get('var') in NO_SCREW else ''), ', '.join(r['at'])]
        cells(s, x, y + 11, cols, vals, size=5.8)
        s.line(x, y + 15.3, x + colw, y + 15.3, w=0.3, c=RULE)
        y += RH
    for sh in pages:
        sh.t(X0F + 10, Y1F - 8, 'Edge: peg centre to the end or edge it is closest to. Relish: peg centre to the end of the tenon. '
             'Where: grid and bent (B2 is grid B at bent 2, P the south porch frame).', size=4.4, fill=MUTED, italic=True, fam='serif')
        sh.t(X0F + 10, Y1F - 19, 'Tenons modelled between 3" and 4" long are cut 4", and their relish is given for the 4" tenon. '
             'Lengthen them in the model to match.', size=4.4, fill=MUTED, italic=True, fam='serif')
    if len(pages) < len(nums): print('joinery schedule needs fewer sheets', len(pages))
    return [sh.svg('Joinery schedule') for sh in pages]

def timber_page(num='TF21'):
    s = page('Timber and hardware', 'Every timber by name, size and length; pegs, plugs, screws, rods', num, 'NTS')
    spec = [('Timber', 104, 'start'), ('Size', 42, 'start'), ('Dressed', 84, 'start'), ('Species', 74, 'start'),
            ('Length', 60, 'end'), ('Qty', 30, 'end'), ('', 8, 'start'), ('Where', 300, 'start')]
    colw = sum(w for _, w, _ in spec)                 # 712
    xs = [X0F + 10, X0F + 10 + colw + 20]
    def head(x, title):
        s.label(x, Y0F + 14, title, size=4.2)
        cx = x
        for (h, w, a) in spec: s.label(cx + (w - 3 if a == 'end' else 0), Y0F + 31, h, size=3.7, anchor=a); cx += w
        s.line(x, Y0F + 35, x + colw, Y0F + 35, w=0.6)
    head(xs[0], f"Timbers  ·  {L['counts']['timbers']} pieces")
    SPN = {'EWP': 'White pine', 'DF': 'Douglas fir'}
    col = 0; y = Y0F + 38; RH = 15; last = None
    for t in L['timbers']:
        if y + RH > Y1F - 10:
            col += 1; y = Y0F + 38; head(xs[col], 'Timbers, continued'); last = None
        x = xs[col]
        cols = []; cx = x
        for (h, w, a) in spec: cols.append((cx, w, a)); cx += w
        nm = t['name'] if t['name'] != last else ''
        if nm and last is not None: y += 3
        last = t['name']
        cells(s, x, y + 11, cols, [nm, t['size'], t['dressed'], SPN.get(t['species'], t['species']), t['len'], t['qty'], '', t['at']], size=5.8)
        s.line(x, y + 14.5, x + colw, y + 14.5, w=0.3, c=RULE)
        y += RH
    # hardware, under the timbers in the second column
    HX = xs[1]; HW = colw
    yy = (y + 30) if col == 1 else Y0F + 14
    s.label(HX, yy, 'Hardware'); s.line(HX, yy + 6, HX + HW, yy + 6, w=0.6)
    def row(q, what, note=''):
        nonlocal yy
        yy += 15
        s.t(HX + 30, yy, str(q), size=5.6, fam='serif', anchor='end', w=500)
        s.t(HX + 40, yy, what, size=5.6, fam='serif')
        if note: s.t(HX + 40 + tw(what, fz(5.6)) * 1.12 + 14, yy, note, size=4.6, fill=MUTED)
        s.line(HX, yy + 4.5, HX + HW, yy + 4.5, w=0.3, c=RULE)
    yy += 4
    for p in L['pegs']: row(p['n'], f"Oak peg, {p['dia']} × {p['len']}")
    # the 8:20 model has 263 plugs and 236 pegs; one of the pegs (post D-4, brace foot, J18) is modelled 1" long, so
    # the joint reader took it for a plug, and no stocked TBS fits under it
    for p in L['plugs']: row(p['n'], f"Oak plug, {p['dia']} × {p['len']}", 'over a TBS screw, in a counterbore')
    for mm, n in L['tbs'].items(): row(n, f'Rothoblaas TBS 8 × {mm} mm')
    if L.get('tbs_fail'):                           # Kayle 11.19.26: "We will screw and plug this brace" (post D-4, J18)
        _fa = L.get('tbs_fail_at') or {}
        _J = L.get('kayle_fams', {}).get('J18', 'J18')
        row(L['tbs_fail'], 'Rothoblaas TBS 8 mm, length to suit', 'where no stocked length fits, screwed and plugged: ' + (', '.join(
            ('post D-4, brace foot, ' + _J if w == 'D4' else f'{w}' + (f' ({n})' if n > 1 else '')) for w, n in sorted(_fa.items())) if _fa else f'post D-4, brace foot, {_J}'))
    _np = sum(p['n'] for p in L['plugs']); _ad = L.get('tbs_added') or {}
    _ADW = {'ridge into king post': 'from the ridge into the king posts'}
    _tj = sum(L['tbs'].values()) + (L.get('tbs_fail') or 0)
    row(_tj, 'TBS at the joints, in all', ', '.join([f'{_np} under the oak plugs'] + [f'{n} {_ADW.get(w, w)}' for w, n in sorted(_ad.items())])
        if _ad else 'one under each oak plug')   # 11.19.26: 272 here against 264 plugs; the 8 are ridge into king post
    for sp in L.get('splines') or []:                # Jeff's redline, Dec 2 model
        row(sp['n'], f"Oak spline, {sp['size']}", f"plate to dormer post, {sp['at']}; its pegs are in the oak pegs above")
    rods = sum(1 for o in L['other'] for _ in range(o['n']) if o['name'].startswith('All Thread'))
    row(rods, '3/4" threaded rod, 18-8 stainless', 'lengths to suit, 3 threads past the nut each end')
    row(sum(o['n'] for o in L['other'] if 'Washer' in o['name']), '3" × 3" × 1/4" plate washer, 18-8 stainless')
    row(sum(o['n'] for o in L['other'] if o['name'].startswith('Nut')), '3/4" heavy hex nut, 18-8 stainless')
    row('', 'Porch bracket rods run on through the wall', 'nut and washer recessed in the stud pack; detail 3, TF18')
    row(len(TLXY), 'Timberlinx TL B175 with its two cross pins', 'porch posts into the PSL beam; detail 5, TF18')
    row('', 'Porch posts B-1/P and A/B-1 on a 1 1/2" standoff', 'screwed to the wall framing from inside')   # Kayle 11.19.26
    _P = json.load(open(ENG + 'all_plan_posts.json'))['posts']
    n_int = sum(1 for p in _P if not p.get('ext', p['mat'] == EXT_MAT))
    row(2 * n_int, 'Rothoblaas TBS 8 × 240 mm, interior post bases', f'(2) per post, {n_int} posts, toed in at 45°; detail 2, TF12')   # Kayle 11.19.26: 2, not 4
    row(4, 'Rothoblaas TBS 8 × 200 mm, porch plate scarf', 'from the top, left of the key; detail 4, TF18; not stocked')
    row(4, 'Rothoblaas TBS 8 × 220 mm, porch plate scarf', 'from the top, right of the key; detail 4, TF18; not stocked')
    # Kayle 11.19.26: "we will automatically update the screw totals in the screw takeoffs". Screws drawn with the
    # editor's screw tool are counted here by size: live in the editor (it fills the group below from the saved edits),
    # and in the PDF from the same edits (KEDITS)
    base = sum(L['tbs'].values()) + (L.get('tbs_fail') or 0) + 2 * n_int + 8
    yy += 15
    s.t(HX + 40, yy, 'Hardware added on the drawings', size=5.6, fam='serif', w=500)
    s.t(HX + 40 + tw('Hardware added on the drawings', fz(5.6)) * 1.12 + 14, yy, 'counted from the screws and hardware drawn with the editor, by item and size', size=4.6, fill=MUTED)
    s.line(HX, yy + 4.5, HX + HW, yy + 4.5, w=0.3, c=RULE)
    NADD = 12                                     # Kayle 11.20.26: any item from the cadwork library, so room for more rows
    import annorender as AR_
    add = {}
    for e in EDITS:
        it = e.get('item') or {}
        if not e.get('added') or e.get('deleted') or it.get('kind') not in ('screw', 'hw', 'axis'): continue
        for it in (AR_.ax_count(it) if it['kind'] == 'axis' else [it]):
          if it.get('kind') != 'screw':
            mm_ = round(float(it.get('mm') or 0), 2); fixed = it.get('c') in AR_.HW_FIXED
            k = (1, it['name'], 0 if fixed else mm_); nm = AR_.hw_name(it); tbs = bool(re.search(r'\bTBS\b', it['name']))
          else:
            d_, mm_ = int(it.get('dia') or 8), int(round(float(it.get('mm') or 0)))
            k = (0, d_, mm_); nm = f'Rothoblaas TBS {d_} × {mm_} mm'; tbs = True
          a_ = add.setdefault(k, [0, set(), nm, tbs]); a_[0] += 1; a_[1].add(str(e.get('sheet', '')))
    s.add(f'<g id="screwtally" data-hx="{HX:.1f}" data-hw="{HW:.1f}" data-y="{yy:.1f}" data-n="{NADD}" data-rule="{RULE}" data-muted="{MUTED}" data-ink="{INK}" data-fs="{5.6 * PT:.2f}" data-fs2="{4.6 * PT:.2f}">')
    ytal = yy
    if not add:
        yy += 15; s.t(HX + 40, yy, 'None yet', size=4.6, fill=MUTED, italic=True, fam='serif')
    rows_ = sorted(add.items(), key=lambda kv: (kv[0][0], str(kv[1][2]).lower() if kv[0][0] else '', kv[0][1:] if not kv[0][0] else kv[0][2]))
    for i, (k, (n_, shs, nm, tbs)) in enumerate(rows_):
        if i >= NADD: break
        row(n_, nm, 'on ' + ', '.join(sorted(shs, key=lambda t: int(re.sub(r'\D', '', t) or 0))))
    s.add('</g>')
    yy = max(yy, ytal + 15 * NADD)                  # room kept for up to twelve rows, so the editor can fill it
    tot = base + sum(v[0] for v in add.values() if v[3])        # the TBS in all: the screw tool's and any library TBS
    yy += 15
    s.t(HX + 30, yy, str(tot), size=5.6, fam='serif', anchor='end', w=500)
    s.o[-1] = s.o[-1].replace('<text ', f'<text id="screwgrand" data-base="{base}" ', 1)   # the editor adds its screws to this
    s.t(HX + 40, yy, 'Rothoblaas TBS in all, every screw on the set', size=5.6, fam='serif')
    s.line(HX, yy + 4.5, HX + HW, yy + 4.5, w=0.3, c=RULE)
    yy += 22
    for i, t_ in enumerate(['Screws are placed one under every oak plug: the shortest stocked length that gets 3" into',
                            'the timber it fastens.']):
        s.t(HX, yy + i * 11, t_, size=4.6, fill=MUTED, italic=True, fam='serif')
    if yy + 22 > Y1F: print('timber page overflows', yy)
    return s.svg('Timber and hardware')

SHIFT = lambda t: re.sub(r'\bTF(1[4-9]|2[01])\b', lambda m: f'TF{int(m.group(1)) - 1}', t)   # TF13 was folded in

BAND_NOTE = PROJ.get('buildup_note') or None
def build():
    sheets = [('tf1', 'TF1 Cover, notes and index', 'The frame in color, the engineer’s notes column and the sheet index.', cover_page())]
    sheets.append(('tf2', 'TF2 Post layout', 'Every post, interior and exterior, cut 3 ft above its bottom, marked by grid, with one schedule.',
                   plan_page('all_plan_posts', 'TF2', 'Post layout', 'Every post, interior and exterior, cut 3\'-0" above its bottom  ·  exterior posts solid')))
    sheets.append(('tf3', 'TF3 Floor framing plan', 'The second floor framing, looking down.',
                   plan_page('plan_floor', 'TF3', 'Floor framing plan', 'Second floor, looking down')))
    sheets.append(('tf4', 'TF4 Roof framing plan', 'The roof framing, looking down.',
                   plan_page('plan_roof', 'TF4', 'Roof framing plan', 'Looking down on the roof framing')))
    for fn, num, t in (('bent_1', 'TF5', 'Section at bent 1'), ('bent_2', 'TF6', 'Section at bent 2'), ('bent_3', 'TF7', 'Section at bent 3'),
                       ('bent_4', 'TF8', 'Section at bent 4'), ('wall_B', 'TF9', 'Section at wall B'),
                       ('wall_C', 'TF10', 'Section at the ridge, grid C'), ('wall_D', 'TF11', 'Section at wall D')):
        sheets.append((fn.replace('_', '-'), f'{num} {t}', 'Joinery inside the timber dashed; joint notes in columns either side.',
                       section_page(fn, num, t, field_note=BAND_NOTE if fn.startswith('bent') else None)))
    sheets.append(('tf12', 'TF12 Interior details', 'The threaded rod, the interior post base, shop notes and legend.', int_details_page()))
    sheets.append(('tf14', 'TF14 Exterior framing plan', 'The Douglas fir timbers from above.',
                   plan_page('ext_plan_frame', 'TF14', 'Exterior framing plan', EXT_NOTE)))
    pv, f = porch_page()
    sheets.append(('tf15', 'TF15 Exterior porch frames', 'The west frame on grid A and the south frame.', pv))
    sheets.append(('tf16', 'TF16 Exterior gable overhang', 'The south gable outriggers and fly rafters, looking north.',
                   section_page('ext_bent_G', 'TF16', 'Exterior gable overhang', [('y', -6.985)], 'south gable',
                                'South gable, looking north (north gable similar)  ·  the interior frame in grey')))
    sheets.append(('tf17', 'TF17 Exterior eaves', 'The eave rafter tails at bent 3, looking north.',
                   section_page('ext_bent_3', 'TF17', 'Exterior eaves', [('y', BENTS_M[2])], 'bent 3',
                                'At bent 3, looking north  ·  the interior frame in grey', BAND_NOTE)))
    sheets.append(('tf18', 'TF18 Exterior details', 'The entry porch bracket at the wall, the entry porch front elevation and the porch plate scarf.', ext_details_page()))
    for i, v in enumerate(joinery_pages()):
        sheets.append((f'tf{19 + i}', f'TF{19 + i} Joinery schedule, {i + 1} of 2', 'Every joint by type, as the sections call them out.', v))
    sheets.append(('tf21', 'TF21 Timber and hardware', 'Every timber by name, size and length, and the hardware.', timber_page()))
    return sheets, f

if __name__ == '__main__':
    sheets, f = build()
    print('porch scale factor', round(f, 3))
    html = open(_P.HERE + 'page_template13.html').read()
    body = ''.join(f'<section class="plate" id="{i}"><header class="plate-head"><h2>{n}</h2><p>{c}</p></header><div class="sheet-wrap">{v}</div></section>\n'
                   for i, n, c, v in sheets)
    html = html.replace('<!--SHEETS-->', body)
    html = re.sub(r'<h1>.*?</h1>', '<h1>' + PROJ['name'] + ', timber frame drawings</h1>', html, count=1, flags=re.S)
    html = re.sub(r'(<h1>.*?</h1>\s*<p>).*?(</p>)', r'\1' + f'{len(sheets)} sheets drawn for 24 × 36 in, from the model {PROJ["model"]}. The title strip runs down the right edge; '
                  r'the drawings are lettered in CAD capitals, each joint called out beside it, the joinery inside the timber dashed. '
                  r'11 × 17 prints are half size, not to scale. Issued for engineer review.\2', html, count=1, flags=re.S)
    html = re.sub(r'<nav>.*?</nav>', '<nav>' + ''.join(f'<a href="#{i}">{n.split(" ")[0]}</a>' for i, n, c, v in sheets) + '</nav>', html, count=1, flags=re.S)
    html = html.replace('The engineer’s logo is shown in ink so the sheet prints in black and white.',
                        'The cover model is in color. The rest of the set stays black and white, so it copies cleanly.')
    shift = SHIFT
    _unused = lambda t: re.sub(r'\bTF(1[4-9]|2[01])\b', lambda m: f'TF{int(m.group(1)) - 1}', t)
    shift_id = lambda t: re.sub(r'\btf(1[4-9]|2[01])\b', lambda m: f'tf{int(m.group(1)) - 1}', t)
    html = shift_id(shift(html))
    open(SP + 'review.html', 'w').write(html)
    json.dump(ANNS, open(ENG + 'anns.json', 'w'))
    json.dump([(shift_id(i), shift(n)) for i, n, c, v in sheets], open(SP + 'sheet_index.json', 'w'))
    print('ok', len(html) / 1e6, 'MB')
