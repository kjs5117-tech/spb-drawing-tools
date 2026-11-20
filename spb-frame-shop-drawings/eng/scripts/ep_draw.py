"""Drawing in the assembly set's manner: timber in its species tone (the cut ones a shade deeper), ink outlines,
the joinery inside dashed in the wood's own grain colour, labels written along the timbers, joinery called out
in plain words with one short leader, strings with slash ticks and their words above the line."""
import math
import numpy as np
from matplotlib.collections import LineCollection
from matplotlib.patches import Circle, PathPatch, Polygon as MPoly
from ep_sheet import INK, MUTED, RULE, FAINT, SERIF, ftin, frac
from eng_hlr import poly_path
from eng_draw import merge

PT = 1 / 72
VIS_LW, CUT_LW, HID_LW = 0.55, 0.75, 0.4
HIDDEN = (0, (3.0, 1.9))
MONO = True                                      # black and white (Kayle, 2026-10-27): no tones; cut timbers get an X
HID_COL = INK if MONO else '#7A6650'             # joinery inside the timber, dashed
X_LW = 0.3

def species(mat):
    from render import palette
    return palette(mat)

def tone(mat, which='face'):
    p = species(mat)
    if which == 'face':                          # the side of a timber, a little lighter than the assembly set
        return tuple(0.55 * np.array(p['top']) + 0.45 * np.array(p['left']))
    if which == 'cut': return p['right']
    return p['left']

OAK = (0.80, 0.72, 0.58)
STEEL = (0.80, 0.80, 0.79)

class Ink:
    """how busy the sheet is where, on a grid: line work 1, timber 0.55, bare paper 0"""
    def __init__(self, w=36.0, h=24.0, px=40):
        self.px = px
        self.g = np.zeros((int(h * px) + 1, int(w * px) + 1), np.float32)

    def line(self, x0, y0, x1, y1, pad=0.02, v=1.0):
        n = max(2, int(math.hypot(x1 - x0, y1 - y0) * self.px * 1.5))
        t = np.linspace(0, 1, n)
        xs, ys = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        r = max(0, int(pad * self.px))
        H, W = self.g.shape
        for dx in range(-r, r + 1):
            for dy in range(-r, r + 1):
                j = np.clip(np.round(xs * self.px).astype(int) + dx, 0, W - 1)
                i = np.clip(np.round(ys * self.px).astype(int) + dy, 0, H - 1)
                self.g[i, j] = np.maximum(self.g[i, j], v)

    def rect(self, x0, y0, x1, y1, pad=0.04, v=1.0):
        H, W = self.g.shape
        i0, i1 = max(0, int((y0 - pad) * self.px)), min(H, int((y1 + pad) * self.px) + 1)
        j0, j1 = max(0, int((x0 - pad) * self.px)), min(W, int((x1 + pad) * self.px) + 1)
        if i1 <= i0 or j1 <= j0: return              # wholly off the sheet (a negative end would wrap round)
        self.g[i0:i1, j0:j1] = np.maximum(self.g[i0:i1, j0:j1], v)

    def mask(self, m, extent, v):
        """a boolean image over extent (x0, x1, y0, y1), row 0 at the top"""
        x0, x1, y0, y1 = extent
        H, W = self.g.shape
        i0, i1 = max(0, int(y0 * self.px)), min(H, int(y1 * self.px))
        j0, j1 = max(0, int(x0 * self.px)), min(W, int(x1 * self.px))
        if i1 <= i0 or j1 <= j0: return
        ii = np.linspace(m.shape[0] - 1, 0, i1 - i0).astype(int)          # paper rows run bottom up
        jj = np.linspace(0, m.shape[1] - 1, j1 - j0).astype(int)
        sub = m[np.ix_(ii, jj)]
        self.g[i0:i1, j0:j1] = np.where(sub, np.maximum(self.g[i0:i1, j0:j1], v), self.g[i0:i1, j0:j1])

    def busy(self, x0, y0, x1, y1):
        H, W = self.g.shape
        i0, i1 = int(y0 * self.px), int(y1 * self.px) + 1
        j0, j1 = int(x0 * self.px), int(x1 * self.px) + 1
        if i0 < 0 or j0 < 0 or i1 > H or j1 > W: return 9.0
        sub = self.g[i0:i1, j0:j1]
        return float(sub.mean()) if sub.size else 9.0

    def covered(self, x0, y0, x1, y1, level=0.3):
        """share of the rectangle on timber or line work"""
        H, W = self.g.shape
        i0, i1 = int(y0 * self.px), int(y1 * self.px) + 1
        j0, j1 = int(x0 * self.px), int(x1 * self.px) + 1
        if i0 < 0 or j0 < 0 or i1 > H or j1 > W: return 1.0
        sub = self.g[i0:i1, j0:j1]
        return float((sub >= level).mean()) if sub.size else 1.0

    def crossings(self, x0, y0, x1, y1, skip=0.08):
        """how many times a leader would cross line work"""
        L = math.hypot(x1 - x0, y1 - y0)
        if L < 2 * skip: return 0
        n = max(3, int(L * self.px * 1.2))
        t = np.linspace(skip / L, 1 - skip / L, n)
        H, W = self.g.shape
        i = np.clip(((y0 + (y1 - y0) * t) * self.px).astype(int), 0, H - 1)
        j = np.clip(((x0 + (x1 - x0) * t) * self.px).astype(int), 0, W - 1)
        on = self.g[i, j] >= 0.99
        return int(np.sum(on[1:] & ~on[:-1]))

class View:
    """a hidden-line scene laid on the sheet in the assembly set's tones: model inches on the view plane ->
    paper inches"""
    def __init__(self, sc, segs, scale, origin_model, origin_paper, parts):
        self.sc, self.scale, self.parts = sc, scale, parts
        self.om, self.op = np.asarray(origin_model, float), np.asarray(origin_paper, float)
        self.vis, self.hid = merge(segs)

    def P(self, x, y):
        return (self.op[0] + (np.asarray(x) - self.om[0]) * self.scale, self.op[1] + (np.asarray(y) - self.om[1]) * self.scale)

    def world(self, pts):
        q = np.atleast_2d(pts) @ self.sc.R[:2].T
        X, Y = self.P(q[:, 0], q[:, 1])
        return np.c_[X, Y]

    def extent(self):
        """the depth buffer's footprint on paper (x0, x1, y0, y1)"""
        sc = self.sc
        X0, Y0 = self.P(sc.lo[0], sc.lo[1]); X1, Y1 = self.P(sc.lo[0] + sc.W / sc.px, sc.lo[1] + sc.H / sc.px)
        return float(X0), float(X1), float(Y0), float(Y1)

    def fill_image(self):
        """each visible pixel in its timber's tone, the cut faces a shade deeper, pegs oak, steel grey"""
        sc = self.sc
        img = np.ones((sc.H, sc.W, 4)); img[..., 3] = 0
        ids = sc.ids
        cap = np.isfinite(sc.z) & (np.abs(sc.z - (sc.slab[0] if sc.slab else -1e9)) < 1e-4)
        for i in np.unique(ids[ids >= 0]):
            p = self.parts[i]
            m = ids == i
            if p['kind'] == 'timber':
                img[m & ~cap, :3] = tone(p['mat'], 'face'); img[m & cap, :3] = tone(p['mat'], 'cut')
            elif 'oak' in (p.get('mat') or '').lower():
                img[m, :3] = OAK
            else:
                img[m, :3] = STEEL
            img[m, 3] = 1
        return img[::-1]                                   # row 0 at the top for imshow

    def draw(self, pp, ink, hidden=True, z=3, fills=True, cut_outline=True):
        ax = pp.ax
        ext = self.extent()
        if fills:
            img = self.fill_image()
            if not MONO: ax.imshow(img, extent=ext, interpolation='nearest', zorder=z - 0.5)
            ink.mask(img[..., 3] > 0, ext, 0.55)                 # labels still keep off the timber
        if cut_outline:
            from shapely.affinity import affine_transform
            from shapely.geometry import LineString
            for i, polys in self.sc.sections:
                for poly in polys:
                    g = affine_transform(poly, [self.scale, 0, 0, self.scale, self.op[0] - self.om[0] * self.scale,
                                                self.op[1] - self.om[1] * self.scale])
                    ax.add_patch(PathPatch(poly_path(g), fc='none', ec=INK, lw=CUT_LW, zorder=z + 0.2))
                    if MONO and self.parts[i]['kind'] == 'timber':   # the cut through a timber: an X, corner to corner
                        c = list(g.minimum_rotated_rectangle.exterior.coords)[:4]
                        for p, q in ((c[0], c[2]), (c[1], c[3])):
                            cut = LineString([p, q]).intersection(g)
                            for piece in getattr(cut, 'geoms', [cut]):
                                if piece.geom_type == 'LineString' and piece.length > 0:
                                    xs, ys = piece.xy
                                    ax.plot(xs, ys, color=INK, lw=X_LW, zorder=z + 0.15, solid_capstyle='butt')
        if self.vis:
            V = np.array(self.vis)
            X0, Y0 = self.P(V[:, 0], V[:, 1]); X1, Y1 = self.P(V[:, 2], V[:, 3])
            ax.add_collection(LineCollection(np.stack([np.c_[X0, Y0], np.c_[X1, Y1]], 1), colors=INK,
                                             linewidths=VIS_LW, zorder=z + 1, capstyle='round'))
            for a, b, c, d in zip(X0, Y0, X1, Y1): ink.line(a, b, c, d)
        if hidden and self.hid:
            Hd = np.array(self.hid)
            X0, Y0 = self.P(Hd[:, 0], Hd[:, 1]); X1, Y1 = self.P(Hd[:, 2], Hd[:, 3])
            ax.add_collection(LineCollection(np.stack([np.c_[X0, Y0], np.c_[X1, Y1]], 1), colors=HID_COL,
                                             linewidths=HID_LW, linestyles=[HIDDEN], zorder=z + 0.5))
            for a, b, c, d in zip(X0, Y0, X1, Y1): ink.line(a, b, c, d, pad=0.01)

SCREW_LW, SCREW_DASH = 0.9, (0, (2.4, 1.3))

def draw_screw(pp, ink, V, s):
    """a TBS screw inside the timber: its shank dashed, heavier than hidden edges, the wafer head a short bar"""
    from eng_screws import HEAD_MM, MM
    (x0, y0), (x1, y1) = V.world(np.array([s['head'], s['tip']]))
    L = math.hypot(x1 - x0, y1 - y0)
    r = HEAD_MM * MM * V.scale / 2
    if L < 0.03:                                       # end on: the head's circle
        pp.ax.add_patch(Circle((x0, y0), r, fc='none', ec=INK, lw=0.6, zorder=5))
        return
    nx, ny = -(y1 - y0) / L, (x1 - x0) / L
    pp.ax.plot([x0, x1], [y0, y1], color=INK, lw=SCREW_LW, ls=SCREW_DASH, zorder=5, dash_capstyle='butt')
    pp.ax.plot([x0 - nx * r, x0 + nx * r], [y0 - ny * r, y0 + ny * r], color=INK, lw=SCREW_LW, zorder=5,
               solid_capstyle='butt')
    ink.line(x0, y0, x1, y1)

# ---- words on and around the drawing
# Kayle 11.19.26 ("on the timber keeps it cleanest"): a seen timber's name goes on the timber wherever it fits its
# length, the white behind the words hiding a line that runs under them; the clearest place along it is still chosen
ALONG_OVER_LINES = False
def along(pp, ink, V, i, text, size=8.6, color=INK, width=None, draw=True):
    """a timber's name written along it inside its outline where no line crosses; False if it won't fit.
    width: the paper width to find room for (default: the text's); draw=False: find the room, mark it taken and
    return (x, y, degrees) for the caller to write in"""
    sc = V.sc
    m = sc.ids == i
    if m.sum() < 30: return False
    yy, xx = np.nonzero(m)
    pts = np.c_[sc.lo[0] + (xx + 0.5) / sc.px, sc.lo[1] + (yy + 0.5) / sc.px]
    c = pts.mean(0)
    _, _, vt = np.linalg.svd(pts - c, full_matrices=False)
    d = vt[0]
    ang = math.degrees(math.atan2(d[1], d[0]))
    if ang > 90: ang -= 180
    if ang <= -90: ang += 180
    if ang < -85: ang += 180                  # near vertical: always read from the bottom up
    # Kayle's cloud 11.19.26 (TF4, "straighten this label"): a timber within 3 degrees of level or plumb reads exactly level or plumb
    if abs(ang) < 3: ang = 0.0
    elif abs(abs(ang) - 90) < 3: ang = 90.0
    d = np.array([math.cos(math.radians(ang)), math.sin(math.radians(ang))]); n = np.array([-d[1], d[0]])
    tw = (width if width is not None else len(text) * size * 0.5 * PT) / V.scale; th = size * 1.2 * PT / V.scale
    proj = (pts - c) @ d
    span = proj.max() - proj.min()
    if span < tw * 1.05: return False
    best = None
    for t in np.linspace(proj.min() + tw / 2, proj.max() - tw / 2, 31):
        for o in (0.0, -0.18, 0.18):
            cc = c + d * t + n * o * th * 3
            gu, gv = np.meshgrid(np.linspace(-tw / 2 - 0.03 / V.scale, tw / 2 + 0.03 / V.scale, 28),
                                 np.linspace(-th / 2, th / 2, 5))
            q = cc + np.outer(gu.ravel(), d) + np.outer(gv.ravel(), n)
            ii = ((q[:, 1] - sc.lo[1]) * sc.px).astype(int); jj = ((q[:, 0] - sc.lo[0]) * sc.px).astype(int)
            ok = (ii >= 0) & (ii < sc.H) & (jj >= 0) & (jj < sc.W)
            if not ok.all() or (sc.ids[ii, jj] != i).any(): continue
            X, Y = V.P(q[:, 0], q[:, 1])
            H, W = ink.g.shape
            gi = np.clip((Y * ink.px).astype(int), 0, H - 1); gj = np.clip((X * ink.px).astype(int), 0, W - 1)
            lines = (ink.g[gi, gj] >= 0.99).mean()
            score = lines * 10 + abs(t - 0.0) / max(span, 1) * 0.6 + abs(o) * 0.5
            if best is None or score < best[0]: best = (score, cc, lines)
    if best is None or (best[2] > 0.0 and not ALONG_OVER_LINES): return False
    X, Y = V.P(best[1][0], best[1][1])
    if draw:
        pp.text(float(X), float(Y), text, size=size, ha='center', va='center', rotation=ang, rotation_mode='anchor',
                color=color, zorder=9, bbox=dict(boxstyle='square,pad=0.15', fc='white', ec='none'))   # v13: knocks out the grid line
    w = tw * V.scale; h = th * V.scale
    R = np.array([[d[0], -d[1]], [d[1], d[0]]])
    corners = np.array([[-w / 2, -h / 2], [w / 2, -h / 2], [w / 2, h / 2], [-w / 2, h / 2]]) @ R.T + [float(X), float(Y)]
    x0, y0 = corners.min(0); x1, y1 = corners.max(0)
    ink.rect(x0, y0, x1, y1, pad=0.0)
    return True if draw else (float(X), float(Y), ang)

def beside(pp, ink, poly_paper, text, size=8.6, bounds=None, width=None, draw=True, strict=False):
    """a cut timber's name written beside its section, level, on bare paper (no leader). width / draw as along();
    draw=False returns (left x, middle y); strict: only where the paper is clear, else False"""
    P = np.asarray(poly_paper.exterior.coords)
    x0, y0 = P.min(0); x1, y1 = P.max(0); cy = (y0 + y1) / 2
    w = width if width is not None else len(text) * size * 0.5 * PT; h = size * 1.25 * PT
    cands = [(x1 + 0.08, cy - h / 2, 'left'), (x0 - 0.08 - w, cy - h / 2, 'right'),
             ((x0 + x1) / 2 - w / 2, y1 + 0.06, 'center'), ((x0 + x1) / 2 - w / 2, y0 - 0.06 - h, 'center'),
             (x1 + 0.06, y1 + 0.04, 'left'), (x1 + 0.06, y0 - 0.04 - h, 'left'),
             (x0 - 0.06 - w, y1 + 0.04, 'right'), (x0 - 0.06 - w, y0 - 0.04 - h, 'right')]
    best = None
    for bx, by, ha in cands:
        if bounds and (bx < bounds[0] or by < bounds[1] or bx + w > bounds[2] or by + h > bounds[3]): continue
        b = ink.covered(bx - 0.03, by - 0.03, bx + w + 0.03, by + h + 0.03, level=0.3)
        if strict and b > 0.005: continue
        if best is None or b < best[0] - 1e-6: best = (b, bx, by)
    if best is None: return False
    _, bx, by = best
    if draw: pp.text(bx, by + h / 2, text, size=size, ha='left', va='center', zorder=9)
    ink.rect(bx, by, bx + w, by + h, pad=0.03)
    return True if draw else (bx, by + h / 2)

def callout(pp, ink, anchor, lines, size=8.2, bounds=None, prefer=None):
    """joinery in plain words: the text level on bare paper near the joint, one thin leader to a dot on it"""
    w = max(len(s) for s in lines) * size * 0.5 * PT + 0.04
    h = len(lines) * size * 1.3 * PT
    ax_, ay_ = anchor
    best = None
    for r in (0.45, 0.65, 0.9, 1.2, 1.6, 2.1, 2.7):
        for k in range(32):
            a = 2 * math.pi * k / 32 + 0.05
            ex, ey = ax_ + r * math.cos(a), ay_ + r * math.sin(a)       # where the leader meets the text
            left = math.cos(a) >= 0                                     # text runs away from the joint
            bx = ex if left else ex - w
            by = ey - h + size * 1.3 * PT * 0.5                          # leader meets the first line
            if bounds and (bx < bounds[0] or by < bounds[1] or bx + w > bounds[2] or by + h > bounds[3]): continue
            b = ink.covered(bx - 0.06, by - 0.06, bx + w + 0.06, by + h + 0.06)
            if b > 0.02: continue                                       # bare paper only
            cr = ink.crossings(ax_, ay_, ex, ey)
            slope = abs(math.sin(a))                                    # level-ish leaders read calmer
            score = b * 12 + cr * 1.0 + r * 0.45 + slope * 1.1
            if prefer is not None: score += 0.3 * (1 - math.cos(a - prefer))
            if best is None or score < best[0]: best = (score, bx, by, ex, ey, left)
        if best is not None and best[0] < r * 0.45 + 0.6: break
    if best is None: return None
    _, bx, by, ex, ey, left = best
    pp.ax.plot([ax_, ex - (0.03 if left else -0.03)], [ay_, ey], color=INK, lw=0.4, zorder=10, solid_capstyle='round')
    pp.ax.plot(ax_, ay_, 'o', ms=2.4, color=INK, zorder=10)
    y = by + h - size * 1.3 * PT * 0.5
    for k, s in enumerate(lines):
        pp.text(bx, y, s, size=size, color=INK if k == 0 else MUTED, ha='left', va='center', zorder=10)
        y -= size * 1.3 * PT
    ink.rect(bx, by, bx + w, by + h, pad=0.05); ink.line(ax_, ay_, ex, ey)
    return bx, by

def tick(pp, x, y, deg=45, size=0.06, lw=1.2):
    dx, dy = size * math.cos(math.radians(deg)), size * math.sin(math.radians(deg))
    pp.ax.plot([x - dx, x + dx], [y - dy, y + dy], color=INK, lw=lw, solid_capstyle='butt', zorder=7)

def hstring(pp, ink, xs, vals, y, ext=None, label=None, label_at='left', size=9.5):
    """a string through paper xs at height y reading model lengths between vals; ext: y of each extension line's
    far end (the outside of the frame or a grid line's foot)"""
    o = np.argsort(xs); xs = [xs[i] for i in o]; vals = [vals[i] for i in o]
    if ext is not None and hasattr(ext, '__len__'): ext = [ext[i] for i in o]
    pp.ax.plot([xs[0] - 0.1, xs[-1] + 0.1], [y, y], color=INK, lw=0.6, zorder=6)
    ink.line(xs[0], y, xs[-1], y)
    for i, x in enumerate(xs):
        tick(pp, x, y)
        if ext is not None:
            e = ext[i] if hasattr(ext, '__len__') else ext
            if e is not None:
                g = 0.07 if e < y else -0.07
                pp.ax.plot([x, x], [e + g, y + (0.1 if y > e else -0.1)], color=INK, lw=0.4, zorder=6)
    for k in range(len(xs) - 1):
        a, b = xs[k], xs[k + 1]
        t = ftin(vals[k + 1] - vals[k])
        w = len(t) * size * 0.5 * PT
        if w < (b - a) - 0.12:
            pp.text((a + b) / 2, y + 0.05, t, size=size, ha='center', va='bottom', zorder=7)
        else:
            pp.text((a + b) / 2, y - 0.07, t, size=size * 0.9, ha='center', va='top', zorder=7)
        ink.rect((a + b) / 2 - w / 2, y - 0.2, (a + b) / 2 + w / 2, y + 0.2)
    if label:
        if label_at == 'left': pp.label(xs[0] - 0.3, y, label, ha='right', va='center')
        else: pp.label(xs[-1] + 0.3, y, label, ha='left', va='center')

def vstring(pp, ink, ys, vals, x, ext=None, label=None, size=9.5, side='left'):
    """a vertical string; the words read up, left of the line (side='left') or right of it"""
    o = np.argsort(ys); ys = [ys[i] for i in o]; vals = [vals[i] for i in o]
    if ext is not None and hasattr(ext, '__len__'): ext = [ext[i] for i in o]
    pp.ax.plot([x, x], [ys[0] - 0.1, ys[-1] + 0.1], color=INK, lw=0.6, zorder=6)
    ink.line(x, ys[0], x, ys[-1]); ink.rect(x - 0.06, ys[0], x + 0.06, ys[-1])   # v13: names keep off strings
    for i, y in enumerate(ys):
        tick(pp, x, y)
        if ext is not None:
            e = ext[i] if hasattr(ext, '__len__') else ext
            if e is not None:
                g = 0.07 if e < x else -0.07
                pp.ax.plot([e + g, x + (0.1 if x > e else -0.1)], [y, y], color=INK, lw=0.4, zorder=6)
    s = -1 if side == 'left' else 1
    for k in range(len(ys) - 1):
        a, b = ys[k], ys[k + 1]
        t = ftin(vals[k + 1] - vals[k])
        w = len(t) * size * 0.5 * PT
        if w < (b - a) - 0.12:
            pp.text(x + s * 0.05, (a + b) / 2, t, size=size, ha='right' if s < 0 else 'left', va='center', rotation=90,
                    rotation_mode='anchor', zorder=7)
        else:
            pp.text(x - s * 0.07, (a + b) / 2, t, size=size * 0.9, ha='left' if s < 0 else 'right', va='center',
                    rotation=90, rotation_mode='anchor', zorder=7)
        ink.rect(x - 0.22, (a + b) / 2 - w / 2, x + 0.22, (a + b) / 2 + w / 2)
    if label: pp.label(x, ys[-1] + 0.3, label, ha='center', va='bottom', rotation=90)

def bubble(pp, ink, x, y, name, r=0.21):
    pp.ax.add_patch(Circle((x, y), r, fc='white', ec=INK, lw=0.9, zorder=8))
    pp.text(x, y, name, size=12.5 if len(name) < 2 else 10, ha='center', va='center', weight=600, zorder=9)
    ink.rect(x - r, y - r, x + r, y + r)

def gridline(pp, x0, y0, x1, y1, ink=None):
    pp.ax.plot([x0, x1], [y0, y1], color=MUTED, lw=0.5, ls=(0, (16, 3.5, 2, 3.5)), zorder=1)
    if ink is not None: ink.line(x0, y0, x1, y1, pad=0.03, v=0.5)

def levels(pp, ink, x, items, gap=0.3):
    """running heights at the right of a drawing: (text, paper y, line from x0); a tick and the height at each"""
    items = sorted(items, key=lambda t: t[1])
    ty = [y for _, y, _ in items]
    for _ in range(80):
        moved = False
        for i in range(1, len(ty)):
            if ty[i] - ty[i - 1] < gap:
                d = (gap - (ty[i] - ty[i - 1])) / 2; ty[i - 1] -= d; ty[i] += d; moved = True
        if not moved: break
    pp.ax.plot([x, x], [items[0][1], items[-1][1]], color=INK, lw=0.6, zorder=6)
    for (text, y, x_from), t in zip(items, ty):
        if x_from is not None: pp.ax.plot([x_from + 0.07, x + 0.1], [y, y], color=INK, lw=0.4, zorder=6)
        tick(pp, x, y)
        if abs(t - y) > 0.01: pp.ax.plot([x + 0.1, x + 0.22, x + 0.32], [y, t, t], color=INK, lw=0.4, zorder=6)
        pp.text(x + 0.38, t, text, size=9.5, ha='left', va='center', zorder=7)
        ink.rect(x, min(y, t) - 0.12, x + 0.4 + len(text) * 9.5 * 0.5 * PT, max(y, t) + 0.12)

def pitch(pp, ink, X, Y, slope, rising_right, run=0.6):
    """the roof pitch above the rafter: 12 along, the rise up, the long side on the roof line"""
    rise = round(slope * 12 * 4) / 4
    h = run * slope
    d = 1 if rising_right else -1
    # the triangle sits on the roof line, legs level and plumb above it
    pp.ax.plot([X, X + d * run], [Y, Y + h], color=INK, lw=0.5, zorder=8)
    pp.ax.plot([X, X], [Y, Y + h], color=INK, lw=0.5, zorder=8)
    pp.ax.plot([X, X + d * run], [Y + h, Y + h], color=INK, lw=0.5, zorder=8)
    pp.text(X + d * run / 2, Y + h + 0.05, '12', size=8.5, ha='center', va='bottom', zorder=8)
    pp.text(X - d * 0.06, Y + h / 2, frac(rise, ''), size=8.5, ha='right' if d > 0 else 'left', va='center', zorder=8)
    ink.rect(min(X, X + d * run) - 0.3, Y - 0.05, max(X, X + d * run) + 0.3, Y + h + 0.25)

def column_labels(pp, ink, V, items, x_col, side='right', size=9, gap=0.34):
    """the porch details' labels: words in one column beside the drawing, each with a level leader running in to
    its part. items: [(part index, text)]; each label sits at a height its part reaches, as near its middle as
    the others allow."""
    sc = V.sc
    rows = []
    for i, text in items:
        if isinstance(i, np.ndarray):                  # points on paper, for what the scene doesn't hold (a screw)
            X, Y = i[:, 0], i[:, 1]
        else:
            m = sc.ids == i
            if not m.any(): continue
            yy, xx = np.nonzero(m)
            Y = V.P(0, sc.lo[1] + (yy + 0.5) / sc.px)[1]
            X = V.P(sc.lo[0] + (xx + 0.5) / sc.px, 0)[0]
        rows.append(dict(i=i, text=text, y0=float(Y.min()) + 0.05, y1=float(Y.max()) - 0.05, ym=float(np.median(Y)),
                         Y=np.asarray(Y), X=np.asarray(X)))
    rows.sort(key=lambda r: r['ym'])
    ys = [min(max(r['ym'], r['y0']), r['y1']) for r in rows]
    for _ in range(100):
        moved = False
        for k in range(1, len(ys)):
            if ys[k] - ys[k - 1] < gap:
                d = (gap - (ys[k] - ys[k - 1])) / 2
                ys[k - 1] -= d; ys[k] += d; moved = True
        if not moved: break
    for r, y in zip(rows, ys):
        near = np.abs(r['Y'] - y) < 0.04
        if near.any():
            xe = r['X'][near].max() if side == 'right' else r['X'][near].min()
        else:
            k = int(np.argmin(np.abs(r['Y'] - y))); xe = r['X'][k]; y = float(r['Y'][k])
        x_in = xe - 0.12 if side == 'right' else xe + 0.12
        x_txt = x_col
        pp.ax.plot([x_in, x_txt - (0.08 if side == 'right' else -0.08)], [y, y], color=INK, lw=0.45, zorder=11)
        pp.text(x_txt, y, r['text'], size=size, ha='left' if side == 'right' else 'right', va='center', zorder=11)
        w = len(r['text']) * size * 0.5 * PT
        ink.rect(x_txt if side == 'right' else x_txt - w, y - 0.1, x_txt + w if side == 'right' else x_txt, y + 0.1)
