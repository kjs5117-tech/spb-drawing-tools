"""Reading a timber's joinery from its cadwork solid. Model inches throughout.

Each timber gets its own frame: s along its length from End A, a across toward Face 1, b across toward
Face 2. Face 1 is the top of a level or sloped timber, the outward face of a post; Face 2 is the next face
turning toward the viewer, so the four long faces unfold in order 1, 2, 3, 4, each drawn End A on the left
with its top edge on the face before it. Faces 1 and 2 are the reference faces: every distance across a
timber is measured from one of them.

Joinery is read face by face from depth maps (how far in from the stock face the first surface lies, on a
1/32" grid), then every edge, depth and centre is snapped to the solid's own vertices, so the numbers are the
model's, not the grid's."""
import math
import numpy as np
from scipy import ndimage

PX = 32                                  # depth-map pixels per inch
TOL = 0.03                               # deeper than this counts as cut

def canon(n):
    i = int(np.argmax(np.abs(n)))
    return n if n[i] > 0 else -n

def overlap(p, q):
    """shared volume of two boxes (s0, s1, a0, a1, b0, b1) over the smaller one's"""
    inter, vol = 1.0, []
    for i in range(3):
        lo, hi = max(p[2 * i], q[2 * i]), min(p[2 * i + 1], q[2 * i + 1])
        inter *= max(0.0, hi - lo)
    vp = np.prod([p[2 * i + 1] - p[2 * i] for i in range(3)]); vq = np.prod([q[2 * i + 1] - q[2 * i] for i in range(3)])
    return inter / max(min(vp, vq), 1e-9)

class Piece:
    def __init__(self, e, centroid_xy):
        self.e = e
        v, f = e['v'], e['f']
        tri = v[f]
        n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        ar = np.linalg.norm(n, axis=1)
        ok = ar > 1e-9
        n = n[ok] / ar[ok, None]; ar = ar[ok] / 2
        area = {}
        dirs = {}
        for nn, a in zip(n, ar):
            c = canon(nn); k = tuple(np.round(c, 3))
            area[k] = area.get(k, 0) + a; dirs.setdefault(k, c)
        order = sorted(area, key=lambda k: -area[k])
        d1 = dirs[order[0]] / np.linalg.norm(dirs[order[0]])
        d2 = next(dirs[k] for k in order[1:] if abs(np.dot(dirs[k], d1)) < 0.02)
        d2 = d2 - np.dot(d2, d1) * d1; d2 /= np.linalg.norm(d2)
        L = np.cross(d1, d2); L /= np.linalg.norm(L)
        # End A: the lower end of anything that isn't level; west or south end of a level timber
        if abs(L[2]) > 0.2:
            if L[2] < 0: L = -L
        elif abs(L[0]) >= abs(L[1]):
            if L[0] < 0: L = -L
        elif L[1] < 0: L = -L
        cands = [d1, -d1, d2, -d2]
        c_xy = v[:, :2].mean(0)
        if abs(L[2]) > 0.95:                       # upright: Face 1 looks out from the middle of the frame
            out = c_xy - np.asarray(centroid_xy)
            if np.linalg.norm(out) < 12: out = np.array([0.0, -1.0])     # a post in the middle: face south
            n1 = max(cands, key=lambda c: c[0] * out[0] + c[1] * out[1])
        else:                                      # level or sloped: Face 1 is the top
            n1 = max(cands, key=lambda c: c[2])
        n2 = np.cross(L, n1)
        self.L, self.n1, self.n2 = L, n1, n2
        self.R = np.array([L, n1, n2])
        p = v @ self.R.T
        self.origin = p.min(0)
        p = p - self.origin
        self.p = p                                 # vertices: s, a, b
        self.f = f
        self.len, self.T1, self.T2 = (float(x) for x in p.max(0))
        self._dm = {}
        self._cands = {}

    # ---- views: (x right, y up, depth into the timber) for faces 1-4 and ends A, B
    def view(self, k, pts=None):
        s, a, b = (self.p if pts is None else pts).T
        T1, T2, Ln = self.T1, self.T2, self.len
        if k == 1: return np.c_[s, T2 - b, T1 - a]
        if k == 2: return np.c_[s, a, T2 - b]
        if k == 3: return np.c_[s, b, a]
        if k == 4: return np.c_[s, T1 - a, b]
        if k == 'A': return np.c_[b, a, s]
        if k == 'B': return np.c_[T2 - b, a, Ln - s]
        raise ValueError(k)

    def extent(self, k):
        if k in (1, 3): return self.len, self.T2
        if k in (2, 4): return self.len, self.T1
        return self.T2, self.T1

    def depth_map(self, k):
        """first-surface depth from the stock face, np.inf where nothing is hit"""
        if k in self._dm: return self._dm[k]
        X, Y = self.extent(k)
        W, H = int(math.ceil(X * PX)), int(math.ceil(Y * PX))
        dm = np.full((H, W), np.inf)
        q = self.view(k)
        tri = q[self.f]
        for t in tri:
            (x0, y0, d0), (x1, y1, d1), (x2, y2, d2) = t
            den = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
            if abs(den) < 1e-12: continue
            i0 = max(int(math.floor(min(x0, x1, x2) * PX)), 0); i1 = min(int(math.ceil(max(x0, x1, x2) * PX)), W)
            j0 = max(int(math.floor(min(y0, y1, y2) * PX)), 0); j1 = min(int(math.ceil(max(y0, y1, y2) * PX)), H)
            if i1 <= i0 or j1 <= j0: continue
            xs = (np.arange(i0, i1) + 0.5) / PX; ys = (np.arange(j0, j1) + 0.5) / PX
            gx, gy = np.meshgrid(xs, ys)
            l0 = ((y1 - y2) * (gx - x2) + (x2 - x1) * (gy - y2)) / den
            l1 = ((y2 - y0) * (gx - x2) + (x0 - x2) * (gy - y2)) / den
            l2 = 1 - l0 - l1
            inside = (l0 >= -1e-6) & (l1 >= -1e-6) & (l2 >= -1e-6)
            if not inside.any(): continue
            d = l0 * d0 + l1 * d1 + l2 * d2
            sub = dm[j0:j1, i0:i1]
            np.minimum(sub, np.where(inside, d, np.inf), out=sub)
        self._dm[k] = dm
        return dm

    def cands(self, k):
        """exact x, y and depth values the view's vertices take, for snapping"""
        if k not in self._cands:
            q = self.view(k)
            self._cands[k] = tuple(np.unique(np.round(q[:, i], 4)) for i in range(3))
        return self._cands[k]

    def snap(self, k, axis, val, reach=2.0 / PX):
        c = self.cands(k)[axis]
        i = np.searchsorted(c, val)
        best = None
        for j in (i - 1, i):
            if 0 <= j < len(c) and abs(c[j] - val) <= reach and (best is None or abs(c[j] - val) < abs(best - val)):
                best = c[j]
        return float(best) if best is not None else float(val)

    # ---- line work: the solid's creases, split into what the view sees and what it doesn't
    def creases(self):
        if not hasattr(self, '_creases'):
            import trimesh
            m = trimesh.Trimesh(self.p, self.f, process=True)
            ang = m.face_adjacency_angles
            ed = m.face_adjacency_edges[ang > math.radians(20)]
            self._creases = (m.vertices, ed)
        return self._creases

    def edges(self, k, step=1.0 / 64):
        """[(x0, y0, x1, y1, visible)] straight segments in view k"""
        V, ed = self.creases()
        q = self.view(k, V)
        dm = self.depth_map(k)
        H, W = dm.shape
        out = []
        for i, j in ed:
            a, b = q[i], q[j]
            ln = math.hypot(b[0] - a[0], b[1] - a[1])
            if ln < 0.01: continue                         # an edge seen end-on
            n = max(2, int(ln / step))
            t = (np.arange(n) + 0.5) / n
            pts = a[None] + (b - a)[None] * t[:, None]
            px = np.clip((pts[:, 0] * PX).astype(int), 0, W - 1); py = np.clip((pts[:, 1] * PX).astype(int), 0, H - 1)
            seen = pts[:, 2] <= dm[py, px] + 0.04 + 1.5 / PX * abs(b[2] - a[2]) / max(ln, 1e-9)
            # runs of seen / unseen samples become segments
            start = 0
            for m_ in range(1, n + 1):
                if m_ == n or seen[m_] != seen[start]:
                    t0 = 0.0 if start == 0 else t[start] - 0.5 / n
                    t1 = 1.0 if m_ == n else t[m_ - 1] + 0.5 / n
                    p0 = a + (b - a) * t0; p1 = a + (b - a) * t1
                    out.append((p0[0], p0[1], p1[0], p1[1], bool(seen[start])))
                    start = m_
        return out

    # ---- joinery, each cut once
    def box3(self, k, x0, x1, y0, y1, d0, d1):
        """a cut seen from face k, as a box in the timber's own frame: (s0, s1, a0, a1, b0, b1)"""
        T1, T2 = self.T1, self.T2
        d1 = min(d1, T1 if k in (1, 3) else T2)
        if k == 1: return (x0, x1, T1 - d1, T1 - d0, T2 - y1, T2 - y0)
        if k == 2: return (x0, x1, y0, y1, T2 - d1, T2 - d0)
        if k == 3: return (x0, x1, d0, d1, y0, y1)
        if k == 4: return (x0, x1, T1 - y1, T1 - y0, d0, d1)
        if k == 'A': return (d0, d1, y0, y1, x0, x1)
        if k == 'B': return (self.len - d1, self.len - d0, y0, y1, T2 - x1, T2 - x0)

    def hole(self, k, r):
        """centre and diameter of a drilled hole, from the solid's own vertices round its rim"""
        q = self.view(k)
        m = (q[:, 0] > r['x0'] - 0.05) & (q[:, 0] < r['x1'] + 0.05) & (q[:, 1] > r['y0'] - 0.05) & (q[:, 1] < r['y1'] + 0.05)
        pts = q[m][:, :2]
        if len(pts) < 6: return (r['x0'] + r['x1']) / 2, (r['y0'] + r['y1']) / 2, max(r['x1'] - r['x0'], r['y1'] - r['y0'])
        cx, cy = (pts[:, 0].min() + pts[:, 0].max()) / 2, (pts[:, 1].min() + pts[:, 1].max()) / 2
        rad = np.hypot(pts[:, 0] - cx, pts[:, 1] - cy)
        return float(cx), float(cy), float(2 * np.median(rad))

    def sub_box(self, k, r, deeper):
        """the part of a cut deeper than 'deeper' (a mortise inside its housing), snapped"""
        sl, m = r['mask']
        dm = self.depth_map(k)[sl]
        inner = m & (dm > deeper + 0.05)
        if not inner.any(): return None
        ys, xs = np.nonzero(inner)
        x0, x1 = (sl[1].start + xs.min()) / PX, (sl[1].start + xs.max() + 1) / PX
        y0, y1 = (sl[0].start + ys.min()) / PX, (sl[0].start + ys.max() + 1) / PX
        fill = inner.sum() / ((xs.max() - xs.min() + 1) * (ys.max() - ys.min() + 1))
        d = dm[inner]
        thru = float(np.isinf(d).mean())
        fin = d[np.isfinite(d)]
        depth = self.snap(k, 2, float(np.median(fin)), reach=0.05) if fin.size and thru < 0.5 else math.inf
        return dict(x0=self.snap(k, 0, x0), x1=self.snap(k, 0, x1), y0=self.snap(k, 1, y0), y1=self.snap(k, 1, y1),
                    depth=depth, fill=float(fill))

    def slopes(self, box):
        """the angled planes inside a cut, as degrees to Face 1 (the cut's slope seen on Face 2) and to End A"""
        s0, s1, a0, a1, b0, b1 = box
        tri = self.p[self.f]
        c = tri.mean(1)
        inside = (c[:, 0] > s0 - 0.02) & (c[:, 0] < s1 + 0.02) & (c[:, 1] > a0 - 0.02) & (c[:, 1] < a1 + 0.02) \
                 & (c[:, 2] > b0 - 0.02) & (c[:, 2] < b1 + 0.02)
        n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        ar = np.linalg.norm(n, axis=1)
        out = {}
        for nn, a_ in zip(n[inside], ar[inside]):
            if a_ < 1e-9: continue
            nn = nn / a_
            if np.max(np.abs(nn)) > 0.999: continue               # square to the timber: not a slope
            ang = round(math.degrees(math.atan2(abs(nn[0]), math.hypot(nn[1], nn[2]))), 1)   # plane vs the timber's length
            out[ang] = out.get(ang, 0) + a_ / 2
        return [a for a, ar_ in sorted(out.items(), key=lambda kv: -kv[1]) if ar_ > 0.5]

    def curve(self, k, r):
        """a curved edge along most of the timber (an arched brace): its ends, its rise, and the radius of the
        circle through its points, read in view k"""
        q = self.view(k)
        V, ed = self.creases()
        qv = self.view(k, V)
        m = (qv[:, 0] > r['x0'] + 0.1) & (qv[:, 0] < r['x1'] - 0.1) & (qv[:, 1] > r['y0'] - 0.02) & (qv[:, 1] < r['y1'] + 0.02)
        pts = np.unique(np.round(qv[m][:, :2], 3), axis=0)
        info = dict(rise=r['y1'] - r['y0'])
        if len(pts) >= 5:
            x, y = pts[:, 0], pts[:, 1]
            A = np.c_[2 * x, 2 * y, np.ones_like(x)]
            sol, *_ = np.linalg.lstsq(A, x ** 2 + y ** 2, rcond=None)
            cx, cy = sol[0], sol[1]; rad = math.sqrt(max(sol[2] + cx ** 2 + cy ** 2, 0))
            info.update(radius=float(rad), centre=(float(cx), float(cy)))
        return info

    def features(self):
        """[dict(kind, faces, box (s0, s1, a0, a1, b0, b1), ...)]: mortises, housings, holes, notches, seats,
        each listed once however many faces show it; ends are read separately (end_features)"""
        if hasattr(self, '_features'): return self._features
        found = []
        for k in (1, 2, 3, 4):
            T = self.T1 if k in (1, 3) else self.T2
            for r in self.regions(k):
                ed = r['edge']
                if ed['A'] or ed['B']: continue                       # an end: tenons and end cuts
                w, h = r['x1'] - r['x0'], r['y1'] - r['y0']
                if r['px'] < 4: continue
                if 0.68 < r['fill'] < 0.83 and abs(w - h) < 0.2 and max(w, h) < 2.1:
                    cx, cy, dia = self.hole(k, r)
                    thru = r['through'] > 0.8
                    depth = math.inf if thru else (r['levels'][-1][0] if r['levels'] else T)
                    # a drilled hole that stops short is a counterbore for a screw head and its plug
                    found.append(dict(kind='Peg hole' if thru else 'Counterbore', faces=[k], face=k, cx=cx, cy=cy, dia=dia,
                                      thru=thru, depth=depth,
                                      box=self.box3(k, cx - dia / 2, cx + dia / 2, cy - dia / 2, cy + dia / 2, 0, depth)))
                    continue
                levels = [l for l, c in r['levels']]
                thru = r['through']
                deep = max(levels) if levels else 0
                if levels and deep < 1 / 16 and (thru < 0.05 or r['px'] / PX ** 2 < 2): continue   # a sliver under 1/16"
                open_edge = ed['top'] or ed['bottom']
                if open_edge:
                    sloped = not levels or (len(levels) > 2)
                    box = self.box3(k, r['x0'], r['x1'], r['y0'], r['y1'], 0, T if thru > 0.8 or not levels else deep)
                    long_ = (r['x1'] - r['x0']) > 0.5 * self.len
                    kind = 'Curve' if (sloped and long_) else ('Seat' if sloped else 'Notch')
                    f = dict(kind=kind, faces=[k], face=k, x0=r['x0'], x1=r['x1'], y0=r['y0'], y1=r['y1'],
                             depth=(math.inf if thru > 0.8 else (deep if levels else None)), sloped=sloped, box=box)
                    if kind == 'Curve': f.update(self.curve(k, r))
                    elif sloped: f['angles'] = self.slopes(box)
                    found.append(f)
                    continue
                shallow = min(levels) if levels else None
                inner = self.sub_box(k, r, shallow) if shallow is not None and (len(levels) > 1 or thru > 0.05) else None
                if shallow is not None and shallow <= 1.25 and inner is not None:
                    found.append(dict(kind='Housing', faces=[k], face=k, x0=r['x0'], x1=r['x1'], y0=r['y0'], y1=r['y1'],
                                      depth=shallow, rounded=r['fill'] < 0.97,
                                      box=self.box3(k, r['x0'], r['x1'], r['y0'], r['y1'], 0, shallow)))
                    found.append(dict(kind='Mortise', faces=[k], face=k, x0=inner['x0'], x1=inner['x1'], y0=inner['y0'], y1=inner['y1'],
                                      depth=inner['depth'], thru=math.isinf(inner['depth']), rounded=inner['fill'] < 0.97,
                                      box=self.box3(k, inner['x0'], inner['x1'], inner['y0'], inner['y1'], shallow, inner['depth'])))
                    continue
                depth = math.inf if thru > 0.8 else (deep if levels else T)
                kind = 'Housing' if depth <= 1.25 else 'Mortise'
                found.append(dict(kind=kind, faces=[k], face=k, x0=r['x0'], x1=r['x1'], y0=r['y0'], y1=r['y1'],
                                  depth=depth, thru=math.isinf(depth), rounded=r['fill'] < 0.97,
                                  box=self.box3(k, r['x0'], r['x1'], r['y0'], r['y1'], 0, depth)))
        # one cut seen from two faces (a through mortise, a hole drilled through, a notch open on two faces)
        # is one feature; a notch seen square from one face and sloped from another is a notch with angled walls
        same = lambda f, g: f['kind'] == g['kind'] or {f['kind'], g['kind']} <= {'Notch', 'Seat'}
        out = []
        for f in found:
            for g in out:
                if same(f, g) and overlap(g['box'], f['box']) > 0.5:
                    g['faces'] = sorted(set(g['faces'] + f['faces']), key=str)
                    if {f['kind'], g['kind']} == {'Notch', 'Seat'}:
                        g['angles'] = list(dict.fromkeys(g.get('angles', []) + f.get('angles', [])))   # biggest plane first
                        if f['kind'] == 'Notch':
                            g.update(kind='Notch', depth=f['depth'],
                                     box=tuple(min(g['box'][i], f['box'][i]) if i % 2 == 0 else max(g['box'][i], f['box'][i]) for i in range(6)))
                    break
            else: out.append(f)
        for f in out:                                    # angled walls on a notch: a dovetail housing
            if f['kind'] == 'Notch':
                f['angles'] = f.get('angles') or self.slopes(f['box'])
                if any(5 < a < 85 for a in f['angles']) and (f['box'][1] - f['box'][0]) < 12: f['kind'] = 'Dovetail housing'
        self._features = out
        return out

    def end_features(self):
        """per end: 'Square' (cut square, nothing on it), 'Tenon' (a flat end face smaller than the section, with
        a shoulder behind it) or 'Shaped' (an angled or stepped end, read from the side views); plus the holes
        drilled through whatever is left at that end"""
        if hasattr(self, '_ends'): return self._ends
        out = {}
        for end in ('A', 'B'):
            dm = self.depth_map(end)
            regs = self.regions(end)
            info = dict(end=end, kind='Square', holes=[])
            if regs:
                core = dm <= TOL
                big = core.sum() / core.size > 0.05
                if core.any() and core.mean() < 0.97 and big:
                    ys, xs = np.nonzero(core)
                    x0, x1 = xs.min() / PX, (xs.max() + 1) / PX
                    y0, y1 = ys.min() / PX, (ys.max() + 1) / PX
                    fill = core.sum() / ((xs.max() - xs.min() + 1) * (ys.max() - ys.min() + 1))
                    lv = sorted({l for r in regs for l, c in r['levels']})
                    flat = len(lv) == 1 and all(r['through'] < 0.05 for r in regs)
                    c = (self.snap(end, 0, x0), self.snap(end, 0, x1), self.snap(end, 1, y0), self.snap(end, 1, y1))
                    flat = flat and (c[1] - c[0]) >= 0.5 and (c[3] - c[2]) >= 0.5
                    open_sides = sum((c[0] > 0.02, c[1] < self.T2 - 0.02, c[2] > 0.02, c[3] < self.T1 - 0.02))
                    if flat and core.mean() > 0.6 and open_sides <= 1:
                        # most of the end stands full, cut back on one side: a step (a lap into a housing), not a
                        # tenon; a tenon is cut back on three or four sides, however little (a dovetail's 1/16")
                        steps = [(r['x0'], r['x1'], r['y0'], r['y1'], r['levels'][0][0]) for r in regs if r['levels']]
                        info.update(kind='Stepped', steps=steps, length=lv[0])
                    else:
                        info.update(kind='Tenon' if flat else 'Shaped', core=c, rounded=fill < 0.97,
                                    length=lv[0] if flat else (max(lv) if lv else None))
                        if flat: info['dovetail'] = self.tapered(end, c, lv[0])
                else:
                    info.update(kind='Shaped')
                if info['kind'] == 'Shaped': info['section'] = self.end_section(end)
            out[end] = info
        # holes through the end zones, seen from the long faces (they sit inside the end regions there)
        for k in (1, 2, 3, 4):
            dm = self.depth_map(k)
            for r in self.regions(k):
                if not (r['edge']['A'] or r['edge']['B']): continue
                sl, m = r['mask']
                holes = m & np.isinf(dm[sl])
                lab, n = ndimage.label(holes)
                for i, s2 in enumerate(ndimage.find_objects(lab), 1):
                    hm = lab[s2] == i
                    h, w = hm.shape
                    if not (0.68 < hm.sum() / (h * w) < 0.83 and abs(h - w) <= 3 and max(h, w) < 2.1 * PX): continue
                    x0 = (sl[1].start + s2[1].start) / PX; x1 = x0 + w / PX
                    y0 = (sl[0].start + s2[0].start) / PX; y1 = y0 + h / PX
                    cx, cy, dia = self.hole(k, dict(x0=x0, x1=x1, y0=y0, y1=y1))
                    T = self.T1 if k in (1, 3) else self.T2
                    box = self.box3(k, cx - dia / 2, cx + dia / 2, cy - dia / 2, cy + dia / 2, 0, T)
                    end = 'A' if r['edge']['A'] else 'B'
                    hs = out[end]['holes']
                    if any(overlap(h_['box'], box) > 0.5 for h_ in hs):
                        for h_ in hs:
                            if overlap(h_['box'], box) > 0.5: h_['faces'] = sorted(set(h_['faces'] + [k]), key=str)
                        continue
                    hs.append(dict(kind='Peg hole', faces=[k], face=k, cx=cx, cy=cy, dia=dia, thru=True, depth=math.inf, box=box))
        # a hole another face sees in the open is already in the body's list: one hole, more faces
        body = [f for f in self.features() if f['kind'] in ('Peg hole', 'Counterbore')]
        for info in out.values():
            keep = []
            for h in info['holes']:
                twin = next((f for f in body if overlap(f['box'], h['box']) > 0.5), None)
                if twin: twin['faces'] = sorted(set(twin['faces'] + h['faces']), key=str)
                else: keep.append(h)
            info['holes'] = keep
        self._ends = out
        return out

    def end_section(self, end):
        """a cut square across the timber through the middle of an angled end's tenon zone: segments in the end
        view's (x, y), and the distance from the end it was taken at"""
        dm = self.depth_map(end)
        fin = np.isfinite(dm)
        s_first = s_sh = None
        for s in np.arange(0.1, 24.0, 0.1):
            a = (fin & (dm <= s)).mean()
            if s_first is None and a > 0.04: s_first = s
            if a > 0.8: s_sh = s; break
        if s_first is None: return None
        s_sh = s_sh or min(24.0, self.len / 2)
        sc = s_first + 0.5 * (s_sh - s_first)
        s_at = sc if end == 'A' else self.len - sc
        tri = self.p[self.f]
        segs = []
        for t in tri:
            d = t[:, 0] - s_at
            if (d > 0).all() or (d < 0).all(): continue
            pts = []
            for i, j in ((0, 1), (1, 2), (2, 0)):
                if (d[i] > 0) != (d[j] > 0) and abs(d[i] - d[j]) > 1e-12:
                    u = d[i] / (d[i] - d[j]); pts.append(t[i] + (t[j] - t[i]) * u)
            if len(pts) == 2:
                q = self.view(end, np.array(pts))
                segs.append((q[0][0], q[0][1], q[1][0], q[1][1]))
        return dict(at=sc, segs=segs)

    def tapered(self, end, core, length):
        """a tenon wider at its end than at its shoulder (a dovetail): the flare per side, seen from Faces 1-4"""
        flare = 0.0
        for k in (1, 2):
            dm = self.depth_map(k)
            H, W = dm.shape
            T = self.T1 if k == 1 else self.T2
            col = lambda s: np.isfinite(dm[:, min(max(int(s * PX), 0), W - 1)]).sum() / PX   # material across, at s
            if end == 'A': at_end, at_sh = col(0.06), col(length - 0.06)
            else:          at_end, at_sh = col(self.len - 0.06), col(self.len - length + 0.06)
            flare = max(flare, (at_end - at_sh) / 2)
        return round(flare, 3) if flare > 0.06 else 0.0

    def tenon_box(self, info):
        """the tenon itself, as a box in the timber's frame"""
        x0, x1, y0, y1 = info['core']
        L = info['length'] or 0
        if info['end'] == 'A': return (0, L, y0, y1, x0, x1)
        return (self.len - L, self.len, y0, y1, self.T2 - x1, self.T2 - x0)

    def to_local(self, v):
        return v @ self.R.T - self.origin

    def mates(self, others, pins=()):
        """what fits each cut: the other timbers inside a mortise, housing or notch, the timber a tenon enters,
        the peg through a hole. Fills feature['mates'] (production numbers) and feature['peg'] (dia, length)."""
        feats = self.features() + [h for e in self.end_features().values() for h in e['holes']]
        loc = [(o, self.to_local(o['v'])) for o in others if o is not self.e]
        for f in feats:
            s0, s1, a0, a1, b0, b1 = f['box']
            got = []
            for o, q in loc:
                inside = ((q[:, 0] > s0 - 0.02) & (q[:, 0] < s1 + 0.02) & (q[:, 1] > a0 - 0.02) & (q[:, 1] < a1 + 0.02)
                          & (q[:, 2] > b0 - 0.02) & (q[:, 2] < b1 + 0.02))
                if inside.sum() >= 4 and f['kind'] != 'Peg hole': got.append(str(o['pn']))
            f['mates'] = sorted(set(got), key=lambda s: (len(s), s))
            if f['kind'] == 'Peg hole':
                c = np.array([(s0 + s1) / 2, (a0 + a1) / 2, (b0 + b1) / 2])
                best = None
                for pc, ax, ln, dia in pins:
                    pl = self.to_local(pc[None])[0]; axl = ax @ self.R.T
                    d = c - pl; r_ = np.linalg.norm(d - (d @ axl) * axl)
                    if r_ < 0.3 and (best is None or r_ < best[0]): best = (r_, dia, ln)
                f['peg'] = (best[1], best[2]) if best else None
        for end, info in self.end_features().items():
            got = []
            if info['kind'] == 'Tenon':                # the timber whose mortise walls hug the tenon
                s0, s1, a0, a1, b0, b1 = self.tenon_box(info)
                for o, q in loc:
                    inside = ((q[:, 0] > s0 - 0.02) & (q[:, 0] < s1 + 0.02) & (q[:, 1] > a0 - 0.02) & (q[:, 1] < a1 + 0.02)
                              & (q[:, 2] > b0 - 0.02) & (q[:, 2] < b1 + 0.02))
                    if inside.sum() >= 4: got.append(str(o['pn']))
            else:                                      # whatever this end bears on or runs into
                zone = (-0.05, 3) if end == 'A' else (self.len - 3, self.len + 0.05)
                for o, q in loc:
                    near = (q[:, 0] > zone[0]) & (q[:, 0] < zone[1]) & (q[:, 1] > -0.05) & (q[:, 1] < self.T1 + 0.05) \
                           & (q[:, 2] > -0.05) & (q[:, 2] < self.T2 + 0.05)
                    if near.sum() >= 4: got.append(str(o['pn']))
            info['mates'] = sorted(set(got), key=lambda s: (len(s), s))
        return feats

    # ---- the cut regions seen from one face
    def regions(self, k):
        dm = self.depth_map(k)
        H, W = dm.shape
        mask = dm > TOL
        lab, n = ndimage.label(mask)
        out = []
        for i, sl in enumerate(ndimage.find_objects(lab), 1):
            m = lab[sl] == i
            ys, xs = sl
            d = dm[sl][m]
            fin = d[np.isfinite(d)]
            x0, x1 = xs.start / PX, xs.stop / PX
            y0, y1 = ys.start / PX, ys.stop / PX
            r = dict(face=k, px=int(m.sum()), x0=self.snap(k, 0, x0), x1=self.snap(k, 0, x1),
                     y0=self.snap(k, 1, y0), y1=self.snap(k, 1, y1),
                     fill=float(m.sum()) / (m.shape[0] * m.shape[1]),
                     through=float(np.isinf(d).mean()),
                     edge=dict(A=xs.start <= 1, B=xs.stop >= W - 1, bottom=ys.start <= 1, top=ys.stop >= H - 1),
                     mask=(sl, m))
            levels = []
            if fin.size:
                vals, counts = np.unique(np.round(fin, 2), return_counts=True)
                for val, cnt in sorted(zip(vals, counts), key=lambda vc: -vc[1]):
                    if cnt < 0.04 * fin.size: break
                    sv = self.snap(k, 2, val, reach=0.03)
                    if all(abs(sv - l_) > 0.02 for l_, _ in levels): levels.append((sv, int(cnt)))
            r['levels'] = sorted(levels)
            out.append(r)
        return out
