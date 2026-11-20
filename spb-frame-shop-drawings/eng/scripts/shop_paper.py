"""The sheet: 11x17 landscape, one axes in paper inches over the whole page, a border, and the title block down
the right edge (logo and contact, project, sheet, dates and scale, revisions, the engineer's stamp, sheet number).
The look is the website's, as in the assembly set: Newsreader for names, Hanken Grotesk for the rest, ink #313731,
no accent colour."""
import os
from fractions import Fraction
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Rectangle

HERE = os.path.dirname(os.path.abspath(__file__))
SERIF, SANS = 'Newsreader', 'Hanken Grotesk'
INK, MUTED, RULE, FAINT = '#313731', '#6B6A62', '#C9C8C2', '#E4E2DC'
W, H = 17.0, 11.0
BORDER = 0.4
TB_W = 2.45                                   # title block width
TB_X = W - BORDER - TB_W
DRAW = (BORDER + 0.25, BORDER + 0.25, TB_X - 0.25, H - BORDER - 0.25)    # x0, y0, x1, y1 of the drawing field
CONTACT = '570-297-0164  ·  info@settlementpostandbeam.com'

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
    n = round(abs(x) * 16); inch, six = divmod(n, 16)
    s = (f'{inch}' if inch or not six else '') + (f' {Fraction(six, 16)}' if six else '')
    return s.strip() + '"'

class Paper:
    """one sheet; draw in paper inches"""
    def __init__(self):
        self.fig = plt.figure(figsize=(W, H), facecolor='white')
        self.ax = self.fig.add_axes([0, 0, 1, 1]); self.ax.set_axis_off()
        self.ax.set_xlim(0, W); self.ax.set_ylim(0, H); self.ax.set_aspect('equal')
        self.logo_box = None

    def text(self, x, y, s, size=7.5, **kw):
        kw.setdefault('color', INK); kw.setdefault('va', 'baseline'); kw.setdefault('ha', 'left')
        return self.ax.text(x, y, s, fontsize=size, **kw)

    def label(self, x, y, s, **kw):
        """the small capitals labels of the title block and tables"""
        return self.text(x, y, s.upper(), size=5.6, color=MUTED, weight=500, **kw)

    def line(self, xs, ys, lw=0.5, color=INK, **kw):
        return self.ax.plot(xs, ys, color=color, lw=lw, solid_capstyle='butt', **kw)

    def rect(self, x, y, w, h, lw=0.5, ec=INK, fc='none', **kw):
        return self.ax.add_patch(Rectangle((x, y), w, h, lw=lw, ec=ec, fc=fc, **kw))

    def frame(self, tb):
        """border, title block; tb: dict(project, set, title, subtitle, number, total, date, scale, drawn, checked,
        model, revisions [(rev, date, text)], status)"""
        x0, y0 = BORDER, BORDER
        self.rect(x0, y0, W - 2 * BORDER, H - 2 * BORDER, lw=0.8)
        self.line([TB_X, TB_X], [y0, H - BORDER], lw=0.8)
        X = TB_X + 0.16; R = W - BORDER - 0.16
        y = H - BORDER
        def rule(yy): self.line([TB_X, W - BORDER], [yy, yy], lw=0.45, color=RULE)
        # logo and contact: the logo PDF is laid in afterwards (box in inches, from the bottom left)
        self.logo_box = (X, y - 0.68, 0.42 * 576 / 139.92, 0.42)
        self.text(X, y - 0.90, CONTACT.replace('  ·  ', '\n'), size=6.2, color=MUTED, va='top', linespacing=1.5)
        y -= 1.32; rule(y)
        # project
        self.label(X, y - 0.22, 'Project')
        self.text(X, y - 0.52, tb['project'], size=15, family=SERIF)
        self.text(X, y - 0.74, tb['set'], size=7.5, color=MUTED)
        y -= 0.92; rule(y)
        # sheet title
        self.label(X, y - 0.22, 'Sheet')
        t = self.text(X, y - 0.52, tb['title'], size=15 if len(tb['title']) < 18 else 12, family=SERIF)
        sub = tb.get('subtitle', '')
        if sub: self.text(X, y - 0.70, sub, size=6.8, color=MUTED, va='top', linespacing=1.45, wrap=False)
        y -= 1.18; rule(y)
        # facts
        rows = [('Date', tb['date']), ('Scale', tb['scale']), ('Drawn', tb.get('drawn', 'Settlement Post & Beam')),
                ('Checked', tb.get('checked', '')), ('Model', tb['model'])]
        for i, (k, v) in enumerate(rows):
            yy = y - 0.2 - i * 0.215
            self.label(X, yy, k)
            self.text(X + 0.62, yy, v, size=6.6 if len(v) < 34 else 5.6)
        y -= 0.2 + len(rows) * 0.215 + 0.04; rule(y)
        # revisions
        self.label(X, y - 0.2, 'Rev'); self.label(X + 0.36, y - 0.2, 'Date'); self.label(X + 0.98, y - 0.2, 'Description')
        revs = tb.get('revisions', [])
        for i in range(3):
            yy = y - 0.42 - i * 0.2
            self.line([X, R], [yy - 0.06, yy - 0.06], lw=0.3, color=FAINT)
            if i < len(revs):
                r, d, s = revs[i]
                self.text(X, yy, r, size=6.4); self.text(X + 0.36, yy, d, size=6.4); self.text(X + 0.98, yy, s, size=6.4)
        y -= 1.08; rule(y)
        # the engineer's stamp
        self.label(X, y - 0.2, "Engineer's stamp")
        side = R - X
        self.rect(X, y - 0.32 - side, side, side, lw=0.45, ec=RULE)
        y -= 0.32 + side + 0.14; rule(y)
        # sheet number
        self.label(X, y - 0.22, 'Sheet no.')
        self.text(X, y - 0.70, tb['number'], size=24, family=SERIF)
        self.text(R, y - 0.70, f"{tb['index']} of {tb['total']}", size=7, color=MUTED, ha='right')
        if tb.get('status'): self.text(X, BORDER + 0.12, tb['status'], size=6, color=MUTED)

    def save(self, pdf):
        pdf.savefig(self.fig, dpi=300); plt.close(self.fig)
