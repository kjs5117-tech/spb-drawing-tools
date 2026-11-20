"""Hidden-line drawings of part of the frame: orthographic, optionally cut to a slab (a section), with every edge
of every solid sorted into what the eye sees and what lies behind or inside something (drawn dashed), and the
faces the cut passes through (drawn in section). Model inches; the view is set by three axes: screen x, screen y,
and depth (away from the viewer)."""
import math
import numpy as np
from matplotlib.path import Path as MPath

def clip_poly(poly, sign, lim):
    """Sutherland-Hodgman: keep the part of a polygon where sign * (d - lim) >= 0 (d = third coordinate)"""
    out = []
    n = len(poly)
    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]
        fa, fb = sign * (a[2] - lim), sign * (b[2] - lim)
        if fa >= 0: out.append(a)
        if (fa >= 0) != (fb >= 0):
            t = fa / (fa - fb)
            out.append(a + (b - a) * t)
    return out

class Scene:
    def __init__(self, parts, axes, slab=None, px=12, edge_deg=20):
        """parts: [dict(v world (n,3), f (m,3), ...)]; axes: (ex, ey, ed) unit vectors; slab: (dmin, dmax) along
        ed to keep, or None for the whole of every part; px: depth-buffer pixels per model inch"""
        self.parts = parts
        self.R = np.array(axes, float)
        self.slab = slab
        self.px = px
        self.edge_deg = edge_deg
        self._build()

    # ---- geometry in view coordinates, cut to the slab
    def _build(self):
        R, slab = self.R, self.slab
        tris, owner = [], []
        self.vq = []
        for i, p in enumerate(self.parts):
            q = p['v'] @ R.T
            self.vq.append(q)
            t = q[p['f']]
            if slab:
                d = t[:, :, 2]
                inside = (d >= slab[0]).all(1) & (d <= slab[1]).all(1)
                out = (d < slab[0]).all(1) | (d > slab[1]).all(1)
                if inside.any(): tris.append(t[inside]); owner.append(np.full(inside.sum(), i))
                for tt in t[~inside & ~out]:
                    poly = clip_poly(list(tt), 1, slab[0])
                    if len(poly) >= 3: poly = clip_poly(poly, -1, slab[1])
                    for k in range(1, len(poly) - 1):
                        tris.append(np.array([[poly[0], poly[k], poly[k + 1]]])); owner.append(np.array([i]))
            else:
                tris.append(t); owner.append(np.full(len(t), i))
        self.tri = np.concatenate(tris) if tris else np.zeros((0, 3, 3))
        self.owner = np.concatenate(owner) if owner else np.zeros(0, int)
        allq = self.tri.reshape(-1, 3)
        self.lo = allq[:, :2].min(0) - 1.0
        self.hi = allq[:, :2].max(0) + 1.0
        self.W = int(math.ceil((self.hi[0] - self.lo[0]) * self.px))
        self.H = int(math.ceil((self.hi[1] - self.lo[1]) * self.px))
        self.sections = self._sections()
        self._zbuffer()

    def to_px(self, x, y):
        return (np.asarray(x) - self.lo[0]) * self.px, (np.asarray(y) - self.lo[1]) * self.px

    def _zbuffer(self):
        W, H, px = self.W, self.H, self.px
        z = np.full((H, W), np.inf, np.float32)
        ids = np.full((H, W), -1, np.int32)
        for t, o in zip(self.tri, self.owner):
            (x0, y0, d0), (x1, y1, d1), (x2, y2, d2) = t
            X0, Y0 = (x0 - self.lo[0]) * px, (y0 - self.lo[1]) * px
            X1, Y1 = (x1 - self.lo[0]) * px, (y1 - self.lo[1]) * px
            X2, Y2 = (x2 - self.lo[0]) * px, (y2 - self.lo[1]) * px
            den = (Y1 - Y2) * (X0 - X2) + (X2 - X1) * (Y0 - Y2)
            if abs(den) < 1e-9: continue
            i0 = max(int(math.floor(min(X0, X1, X2))), 0); i1 = min(int(math.ceil(max(X0, X1, X2))) + 1, W)
            j0 = max(int(math.floor(min(Y0, Y1, Y2))), 0); j1 = min(int(math.ceil(max(Y0, Y1, Y2))) + 1, H)
            if i1 <= i0 or j1 <= j0: continue
            gx, gy = np.meshgrid(np.arange(i0, i1) + 0.5, np.arange(j0, j1) + 0.5)
            l0 = ((Y1 - Y2) * (gx - X2) + (X2 - X1) * (gy - Y2)) / den
            l1 = ((Y2 - Y0) * (gx - X2) + (X0 - X2) * (gy - Y2)) / den
            l2 = 1 - l0 - l1
            ins = (l0 >= -1e-6) & (l1 >= -1e-6) & (l2 >= -1e-6)
            if not ins.any(): continue
            d = (l0 * d0 + l1 * d1 + l2 * d2).astype(np.float32)
            sub = z[j0:j1, i0:i1]; sid = ids[j0:j1, i0:i1]
            better = ins & (d < sub)
            sub[better] = d[better]; sid[better] = o
        # the cut faces stand in front of whatever is inside the cut timber
        if self.slab:
            for i, polys in self.sections:
                for poly in polys:
                    P = np.asarray(poly.exterior.coords)
                    X, Y = self.to_px(P[:, 0], P[:, 1])
                    i0, i1 = max(int(X.min()), 0), min(int(math.ceil(X.max())) + 1, W)
                    j0, j1 = max(int(Y.min()), 0), min(int(math.ceil(Y.max())) + 1, H)
                    if i1 <= i0 or j1 <= j0: continue
                    m = self.mask(poly, i0, i1, j0, j1)
                    sub = z[j0:j1, i0:i1]; sid = ids[j0:j1, i0:i1]
                    better = m & (self.slab[0] < sub)
                    sub[better] = self.slab[0]; sid[better] = i
        self.z, self.ids = z, ids

    def _sections(self):
        """[(part index, [shapely Polygon])]: where the front of the slab cuts through a part, holes kept (a
        mortise or peg hole the cut passes through). trimesh's section works on merged vertices, so the loops
        close; loops are combined even-odd."""
        if not self.slab: return []
        import trimesh
        from shapely.geometry import Polygon
        out = []
        d0 = self.slab[0]
        ed = self.R[2]
        for i, p in enumerate(self.parts):
            q = self.vq[i]
            if not (q[:, 2].min() < d0 < q[:, 2].max()): continue
            m = trimesh.Trimesh(p['v'], p['f'], process=True)
            try: sec = m.section(plane_normal=ed, plane_origin=ed * d0)
            except Exception: sec = None
            if sec is None: continue
            region = None
            for loop in sec.discrete:
                if len(loop) < 3: continue
                pg = Polygon(loop @ self.R[:2].T).buffer(0)
                if pg.is_empty or pg.area < 0.005: continue
                region = pg if region is None else region.symmetric_difference(pg)
            if region is None or region.is_empty: continue
            polys = [g for g in getattr(region, 'geoms', [region]) if g.geom_type == 'Polygon' and g.area > 0.05]
            if polys: out.append((i, polys))
        return out

    def mask(self, poly, i0, i1, j0, j1):
        """pixels of a shapely polygon (holes left out) in the buffer window [j0:j1, i0:i1]"""
        gx, gy = np.meshgrid(np.arange(i0, i1) + 0.5, np.arange(j0, j1) + 0.5)
        pts = np.c_[gx.ravel(), gy.ravel()]
        def inside(ring):
            P = np.asarray(ring.coords)
            X, Y = self.to_px(P[:, 0], P[:, 1])
            return MPath(np.c_[X, Y]).contains_points(pts)
        m = inside(poly.exterior)
        for h in poly.interiors: m &= ~inside(h)
        return m.reshape(gx.shape)

    # ---- edges: creases and silhouettes, sorted into seen and hidden
    def edges(self, step=1 / 16, tol=0.06):
        """[(part index, x0, y0, x1, y1, seen)] in model inches on the view plane"""
        import trimesh
        out = []
        view = self.R[2]
        for i, p in enumerate(self.parts):
            m = trimesh.Trimesh(p['v'], p['f'], process=True)
            if len(m.faces) == 0: continue
            adj = m.face_adjacency
            ang = m.face_adjacency_angles
            fn = m.face_normals
            s1, s2 = fn[adj[:, 0]] @ view, fn[adj[:, 1]] @ view
            # a silhouette is where the surface turns from facing us to facing away; a flat face seen exactly
            # edge-on only flickers in sign, and its triangles' seams are not edges
            pick = (ang > math.radians(self.edge_deg)) | (((s1 * s2) < 0) & (np.minimum(np.abs(s1), np.abs(s2)) > 2e-3))
            # a rounded edge (a tenon's or a mortise's routed corner) turns in small facets, each under the crease
            # angle: its outline is where a face seen edge-on meets the first facet that turns toward us
            a1, a2 = np.abs(s1), np.abs(s2)
            pick |= (np.minimum(a1, a2) < 0.02) & (np.maximum(a1, a2) > 0.05)
            ed = m.face_adjacency_edges[pick]
            q = m.vertices @ self.R.T
            for a_, b_ in ed:
                a, b = q[a_], q[b_]
                if self.slab:                                   # keep the part of the edge inside the slab
                    da, db = a[2], b[2]
                    t0, t1 = 0.0, 1.0
                    for sign, lim in ((1, self.slab[0]), (-1, self.slab[1])):
                        fa, fb = sign * (da - lim), sign * (db - lim)
                        if fa < 0 and fb < 0: t0, t1 = 1, 0; break
                        if fa < 0: t0 = max(t0, fa / (fa - fb))
                        if fb < 0: t1 = min(t1, fa / (fa - fb))
                    if t1 <= t0: continue
                    a, b = a + (b - a) * t0, a + (b - a) * t1
                out.append((i, a, b))
        if not out: return []
        # sample every edge against the depth buffer
        res = []
        A = np.array([a for _, a, _ in out]); B = np.array([b for _, _, b in out])
        L = np.hypot(B[:, 0] - A[:, 0], B[:, 1] - A[:, 1])
        n = np.maximum(2, (L / step).astype(int))
        for (i, a, b), ln, k in zip(out, L, n):
            if ln < 0.02: continue
            t = (np.arange(k) + 0.5) / k
            pts = a[None] + (b - a)[None] * t[:, None]
            X, Y = self.to_px(pts[:, 0], pts[:, 1])
            Xi = np.clip(X.astype(int), 0, self.W - 1); Yi = np.clip(Y.astype(int), 0, self.H - 1)
            slope = abs(b[2] - a[2]) / max(ln, 1e-9)
            # seen when nothing in the depth buffer stands in front (allow the pixel's own spread)
            zz = self.z[Yi, Xi]
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                zz = np.maximum(zz, self.z[np.clip(Yi + dy, 0, self.H - 1), np.clip(Xi + dx, 0, self.W - 1)])
            seen = pts[:, 2] <= zz + tol + slope * 1.5 / self.px
            start = 0
            for j in range(1, k + 1):
                if j == k or seen[j] != seen[start]:
                    u0 = 0.0 if start == 0 else t[start] - 0.5 / k
                    u1 = 1.0 if j == k else t[j - 1] + 0.5 / k
                    p0 = a + (b - a) * u0; p1 = a + (b - a) * u1
                    res.append((i, p0[0], p0[1], p1[0], p1[1], bool(seen[start])))
                    start = j
        # a hidden line lying on a seen one is the same line, drawn once
        key = lambda x, y: (round(x * 8), round(y * 8))
        seen_keys = set()
        for i, x0, y0, x1, y1, s in res:
            if not s: continue
            for u in np.linspace(0, 1, max(2, int(math.hypot(x1 - x0, y1 - y0) * 8) + 1)):
                seen_keys.add(key(x0 + (x1 - x0) * u, y0 + (y1 - y0) * u))
        final = []
        for r in res:
            i, x0, y0, x1, y1, s = r
            if not s:
                mids = [key(x0 + (x1 - x0) * u, y0 + (y1 - y0) * u) for u in (0.25, 0.5, 0.75)]
                if sum(m in seen_keys for m in mids) >= 2: continue
            final.append(r)
        return final

def poly_path(poly):
    """a shapely polygon as a matplotlib path, holes cut out (exterior counter-clockwise, holes clockwise)"""
    from shapely.geometry.polygon import orient
    poly = orient(poly, 1.0)
    verts, codes = [], []
    for ring in [poly.exterior, *poly.interiors]:
        P = np.asarray(ring.coords)
        verts += list(P); codes += [MPath.MOVETO] + [MPath.LINETO] * (len(P) - 2) + [MPath.CLOSEPOLY]
    return MPath(np.array(verts), codes)
