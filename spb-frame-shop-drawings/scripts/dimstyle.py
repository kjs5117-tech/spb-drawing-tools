"""One dimension style for every string, the way drafting software draws them (Kayle 11.19.26: "make the dimension
look consistent and like they were drawn in professional drafting software", "the dimension should always be centered
in the span", "should always sit the same distance off the string line", "the elevation level text blends in").

- Dimension lines and extension lines in one thin weight; 45 degree ticks, heavier, one length.
- Extension lines stop 1/16" short of the object and run a set amount past the dimension line.
- The text: one size, centred in its span, always the same distance off the line. Where a span is too short for
  its text, the text moves just past the end of the string (first or last span) or to the other side of the line,
  still the same distance off.
- Levels: a datum head (a target, two quarters filled) with the level's name in bold capitals and its height,
  set apart from the callouts; a thin dashed line runs from the object to the head.
Patched over ep_draw / ep_section's hstring, vstring and levels by eng_debach_k."""
import math
import numpy as np
from matplotlib.patches import Circle, Wedge
from ep_sheet import INK, ftin
from style_labels import text_w

DIM_PT = 8.0       # every dimension's text
TXT_GAP = 0.05     # text baseline off its line, always
EXT_GAP = 0.0625   # extension line short of the object
EXT_OVER = 0.09    # extension line past the dimension line
RUN_OVER = 0.0     # dimension line past the outer ticks
TICK = 0.045       # half the tick's length
LW = 0.45          # dimension and extension lines
LW_TICK = 1.1
KO = dict(boxstyle='square,pad=0.08', fc='white', ec='none')   # dimension text knocks out lines under it
LEVEL_PT = 8.4
HEAD_R = 0.075


def _tick(pp, x, y):
    pp.ax.plot([x - TICK, x + TICK], [y - TICK, y + TICK], color=INK, lw=LW_TICK, solid_capstyle='butt', zorder=7)


def _line(pp, xs, ys, lw=LW, **kw):
    pp.ax.plot(xs, ys, color=INK, lw=lw, solid_capstyle='butt', zorder=6, **kw)


def _scan(ink, x0, y, d, limit=16.0):
    """the first drawn line met going from (x0, y) in direction d (+1 right, -1 left)"""
    H, W = ink.g.shape
    i = int(y * ink.px)
    if not 0 <= i < H: return None
    j0 = int(x0 * ink.px); n = int(limit * ink.px)
    js = np.arange(j0, j0 + d * n, d)
    js = js[(js >= 0) & (js < W)]
    if not len(js): return None
    rows = ink.g[max(0, i - 2):min(H, i + 3)][:, js]        # a band, so a line drawn right on y is met
    hit = np.nonzero((rows >= 0.99).any(0))[0]
    return (js[hit[0]] + 0.5) / ink.px if len(hit) else None


def hstring(pp, ink, xs, vals, y, ext=None, label=None, label_at='left', size=DIM_PT):
    o = np.argsort(xs); xs = [float(xs[i]) for i in o]; vals = [vals[i] for i in o]
    if ext is not None and hasattr(ext, '__len__'): ext = [ext[i] for i in o]
    spans = []
    for k in range(len(xs) - 1):
        t = ftin(vals[k + 1] - vals[k]); w = text_w(t, size)
        spans.append((xs[k], xs[k + 1], t, w))
    x_lo, x_hi = xs[0] - RUN_OVER, xs[-1] + RUN_OVER
    for k, (a, b, t, w) in enumerate(spans):
        if w + 0.12 < b - a:
            pp.text((a + b) / 2, y + TXT_GAP, t, size=size, ha='center', va='baseline', zorder=7, bbox=KO)
            ink.rect((a + b) / 2 - w / 2, y, (a + b) / 2 + w / 2, y + TXT_GAP + 0.13)
        elif k == len(spans) - 1:
            pp.text(b + 0.08, y + TXT_GAP, t, size=size, ha='left', va='baseline', zorder=7, bbox=KO)
            x_hi = max(x_hi, b + 0.08 + w); ink.rect(b, y, b + 0.08 + w, y + TXT_GAP + 0.13)
        elif k == 0:
            pp.text(a - 0.08, y + TXT_GAP, t, size=size, ha='right', va='baseline', zorder=7, bbox=KO)
            x_lo = min(x_lo, a - 0.08 - w); ink.rect(a - 0.08 - w, y, a, y + TXT_GAP + 0.13)
        else:
            pp.text((a + b) / 2, y - TXT_GAP, t, size=size, ha='center', va='top', zorder=7, bbox=KO)
            ink.rect((a + b) / 2 - w / 2, y - TXT_GAP - 0.13, (a + b) / 2 + w / 2, y)
    _line(pp, [x_lo, x_hi], [y, y]); ink.line(x_lo, y, x_hi, y)
    for i, x in enumerate(xs):
        _tick(pp, x, y)
        e = (ext[i] if hasattr(ext, '__len__') else ext) if ext is not None else None
        if e is None: continue
        s = 1 if e < y else -1                       # the object is below (s=1) or above
        _line(pp, [x, x], [e + s * EXT_GAP, y + s * EXT_OVER]); ink.line(x, e + s * EXT_GAP, x, y, pad=0.06)


def vstring(pp, ink, ys, vals, x, ext=None, label=None, size=DIM_PT, side='left'):
    """words read up; side: which side of the line they sit. A single ext x is taken as where to start looking for
    the object at each height: the extension line runs to the first drawn line met"""
    o = np.argsort(ys); ys = [float(ys[i]) for i in o]; vals = [vals[i] for i in o]
    if ext is not None and hasattr(ext, '__len__'): ext = [ext[i] for i in o]
    s = -1 if side == 'left' else 1
    spans = []
    for k in range(len(ys) - 1):
        t = ftin(vals[k + 1] - vals[k]); spans.append((ys[k], ys[k + 1], t, text_w(t, size)))
    y_lo, y_hi = ys[0] - RUN_OVER, ys[-1] + RUN_OVER

    def put(xa, ya, t, w, on):                        # on: -1 left of the line, +1 right
        cap = 0.72 * size / 72                        # on the right the baseline sits a cap height further out
        pp.text(xa - TXT_GAP if on < 0 else xa + TXT_GAP + cap, ya, t, size=size, rotation=90, rotation_mode='anchor',
                ha='center', va='baseline', zorder=7, bbox=KO)
        ink.rect(min(xa, xa + on * (TXT_GAP + 0.13)), ya - w / 2, max(xa, xa + on * (TXT_GAP + 0.13)), ya + w / 2)
    for k, (a, b, t, w) in enumerate(spans):
        if w + 0.12 < b - a: put(x, (a + b) / 2, t, w, s)
        elif k == len(spans) - 1:
            put(x, b + 0.08 + w / 2, t, w, s); y_hi = max(y_hi, b + 0.08 + w)
        elif k == 0:
            put(x, a - 0.08 - w / 2, t, w, s); y_lo = min(y_lo, a - 0.08 - w)
        else: put(x, (a + b) / 2, t, w, -s)
    _line(pp, [x, x], [y_lo, y_hi]); ink.line(x, y_lo, x, y_hi); ink.rect(x - 0.05, y_lo, x + 0.05, y_hi)
    for i, y in enumerate(ys):
        _tick(pp, x, y)
        if ext is None: continue
        if hasattr(ext, '__len__'): e = ext[i]
        else:
            d = 1 if ext > x else -1
            e = _scan(ink, ext, y, d) or ext
        if e is None: continue
        d = 1 if e > x else -1
        _line(pp, [e - d * EXT_GAP, x - d * EXT_OVER], [y, y]); ink.line(e - d * EXT_GAP, y, x, y, pad=0.06)


NAMES = {'top of subfloor': 'T.O. SUBFLOOR', 'rafter heel at plate': 'RAFTER HEEL', 'peak': 'PEAK',
         'bottom of post': 'B.O. POST'}


def level_name(n):
    n0 = n.strip().lower()
    if n0 in NAMES: return NAMES[n0]
    if n0.startswith('top of '): return 'T.O. ' + n[7:].upper()
    return n.upper()


def head(pp, x, y):
    pp.ax.add_patch(Circle((x, y), HEAD_R, fc='white', ec=INK, lw=0.7, zorder=8))
    for a in (0, 180):
        pp.ax.add_patch(Wedge((x, y), HEAD_R, a, a + 90, fc=INK, ec='none', zorder=9))


def levels(pp, ink, x, items, gap=0.24):
    """items: (text, paper y, x the drawing ends at); text 'Name  +height'. A level head at x for each"""
    items = sorted(items, key=lambda t: t[1])
    ty = [y for _, y, _ in items]
    for _ in range(200):
        moved = False
        for i in range(1, len(ty)):
            if ty[i] - ty[i - 1] < gap:
                d = (gap - (ty[i] - ty[i - 1])) / 2; ty[i - 1] -= d; ty[i] += d; moved = True
        if not moved: break
    wcol = max(text_w(level_name(tx_.partition('  ')[0]), LEVEL_PT) * 1.08 for tx_, _, _ in items)   # heights in one column
    # where each level's dashed line starts, found before any head is drawn, so one level's head and text
    # can't stop the next level's line short
    XS = []
    for (text, y, x_from) in items:
        xo = _scan(ink, x - 0.3, y, -1, limit=max(1.0, x - 0.3 - (x_from or x) + 14)) if x_from is not None else None
        XS.append((xo + EXT_GAP) if xo is not None else (x_from + 0.07 if x_from is not None else x - 0.5))
    for (text, y, x_from), t, xs in zip(items, ty, XS):
        nm, _, h = text.partition('  ')
        h = h.strip().lstrip('+')
        if h in ('0"', '-'): h = "0'-0\""
        xe = x - 0.32
        _line(pp, [xs, xe], [y, y], lw=0.45, ls=(0, (7, 3)))
        ink.line(xs, y, xe, y, pad=0.06, v=0.6)          # a leader may cross a level's dashed line; a note may not sit on it
        if abs(t - y) > 0.01:
            _line(pp, [xe, xe + 0.12, x - HEAD_R], [y, t, t], lw=0.45)
        else: _line(pp, [xe, x - HEAD_R], [y, y], lw=0.45)
        head(pp, x, t)
        N = level_name(nm)
        tx = x + HEAD_R + 0.09
        pp.text(tx, t, N, size=LEVEL_PT, weight=600, ha='left', va='center', zorder=9)
        wn = wcol
        pp.text(tx + wn + 0.16, t, h, size=LEVEL_PT, ha='left', va='center', zorder=9)
        ink.rect(xe, min(y, t) - 0.1, tx + wn + 0.16 + text_w(h, LEVEL_PT), max(y, t) + 0.1)


def install(ep_draw, ep_section):
    for m in (ep_draw, ep_section):
        m.hstring = hstring; m.vstring = vstring; m.levels = levels
