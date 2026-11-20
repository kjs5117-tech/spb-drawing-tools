"""The engineering sheet in the assembly set's look: 24x36, a drawing field, and one title strip along the foot
split by hairlines (logo and contact | project | sheet | species | engineer | sheet number), with a square for
the engineer's stamp standing in the field's lower right corner. Newsreader for names, Hanken Grotesk for the
rest, ink #313731, no accent colour; timber in the assembly set's species tones."""
import os, datetime
from fractions import Fraction
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Rectangle

SERIF, SANS = 'Newsreader', 'Hanken Grotesk'
INK, MUTED, RULE, FAINT = '#313731', '#6B6A62', '#C9C8C2', '#E4E2DC'
W, H = 36.0, 24.0
M = 0.6                                         # margin
STRIP = (M, 0.55, W - M, 1.85)                  # x0, y0, x1, y1 of the title strip
FIELD = (M, 2.2, W - M, H - M)                  # the drawing field
STAMP = (W - M - 3.3, 2.2, W - M, 5.5)          # the engineer's stamp, in the field's corner
CONTACT = '570-297-0164  ·  info@settlementpostandbeam.com'
LOGO_H = 0.62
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

def frac(x, unit='"'):
    """inches with a fraction, never feet (sizes across a timber)"""
    if x is None: return '-'
    n = round(abs(x) * 16); inch, six = divmod(n, 16)
    s = (f'{inch}' if inch or not six else '') + (f' {Fraction(six, 16)}' if six else '')
    return s.strip() + unit

def nominal(a, b):
    """'8x10': each side rounded up to the whole inch (timbers are dressed under their nominal size)"""
    import math
    a, b = sorted((a, b))
    return f'{math.ceil(a - 0.02)}x{math.ceil(b - 0.02)}'

class Paper:
    def __init__(self):
        self.fig = plt.figure(figsize=(W, H), facecolor='white')
        self.ax = self.fig.add_axes([0, 0, 1, 1]); self.ax.set_axis_off()
        self.ax.set_xlim(0, W); self.ax.set_ylim(0, H); self.ax.set_aspect('equal')
        self.logo_box = None

    def text(self, x, y, s, size=9, **kw):
        kw.setdefault('color', INK); kw.setdefault('va', 'baseline'); kw.setdefault('ha', 'left')
        return self.ax.text(x, y, s, fontsize=size, **kw)

    def label(self, x, y, s, size=8.2, **kw):
        """the small capitals labels"""
        kw.setdefault('color', MUTED)
        return self.text(x, y, s.upper(), size=size, weight=500, **kw)

    def line(self, xs, ys, lw=0.5, color=INK, **kw):
        return self.ax.plot(xs, ys, color=color, lw=lw, solid_capstyle='butt', **kw)

    def rect(self, x, y, w, h, lw=0.5, ec=INK, fc='none', **kw):
        return self.ax.add_patch(Rectangle((x, y), w, h, lw=lw, ec=ec, fc=fc, **kw))

    def strip(self, tb, species, swatch):
        """tb: dict(project, set, title, note, number, index, total, date, model, status)"""
        x0, y0, x1, y1 = STRIP
        w = x1 - x0
        self.line([x0, x1], [y1, y1], lw=1.2)
        self.line([x0, x1], [y0, y0], lw=0.5)
        cuts = [0.17, 0.335, 0.655, 0.755, 0.865]
        for c in cuts: self.line([x0 + c * w] * 2, [y0 + 0.14, y1 - 0.14], lw=0.8, color=RULE)
        hh = y1 - y0
        Y = lambda f: y0 + f * hh
        # logo and contact (logo laid in afterwards)
        self.logo_box = (x0, Y(0.36), LOGO_H * LOGO_ASPECT, LOGO_H)
        self.text(x0, Y(0.12), CONTACT, size=9, color=MUTED, va='center')
        X = x0 + cuts[0] * w + 0.22
        self.label(X, Y(0.76), 'Project', va='center')
        self.text(X, Y(0.45), tb['project'], size=23, family=SERIF, va='center')
        self.text(X, Y(0.15), tb['set'], size=11, color=MUTED, va='center')
        X = x0 + cuts[1] * w + 0.22
        self.label(X, Y(0.76), 'Sheet', va='center')
        t = tb['title']
        self.text(X, Y(0.45), t, size=23 if len(t) < 44 else 18, family=SERIF, va='center')
        self.text(X, Y(0.15), tb.get('note', ''), size=11, color=MUTED, va='center')
        X = x0 + cuts[2] * w + 0.22
        self.label(X, Y(0.76), 'Species', va='center')
        for i, (m, role) in enumerate(species[:2]):
            yy = Y(0.46 - i * 0.28)
            if swatch: self.ax.add_patch(Rectangle((X, yy - 0.12), 0.24, 0.24, fc=swatch(m), ec=INK, lw=0.5))
            self.text(X + (0.36 if swatch else 0), yy, f'{m}' + (f'  ·  {role}' if role else ''), size=11, va='center')
        X = x0 + cuts[3] * w + 0.22
        self.label(X, Y(0.76), 'Engineer', va='center')
        eng = tb.get('engineer') or {}
        if eng.get('logo') and os.path.exists(eng['logo']):     # the engineer's logo in ink, their contact under it
            img = plt.imread(eng['logo'])
            lh = 0.34; lw = lh * img.shape[1] / img.shape[0]
            room = (cuts[4] - cuts[3]) * w - 0.44
            if lw > room: lw = room; lh = lw * img.shape[0] / img.shape[1]
            top = Y(0.64)
            self.ax.imshow(img, extent=(X, X + lw, top - lh, top), interpolation='antialiased', zorder=5)
            yy = top - lh - 0.12
            for line in eng.get('contact', []):
                self.text(X, yy, line, size=7.6, color=MUTED, va='top'); yy -= 0.15
        elif eng.get('name'):
            self.text(X, Y(0.42), eng['name'], size=11, va='center')
        X = x0 + cuts[4] * w + 0.22
        self.label(X, Y(0.76), 'Sheet no.', va='center')
        self.label(x1, Y(0.76), tb['date'], ha='right', va='center')
        t = self.text(X, Y(0.42), tb['number'], size=34, family=SERIF, va='center')
        self.ax.annotate(f"  of {tb['total']}", xycoords=t, xy=(1, 0.3), fontsize=13, color=MUTED, va='baseline')
        mdl = f"From {tb['model']}"
        self.text(X, Y(0.12), mdl, size=max(6.5, min(9, 9 * 40 / max(len(mdl), 1))), color=MUTED, va='center')
        # the engineer's stamp
        sx0, sy0, sx1, sy1 = STAMP
        self.rect(sx0, sy0 + 0.05, sx1 - sx0, sy1 - sy0 - 0.05, lw=0.6, ec=RULE)
        self.label(sx0 + 0.15, sy1 - 0.25, "Engineer's stamp", va='center')
        self.text(sx0 + 0.15, sy0 + 0.28, tb.get('status', ''), size=8, color=MUTED, va='center')

    def save(self, pdf):
        pdf.savefig(self.fig, dpi=300); plt.close(self.fig)
