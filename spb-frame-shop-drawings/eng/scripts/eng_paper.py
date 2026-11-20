"""The engineering sheet: 24x36 (ARCH D) landscape, one axes in paper inches over the whole page, a border, and
the title block down the right edge: logo and contact, project, sheet, dates and scale, revisions, a large box
for the engineer's stamp, sheet number. The look is the website's and the assembly set's: Newsreader for names,
Hanken Grotesk for the rest, ink #313731, no accent colour."""
import os
from fractions import Fraction
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Rectangle

SERIF, SANS = 'Newsreader', 'Hanken Grotesk'
INK, MUTED, RULE, FAINT = '#313731', '#6B6A62', '#C9C8C2', '#E4E2DC'
W, H = 36.0, 24.0
BORDER = 0.5
TB_W = 3.9                                    # title block width
TB_X = W - BORDER - TB_W
DRAW = (BORDER + 0.35, BORDER + 0.35, TB_X - 0.35, H - BORDER - 0.35)    # x0, y0, x1, y1 of the drawing field
CONTACT = '570-297-0164  ·  info@settlementpostandbeam.com'
LOGO_H = 0.62                                 # the logo's height on the sheet, inches
LOGO_ASPECT = 576 / 139.92

def setup_fonts(font_dir):
    for f in os.listdir(font_dir):
        if f.endswith('.ttf'): font_manager.fontManager.addfont(os.path.join(font_dir, f))
    plt.rcParams.update({'font.family': SANS, 'font.size': 8, 'text.color': INK, 'pdf.fonttype': 42,
                         'axes.unicode_minus': False, 'hatch.linewidth': 0.3})

def ftin(x, zero='0"'):
    """inches -> ft-in-1/16"""
    if x is None: return '-'
    sign = '-' if x < -1e-9 else ''
    x = abs(x)
    n = round(x * 16); ft, rem = divmod(n, 192); inch, six = divmod(rem, 16)
    if n == 0: return zero
    s = (f'{inch}' if inch or ft or not six else '') + (f' {Fraction(six, 16)}' if six else '')
    s = s.strip()
    return f'{sign}{ft}\'-{s}"' if ft else f'{sign}{s}"'

def frac(x):
    """inches -> inches with a fraction, never feet (sizes across a timber)"""
    if x is None: return '-'
    n = round(abs(x) * 16); inch, six = divmod(n, 16)
    s = (f'{inch}' if inch or not six else '') + (f' {Fraction(six, 16)}' if six else '')
    return s.strip() + '"'

def size_txt(a, b):
    """'7 1/2 x 9 1/4' (the smaller first)"""
    a, b = sorted((a, b))
    return f'{frac(a)[:-1]} × {frac(b)[:-1]}'

class Paper:
    """one sheet; draw in paper inches"""
    def __init__(self):
        self.fig = plt.figure(figsize=(W, H), facecolor='white')
        self.ax = self.fig.add_axes([0, 0, 1, 1]); self.ax.set_axis_off()
        self.ax.set_xlim(0, W); self.ax.set_ylim(0, H); self.ax.set_aspect('equal')
        self.logo_box = None

    def text(self, x, y, s, size=9, **kw):
        kw.setdefault('color', INK); kw.setdefault('va', 'baseline'); kw.setdefault('ha', 'left')
        return self.ax.text(x, y, s, fontsize=size, **kw)

    def label(self, x, y, s, size=7.2, **kw):
        """the small capitals labels of the title block and tables"""
        kw.setdefault('color', MUTED)
        return self.text(x, y, s.upper(), size=size, weight=500, **kw)

    def line(self, xs, ys, lw=0.5, color=INK, **kw):
        return self.ax.plot(xs, ys, color=color, lw=lw, solid_capstyle='butt', **kw)

    def rect(self, x, y, w, h, lw=0.5, ec=INK, fc='none', **kw):
        return self.ax.add_patch(Rectangle((x, y), w, h, lw=lw, ec=ec, fc=fc, **kw))

    def frame(self, tb):
        """border, title block; tb: dict(project, set, title, subtitle, number, index, total, date, scale, drawn,
        checked, model, revisions [(rev, date, text)], status)"""
        x0, y0 = BORDER, BORDER
        self.rect(x0, y0, W - 2 * BORDER, H - 2 * BORDER, lw=1.0)
        self.line([TB_X, TB_X], [y0, H - BORDER], lw=1.0)
        X = TB_X + 0.24; R = W - BORDER - 0.24
        y = H - BORDER
        def rule(yy): self.line([TB_X, W - BORDER], [yy, yy], lw=0.6, color=RULE)
        # logo and contact: the logo PDF is laid in afterwards (box in inches, from the bottom left)
        self.logo_box = (X, y - 0.3 - LOGO_H, LOGO_H * LOGO_ASPECT, LOGO_H)
        self.text(X, y - 0.3 - LOGO_H - 0.28, CONTACT.replace('  ·  ', '\n'), size=8, color=MUTED, va='top',
                  linespacing=1.55)
        y -= 1.86; rule(y)
        # project
        self.label(X, y - 0.3, 'Project')
        self.text(X, y - 0.72, tb['project'], size=22, family=SERIF)
        self.text(X, y - 1.0, tb['set'], size=9, color=MUTED)
        y -= 1.24; rule(y)
        # sheet title
        self.label(X, y - 0.3, 'Sheet')
        t = tb['title']
        self.text(X, y - 0.74, t, size=22 if len(t) < 16 else (18 if len(t) < 22 else 15), family=SERIF)
        sub = tb.get('subtitle', '')
        if sub: self.text(X, y - 0.98, sub, size=8.6, color=MUTED, va='top', linespacing=1.45)
        y -= 1.62; rule(y)
        # facts
        rows = [('Date', tb['date']), ('Scale', tb['scale']), ('Drawn', tb.get('drawn', 'Settlement Post & Beam')),
                ('Checked', tb.get('checked', '')), ('Model', tb['model'])]
        for i, (k, v) in enumerate(rows):
            yy = y - 0.3 - i * 0.29
            self.label(X, yy, k)
            self.text(X + 0.85, yy, v, size=8.6 if len(v) < 34 else 7.2)
        y -= 0.3 + len(rows) * 0.29 + 0.06; rule(y)
        # revisions
        self.label(X, y - 0.28, 'Rev'); self.label(X + 0.5, y - 0.28, 'Date'); self.label(X + 1.35, y - 0.28, 'Description')
        revs = tb.get('revisions', [])
        for i in range(4):
            yy = y - 0.58 - i * 0.27
            self.line([X, R], [yy - 0.08, yy - 0.08], lw=0.4, color=FAINT)
            if i < len(revs):
                r, d, s = revs[i]
                self.text(X, yy, r, size=8.2); self.text(X + 0.5, yy, d, size=8.2); self.text(X + 1.35, yy, s, size=8.2)
        y -= 1.78; rule(y)
        # the engineer's stamp
        self.label(X, y - 0.28, "Engineer's stamp")
        side = R - X
        self.rect(X, y - 0.44 - side, side, side, lw=0.6, ec=RULE)
        y -= 0.44 + side + 0.2; rule(y)
        # sheet number
        self.label(X, y - 0.3, 'Sheet no.')
        self.text(X, y - 1.0, tb['number'], size=34, family=SERIF)
        self.text(R, y - 1.0, f"{tb['index']} of {tb['total']}", size=9, color=MUTED, ha='right')
        if tb.get('status'): self.text(X, BORDER + 0.18, tb['status'], size=8, color=MUTED)

    def save(self, pdf):
        pdf.savefig(self.fig, dpi=300); plt.close(self.fig)
