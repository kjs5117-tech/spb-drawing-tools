"""Putting hidden-line views on paper, and the drafting around them: line weights, merged line work (an edge
shared by two solids is drawn once, a hidden dash pattern isn't restarted by every little piece), cut timbers
shaded with an X, dimension strings with slash ticks, grid bubbles, level marks, the roof pitch, joint tags and
timber labels placed where the paper is clear."""
import math
import numpy as np
from matplotlib.collections import LineCollection
from matplotlib.patches import Circle, PathPatch, FancyBboxPatch, Polygon as MPoly
from eng_paper import INK, MUTED, RULE, FAINT, SERIF, ftin, frac
from eng_hlr import poly_path

PT = 1 / 72
VIS_LW, CUT_LW, HID_LW = 0.55, 0.9, 0.38
HIDDEN = (0, (3.2, 1.8))

# ---- line work
def merge(segs, ang_tol=0.4, off_tol=0.02, gap=0.04, snap_hidden=0.3, snap_seen=0.1, share=0.6):
    """collinear pieces joined, overlaps drawn once; hidden pieces lying on visible ones dropped.
    Lines are grouped by how near they are, not by fixed bins, so two copies of one edge always meet. Two timbers'
    parallel lines a hair apart (a tenon's end short of its mortise's bottom, the tolerance cut on a housed end)
    are drawn once: hidden ones within snap_hidden, seen ones within snap_seen, when they share most of their length.
    segs: [(i, x0, y0, x1, y1, seen)] -> (visible [(x0, y0, x1, y1)], hidden [...])"""
    items = []
    for i, x0, y0, x1, y1, s in segs:
        L = math.hypot(x1 - x0, y1 - y0)
        if L < 1e-4: continue
        items.append([math.atan2(y1 - y0, x1 - x0) % math.pi, i, x0, y0, x1, y1, bool(s), L])
    if not items: return [], []
    items.sort(key=lambda it: it[0])
    tol = math.radians(ang_tol)
    clusters = [[items[0]]]
    for it in items[1:]:
        if it[0] - clusters[-1][-1][0] <= tol: clusters[-1].append(it)
        else: clusters.append([it])
    if len(clusters) > 1 and clusters[0][0][0] + math.pi - clusters[-1][-1][0] <= tol:   # across 0 / 180 degrees
        for it in clusters[-1]: it[0] -= math.pi
        clusters[0] = clusters.pop() + clusters[0]
    vis, hid = [], []
    for cl in clusters:
        th = sum(it[0] * it[7] for it in cl) / sum(it[7] for it in cl)
        ux, uy = math.cos(th), math.sin(th)
        rows = []
        for th_, i, x0, y0, x1, y1, s, L in cl:
            off = (-(x0 + x1) * uy + (y0 + y1) * ux) / 2
            a, c = x0 * ux + y0 * uy, x1 * ux + y1 * uy
            rows.append((off, min(a, c), max(a, c), s, i))
        rows.sort(key=lambda r: r[0])
        groups = [[rows[0]]]
        for r in rows[1:]:
            if r[0] - groups[-1][-1][0] <= off_tol: groups[-1].append(r)
            else: groups.append([r])
        G = []
        for g in groups:
            off = sum(r[0] * (r[2] - r[1]) for r in g) / max(sum(r[2] - r[1] for r in g), 1e-9)
            def runs(sel):
                out = []
                for _, a, c, s, i in sorted((r for r in g if r[3] == sel), key=lambda r: r[1]):
                    if out and a <= out[-1][1] + gap:
                        out[-1][1] = max(out[-1][1], c); out[-1][2].add(i)
                    else: out.append([a, c, {i}])
                return out
            G.append([off, runs(True), runs(False)])
        def overlap(r1, r2):
            return min(r1[1], r2[1]) - max(r1[0], r2[0])
        # a hair apart: drawn once (the longer of the two stays)
        for k1 in range(len(G)):
            for k2 in range(k1 + 1, len(G)):
                d = G[k2][0] - G[k1][0]
                if d > snap_hidden: break
                for slot, lim in ((1, snap_seen), (2, snap_hidden)):
                    if d > lim: continue
                    for r1 in G[k1][slot]:
                        for r2 in G[k2][slot]:
                            if r1[2] & r2[2] or r1[0] >= r1[1] or r2[0] >= r2[1]: continue
                            if overlap(r1, r2) < share * min(r1[1] - r1[0], r2[1] - r2[0]): continue
                            short = r1 if r1[1] - r1[0] < r2[1] - r2[0] else r2
                            short[0] = short[1]                  # dropped
        to_xy = lambda t, off: (t * ux - off * uy, t * uy + off * ux)
        for k, (off, v, h) in enumerate(G):
            near_v = [r for kk in range(len(G)) if abs(G[kk][0] - off) <= snap_seen for r in G[kk][1] if r[1] > r[0]]
            for a, c, _ in v:
                if c > a: vis.append((*to_xy(a, off), *to_xy(c, off)))
            for a, c, _ in h:
                if c <= a: continue
                pieces = [[a, c]]
                for va, vc, _ in near_v:                         # what a seen line covers is not drawn again dashed
                    nxt = []
                    for p, q in pieces:
                        if vc <= p or va >= q: nxt.append([p, q]); continue
                        if va > p: nxt.append([p, va])
                        if vc < q: nxt.append([vc, q])
                    pieces = nxt
                for p, q in pieces:
                    if q - p > 0.06: hid.append((*to_xy(p, off), *to_xy(q, off)))
    return vis, hid

class Ink:
    """what's drawn where on the sheet, on a grid, so labels and tags go where the paper is clear"""
    def __init__(self, w, h, px=40):
        self.px = px
        self.g = np.zeros((int(h * px) + 1, int(w * px) + 1), np.uint8)

    def _ij(self, x, y):
        return int(round(y * self.px)), int(round(x * self.px))

    def line(self, x0, y0, x1, y1, pad=0.02):
        n = max(2, int(math.hypot(x1 - x0, y1 - y0) * self.px * 1.5))
        t = np.linspace(0, 1, n)
        xs, ys = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        r = max(0, int(pad * self.px))
        H, W = self.g.shape
        for dx in range(-r, r + 1):
            for dy in range(-r, r + 1):
                j = np.clip(np.round((xs) * self.px).astype(int) + dx, 0, W - 1)
                i = np.clip(np.round((ys) * self.px).astype(int) + dy, 0, H - 1)
                self.g[i, j] = 1

    def rect(self, x0, y0, x1, y1, pad=0.03):
        H, W = self.g.shape
        i0, i1 = max(0, int((y0 - pad) * self.px)), min(H, int((y1 + pad) * self.px) + 1)
        j0, j1 = max(0, int((x0 - pad) * self.px)), min(W, int((x1 + pad) * self.px) + 1)
        self.g[i0:i1, j0:j1] = 1

    def poly(self, P):
        from matplotlib.path import Path
        P = np.asarray(P)
        x0, y0 = P.min(0); x1, y1 = P.max(0)
        H, W = self.g.shape
        i0, i1 = max(0, int(y0 * self.px)), min(H, int(y1 * self.px) + 2)
        j0, j1 = max(0, int(x0 * self.px)), min(W, int(x1 * self.px) + 2)
        if i1 <= i0 or j1 <= j0: return
        gx, gy = np.meshgrid((np.arange(j0, j1) + 0.5) / self.px, (np.arange(i0, i1) + 0.5) / self.px)
        m = Path(P).contains_points(np.c_[gx.ravel(), gy.ravel()]).reshape(gx.shape)
        self.g[i0:i1, j0:j1][m] = 1

    def busy(self, x0, y0, x1, y1):
        """share of the rectangle already drawn on (1 off the sheet)"""
        H, W = self.g.shape
        i0, i1 = int(y0 * self.px), int(y1 * self.px) + 1
        j0, j1 = int(x0 * self.px), int(x1 * self.px) + 1
        if i0 < 0 or j0 < 0 or i1 > H or j1 > W: return 1.0
        sub = self.g[i0:i1, j0:j1]
        return float(sub.mean()) if sub.size else 1.0

    def busy_line(self, x0, y0, x1, y1, skip=0.06):
        """share of a leader's length that crosses line work (its ends left out)"""
        L = math.hypot(x1 - x0, y1 - y0)
        if L < 2 * skip: return 0.0
        n = max(3, int(L * self.px))
        t = np.linspace(skip / L, 1 - skip / L, n)
        xs, ys = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        H, W = self.g.shape
        i = np.clip((ys * self.px).astype(int), 0, H - 1); j = np.clip((xs * self.px).astype(int), 0, W - 1)
        return float(self.g[i, j].mean())

class View:
    """a hidden-line scene laid on the sheet: model inches on the view plane -> paper inches"""
    def __init__(self, sc, segs, scale, origin_model, origin_paper):
        self.sc, self.scale = sc, scale
        self.om, self.op = np.asarray(origin_model, float), np.asarray(origin_paper, float)
        self.vis, self.hid = merge(segs)
        self.segs = segs

    def P(self, x, y):
        return (self.op[0] + (np.asarray(x) - self.om[0]) * self.scale, self.op[1] + (np.asarray(y) - self.om[1]) * self.scale)

    def M(self, X, Y):
        """paper -> model view coords"""
        return (self.om[0] + (np.asarray(X) - self.op[0]) / self.scale, self.om[1] + (np.asarray(Y) - self.op[1]) / self.scale)

    def world(self, pts):
        """world points -> paper"""
        q = np.atleast_2d(pts) @ self.sc.R[:2].T
        X, Y = self.P(q[:, 0], q[:, 1])
        return np.c_[X, Y]

    def draw(self, pp, ink, cut_fill=FAINT, xmarks=True, z=3, hidden=True):
        ax = pp.ax
        # cut timbers: shaded, outlined, an X across the rectangular ones
        for i, polys in self.sc.sections:
            for poly in polys:
                from shapely.affinity import affine_transform
                g = affine_transform(poly, [self.scale, 0, 0, self.scale, self.op[0] - self.om[0] * self.scale,
                                            self.op[1] - self.om[1] * self.scale])
                ax.add_patch(PathPatch(poly_path(g), fc=cut_fill, ec=INK, lw=CUT_LW, zorder=z))
                ink.poly(np.asarray(g.exterior.coords))
                if xmarks:
                    r = g.minimum_rotated_rectangle
                    if r.area > 0 and g.area / r.area > 0.82:
                        c = np.asarray(r.exterior.coords)[:4]
                        for a, b in ((0, 2), (1, 3)):
                            ax.plot([c[a][0], c[b][0]], [c[a][1], c[b][1]], color=RULE, lw=0.4, zorder=z + 0.1)
        if self.vis:
            V = np.array(self.vis)
            X0, Y0 = self.P(V[:, 0], V[:, 1]); X1, Y1 = self.P(V[:, 2], V[:, 3])
            ax.add_collection(LineCollection(np.stack([np.c_[X0, Y0], np.c_[X1, Y1]], 1), colors=INK, linewidths=VIS_LW,
                                             zorder=z + 1, capstyle='round'))
            for a, b, c, d in zip(X0, Y0, X1, Y1): ink.line(a, b, c, d)
        if hidden and self.hid:
            Hd = np.array(self.hid)
            X0, Y0 = self.P(Hd[:, 0], Hd[:, 1]); X1, Y1 = self.P(Hd[:, 2], Hd[:, 3])
            ax.add_collection(LineCollection(np.stack([np.c_[X0, Y0], np.c_[X1, Y1]], 1), colors=INK, linewidths=HID_LW,
                                             linestyles=[HIDDEN], zorder=z + 0.5))
            for a, b, c, d in zip(X0, Y0, X1, Y1): ink.line(a, b, c, d, pad=0.01)

    def owner_at(self, X, Y):
        """which part the eye sees at a paper point (-1 for none)"""
        x, y = self.M(X, Y)
        i, j = int((y - self.sc.lo[1]) * self.sc.px), int((x - self.sc.lo[0]) * self.sc.px)
        if 0 <= i < self.sc.H and 0 <= j < self.sc.W: return int(self.sc.ids[i, j])
        return -1

# ---- drafting
def tick(pp, x, y, deg=45, size=0.055, lw=1.1):
    dx, dy = size * math.cos(math.radians(deg)), size * math.sin(math.radians(deg))
    pp.ax.plot([x - dx, x + dx], [y - dy, y + dy], color=INK, lw=lw, solid_capstyle='butt', zorder=7)

def hchain(pp, ink, xs, y, vals=None, ext_from=None, size=8.5, label=None, label_at='left'):
    """a horizontal string through paper points xs at height y, reading the model values vals (inches);
    ext_from: the y each extension line starts from"""
    order = np.argsort(xs); xs = [xs[i] for i in order]
    vals = [vals[i] for i in order] if vals is not None else xs
    pp.ax.plot([xs[0] - 0.08, xs[-1] + 0.08], [y, y], color=INK, lw=0.5, zorder=6)
    ink.line(xs[0], y, xs[-1], y)
    for i, x in enumerate(xs):
        tick(pp, x, y)
        if ext_from is not None:
            y0 = ext_from[i] if hasattr(ext_from, '__len__') else ext_from
            g = 0.06 if y0 < y else -0.06
            pp.ax.plot([x, x], [y0 + g, y + (0.08 if y > y0 else -0.08)], color=INK, lw=0.35, zorder=6)
    for k, (a, b) in enumerate(zip(xs[:-1], xs[1:])):
        t = ftin(vals[k + 1] - vals[k])
        w = len(t) * size * 0.52 * PT
        if w < (b - a) - 0.08:
            pp.text((a + b) / 2, y + 0.045, t, size=size, ha='center', va='bottom', zorder=7)
            ink.rect((a + b) / 2 - w / 2, y, (a + b) / 2 + w / 2, y + 0.18)
        else:
            pp.text((a + b) / 2, y - 0.05, t, size=size * 0.92, ha='center', va='top', zorder=7)
            ink.rect((a + b) / 2 - w / 2, y - 0.2, (a + b) / 2 + w / 2, y)
    if label:
        if label_at == 'left': pp.label(xs[0] - 0.22, y, label, ha='right', va='center')
        else: pp.label(xs[-1] + 0.22, y, label, ha='left', va='center')

def vchain(pp, ink, ys, x, vals=None, ext_from=None, size=8.5, label=None):
    order = np.argsort(ys); ys = [ys[i] for i in order]
    vals = [vals[i] for i in order] if vals is not None else ys
    pp.ax.plot([x, x], [ys[0] - 0.08, ys[-1] + 0.08], color=INK, lw=0.5, zorder=6)
    ink.line(x, ys[0], x, ys[-1])
    for i, y in enumerate(ys):
        tick(pp, x, y)
        if ext_from is not None:
            x0 = ext_from[i] if hasattr(ext_from, '__len__') else ext_from
            g = 0.06 if x0 < x else -0.06
            pp.ax.plot([x0 + g, x + (0.08 if x > x0 else -0.08)], [y, y], color=INK, lw=0.35, zorder=6)
    for k, (a, b) in enumerate(zip(ys[:-1], ys[1:])):
        t = ftin(vals[k + 1] - vals[k])
        w = len(t) * size * 0.52 * PT
        if w < (b - a) - 0.08:
            pp.text(x - 0.045, (a + b) / 2, t, size=size, ha='right', va='center', rotation=90, zorder=7)
            ink.rect(x - 0.18, (a + b) / 2 - w / 2, x, (a + b) / 2 + w / 2)
        else:
            pp.text(x + 0.05, (a + b) / 2, t, size=size * 0.92, ha='left', va='center', rotation=90, zorder=7)
            ink.rect(x, (a + b) / 2 - w / 2, x + 0.2, (a + b) / 2 + w / 2)
    if label: pp.label(x, ys[-1] + 0.2, label, ha='center', va='bottom', rotation=90)

def bubble(pp, ink, x, y, name, r=0.2):
    pp.ax.add_patch(Circle((x, y), r, fc='white', ec=INK, lw=0.8, zorder=8))
    pp.text(x, y, name, size=11 if len(name) < 2 else 9, ha='center', va='center', weight=600, zorder=9)
    ink.rect(x - r, y - r, x + r, y + r)

def centre_line(pp, ink, x0, y0, x1, y1):
    pp.ax.plot([x0, x1], [y0, y1], color=MUTED, lw=0.45, ls=(0, (14, 3, 2, 3)), zorder=2)

def levels(pp, ink, x, items, gap=0.24, length=0.5):
    """level marks on the right of a drawing: (text, paper y); texts pushed apart when close, a jog to each"""
    items = sorted(items, key=lambda t: t[1])
    ty = [y for _, y in items]
    for _ in range(60):
        moved = False
        for i in range(1, len(ty)):
            if ty[i] - ty[i - 1] < gap:
                d = (gap - (ty[i] - ty[i - 1])) / 2; ty[i - 1] -= d; ty[i] += d; moved = True
        if not moved: break
    for (text, y), t in zip(items, ty):
        pp.ax.plot([x, x + length * 0.55], [y, y], color=INK, lw=0.5, zorder=6)
        pp.ax.plot([x + length * 0.55, x + length * 0.75, x + length], [y, t, t], color=INK, lw=0.5, zorder=6)
        tri = np.array([[x + 0.12, y], [x + 0.05, y + 0.12], [x + 0.19, y + 0.12]])
        pp.ax.add_patch(MPoly(tri, closed=True, fc=INK, ec=INK, lw=0.4, zorder=7))
        pp.text(x + length + 0.07, t, text, size=8.2, ha='left', va='center', zorder=7)
        ink.rect(x, min(y, t) - 0.1, x + length + 0.1 + len(text) * 8.2 * 0.5 * PT, max(y, t) + 0.14)

def pitch(pp, ink, x, y, slope, flip=False, run=0.5):
    """the roof pitch: a small triangle on the rafter's top edge, 12 along, the rise up"""
    rise = slope * 12
    r = round(rise * 4) / 4
    d = -1 if flip else 1
    h = run * slope
    pp.ax.plot([x, x + d * run, x + d * run], [y, y, y + h], color=INK, lw=0.5, zorder=8)
    pp.text(x + d * run / 2, y - 0.04, '12', size=7.5, ha='center', va='top', zorder=8)
    pp.text(x + d * (run + 0.05), y + h / 2, frac(r)[:-1], size=7.5, ha='left' if d > 0 else 'right', va='center', zorder=8)
    ink.rect(min(x, x + d * run) - 0.1, y - 0.18, max(x, x + d * run) + 0.3, y + h + 0.05)

def place(ink, anchor, w, h, radii=(0.35, 0.55, 0.8, 1.1, 1.5, 2.0, 2.6), bounds=None, avoid_dirs=None, lead_w=3.0):
    """the clearest spot for a w x h box near anchor (its centre), and its score"""
    ax_, ay_ = anchor
    best = None
    for r in radii:
        for k in range(24):
            a = 2 * math.pi * k / 24 + 0.13
            cx, cy = ax_ + r * math.cos(a), ay_ + r * math.sin(a)
            x0, y0, x1, y1 = cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2
            if bounds and (x0 < bounds[0] or y0 < bounds[1] or x1 > bounds[2] or y1 > bounds[3]): continue
            box = ink.busy(x0 - 0.03, y0 - 0.03, x1 + 0.03, y1 + 0.03)
            # the leader runs from the anchor to the box's nearest edge
            ex = min(max(ax_, x0), x1); ey = min(max(ay_, y0), y1)
            lead = ink.busy_line(ax_, ay_, ex, ey)
            score = box * 10 + lead * lead_w + r * 0.25
            if best is None or score < best[0]: best = (score, cx, cy, ex, ey)
        if best is not None and best[0] < 0.25 + r * 0.25: break
    return best

def tag(pp, ink, anchor, text, r=0.15, bounds=None, size=7.8):
    """a joint tag: the type in a circle, its leader to the joint, at the clearest spot near it"""
    best = place(ink, anchor, 2 * r + 0.04, 2 * r + 0.04, bounds=bounds,
                 radii=(0.24, 0.34, 0.46, 0.62, 0.82, 1.08, 1.4, 1.8, 2.3), lead_w=8.0)
    if best is None: return None
    _, cx, cy, _, _ = best
    d = math.hypot(cx - anchor[0], cy - anchor[1])
    ux, uy = (cx - anchor[0]) / max(d, 1e-9), (cy - anchor[1]) / max(d, 1e-9)
    ex, ey = cx - ux * r, cy - uy * r
    pp.ax.plot([anchor[0], ex], [anchor[1], ey], color=INK, lw=0.4, zorder=9)
    pp.ax.plot(anchor[0], anchor[1], 'o', ms=2.0, color=INK, zorder=9)
    pp.ax.add_patch(Circle((cx, cy), r, fc='white', ec=INK, lw=0.7, zorder=10))
    pp.text(cx, cy - 0.005, text, size=size if len(text) < 4 else size * 0.86, ha='center', va='center', weight=600, zorder=11)
    ink.rect(cx - r, cy - r, cx + r, cy + r, pad=0.04); ink.line(anchor[0], anchor[1], ex, ey)
    return cx, cy

def label_box(pp, ink, anchor, lines, size=8.2, bounds=None, pad=0.05):
    """a timber's label (number bold, then its name and size) at the clearest spot near it, with a leader"""
    w = max(len(s) for s in lines) * size * 0.52 * PT + 2 * pad
    h = len(lines) * size * 1.3 * PT + 2 * pad
    best = place(ink, anchor, w, h, bounds=bounds)
    if best is None: return None
    _, cx, cy, ex, ey = best
    pp.ax.plot([anchor[0], ex], [anchor[1], ey], color=INK, lw=0.4, zorder=9)
    pp.ax.plot(anchor[0], anchor[1], 'o', ms=1.8, color=INK, zorder=9)
    y = cy + h / 2 - pad - size * PT * 0.95
    for k, s in enumerate(lines):
        pp.text(cx - w / 2 + pad, y, s, size=size, weight=700 if k == 0 else 400, color=INK if k == 0 else MUTED,
                ha='left', va='baseline', zorder=10)
        y -= size * 1.3 * PT
    ink.rect(cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2, pad=0.03); ink.line(anchor[0], anchor[1], ex, ey)
    return cx, cy


def inside_label(pp, ink, V, i, text, size=7.4, margin=0.03, lines=1):
    """a timber's label written along it, inside its outline, where no line crosses; False if it won't fit.
    text may hold a newline for a two-line label"""
    sc = V.sc
    m = sc.ids == i
    if m.sum() < 30: return False
    yy, xx = np.nonzero(m)
    pts = np.c_[sc.lo[0] + (xx + 0.5) / sc.px, sc.lo[1] + (yy + 0.5) / sc.px]        # model view coords
    c = pts.mean(0)
    u, s_, vt = np.linalg.svd(pts - c, full_matrices=False)
    d = vt[0]
    ang = math.degrees(math.atan2(d[1], d[0]))
    if ang > 90: ang -= 180
    if ang <= -90: ang += 180
    d = np.array([math.cos(math.radians(ang)), math.sin(math.radians(ang))]); n = np.array([-d[1], d[0]])
    rows = text.split(chr(10))
    tw = max(len(r) for r in rows) * size * 0.5 * PT / V.scale; th = len(rows) * size * 1.2 * PT / V.scale   # model inches
    proj = (pts - c) @ d
    best = None
    span = proj.max() - proj.min()
    for t in (np.linspace(proj.min() + tw / 2, proj.max() - tw / 2, 25) if span > tw else []):
        for o in (0.0, -0.15, 0.15):
            cc = c + d * t + n * o * th * 4
            gu, gv = np.meshgrid(np.linspace(-tw / 2 - margin / V.scale, tw / 2 + margin / V.scale, 24),
                                 np.linspace(-th / 2 - margin / V.scale, th / 2 + margin / V.scale, 5))
            q = cc + np.outer(gu.ravel(), d) + np.outer(gv.ravel(), n)
            ii = ((q[:, 1] - sc.lo[1]) * sc.px).astype(int); jj = ((q[:, 0] - sc.lo[0]) * sc.px).astype(int)
            ok = (ii >= 0) & (ii < sc.H) & (jj >= 0) & (jj < sc.W)
            if not ok.all(): continue
            if (sc.ids[ii, jj] != i).any(): continue
            X, Y = V.P(q[:, 0], q[:, 1])
            H, W = ink.g.shape
            gi = np.clip((Y * ink.px).astype(int), 0, H - 1); gj = np.clip((X * ink.px).astype(int), 0, W - 1)
            busy = ink.g[gi, gj].mean()
            score = busy * 10 + abs(t) / max(span, 1) * 0.5 + abs(o)
            if best is None or score < best[0]: best = (score, cc, busy)
    if best is None or best[2] > 0.02: return False
    X, Y = V.P(best[1][0], best[1][1])
    pp.text(float(X), float(Y), text, size=size, ha='center', va='center', rotation=ang, rotation_mode='anchor', zorder=9,
            linespacing=1.15, bbox=dict(boxstyle='square,pad=0.12', fc='white', ec='none'))
    w = tw * V.scale; h = th * V.scale
    corners = np.array([[-w / 2, -h / 2], [w / 2, -h / 2], [w / 2, h / 2], [-w / 2, h / 2]])
    R = np.array([[d[0], -d[1]], [d[1], d[0]]])
    ink.poly(np.array([float(X), float(Y)]) + corners @ R.T)
    return True
