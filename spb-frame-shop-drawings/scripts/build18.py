"""Debach shop drawing review page, 11x17 (ledger, landscape). Units: 1 = 0.01 inch. Sheet 1700 x 1100."""
import base64, json, re, math
from fractions import Fraction
import spbpaths as _P
SP = _P.WORK
BR = _P.BRAND
import os as _os
_BLANK = 'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNkYAAAAAYAAjCB0C8AAAAASUVORK5CYII='
def b64(path, mime):   # a file that isn't there (an old v10 picture on a new job) comes out as a blank pixel
    if not _os.path.exists(path): return 'data:image/png;base64,' + _BLANK
    return f'data:{mime};base64,' + base64.b64encode(open(path, 'rb').read()).decode()
logo_svg = re.sub(r'<metadata>.*?</metadata>', '', open(BR + 'settlement-horizontal-small-ink.svg').read(), flags=re.S)
LOGO = 'data:image/svg+xml;base64,' + base64.b64encode(logo_svg.encode()).decode(); LOGO_AR = 4837.3 / 1174.8
SLICK = b64(_P.ASSETS + 'slick_ink.png', 'image/png'); SLICK_AR = 392 / 332
COLOR = b64(SP + 'c_sw.png', 'image/png'); COLOR_AR = 1800 / 1572
BENT = b64(SP + 'v_bent2.png', 'image/png'); BM = json.load(open(SP + 'v_bent2.png.json')) if _os.path.exists(SP + 'v_bent2.png.json') else {}
INK, MUTED, RULE, RULE2, TONE = '#313731', '#6B6A62', 'rgba(49,55,49,0.18)', 'rgba(49,55,49,0.38)', '#EEECE6'
PT = 100 / 72
SW, SH = 1700, 1100

def ftin(m):
    n = round(m / 0.0254 * 16); ft, rem = divmod(n, 192); inch, six = divmod(rem, 16)
    s = ((f'{inch}' if inch or not six else '') + (f' {Fraction(six, 16)}' if six else '')).strip() or '0'
    return f"{ft}'-{s}\"" if ft else f'{s}"'
def esc(s): return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
def tw(s, size): return len(s) * size * PT * 0.5   # rough text width

class S:
    def __init__(self): self.o = []
    def add(self, s): self.o.append(s)
    def t(self, x, y, s, size=6, fam='sans', w=400, fill=INK, anchor='start', ls=0, upper=False, italic=False):
        if upper: s = s.upper()
        st = f'font-family:var(--{fam});font-size:{size*PT:.2f}px;font-weight:{w};fill:{fill};'
        if ls: st += f'letter-spacing:{ls}em;'
        if italic: st += 'font-style:italic;'
        self.add(f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}" style="{st}">{esc(s)}</text>')
    def label(self, x, y, s, anchor='start', size=4.6, fill=MUTED):
        self.t(x, y, s, size=size, w=500, fill=fill, anchor=anchor, ls=0.14, upper=True)
    def line(self, x0, y0, x1, y1, w=0.5, c=INK, dash=None):
        d = f' stroke-dasharray="{dash}"' if dash else ''
        self.add(f'<line x1="{x0:.1f}" y1="{y0:.1f}" x2="{x1:.1f}" y2="{y1:.1f}" stroke="{c}" stroke-width="{w}"{d}/>')
    def rect(self, x, y, w, h, sw=0.5, c=INK, fill='none', dash=None, rx=0):
        d = f' stroke-dasharray="{dash}"' if dash else ''
        self.add(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" stroke="{c}" stroke-width="{sw}" fill="{fill}"{d}/>')
    def img(self, x, y, w, h, href):
        self.add(f'<image x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" href="{href}" preserveAspectRatio="xMidYMid meet"/>')
    def svg(self, title):
        return (f'<svg class="sheet" viewBox="0 0 {SW} {SH}" role="img" aria-label="{esc(title)}" xmlns="http://www.w3.org/2000/svg">'
                f'<rect width="{SW}" height="{SH}" fill="var(--sheet)"/>' + ''.join(self.o) + '</svg>')

def field(s, x, y, w, lab, val, todo=False):
    s.label(x, y, lab, size=4.2)
    if todo:
        s.line(x, y + 14, x + w, y + 14, w=0.4, c=RULE2, dash='2 2')
        s.t(x, y + 11.5, val, size=5.6, fill=MUTED, italic=True, fam='serif')
    else:
        s.t(x, y + 11.5, val, size=6.2, fam='serif')

TB0, TB1, TOP, BOT = 1418, 1675, 25, 1075
def title_block(s, title, sub, number, total, scale):
    p = 12; X = TB0 + p; Wd = TB1 - TB0 - 2 * p
    s.line(TB0, TOP, TB0, BOT, w=0.9)
    def div(y): s.line(TB0, y, TB1, y, w=0.6)
    y = TOP
    lw = Wd * 0.78; lh = lw / LOGO_AR
    s.img(X, y + 14, lw, lh, LOGO)
    yy = y + 14 + lh + 16
    s.t(X, yy, 'Settlement Post & Beam LLC', size=5.8, fam='serif')
    s.t(X, yy + 9, '2007 Sylvania Road, Troy, PA 16947', size=4.6, fill=MUTED)
    s.t(X, yy + 17, '570.297.0164  ·  info@settlementpostandbeam.com', size=4.6, fill=MUTED)
    y = yy + 25; div(y)
    s.label(X, y + 13, 'Engineer of record')
    gh = 52; gw = gh * SLICK_AR; s.img(X - 2, y + 19, gw, gh, SLICK)
    tx = X + gw + 8
    s.t(tx, y + 31, 'Jeff Hershberger, P.E.', size=7, fam='serif')
    s.t(tx, y + 41, 'Slick Timberworks & Engineering', size=4.7, fill=MUTED)
    s.t(tx, y + 50, 'www.slicktimber.com', size=4.6, fill=MUTED)
    s.t(tx, y + 58, 'jeff@slicktimber.com', size=4.6, fill=MUTED)
    s.t(tx, y + 66, '208-577-1570', size=4.6, fill=MUTED)
    y = y + 80; div(y)
    s.label(X, y + 13, "Engineer's seal")
    side = Wd; bh = 238
    s.rect(X, y + 20, side, bh, sw=0.5, c=RULE2)
    cx, cy = X + side / 2, y + 20 + bh / 2
    s.add(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{bh*0.36:.1f}" fill="none" stroke="{RULE}" stroke-width="0.6" stroke-dasharray="2 3"/>')
    s.t(cx, cy + 2, 'Seal, signature and date', size=5, fill=MUTED, anchor='middle', italic=True, fam='serif')
    yy = y + 20 + bh + 11
    s.t(X, yy, 'Not for fabrication until sealed by the engineer of record.', size=4.4, fill=MUTED)
    y = yy + 8; div(y)
    s.label(X, y + 13, 'Issue status')
    yy = y + 27
    for name, on in [('Preliminary', False), ('For engineer review', True), ('Released for fabrication', False)]:
        s.rect(X, yy - 6, 7, 7, sw=0.6, fill=INK if on else 'none')
        s.t(X + 13, yy, name, size=6 if on else 5.6, fam='serif', fill=INK if on else MUTED, w=500 if on else 400)
        yy += 12
    y = yy - 3; div(y)
    s.label(X, y + 13, 'Revisions')
    cols = [X, X + 22, X + 64, X + Wd - 18]
    yy = y + 25
    for c, h in zip(cols, ['No.', 'Date', 'Description', 'By']): s.label(c, yy, h, size=4)
    s.line(X, yy + 4, X + Wd, yy + 4, w=0.4, c=RULE2)
    for r in [('A', '11.18.26', 'Issued for engineer review', '')] + [('', '', '', '')] * 3:
        yy += 12
        for c, v in zip(cols, r):
            if v: s.t(c, yy, v, size=5.4, fam='serif')
        s.line(X, yy + 4, X + Wd, yy + 4, w=0.35, c=RULE)
    y = yy + 11; div(y)
    s.label(X, y + 13, 'Project')
    s.t(X, y + 30, 'The Debach Cottage', size=10.5, fam='serif')
    s.t(X, y + 40, '105 Sunset Cove Lane, Speculator, NY', size=5, fill=MUTED)
    yy = y + 54
    for k, v, todo in [('Owner', 'Mike and Linda Debach', False), ('Designer', 'Mike Beganyi Design + Consulting', False), ('Builder', 'to confirm', True)]:
        s.label(X, yy, k, size=4)
        s.t(X + 48, yy, v, size=5.5, fam='serif', fill=MUTED if todo else INK, italic=todo)
        yy += 10
    y = yy - 1; div(y)
    s.label(X, y + 12, 'Model')
    s.t(X, y + 23, 'Debach-111826.ifc', size=5.8, fam='serif')
    s.t(X, y + 32, 'cadwork 32  ·  exported 11.18.26, 12:54  ·  229 timbers', size=4.4, fill=MUTED)
    y = y + 40; div(y)
    cw = Wd / 2
    field(s, X, y + 12, cw - 10, 'Drawn by', 'KJS')
    field(s, X + cw, y + 12, cw, 'Checked by', 'to confirm', todo=True)
    field(s, X, y + 36, cw - 10, 'Date', '11.18.26')
    field(s, X + cw, y + 36, cw, 'Scale', scale)
    y = y + 58; div(y)
    s.label(X, y + 12, 'Sheet')
    s.t(X, y + 28, title, size=9, fam='serif')
    s.t(X, y + 37, sub, size=5, fill=MUTED, italic=True, fam='serif')
    s.t(X, BOT - 13, number, size=30, fam='serif')
    s.t(X + Wd, BOT - 13, f'of {total}', size=7, fill=MUTED, anchor='end', fam='serif')
    s.label(X + Wd, BOT - 36, 'SP&B job no.  —', anchor='end', size=4.2)

def frame(s): s.rect(25, 25, 1650, 1050, sw=1.0)
def view_title(s, x, y, num, title, scale, w):
    s.add(f'<circle cx="{x+9:.1f}" cy="{y-3.5:.1f}" r="9" fill="none" stroke="{INK}" stroke-width="0.6"/>')
    s.t(x + 9, y - 0.5, str(num), size=7, fam='serif', anchor='middle')
    s.t(x + 25, y, title, size=8.4, fam='serif')
    s.line(x + 25, y + 6, x + w, y + 6, w=0.6)
    s.t(x + 25, y + 16, scale, size=5, fill=MUTED)

INDEX = [('TF1', 'Cover and general structural notes'), ('TF2', 'Post layout and post bases'), ('TF3', 'Floor framing plan'),
         ('TF4', 'Roof framing plan'), ('TF5', 'Bent 1'), ('TF6', 'Bent 2'), ('TF7', 'Bent 3'), ('TF8', 'Bent 4'),
         ('TF9', 'West wall, grid B'), ('TF10', 'Section at the ridge, grid C'), ('TF11', 'East wall, grid D'),
         ('TF12', 'Porch frames, west and south'), ('TF13', 'Details, shop notes and legend'),
         ('TF14', 'Joinery schedule'), ('TF15', 'Timber and hardware list')]
NSHEET = len(INDEX)

def cover():
    s = S(); frame(s)
    title_block(s, 'Cover and general notes', 'General structural notes, model view, index', 'TF1', NSHEET, 'NTS')
    L, M = 60, 830
    s.label(L, 66, 'General structural notes')
    s.t(M, 66, 'by the engineer of record', size=5.2, fill=MUTED, italic=True, fam='serif', anchor='end')
    s.line(L, 72, M, 72, w=0.7)
    top, bot, gap = 86, 1040, 22; cw = (M - L - 2 * gap) / 3
    for i in range(3): s.rect(L + i * (cw + gap), top, cw, bot - top, sw=0.45, c=RULE, dash='1 4')
    my = (top + bot) / 2
    s.t((L + M) / 2, my - 6, 'Reserved for the engineer of record', size=8.5, fam='serif', fill=MUTED, anchor='middle', italic=True)
    s.t((L + M) / 2, my + 10, 'Design criteria  ·  species and grades  ·  connections and fasteners  ·  special inspections', size=5, fill=MUTED, anchor='middle')
    s.line(862, 50, 862, 1050, w=0.45, c=RULE2)
    X0, R = 894, 1385
    s.t(X0, 112, 'The Debach Cottage', size=24, fam='serif', w=300)
    s.t(X0, 134, 'Timber frame shop drawings  ·  Speculator, New York', size=7.5, fam='serif', fill=MUTED, italic=True)
    iw = R - X0 + 10; ih = iw / COLOR_AR
    s.img(X0 - 5, 160, iw, ih, COLOR)
    s.label((X0 + R) / 2, 160 + ih + 16, 'The frame from the southwest', anchor='middle')
    y = 160 + ih + 40
    for i, (col, nm, gr) in enumerate([('#EFD09A', 'Eastern white pine', 'Interior frame. Fresh sawn, boxed heart, No. 1.'),
                                        ('#A8693C', 'Douglas fir', 'Exterior. Kiln dried KD19, No. 1 and better, FOHC.')]):
        yy = y + i * 17
        s.rect(X0, yy - 7, 16, 9, sw=0.5, fill=col)
        s.t(X0 + 24, yy, nm, size=6.4, fam='serif', w=500); s.t(X0 + 112, yy, gr, size=6.2, fam='serif', fill=MUTED)
    y = y + 70
    s.label(X0, y, 'Sheet index'); s.t(R, y, 'proposed', size=5.2, fill=MUTED, italic=True, fam='serif', anchor='end')
    s.line(X0, y + 6, R, y + 6, w=0.7)
    for i, (n, t) in enumerate(INDEX):
        yy = y + 6 + (i + 1) * 14.5
        s.t(X0, yy - 4, n, size=5.6, w=500); s.t(X0 + 34, yy - 4, t, size=6.2, fam='serif')
        s.line(X0, yy + 1, R, yy + 1, w=0.35, c=RULE)
    yy = y + 6 + (len(INDEX) + 1) * 14.5 + 22
    s.label(X0, yy, 'Issued'); s.t(X0, yy + 14, 'For engineer review  ·  11.18.26', size=7, fam='serif')
    return s.svg('Cover sheet')

POSTS_INT = [(3.65,-6.39),(3.65,6.39),(0,-6.39),(3.65,2.37),(-3.65,6.39),(3.65,-1.82),(3.65,1.82),(-1.27,-1.82),(0,6.39),(-3.65,-6.39),(-3.65,1.82),(-3.65,-1.82),(0,-1.82),(0,1.82)]
POSTS_EXT = [(0,-9.61),(-3.55,-6.85),(3.55,-6.85),(-6.87,-6.29),(-3.55,-9.61),(3.55,-9.61),(-6.87,-9.61),(-6.87,-1.97),(-4.11,-6.29)]
def key_plan(s, x, y, w, h):
    xmin, xmax, ymin, ymax = -7.6, 4.9, -10.2, 7.0
    sc = min(w / (xmax - xmin), h / (ymax - ymin)); ox = x + (w - (xmax - xmin) * sc) / 2
    P = lambda a, b: (ox + (a - xmin) * sc, y + (ymax - b) * sc)
    pts = [(-6.87,-9.61),(3.55,-9.61),(3.55,-6.85),(-3.55,-6.85),(-3.55,-6.29),(-6.87,-6.29),(-6.87,-1.97)]
    s.add('<polyline points="' + ' '.join('%.1f,%.1f' % P(a, b) for a, b in pts) + f'" fill="none" stroke="{MUTED}" stroke-width="0.5" stroke-dasharray="3 2"/>')
    a0, a1 = P(-3.743, 6.486), P(3.743, -6.486)
    s.rect(a0[0], a0[1], a1[0] - a0[0], a1[1] - a0[1], sw=0.6, fill=TONE)
    for i, by in enumerate([-6.39, -1.82, 1.82, 6.39]):
        on = i == 1
        if on: s.rect(P(-4.2, 0)[0], P(0, by + 0.42)[1], (8.4) * sc, 0.84 * sc, sw=0, c='none', fill=INK)
        else:
            p0, p1 = P(-4.3, by), P(4.3, by); s.line(p0[0], p0[1], p1[0], p1[1], w=0.4, c=MUTED, dash='7 2 1.5 2')
        s.t(P(4.55, by)[0] + 3, P(0, by)[1] + 2.5, str(i + 1), size=6, fam='serif', w=600 if on else 400)
    for a, b in POSTS_INT:
        px, py = P(a, b); r = 0.13 * sc; s.rect(px - r, py - r, 2 * r, 2 * r, sw=0.45, fill='var(--sheet)')
    for a, b in POSTS_EXT:
        px, py = P(a, b); r = 0.11 * sc; s.rect(px - r, py - r, 2 * r, 2 * r, sw=0.45, c=MUTED, fill='var(--sheet)')
    yb = y + h + 14
    s.rect(x, yb - 5, 14, 6, sw=0, c='none', fill=INK); s.t(x + 19, yb, 'This sheet: bent 2', size=5)
    s.rect(x + 100, yb - 5, 10, 6, sw=0.5, fill=TONE); s.t(x + 115, yb, 'Interior frame', size=5, fill=MUTED)
    s.line(x + 182, yb - 2, x + 198, yb - 2, w=0.5, c=MUTED, dash='3 2'); s.t(x + 203, yb, 'Porches', size=5, fill=MUTED)

def shop_notes(s, x, y, w):
    s.label(x, y, 'Shop notes')
    s.line(x, y + 5, x + w, y + 5, w=0.6)
    notes = ['Dimensions govern. Do not scale the drawings.', 'Check every timber against the model before cutting.',
             'Drawbore pegged joints with a 1/8" offset.', 'Round over exposed edges 3/8".',
             'Sand exposed faces smooth. Seal end grain with liquid wax.', 'Tag each timber with its production number once issued.',
             'Threaded rods: 3/4" 18-8 stainless, 3" plate washer and heavy hex nut each end.',
             'Connections and fasteners per the engineer of record, TF1.']
    yy = y + 22
    for i, n in enumerate(notes):
        s.t(x, yy, f'{i+1}.', size=6, fam='serif', fill=MUTED); s.t(x + 13, yy, n, size=6, fam='serif'); yy += 13
    s.label(x, yy + 10, 'Timber')
    for i, t in enumerate(['Interior frame: eastern white pine, fresh sawn, boxed heart, No. 1.',
                           'Exterior: Douglas fir, kiln dried KD19, No. 1 and better, FOHC (free of heart center).']):
        s.t(x, yy + 23 + 12 * i, t, size=6, fam='serif')

def legend(s, x, y, w):
    s.label(x, y, 'Legend'); s.line(x, y + 5, x + w, y + 5, w=0.6)
    yy = y + 22; L = 56
    for kind, name in [('vis', 'Timber, seen'), ('hid', 'Joinery inside the timber'), ('grid', 'Grid line, post centre'),
                       ('screw', 'Rothoblaas TBS screw'), ('rod', '3/4" threaded rod, 3" plate washer, heavy hex nut'), ('peg', 'Oak peg'), ('tag', 'Timber, size and name')]:
        m = yy - 2
        if kind == 'vis': s.line(x, m, x + L, m, w=1.1)
        elif kind == 'hid': s.line(x, m, x + L, m, w=0.5, dash='4 2')
        elif kind == 'grid': s.line(x, m, x + L, m, w=0.4, c=MUTED, dash='12 3 2 3')
        elif kind == 'screw': s.line(x + 5, m, x + L, m, w=0.9, dash='5 2'); s.line(x + 5, m - 4, x + 5, m + 4, w=1.2)
        elif kind == 'rod':
            s.line(x + 8, m - 1.6, x + L - 8, m - 1.6, w=0.4, dash='2 1'); s.line(x + 8, m + 1.6, x + L - 8, m + 1.6, w=0.4, dash='2 1'); s.rect(x + 6.8, m - 6, 1.2, 12, sw=0.3, fill=INK); s.rect(x + 2.5, m - 3.2, 4.3, 6.4, sw=0.45); s.rect(x + L - 8, m - 6, 1.2, 12, sw=0.3, fill=INK); s.rect(x + L - 6.8, m - 3.2, 4.3, 6.4, sw=0.45)
        elif kind == 'peg': s.add(f'<circle cx="{x+L/2:.1f}" cy="{m:.1f}" r="2.8" fill="{INK}"/>')
        else:
            s.t(x, yy, '8x8 post', size=5.4, fam='serif')
        s.t(x + L + 12, yy, name, size=6, fam='serif'); yy += 15


def hatch(s, x, y, w, h, step=2.2, sw=0.3):
    """45 degree section hatch clipped to a rectangle."""
    cid = f'h{abs(hash((round(x,1),round(y,1),round(w,1),round(h,1))))%10**8}'
    s.add(f'<clipPath id="{cid}"><rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}"/></clipPath>')
    g = f'<g clip-path="url(#{cid})">'
    k = -h
    while k < w + h:
        g += f'<line x1="{x+k:.2f}" y1="{y+h:.2f}" x2="{x+k+h:.2f}" y2="{y:.2f}" stroke="{INK}" stroke-width="{sw}"/>'
        k += step
    s.add(g + '</g>')
    s.rect(x, y, w, h, sw=0.6)

def hex_nut_side(s, x0, cy, u, dirn=1, sw=0.6):
    """Heavy hex nut 3/4", seen across corners: 1.443" corners, 1 1/4" flats, 47/64" thick, double chamfered."""
    L = 0.734 * u; R = 0.7215 * u; F = 0.36 * u; c = 0.07 * u
    x1 = x0 + dirn * L
    xa, xb = min(x0, x1), max(x0, x1)
    s.add(f'<path d="M{xa+c:.2f},{cy-R:.2f} H{xb-c:.2f} L{xb:.2f},{cy-R+c:.2f} V{cy+R-c:.2f} L{xb-c:.2f},{cy+R:.2f} H{xa+c:.2f} L{xa:.2f},{cy+R-c:.2f} V{cy-R+c:.2f} Z" fill="var(--sheet)" stroke="{INK}" stroke-width="{sw}"/>')
    for ya, yb in ((-R, -F), (-F, F), (F, R)):
        for xe, sg in ((xa, 1), (xb, -1)):
            bulge = 0.11 * u * (1.6 if ya == -F else 1.0)
            s.add(f'<path d="M{xe:.2f},{cy+ya:.2f} Q{xe+sg*bulge:.2f},{cy+(ya+yb)/2:.2f} {xe:.2f},{cy+yb:.2f}" fill="none" stroke="{INK}" stroke-width="{sw*0.6:.2f}"/>')
    s.line(xa + 0.12 * u, cy - F, xb - 0.12 * u, cy - F, w=sw * 0.8)
    s.line(xa + 0.12 * u, cy + F, xb - 0.12 * u, cy + F, w=sw * 0.8)
    return x1

def hex_end(s, cx, cy, u, sw=0.6):
    r = 0.7215 * u
    pts = ' '.join(f'{cx + r*math.cos(math.radians(60*k)):.2f},{cy + r*math.sin(math.radians(60*k)):.2f}' for k in range(6))
    s.add(f'<polygon points="{pts}" fill="var(--sheet)" stroke="{INK}" stroke-width="{sw}"/>')
    s.add(f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{0.625*u:.2f}" fill="none" stroke="{INK}" stroke-width="{sw*0.5:.2f}"/>')  # bearing face chamfer circle
    s.add(f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{0.375*u:.2f}" fill="var(--sheet)" stroke="{INK}" stroke-width="{sw}"/>')
    rm = 0.31 * u   # thread root, drawn as a three-quarter circle
    s.add(f'<path d="M{cx+rm:.2f},{cy:.2f} A{rm:.2f},{rm:.2f} 0 1 1 {cx:.2f},{cy-rm:.2f}" fill="none" stroke="{INK}" stroke-width="{sw*0.45:.2f}"/>')

def dim_h(s, x0, x1, y, txt, above=True, ext_from=None, side=None):
    s.line(x0, y, x1, y, w=0.35)
    for xx in (x0, x1):
        s.line(xx - 2, y + 2, xx + 2, y - 2, w=0.6)
        if ext_from is not None: s.line(xx, ext_from, xx, y + (2 if ext_from > y else -2), w=0.3)
    if side == 'right':
        s.line(x1, y, x1 + 8, y, w=0.35); s.t(x1 + 10, y + 1.8, txt, size=4.6, fam='serif')
    elif side == 'left':
        s.line(x0 - 8, y, x0, y, w=0.35); s.t(x0 - 10, y + 1.8, txt, size=4.6, fam='serif', anchor='end')
    else:
        s.t((x0 + x1) / 2, y - 2.5 if above else y + 7.5, txt, size=4.6, fam='serif', anchor='middle')

def dim_v(s, x, y0, y1, txt, ext_from=None):
    s.line(x, y0, x, y1, w=0.35)
    for yy in (y0, y1):
        s.line(x - 2, yy + 2, x + 2, yy - 2, w=0.6)
        if ext_from is not None: s.line(ext_from, yy, x + (2 if ext_from > x else -2), yy, w=0.3)
    s.t(x + 4, (y0 + y1) / 2 + 1.8, txt, size=4.6, fam='serif')

def _cross(a, b, c, d):
    def o(p, q, r): return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    return o(a, b, c) * o(a, b, d) < 0 and o(c, d, a) * o(c, d, b) < 0

LEADERS = []                 # every leader drawn on the sheet: (polyline points), checked for crossings
def place_column(s, items, NX, y0, dy, size=4.8, anchor='start', bubble=False):
    """Notes in a column at NX, from y0 down, each leadered to its point. The rows go to the points by least total
    leader length, so no two leaders cross (Kayle 11.18.26: leaders "don't ever cross over one another")."""
    from scipy.optimize import linear_sum_assignment
    n = len(items); slots = [y0 + i * dy for i in range(n)]
    C = [[math.hypot(px - NX, py - (sy - 2)) for sy in slots] for (px, py), _ in items]
    r, c = linear_sum_assignment(C)
    out = [None] * n
    sg = 1 if anchor == 'start' else -1
    asg = dict(zip(r, c))
    def path(i):
        (px, py), _ = items[i]; ly = slots[asg[i]]
        return [(px, py), (NX, ly)] if bubble else [(px, py), (NX - sg * 6, ly - 2), (NX - sg * 2, ly - 2)]
    def hit(i, k):
        A, B = path(i), path(k)
        return any(_cross(A[a], A[a + 1], B[b], B[b + 1]) for a in range(len(A) - 1) for b in range(len(B) - 1))
    for _ in range(4 * n * n):                      # swap any two rows whose leaders still cross, the elbows included
        bad = [(i, k) for i in range(n) for k in range(i + 1, n) if hit(i, k)]
        if not bad: break
        i, k = bad[0]; asg[i], asg[k] = asg[k], asg[i]
    r, c = list(asg.keys()), list(asg.values())
    for i, j in zip(r, c):
        (px, py), txt = items[i]; ly = slots[j]
        if bubble:
            pts = [(px, py), (NX, ly)]
            s.add(f'<polyline points="{px:.1f},{py:.1f} {NX:.1f},{ly:.1f}" fill="none" stroke="{INK}" stroke-width="0.35"/>')
            s.add(f'<circle cx="{NX:.1f}" cy="{ly:.1f}" r="{size*1.15:.1f}" fill="var(--sheet)" stroke="{INK}" stroke-width="0.5"/>')
        else:
            pts = [(px, py), (NX - sg * 6, ly - 2), (NX - sg * 2, ly - 2)]
            s.add('<polyline points="' + ' '.join(f'{a:.1f},{b:.1f}' for a, b in pts) + f'" fill="none" stroke="{INK}" stroke-width="0.35"/>')
            s.t(NX, ly, txt, size=size, fam='serif', anchor=anchor)
        s.add(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="1" fill="{INK}"/>')
        LEADERS.append(pts); out[j] = (i, ly)
    return out

def leader_crossings():
    bad = 0
    for i in range(len(LEADERS)):
        for j in range(i + 1, len(LEADERS)):
            A, B = LEADERS[i], LEADERS[j]
            if any(_cross(A[a], A[a + 1], B[b], B[b + 1]) for a in range(len(A) - 1) for b in range(len(B) - 1)): bad += 1
    return bad

def rod_detail(s, x, y, w, h):
    """Rod end at 3" = 1'-0" (25 units per inch): section along the rod and end view."""
    u = 25.0; cy = y + h * 0.50
    tx1 = x + 205; tx0 = tx1 - 5.0 * u                # 5" of timber shown, bearing face at tx1
    hh = min(2.2 * u, h / 2 - 6)
    # timber, broken top, bottom and left
    def zig_h(x0, x1, yy):
        m = (x0 + x1) / 2
        return f'M{x0:.1f},{yy:.1f} H{m-4:.1f} L{m-1.5:.1f},{yy-5:.1f} L{m+1.5:.1f},{yy+5:.1f} L{m+4:.1f},{yy:.1f} H{x1:.1f}'
    s.add(f'<path d="{zig_h(tx0, tx1, cy-hh)}" fill="none" stroke="{INK}" stroke-width="0.4"/>')
    s.add(f'<path d="{zig_h(tx0, tx1, cy+hh)}" fill="none" stroke="{INK}" stroke-width="0.4"/>')
    s.add(f'<path d="M{tx0:.1f},{cy-hh:.1f} V{cy-6:.1f} L{tx0-5:.1f},{cy-2:.1f} L{tx0+5:.1f},{cy+2:.1f} L{tx0:.1f},{cy+6:.1f} V{cy+hh:.1f}" fill="none" stroke="{INK}" stroke-width="0.4"/>')
    s.line(tx1, cy - hh, tx1, cy + hh, w=1.0)                                  # bearing face
    s.line(tx0 + 3, cy - 0.5 * u, tx1, cy - 0.5 * u, w=0.45, dash='4 2')       # 1" slot
    s.line(tx0 + 3, cy + 0.5 * u, tx1, cy + 0.5 * u, w=0.45, dash='4 2')
    s.line(tx0 + 3, cy - 0.375 * u, tx1, cy - 0.375 * u, w=0.5, dash='2.5 1.5')  # rod inside the timber
    s.line(tx0 + 3, cy + 0.375 * u, tx1, cy + 0.375 * u, w=0.5, dash='2.5 1.5')
    # plate washer in section, hole 13/16"
    wt = 0.25 * u; hole = 0.406 * u
    hatch(s, tx1, cy - 1.5 * u, wt, 1.5 * u - hole)
    hatch(s, tx1, cy + hole, wt, 1.5 * u - hole)
    # heavy hex nut
    n0 = tx1 + wt
    n1 = hex_nut_side(s, n0, cy, u)
    # rod outside, with thread root lines and a chamfered end
    re_ = n1 + 0.3 * u; c = 0.04 * u   # 3 threads past the nut (3/4"-10, 0.1" pitch)
    s.add(f'<path d="M{n1:.1f},{cy-0.375*u:.1f} H{re_-c:.1f} L{re_:.1f},{cy-0.375*u+c:.1f} V{cy+0.375*u-c:.1f} L{re_-c:.1f},{cy+0.375*u:.1f} H{n1:.1f}" fill="var(--sheet)" stroke="{INK}" stroke-width="0.6"/>')
    s.line(n1, cy - 0.31 * u, re_ - c, cy - 0.31 * u, w=0.3)
    s.line(n1, cy + 0.31 * u, re_ - c, cy + 0.31 * u, w=0.3)
    s.line(tx0 - 8, cy, re_ + 8, cy, w=0.3, c=MUTED, dash='10 2 2 2')            # rod centre line
    # dimensions
    dim_h(s, tx1, n0, cy - 1.5 * u - 7, '1/4"', ext_from=cy - 1.5 * u, side='left')
    dim_h(s, n0, n1, cy + 1.5 * u + 9, '47/64"', above=False, ext_from=cy + 0.72 * u)
    dim_v(s, tx0 + 1.2 * u, cy - 0.5 * u, cy + 0.5 * u, '1"')
    # end view
    ex = x + w - 2.0 * u - 14; ey = cy
    s.rect(ex - 1.5 * u, ey - 1.5 * u, 3 * u, 3 * u, sw=0.6, fill=TONE)
    hex_end(s, ex, ey, u)
    s.line(ex - 1.9 * u, ey, ex + 1.9 * u, ey, w=0.3, c=MUTED, dash='10 2 2 2')
    s.line(ex, ey - 1.9 * u, ex, ey + 1.9 * u, w=0.3, c=MUTED, dash='10 2 2 2')
    dim_h(s, ex - 1.5 * u, ex + 1.5 * u, ey - 1.5 * u - 9, '3"', ext_from=ey - 1.5 * u)
    dim_v(s, ex + 1.5 * u + 12, ey - 0.625 * u, ey + 0.625 * u, '1 1/4" flats', ext_from=ex + 0.62 * u)
    s.label(ex, ey + 1.9 * u + 9, 'End view', anchor='middle', size=3.8)
    # notes, set out in a column between the two views
    NX = re_ + 26; dyn = 13
    items = [((re_ - 0.2 * u, cy - 0.31 * u), '3/4" 18-8 stainless threaded rod'),
             ((tx1 + wt * 0.5, cy - 1.2 * u), '3" x 3" x 1/4" plate washer'),
             ((n0 + 0.37 * u, cy - 0.72 * u), '3/4" heavy hex nut'),
             ((tx0 + 2.6 * u, cy + 0.5 * u), '1" wide slot for the rod, to confirm'),
             ((tx1, cy + hh - 6), 'Bearing face of the timber')]
    ny = y + 12
    place_column(s, items, NX, ny, dyn)
    ny += len(items) * dyn + 6
    for i, t_ in enumerate(['Rod 3 threads past the nut', 'Washer and nut at each end', 'Rod grade, engineer to confirm']):
        s.t(NX + 2, ny + i * 11.5, t_, size=4.6, fill=MUTED, italic=True, fam='serif')

def typical():
    s = S(); frame(s)
    title_block(s, 'Bent 2', 'Elevation looking north', 'TF6', 13, '1/4" = 1\'-0"')
    m = BM; U = 1 / 0.3048 * 0.25 * 100; k = U / m['sc']
    ox, oy = 70, 48; iw, ih = m['W'] * k, m['H'] * k
    def P(xm, zm): return ox + (xm - m['mn'][0] + m['pad']) * m['sc'] * k, oy + (m['H'] - (zm - m['mn'][1] + m['pad']) * m['sc']) * k
    xs = [-3.648, -1.266, 3.648]; _, yb = P(0, 0.286)
    for gx in xs:
        x, _ = P(gx, 0); s.line(x, oy + 12, x, yb + 72, w=0.4, c=MUTED, dash='12 3 2 3')
    s.img(ox, oy, iw, ih, BENT)
    for gx, nm in zip(xs, 'ABC'):
        x, _ = P(gx, 0); y = yb + 83
        s.add(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="10" fill="var(--sheet)" stroke="{INK}" stroke-width="0.6"/>')
        s.t(x, y + 3, nm, size=7, fam='serif', anchor='middle')
    def tick(x, y): s.line(x - 3.5, y + 3.5, x + 3.5, y - 3.5, w=0.8)
    def hdim(xa, xb, y, txt):
        a, _ = P(xa, 0); b, _ = P(xb, 0); s.line(a, y, b, y, w=0.4)
        for x in (a, b): tick(x, y)
        s.t((a + b) / 2, y - 3.5, txt, size=5.6, fam='serif', anchor='middle')
    hdim(-3.648, -1.266, yb + 24, ftin(2.382)); hdim(-1.266, 3.648, yb + 24, ftin(4.914)); hdim(-3.648, 3.648, yb + 50, ftin(7.296))
    rx, _ = P(3.743, 0); z0 = 0.286
    def vdim(za, zb, x, txt):
        _, a = P(0, za); _, b = P(0, zb); s.line(x, a, x, b, w=0.4)
        for y in (a, b): tick(x, y); s.line(x - 5, y, x + 9, y, w=0.3, c=MUTED)
        s.add(f'<text transform="translate({x-3.5:.1f},{(a+b)/2:.1f}) rotate(-90)" text-anchor="middle" style="font-family:var(--serif);font-size:{5.6*PT:.2f}px;fill:{INK}">{esc(txt)}</text>')
    for i, zz in enumerate((3.054, 5.917, 8.296)): vdim(z0, zz, rx + 36 + 28 * i, ftin(zz - z0))
    for zz, nm in ((3.054, 'Top of tie beam'), (5.917, 'Top of post'), (8.296, 'Top of king post'), (z0, 'Bottom of post')):
        _, y = P(0, zz); s.t(rx + 128, y + 2, nm, size=5, fill=MUTED)
    for zz in (3.054, 5.917, 8.296):
        _, y = P(0, zz); s.line(rx + 6, y, rx + 124, y, w=0.25, c=RULE, dash='2 2')
    def tag(x, y, txt, rot=0, num=None):
        fs = 5.6; wtxt = len(txt) * fs * PT * 0.52
        g = f'<g transform="translate({x:.1f},{y:.1f}) rotate({rot})">'
        g += f'<rect x="-2" y="-7" width="{wtxt+4:.1f}" height="9.5" fill="var(--sheet)"/>'
        g += f'<text x="0" y="0" style="font-family:var(--serif);font-size:{fs*PT:.2f}px;fill:{INK}">{esc(txt)}</text>'
        bx = wtxt + 5
        if num:  # production no. box only once numbers exist; space is left for it until then
            g += f'<rect x="{bx:.1f}" y="-7" width="16" height="9.5" rx="2.5" fill="var(--sheet)" stroke="{INK}" stroke-width="0.5"/>'
            g += f'<text x="{bx+8:.1f}" y="0" text-anchor="middle" style="font-family:var(--sans);font-size:{4.8*PT:.2f}px;font-weight:500;fill:{INK}">{num}</text>'
        g += '</g>'
        s.add(g)
    x, y = P(-3.648, 1.0); tag(x + 2.5, y, '8x8 post', rot=-90)
    x, y = P(3.648, 1.0); tag(x + 2.5, y, '8x8 post', rot=-90)
    x, y = P(-1.266, 0.8); tag(x + 2.5, y, '10x10 post', rot=-90)
    x, y = P(0.55, 2.86); tag(x, y + 3, '10x16 tie beam')
    x, y = P(-0.95, 5.96); tag(x, y + 3, '10x10 collar')
    x, y = P(0, 6.9); tag(x + 2.5, y, '10x10 king post', rot=-90)
    x, y = P(1.55, 7.02); tag(x, y, 'rafter', rot=31.6)
    jx, jy = P(-3.55, 2.86); kx, ky = jx + 48, jy - 48
    s.add(f'<polyline points="{jx+3:.1f},{jy-3:.1f} {kx:.1f},{ky:.1f} {kx+130:.1f},{ky:.1f}" fill="none" stroke="{INK}" stroke-width="0.45"/>')
    s.add(f'<circle cx="{jx+3:.1f}" cy="{jy-3:.1f}" r="1.8" fill="{INK}"/>')
    s.t(kx + 4, ky - 4, 'J1 typ., see joinery schedule', size=5.4, fam='serif', italic=True, fill=MUTED)

    # threaded rods, per Kayle 11.18.26: 3/4" rod, 3" plate washer and heavy hex nut, 1" slot
    zr = 314.9 * 0.0254; a, yr = P(-0.41, zr); b, _ = P(0.41, zr)
    q = U * 0.0254   # units per inch at 1/4" scale
    s.line(a, yr - 0.375 * q, b, yr - 0.375 * q, w=0.35, dash='2 1')
    s.line(a, yr + 0.375 * q, b, yr + 0.375 * q, w=0.35, dash='2 1')
    for xw, dn in ((a, -1), (b, 1)):
        x0 = xw if dn > 0 else xw - 0.25 * q
        s.rect(x0, yr - 1.5 * q, 0.25 * q, 3 * q, sw=0.3, fill=INK)                   # washer
        n0 = xw + dn * 0.25 * q; L = 0.734 * q; R = 0.7215 * q
        s.rect(min(n0, n0 + dn * L), yr - R, L, 2 * R, sw=0.35, fill='var(--sheet)')  # heavy hex nut
        s.line(min(n0, n0 + dn * L), yr - 0.36 * q, max(n0, n0 + dn * L), yr - 0.36 * q, w=0.2)
        s.line(min(n0, n0 + dn * L), yr + 0.36 * q, max(n0, n0 + dn * L), yr + 0.36 * q, w=0.2)
        e0 = n0 + dn * L; e1 = e0 + dn * 0.3 * q
        s.rect(min(e0, e1), yr - 0.375 * q, 0.3 * q, 0.75 * q, sw=0.3, fill='var(--sheet)')
    kx2, ky2 = b + 40, yr - 26
    s.add(f'<polyline points="{b+1:.1f},{yr-1:.1f} {kx2:.1f},{ky2:.1f} {kx2+118:.1f},{ky2:.1f}" fill="none" stroke="{INK}" stroke-width="0.45"/>')
    s.t(kx2 + 4, ky2 - 4, '3/4" threaded rod, see 2', size=5.4, fam='serif')
    gx_, gy_ = P(-145.9 * 0.0254, 116.5 * 0.0254)
    s.rect(gx_ - 1.5 * q, gy_ - 1.5 * q, 3 * q, 3 * q, sw=0.4, fill=TONE)
    hex_end(s, gx_, gy_, q, sw=0.35)
    lx2, ly2 = gx_ + 52, gy_ + 70
    s.add(f'<polyline points="{gx_+3:.1f},{gy_+3:.1f} {lx2:.1f},{ly2:.1f} {lx2+150:.1f},{ly2:.1f}" fill="none" stroke="{INK}" stroke-width="0.45"/>')
    s.t(lx2 + 4, ly2 - 4, '3/4" threaded rod through the girts, see 2', size=5.4, fam='serif')
    vt = yb + 124
    view_title(s, ox - 10, vt, 1, 'Bent 2, elevation looking north', '1/4" = 1\'-0"   ·   joinery inside the timber dashed when drawn', 760)
    dy, dh = vt + 34, 1040 - (vt + 34) - 38
    rod_detail(s, 60, dy, 530, dh)
    view_title(s, 60, 1040 - 8, 2, 'Threaded rod, typ.', '3" = 1\'-0"', 530)
    s.rect(620, dy, 250, dh, sw=0.45, c=RULE2, dash='2 3')
    s.t(745, dy + dh / 2 + 2, 'Detail as needed', size=6, fam='serif', fill=MUTED, italic=True, anchor='middle')
    view_title(s, 620, 1040 - 8, 3, 'Post base, typ.', '1 1/2" = 1\'-0"', 250)
    ZX, ZW = 990, 1385 - 990
    s.label(ZX, 66, 'Key plan'); s.t(ZX + ZW, 66, 'north up', size=5, fill=MUTED, italic=True, fam='serif', anchor='end')
    s.line(ZX, 72, ZX + ZW, 72, w=0.6)
    key_plan(s, ZX, 86, ZW, 330)
    shop_notes(s, ZX, 480, ZW)
    legend(s, ZX, 705, ZW)
    return s.svg('Typical shop drawing sheet')


# ---------------------------------------------------------------- v10: sheets from the Kinter pipeline
import numpy as _np
ENG = SP + 'engsvg/'
BENTS_M = [-6.39, -1.82, 1.82, 6.39]          # bents 1 to 4, south to north, metres
GRID_X = {'A': -6.87, 'B': -3.648, 'C': 0.0, 'D': 3.648}

def key_plan(s, x, y, w, h, hl=('y', -1.82), cap='bent 2', small=False):
    xmin, xmax, ymin, ymax = -7.6, 4.9, -10.2, 7.0
    sc = min(w / (xmax - xmin), h / (ymax - ymin)); ox = x + (w - (xmax - xmin) * sc) / 2
    P = lambda a, b: (ox + (a - xmin) * sc, y + (ymax - b) * sc)
    pts = [(-6.87,-9.61),(3.55,-9.61),(3.55,-6.85),(-3.55,-6.85),(-3.55,-6.29),(-6.87,-6.29),(-6.87,-1.97)]
    s.add('<polyline points="' + ' '.join('%.1f,%.1f' % P(a, b) for a, b in pts) + f'" fill="none" stroke="{MUTED}" stroke-width="0.5" stroke-dasharray="3 2"/>')
    a0, a1 = P(-3.743, 6.486), P(3.743, -6.486)
    s.rect(a0[0], a0[1], a1[0] - a0[0], a1[1] - a0[1], sw=0.6, fill=TONE)
    fs = 4.6 if small else 6
    for i, by in enumerate(BENTS_M):
        p0, p1 = P(-4.3, by), P(4.3, by); s.line(p0[0], p0[1], p1[0], p1[1], w=0.4, c=MUTED, dash='7 2 1.5 2')
        s.t(P(4.55, by)[0] + 3, P(0, by)[1] + 2.5, str(i + 1), size=fs, fam='serif', w=600 if hl == ('y', by) else 400)
    for nm, gx in GRID_X.items():
        if nm == 'A': continue
        p0, p1 = P(gx, 7.0), P(gx, -7.0); s.line(p0[0], p0[1], p1[0], p1[1], w=0.3, c=MUTED, dash='7 2 1.5 2')
        s.t(p0[0], p0[1] - 2, nm, size=fs, fam='serif', anchor='middle', w=600 if hl == ('x', gx) else 400)
    for a, b in POSTS_INT:
        px, py = P(a, b); r = 0.13 * sc; s.rect(px - r, py - r, 2 * r, 2 * r, sw=0.45, fill='var(--sheet)')
    for a, b in POSTS_EXT:
        px, py = P(a, b); r = 0.11 * sc; s.rect(px - r, py - r, 2 * r, 2 * r, sw=0.45, c=MUTED, fill='var(--sheet)')
    hls = hl if isinstance(hl, list) else [hl]
    for ax, v in hls:                                     # this sheet's line, as a solid band
        if ax == 'y':
            xa, xb = (-6.87, 3.55) if v < -9 else (-4.2, 4.2)
            p0, p1 = P(xa, v), P(xb, v)
        else:
            ya, yb = (-9.61, -1.97) if v < -6 else (-7.0, 7.0)
            p0, p1 = P(v, yb), P(v, ya)
        s.line(p0[0], p0[1], p1[0], p1[1], w=3.2 if not small else 2.4)
    yb = y + h + (10 if small else 14)
    s.rect(x, yb - 5, 14, 3.2, sw=0, c='none', fill=INK); s.t(x + 19, yb, 'This sheet: ' + cap, size=4.6 if small else 5)
    if not small:
        s.rect(x + 100, yb - 5, 10, 6, sw=0.5, fill=TONE); s.t(x + 115, yb, 'Interior frame', size=5, fill=MUTED)
        s.line(x + 182, yb - 2, x + 198, yb - 2, w=0.5, c=MUTED, dash='3 2'); s.t(x + 203, yb, 'Porches', size=5, fill=MUTED)

import re as _re
RETITLE = {'Section at bent P': 'Section at the south porch frame', 'Section at wall A': 'Section at the west porch frame',
           'Section at wall C': 'Section at the ridge, grid C'}
def embed(fn, x=0, y=0, w=SW, h=SH, crop=None):
    t = open(fn).read()
    t = t[t.index('<svg'):]
    t = _re.sub(r'<metadata>.*?</metadata>', '', t, flags=_re.S)
    t = _re.sub(r' id="(?!p[0-9a-f]{8,})[^"]*"', '', t)
    t = _re.sub(r'(\d+\.\d{2})\d+', r'\1', t)
    t = _re.sub(r'\n\s*', ' ', t).replace('xlink:href', 'href')
    for a, b in RETITLE.items(): t = t.replace('>' + a + '<', '>' + b + '<')
    m0 = _re.search(r'viewBox="([^"]*)"', t[:2000])        # the drawing's own sheet: 17 x 11 in at F_ (1530 x 990 pt at 1.25)
    vb = (m0.group(1) if m0 else '0 0 1774.8 1148.4') if crop is None else ' '.join(f'{v:.1f}' for v in crop)
    t = _re.sub(r'<svg [^>]*>', f'<svg x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" viewBox="{vb}" preserveAspectRatio="xMidYMid meet">', t, count=1)
    return t

def ink_free(png, box):
    """share of the box (sheet units) that is blank in the section's PNG"""
    from PIL import Image
    im = _np.asarray(Image.open(png).convert('L')); H, W = im.shape
    x0, y0, x1, y1 = box; k = W / SW
    sub = im[int(y0 * k):int(y1 * k), int(x0 * k):int(x1 * k)]
    return float((sub > 235).mean()) if sub.size else 0.0

def section_sheet(fname, title, sub, num, hl, cap):
    s = S(); frame(s)
    title_block(s, title, sub, num, NSHEET, json.load(open(ENG + fname + '.json'))['scale'])
    s.add(embed(ENG + fname + '.svg'))
    png = ENG + fname + '.png'
    cands = [(1235, 820, 1390, 1052), (1235, 48, 1390, 280), (48, 48, 203, 280)]
    box = max(cands, key=lambda b: ink_free(png, b))
    kx, ky = box[0] + 8, box[1] + 18
    s.label(kx, ky - 6, 'Key plan', size=3.8)
    key_plan(s, kx, ky, 140, 175, hl, cap, small=True)
    s.t(1386, 1046, 'Shop notes, legend, species and grades: see TF13', size=4.6, fill=MUTED, anchor='end', italic=True, fam='serif')
    return s.svg(title)

def poly_path(pts, P):
    return 'M' + ' L'.join('%.2f,%.2f' % P(a, b) for a, b in pts) + ' Z'

def keynote(s, px, py, lx, ly, n, left=False):
    s.add(f'<polyline points="{px:.1f},{py:.1f} {lx:.1f},{ly:.1f}" fill="none" stroke="{INK}" stroke-width="0.35"/>')
    s.add(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="1" fill="{INK}"/>')
    s.add(f'<circle cx="{lx:.1f}" cy="{ly:.1f}" r="5.6" fill="var(--sheet)" stroke="{INK}" stroke-width="0.5"/>')
    s.t(lx, ly + 2.1, str(n), size=4.8, anchor='middle', w=500)

def keylist(s, x, y, items, w, size=5.2, dy=11.5):
    for i, t in enumerate(items):
        yy = y + i * dy
        r_ = size * 1.15
        s.add(f'<circle cx="{x+r_:.1f}" cy="{yy-size*0.45:.1f}" r="{r_:.1f}" fill="none" stroke="{INK}" stroke-width="0.45"/>')
        s.t(x + r_, yy, str(i + 1), size=size * 0.85, anchor='middle', w=500)
        s.t(x + 2 * r_ + 7, yy, t, size=size, fam='serif')

def xmark(s, pts, P):
    xs = [P(a, b) for a, b in pts]; xa = min(p[0] for p in xs); xb = max(p[0] for p in xs); ya = min(p[1] for p in xs); yb = max(p[1] for p in xs)
    s.line(xa, ya, xb, yb, w=0.3, c=MUTED); s.line(xa, yb, xb, ya, w=0.3, c=MUTED)

def tbs(s, x0, y, x1, sw=0.9):
    """TBS screw, head at x0, tip at x1 (level)"""
    s.line(x0, y, x1, y, w=sw, dash='4 1.6'); s.line(x0, y - 3, x0, y + 3, w=1.3)

def bracket_detail(s, X0, Y0, u=100 / 24.0, size=4.8):
    """Entry porch bracket at the wall, section at the rod, 1/2" = 1'-0". X0: exterior face of sheathing; Y0: top of post."""
    P = lambda xm, z: (X0 + (xm + 285.12) * u, Y0 - (z - 107.0) * u)
    B = json.load(open(_P.work('bracket_sec.json')))
    def fix(p):    # no nut pocket in the back of the post: the rod runs on through the wall (Kayle 11.18.26)
        return [(-285.12 if (-286.3 < a < -285.4 and b > 102.9) else a, b) for a, b in p]
    # wall: 1/2" sheathing and 2x6 stud pack, broken top and bottom
    zt, zb = 118.0, 26.0
    for xa, xb_, lab in ((-285.12, -284.62, 'sh'), (-284.62, -279.12, 'st')):
        a, b = P(xa, zt), P(xb_, zb)
        s.rect(a[0], a[1], b[0] - a[0], b[1] - a[1], sw=0.5, fill=TONE if lab == 'sh' else 'none')
    for zz in (zt, zb):
        a, b = P(-286.5, zz), P(-277.6, zz); m = (a[0] + b[0]) / 2
        s.add(f'<path d="M{a[0]:.1f},{a[1]:.1f} H{m-3:.1f} L{m-1:.1f},{a[1]-4:.1f} L{m+1:.1f},{a[1]+4:.1f} L{m+3:.1f},{a[1]:.1f} H{b[0]:.1f}" fill="var(--sheet)" stroke="{INK}" stroke-width="0.35"/>')
    # timbers in the cut: bracket post, arm, brace (lengthwise); porch roof timbers above (crosswise, X'd)
    for pn in ('5414', '3633', '5983'):
        for i, p in enumerate(B[pn]):
            if len(p) == 37: continue                    # peg holes drawn as pegs below
            pp_ = fix(p) if pn == '5983' else p
            s.add(f'<path d="{poly_path(pp_, P)}" fill="var(--sheet)" stroke="{INK}" stroke-width="0.8"/>')
    for pn in ('7215', '9302', '9460'):
        p = B[pn][0]
        s.add(f'<path d="{poly_path(p, P)}" fill="var(--sheet)" stroke="{INK}" stroke-width="0.6"/>'); xmark(s, p, P)
    for cx, cz in ((-290.12, 52.2), (-290.12, 55.2), (-318.2, 100.0)):
        q = P(cx, cz); s.add(f'<circle cx="{q[0]:.1f}" cy="{q[1]:.1f}" r="{0.5*u:.1f}" fill="{INK}"/>')
    # 3/4" rod: corbel end in the pocket of the arm, through the post and the wall, to the stud pack
    zc = 105.0; RD = 0.75
    w0a, w0b = -300.62, -300.37; n0 = w0a - 0.734; e0 = n0 - 0.3
    w1a, w1b = -279.12, -278.87; n1 = w1b + 0.734; e1 = n1 + 0.3
    for sg in (-1, 1):
        a, b = P(w0b, zc + sg * RD / 2), P(w1a, zc + sg * RD / 2); s.line(a[0], a[1], b[0], b[1], w=0.45, dash='2.5 1.2')
    for xa, xb_ in ((w0a, w0b), (w1a, w1b)):
        a, b = P(xa, zc + 1.5), P(xb_, zc - 1.5); s.rect(a[0], a[1], b[0] - a[0], b[1] - a[1], sw=0.3, fill=INK)
    for xa, xb_ in ((n0, w0a), (w1b, n1)):
        a, b = P(xa, zc + 0.72), P(xb_, zc - 0.72); s.rect(a[0], a[1], b[0] - a[0], b[1] - a[1], sw=0.45, fill='var(--sheet)')
    for xa, xb_ in ((e0, n0), (n1, e1)):
        a, b = P(xa, zc + RD / 2), P(xb_, zc - RD / 2); s.rect(a[0], a[1], b[0] - a[0], b[1] - a[1], sw=0.4, fill='var(--sheet)')
    a, b = P(e0 - 2, zc), P(e1 + 2, zc); s.line(a[0], a[1], b[0], b[1], w=0.25, c=MUTED, dash='8 2 1.5 2')
    # 4 groups of (2) TBS 8 x 240 from inside, through the stud pack into the back of the post
    GZ = (40.0, 68.0, 80.0, 92.0)
    tip = -279.12 - 240 / 25.4
    for zz in GZ:
        a, b = P(-279.12, zz), P(tip, zz); tbs(s, a[0], a[1], b[0])
    # dimensions
    a, b = P(-285.12, 0), P(tip, 0); yd = P(0, 32.15)[1] + 16
    dim_h(s, b[0], a[0], yd, '3 7/16"', above=False, ext_from=P(0, 40)[1] + 3)
    a2 = P(-279.12, 0)
    dim_h(s, a[0], a2[0], yd, '6"', above=False)
    # keynotes in two columns, left and right of the bracket, each row going to its point by least leader length
    notes = [((-288.5, 72), 'Bracket post, Douglas fir, set against the sheathing'),
             ((-320, 103.5), 'Bracket arm, nut and washer in a pocket'),
             ((-306, 80), 'Bracket brace'),
             ((-284.87, 116.0), '1/2" sheathing'),
             ((-281.8, 116.0), '2x6 stud pack, per the S drawings'),
             ((-296, 105.0), '3/4" 18-8 stainless threaded rod, about 24" long'),
             ((-300.5, 103.4), '3" plate washer and heavy hex nut, in the pocket'),
             ((-278.0, 103.3), '3" plate washer and heavy hex nut, inside face of the studs'),
             ((-283, 68.0), '4 groups of (2) TBS 8 x 240 from inside, 3 7/16" into the post')]
    left = [n for n in notes if n[0][0] < -289]; right = [n for n in notes if n[0][0] >= -289]
    dy = size * 4.2
    order = []
    for grp, xm, anchor in ((left, -352, 'end'), (right, -268, 'start')):
        its = [(P(*a), t_) for a, t_ in grp]
        y0 = P(0, 112)[1]
        res = place_column(s, its, P(xm, 0)[0], y0, dy, size=size, bubble=True)
        order += [(grp[i][1], ly, P(xm, 0)[0]) for i, ly in res]
    # number the bubbles left column first, top to bottom, then the right
    order.sort(key=lambda t: (t[2], t[1]))
    for n_, (t_, ly, lx) in enumerate(order):
        s.t(lx, ly + size * 0.45, str(n_ + 1), size=size, anchor='middle', w=500)
    return [t_ for t_, _, _ in order], P

def scarf_detail(s, X0, Y0, u=100 / 12.0):
    """Porch plate scarf with opposing oak wedges, 1" = 1'-0". Elevation, then a section through the key."""
    P = lambda xm, z: (X0 + (xm + 138.0) * u, Y0 - (z - 115.0) * u)
    xL, xR = -138.0, -82.0
    top, bot = 115.0, 105.75
    def brk(x, ya, yb):
        a, b = P(x, ya), P(x, yb); m = (a[1] + b[1]) / 2
        s.add(f'<path d="M{a[0]:.1f},{a[1]:.1f} V{m-3:.1f} L{a[0]-4:.1f},{m-1:.1f} L{a[0]+4:.1f},{m+1:.1f} L{a[0]:.1f},{m+3:.1f} V{b[1]:.1f}" fill="none" stroke="{INK}" stroke-width="0.4"/>')
    a, b = P(xL, top), P(xR, top); s.line(a[0], a[1], b[0], b[1], w=0.9)
    a, b = P(xL, bot), P(xR, bot); s.line(a[0], a[1], b[0], b[1], w=0.9)
    brk(xL, top, bot); brk(xR, top, bot)
    splay = [(-127.79, 115.0), (-127.79, 113.16), (-91.79, 107.59), (-91.79, 105.75)]
    s.add('<polyline points="' + ' '.join('%.1f,%.1f' % P(*p) for p in splay) + f'" fill="none" stroke="{INK}" stroke-width="0.9"/>')
    key = [(-110.83, 111.51), (-108.38, 111.01), (-108.75, 109.24), (-111.19, 109.74)]
    s.add(f'<path d="{poly_path(key, P)}" fill="{TONE}" stroke="{INK}" stroke-width="0.8"/>')
    kc = _np.mean(key, axis=0)
    # wedge end grain lines in the key
    for f in (0.33, 0.66):
        pa = (key[0][0] + f * (key[1][0] - key[0][0]), key[0][1] + f * (key[1][1] - key[0][1]))
        pb = (key[3][0] + f * (key[2][0] - key[3][0]), key[3][1] + f * (key[2][1] - key[3][1]))
        A, Bq = P(*pa), P(*pb); s.line(A[0], A[1], Bq[0], Bq[1], w=0.3, c=MUTED)
    s.t(P(-131, 0)[0], P(0, 110.6)[1], 'left plate', size=4.8, fam='serif', fill=MUTED)
    s.t(P(-90, 0)[0], P(0, 112.6)[1], 'right plate', size=4.8, fam='serif', fill=MUTED)
    # dimensions
    yd = P(0, top)[1] - 12
    dim_h(s, P(-127.79, 0)[0], P(-91.79, 0)[0], yd, '3\'-0" scarf', ext_from=P(0, top)[1] - 2)
    dim_v(s, P(-127.79, 0)[0] - 10, P(0, 115)[1], P(0, 113.16)[1], '1 13/16"', ext_from=P(-127.79, 0)[0])
    dim_v(s, P(-91.79, 0)[0] + 8, P(0, 107.59)[1], P(0, 105.75)[1], '1 13/16"', ext_from=P(-91.79, 0)[0])
    # section A-A through the key, below: plan of the two wedges, driven from opposite faces
    Yp = P(0, bot)[1] + 52; w_ = 7.25
    Q = lambda xm, yy: (X0 + (xm + 138.0) * u, Yp + yy * u)
    a, b = Q(-123, 0), Q(-96, w_); s.rect(a[0], a[1], b[0] - a[0], b[1] - a[1], sw=0.8)
    k0, k1 = -111.0, -108.5
    a, b = Q(k0, 0), Q(k1, w_); s.rect(a[0], a[1], b[0] - a[0], b[1] - a[1], sw=0.8, fill='var(--sheet)')
    c0, c1 = Q(k0 + 0.9, 0), Q(k1 - 0.9, w_)
    s.line(c0[0], c0[1] - 4, c1[0], c1[1] + 4, w=0.8)                     # the wedges' sliding faces
    for (wx, wy, dy) in (((k0 + k1) / 2 - 0.55, -1.2, 1), ((k0 + k1) / 2 + 0.55, w_ + 1.2, -1)):
        q = Q(wx, wy); s.add(f'<path d="M{q[0]:.1f},{q[1]-dy*9:.1f} V{q[1]:.1f} M{q[0]-2:.1f},{q[1]-dy*3:.1f} L{q[0]:.1f},{q[1]:.1f} L{q[0]+2:.1f},{q[1]-dy*3:.1f}" fill="none" stroke="{INK}" stroke-width="0.5"/>')
    for xx in (-123, -96):
        a, b = Q(xx, 0), Q(xx, w_)
    dim_h(s, Q(k0, 0)[0], Q(k1, 0)[0], Q(0, w_)[1] + 12, '2 1/2"', above=False, ext_from=Q(0, w_)[1] + 2, side='right')
    s.label(Q(-123, 0)[0], Q(0, w_)[1] + 26, 'Section A-A through the key, from above', size=3.8)
    # callouts, each beside what it names
    def call(pt, lx, ly, t, anchor='start'):
        s.add(f'<polyline points="{pt[0]:.1f},{pt[1]:.1f} {lx:.1f},{ly-2:.1f} {lx + (6 if anchor == 'start' else -6):.1f},{ly-2:.1f}" fill="none" stroke="{INK}" stroke-width="0.35"/>')
        s.add(f'<circle cx="{pt[0]:.1f}" cy="{pt[1]:.1f}" r="1" fill="{INK}"/>')
        s.t(lx + (8 if anchor == 'start' else -8), ly, t, size=4.8, fam='serif', anchor=anchor)
    kp = P(*kc)
    call(kp, kp[0] + 40, P(0, top)[1] - 26, '(2) opposing oak wedges fill the key, 2 1/2" x 1 13/16", through the plate')
    sp = P(-100, 108.85); call(sp, sp[0] + 30, P(0, bot)[1] + 20, 'Stop splayed scarf, 3\'-0", as cut in the model')
    pc = Q(k1 - 0.2, w_ * 0.5); call(pc, Q(-96, 0)[0] + 6, pc[1] + 2, 'Wedges driven from opposite')
    s.t(Q(-96, 0)[0] + 14, pc[1] + 11, 'faces, one each side.', size=4.8, fam='serif')
    s.t(Q(-96, 0)[0] + 14, pc[1] + 20, 'Taper to confirm.', size=4.8, fam='serif', fill=MUTED, italic=True)
    s.t(P(-109.8, 0)[0] + 5, P(0, bot)[1] + 30, 'A', size=5.5, w=600)
    s.line(P(-109.8, 0)[0], P(0, top)[1] - 4, P(-109.8, 0)[0], P(0, bot)[1] + 24, w=0.35, dash='6 2')

def post_base_detail(s, X0, Y0, W, u=12.5, NXo=16, ph=11, size=4.8, dy=13):
    """Interior post base as modelled (Debach-111826.ifc): a 4" round stub tenon 3/4" long into the subfloor, TBS toed in at 45 deg
    from outside into solid blocking (Kayle 11.18.26: flatter, well clear of the bottom). Sizes Kayle hasn't given are to confirm."""
    cx = X0 + W * 0.38
    P = lambda xx, z: (cx + xx * u, Y0 - z * u)       # xx: inches from the post centre; z: inches above the top of the subfloor
    pw = 7.25
    # post, broken at the top
    a, b = P(-pw / 2, ph), P(pw / 2, 0); s.rect(a[0], a[1], b[0] - a[0], b[1] - a[1], sw=0.9, fill='var(--sheet)')
    m = (a[0] + b[0]) / 2
    s.add(f'<path d="M{a[0]-4:.1f},{a[1]:.1f} H{m-4:.1f} L{m-1.5:.1f},{a[1]-5:.1f} L{m+1.5:.1f},{a[1]+5:.1f} L{m+4:.1f},{a[1]:.1f} H{b[0]+4:.1f}" fill="var(--sheet)" stroke="{INK}" stroke-width="0.4"/>')
    # subfloor, 3/4" to confirm; solid LVL blocking below, per S-1.3
    sf = 0.75
    a, b = P(-9, 0), P(9, -sf); s.rect(a[0], a[1], b[0] - a[0], b[1] - a[1], sw=0.5, fill=TONE)
    a, b = P(-5.5, -sf), P(5.5, -sf - 9.0); s.rect(a[0], a[1], b[0] - a[0], b[1] - a[1], sw=0.6); xmark(s, [(-5.5, -sf), (5.5, -sf - 9.0)], P)
    s.line(P(-9, 0)[0] - 4, P(0, -sf - 9)[1], P(9, 0)[0] + 4, P(0, -sf - 9)[1], w=0.3, c=MUTED, dash='3 2')
    # 4" round stub tenon, hidden, into a 4" bore through the subfloor and into the blocking
    st = 0.75                                    # 3/4" long as modelled in Debach-111826
    a, b = P(-2, 0), P(2, -st); s.rect(a[0], a[1], b[0] - a[0], b[1] - a[1], sw=0.8, dash='4 1.8', fill='none')
    # TBS 8 x 240 toed in at 45 deg from 2 1/2" up the face, one face each side shown (Stas TF2 style V)
    L_ = 240 / 25.4
    for sg in (-1, 1):
        h0 = P(sg * pw / 2, 2.5); t0 = P(sg * (pw / 2 - L_ * 0.7071), 2.5 - L_ * 0.7071)
        s.line(h0[0], h0[1], t0[0], t0[1], w=0.9, dash='4 1.6')
        ang = math.atan2(t0[1] - h0[1], t0[0] - h0[0]); nx, ny = -math.sin(ang), math.cos(ang)
        s.line(h0[0] - 3 * nx, h0[1] - 3 * ny, h0[0] + 3 * nx, h0[1] + 3 * ny, w=1.3)
    a = P(0, 0); s.line(a[0], P(0, ph + 1)[1], a[0], P(0, -sf - 10)[1], w=0.25, c=MUTED, dash='8 2 1.5 2')
    NX = P(9, 0)[0] + NXo
    notes = [(P(-1.5, ph * 0.6), 'Interior post, eastern white pine'),
             (P(1.2, -0.4), '4" round stub tenon, 3/4" long, as modelled'),
             (P(7, -0.35), 'Subfloor, thickness to confirm'),
             (P(4.5, -7), 'Solid LVL blocking to built up post below, per S-1.3'),
             (P(pw / 2 - 0.9, 1.6), '(2) TBS 8 x 240 at 45° in two opposite faces, 4 total, into the blocking, to confirm')]
    place_column(s, notes, NX, Y0 - ph * u + 8, dy, size=size)

def tri_flag(s, x, y, filled=True, r=5):
    s.add(f'<polygon points="{x:.1f},{y-r:.1f} {x+r*0.87:.1f},{y+r*0.5:.1f} {x-r*0.87:.1f},{y+r*0.5:.1f}" fill="{INK if filled else "var(--sheet)"}" stroke="{INK}" stroke-width="0.6"/>')

def details():
    s = S(); frame(s)
    title_block(s, 'Details', 'Rod, porch bracket, scarf, post base, shop notes', 'TF13', NSHEET, 'As noted')
    # 1 rod, typ.
    rod_detail(s, 55, 64, 520, 250)
    view_title(s, 55, 352, 1, 'Threaded rod, typ.', '3" = 1\'-0"', 520)
    # 3 scarf with wedges
    scarf_detail(s, 70, 420)
    view_title(s, 55, 660, 3, 'Porch plate scarf, opposing oak wedges', '1" = 1\'-0"', 520)
    # 5 porch post on the PSL beam: not drawn yet, no attachment settled
    s.rect(55, 700, 520, 300, sw=0.45, c=RULE2, dash='2 3')
    tri_flag(s, 75, 726)
    s.t(88, 729, 'Flagged for review', size=6.4, fam='serif', w=500)
    for i, t in enumerate(['Porch posts stand on the 7 x 11 7/8" 2.2E PSL beam (S-1.3).',
                           'Each post into the PSL with a timber link.',
                           'Which timber link, its size and its fasteners are not set yet,',
                           'so this detail waits until we go over it together.']):
        s.t(88, 748 + i * 13, t, size=5.6, fam='serif', fill=INK if i < 2 else MUTED)
    view_title(s, 55, 1040, 5, 'Porch post at the PSL beam', 'to come', 520)
    # 2 porch bracket at the wall
    notes, P = bracket_detail(s, 900, 140)
    keylist(s, 610, 520, notes, 390, size=4.9, dy=11)
    tri_flag(s, 615, 630, filled=True, r=4)
    s.t(624, 632, 'The model has a 5/8" rod here, with its nut let into the back of the post.', size=4.6, fill=MUTED, italic=True, fam='serif')
    s.t(624, 641, 'Drawn with the 3/4" rod running on through the wall. Groups spaced to confirm.', size=4.6, fill=MUTED, italic=True, fam='serif')
    view_title(s, 600, 672, 2, 'Entry porch bracket at the wall', '1/2" = 1\'-0"   ·   section at the rod', 405)
    # 4 interior post base
    post_base_detail(s, 610, 880, 390)
    view_title(s, 600, 1040, 4, 'Interior post base', '1 1/2" = 1\'-0"', 405)
    # right column: shop notes, legend
    ZX, ZW = 1035, 1385 - 1035
    shop_notes(s, ZX, 66, ZW)
    legend(s, ZX, 330, ZW)
    yy = 470
    s.label(ZX, yy, 'Flagged for review'); s.line(ZX, yy + 5, ZX + ZW, yy + 5, w=0.6)
    tri_flag(s, ZX + 6, yy + 20, filled=False); s.t(ZX + 18, yy + 22, 'In cadwork, missing from the IFC export. Redraw from the next export.', size=5.2, fam='serif')
    tri_flag(s, ZX + 6, yy + 36, filled=True); s.t(ZX + 18, yy + 38, 'Missing from the model too. Review in the model.', size=5.2, fam='serif')
    return s.svg('Details sheet')

SECTIONS = [('bent_1', 'Bent 1', 'Section looking north', 'TF5', ('y', BENTS_M[0]), 'bent 1'),
            ('bent_2', 'Bent 2', 'Section looking north', 'TF6', ('y', BENTS_M[1]), 'bent 2'),
            ('bent_3', 'Bent 3', 'Section looking north', 'TF7', ('y', BENTS_M[2]), 'bent 3'),
            ('bent_4', 'Bent 4', 'Section looking north', 'TF8', ('y', BENTS_M[3]), 'bent 4'),
            ('wall_B', 'West wall, grid B', 'Section looking east', 'TF9', ('x', GRID_X['B']), 'grid B'),
            ('wall_C', 'Section at the ridge', 'Grid C, looking east', 'TF10', ('x', GRID_X['C']), 'grid C'),
            ('wall_D', 'East wall, grid D', 'Section looking west', 'TF11', ('x', GRID_X['D']), 'grid D')]

def content_box(png, ymax=0.875):
    from PIL import Image
    im = _np.asarray(Image.open(png).convert('L')); H, W = im.shape
    m = im[:int(H * ymax)] < 235
    ys, xs = _np.where(m)
    try:
        m0 = _re.search(r'viewBox="0 0 ([\d.]+)', open(png[:-4] + '.svg').read(2000)); VW = float(m0.group(1))
    except Exception: VW = 1774.8
    k = VW / W
    return xs.min() * k - 10, ys.min() * k - 12, xs.max() * k + 10, ys.max() * k + 8

def porch_sheet():
    s = S(); frame(s)
    title_block(s, 'Porch frames', 'West frame, grid A, and south frame', 'TF12', NSHEET, '1/4" = 1\'-0"')
    k = SW / 1774.8; y = 50
    for fn in ('wall_A', 'bent_P'):
        x0, y0, x1, y1 = content_box(ENG + fn + '.png')
        w, h = (x1 - x0) * k, (y1 - y0) * k
        s.add(embed(ENG + fn + '.svg', 60, y, w, h, crop=(x0, y0, x1 - x0, y1 - y0)))
        y += h + 20
    yy = 1005
    s.label(60, yy - 14, 'Flagged for review', size=3.8)
    tri_flag(s, 66, yy - 2, filled=False, r=4); s.t(76, yy, 'Mortise or housing in cadwork but missing from the IFC export, so not drawn here. Redraw from the next export.', size=5, fam='serif')
    tri_flag(s, 66, yy + 11, filled=True, r=4); s.t(76, yy + 13, 'Mortise or tenon missing from the cadwork model too (not in the BTL). Review in the model.', size=5, fam='serif')
    key_plan(s, 1243, 838, 140, 175, [('x', -6.87), ('y', -9.61)], 'porch frames', small=True)
    s.label(1243, 832, 'Key plan', size=3.8)
    s.t(1386, 1046, 'Shop notes, legend, species and grades: see TF13', size=4.6, fill=MUTED, anchor='end', italic=True, fam='serif')
    return s.svg('Porch frames')

sheets = [('cover', 'TF1 Cover', 'The model in color: white pine inside, the darker Douglas fir outside. The engineer’s notes run in three columns on the left.', cover())]
for fn, t, sub, num, hl, cap in SECTIONS:
    sheets.append((fn, f'{num} {t}', f'{sub}, drawn from the cadwork solids the Kinter way. Joinery inside the timber dashed; triangles flag what to review.', section_sheet(fn, t, sub, num, hl, cap)))
sheets.append(('porch', 'TF12 Porch frames', 'West frame on grid A and the south frame, with the oak wedges in the plate scarf.', porch_sheet()))
sheets.append(('details', 'TF13 Details', 'The rod, the entry porch bracket through the wall with its screws, the scarf wedges, the post base, shop notes and legend.', details()))
html = open(_P.HERE + 'page_template13.html').read()
body = ''.join(f'<section class="plate" id="{i}"><header class="plate-head"><h2>{n}</h2><p>{c}</p></header><div class="sheet-wrap">{v}</div></section>\n' for i, n, c, v in sheets)
html = html.replace('<!--SHEETS-->', body)
html = html.replace('Three sample sheets on ARCH D (24 × 36 in). Two cover layouts to compare, and one typical sheet drawn from the cadwork model with the full title block. Fields marked “to confirm” are still open.',
                    'Ten of the fifteen sheets, on 11 × 17 in (ledger). The bents, walls and porch frames are drawn from the cadwork solids the way Kinter was, so the joinery shows as cut. Plans and schedules (TF2 to TF4, TF14, TF15) come next. Fields marked “to confirm” are still open.')
html = html.replace('<nav><a href="#cover-a">Cover A</a><a href="#cover-b">Cover B</a><a href="#typical">Typical sheet</a></nav>',
                    '<nav>' + ''.join(f'<a href="#{i}">{n.split(" ")[0]}</a>' for i, n, c, v in sheets) + '</nav>')
html = html.replace('The engineer’s logo is shown in ink so the sheet prints in black and white.', 'The cover model is in color. The rest of the set stays black and white, so it copies cleanly.')
open(SP + 'debach-shop-sheets.html', 'w').write(html); print('ok', len(html))
