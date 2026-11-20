"""Software hidden-line renderer for labelled axonometric / elevation views.
All units inches. Z up.

Drawn, not painted (Kayle chose this look 2026-10-26: "the color one is perfect"). Each species gets three
flat tones (top, and the two sides as the view sees them) and hairline grain from a growth-ring model
around each timber's heart: long faces show grain, cut ends show rings, and both meet at the corners.
Species must read apart in colour and in black and white: pale woods get faint, open grain; darker woods
deeper tones and tighter, stronger grain. The pen style (black and white, all vector) is View.pen()."""
import numpy as np, math

# tones (top, left-facing side, right-facing side); grain colour, its strength, drawn ring spacing (in).
# White Pine and Doug Fir are the ones Kayle approved on Kinter; the rest follow the same recipe.
SPECIES = {
    'White Pine':   dict(top=(0.933, 0.898, 0.816), left=(0.886, 0.835, 0.733), right=(0.816, 0.753, 0.635),
                         grain=(0.529, 0.443, 0.318), alpha=0.38, ring=0.75, tag='#FBF4E2'),
    'Doug Fir':     dict(top=(0.855, 0.722, 0.565), left=(0.784, 0.620, 0.447), right=(0.698, 0.533, 0.373),
                         grain=(0.361, 0.208, 0.106), alpha=0.46, ring=0.55, tag='#F5E4D2'),
    'White Oak':    dict(top=(0.871, 0.812, 0.702), left=(0.800, 0.729, 0.604), right=(0.714, 0.639, 0.514),
                         grain=(0.369, 0.302, 0.208), alpha=0.48, ring=0.45),
    'Red Oak':      dict(top=(0.882, 0.776, 0.675), left=(0.816, 0.686, 0.573), right=(0.729, 0.596, 0.486),
                         grain=(0.420, 0.255, 0.173), alpha=0.48, ring=0.45),
    'Hemlock':      dict(top=(0.906, 0.859, 0.776), left=(0.851, 0.788, 0.686), right=(0.776, 0.702, 0.588),
                         grain=(0.475, 0.384, 0.278), alpha=0.42, ring=0.62),
    'Spruce':       dict(top=(0.937, 0.922, 0.863), left=(0.886, 0.863, 0.792), right=(0.812, 0.784, 0.702),
                         grain=(0.533, 0.486, 0.396), alpha=0.36, ring=0.78),
    'Cedar':        dict(top=(0.843, 0.659, 0.545), left=(0.773, 0.573, 0.455), right=(0.690, 0.494, 0.384),
                         grain=(0.388, 0.212, 0.141), alpha=0.48, ring=0.50),
    'Yellow Cedar': dict(top=(0.937, 0.878, 0.733), left=(0.886, 0.812, 0.647), right=(0.816, 0.733, 0.561),
                         grain=(0.529, 0.431, 0.267), alpha=0.40, ring=0.55),
    'Larch':        dict(top=(0.867, 0.702, 0.553), left=(0.796, 0.604, 0.443), right=(0.710, 0.518, 0.369),
                         grain=(0.373, 0.204, 0.110), alpha=0.50, ring=0.40),
    'Cypress':      dict(top=(0.906, 0.831, 0.710), left=(0.847, 0.753, 0.616), right=(0.765, 0.667, 0.525),
                         grain=(0.467, 0.353, 0.231), alpha=0.44, ring=0.50),
    'Timber':       dict(top=(0.902, 0.851, 0.757), left=(0.843, 0.776, 0.667), right=(0.765, 0.694, 0.576),
                         grain=(0.459, 0.373, 0.267), alpha=0.42, ring=0.60),
}
GREY = dict(top=(0.929, 0.925, 0.910), left=(0.882, 0.878, 0.863), right=(0.827, 0.824, 0.808))
ALIASES = (('white pine', 'White Pine'), ('ewp', 'White Pine'), ('pine', 'White Pine'), ('douglas', 'Doug Fir'),
           ('doug', 'Doug Fir'), ('fir', 'Doug Fir'), ('red oak', 'Red Oak'), ('oak', 'White Oak'),
           ('hemlock', 'Hemlock'), ('spruce', 'Spruce'), ('yellow cedar', 'Yellow Cedar'), ('alaska', 'Yellow Cedar'),
           ('cedar', 'Cedar'), ('larch', 'Larch'), ('tamarack', 'Larch'), ('cypress', 'Cypress'))

def palette(mat):
    """the drawing palette for a cadwork material name ('Doug Fir', 'DF', 'Eastern White Pine'...)"""
    m = (mat or '').lower()
    if m == 'df' or m.startswith('df '): return SPECIES['Doug Fir']
    for key, name in ALIASES:
        if key in m: return SPECIES[name]
    return SPECIES.get(mat, SPECIES['Timber'])

def swatch(mat):
    return palette(mat)['left']                          # the plan and the key use the middle tone

def lightness(mat):
    r, g, b = palette(mat)['top']
    return 0.2126 * r + 0.7152 * g + 0.0722 * b
LINE_HALF_PX = 0.55                                      # grain hairline, half width in image pixels
TONE_PT = (3.2, 2.4, 1.7)                                # pen: tone spacing (pt) on the darker woods, top / lit side / shaded side
PEN_RING = {'light': (1.0, 1.6), 'dark': (0.55, 1.2)}    # pen: ring spacing (in), closest rings drawn (pt)

def view_matrix(azim_deg, elev_deg):
    """Orthographic camera: azim = direction camera looks FROM, measured from +X toward +Y; elev above horizon."""
    a, e = math.radians(azim_deg), math.radians(elev_deg)
    cam = np.array([math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)])  # unit vector to camera
    up = np.array([0, 0, 1.0])
    right = np.cross(up, cam); right /= np.linalg.norm(right)
    vup = np.cross(cam, right)
    return np.array([right, vup, cam])   # rows: screen x, screen y, depth (toward camera)

def fit_scale(els, azim, elev, w_in, h_in, dpi=300, margin=12):
    """pixels per model inch so the view fills w_in x h_in printed inches at dpi"""
    pts = np.concatenate([e['v'] for e in els]) @ view_matrix(azim, elev).T
    return min(w_in * dpi / (np.ptp(pts[:, 0]) + 2 * margin), h_in * dpi / (np.ptp(pts[:, 1]) + 2 * margin))

def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)

_WOOD = {}
def wood_frame(e):
    """the timber's own axes and its heart (pith) line, seeded by the element so every piece differs"""
    if e['id'] in _WOOD: return _WOOD[e['id']]
    v = e['v']; c = v.mean(0)
    _, _, vt = np.linalg.svd(v - c, full_matrices=False)
    a, b, cc = vt
    pb, pc = (v - c) @ b, (v - c) @ cc
    db, dc = np.ptp(pb), np.ptp(pc)
    mid = c + b * (pb.max() + pb.min()) / 2 + cc * (pc.max() + pc.min()) / 2
    rng = np.random.default_rng(e['id'])
    if min(db, dc) >= 5.5:      # boxed heart: the pith near the middle
        pith = mid + b * rng.uniform(-0.12, 0.12) * db + cc * rng.uniform(-0.12, 0.12) * dc
    else:                       # sawn from a bigger log: the heart lies outside the piece
        t = rng.uniform(0, 2 * np.pi)
        pith = mid + (b * np.cos(t) + cc * np.sin(t)) * (max(db, dc) / 2 + rng.uniform(8, 18))
    tilt, tt = rng.uniform(0.002, 0.006), rng.uniform(0, 2 * np.pi)     # a little run-out, so lines wander
    axis = a + tilt * (b * np.cos(tt) + cc * np.sin(tt)); axis /= np.linalg.norm(axis)
    b2 = np.cross(axis, cc); b2 /= np.linalg.norm(b2); c2 = np.cross(axis, b2)
    wf = dict(axis=axis, pith=pith, b2=b2, c2=c2,
              waves=(rng.uniform(60, 110), rng.uniform(0, 6.3), rng.uniform(25, 40), rng.uniform(0, 6.3),
                     rng.uniform(0, 6.3), rng.uniform(0, 6.3)))
    _WOOD[e['id']] = wf
    return wf

def ring_phase(P, wf, spacing):
    """growth-ring number at world points P (fraction = between rings), its rate per inch of radius,
    and the outward direction across the rings"""
    d = P - wf['pith']; s = d @ wf['axis']
    q = d - np.outer(s, wf['axis']); r = np.linalg.norm(q, axis=1)
    L1, p1, L2, p2, p3, p4 = wf['waves']
    ang = np.arctan2(q @ wf['c2'], q @ wf['b2'])
    # gentle wander along the length, slightly oval rings
    r2 = r + 0.12 * np.sin(2 * np.pi * s / L1 + p1) + 0.03 * np.sin(2 * np.pi * s / L2 + p2) \
           + 0.04 * r * np.sin(2 * ang + p3)
    u = r2 / spacing
    phi = u + 0.25 * np.sin(1.7 * u + p4)                 # uneven ring widths, as real growth is
    rate = (1 + 0.425 * np.cos(1.7 * u + p4)) / spacing
    return phi, rate, q / np.maximum(r, 1e-6)[:, None]

class View:
    def __init__(self, els, azim, elev, px_per_in=6.0, margin=12, focus=None):
        """focus: indexes into els to frame the view on (a step that adds pieces to one end of a big frame);
        the rest is still drawn where it falls inside"""
        self.els = els
        self.M = view_matrix(azim, elev)
        pts = np.concatenate([els[i]['v'] for i in (focus if focus else range(len(els)))]) @ self.M.T
        lo, hi = pts.min(0), pts.max(0)
        self.lo, self.hi = lo, hi
        self.s = px_per_in
        self.W = int((hi[0] - lo[0] + 2 * margin) * px_per_in) + 1
        self.H = int((hi[1] - lo[1] + 2 * margin) * px_per_in) + 1
        self.margin = margin
        self.render()

    def proj(self, v):
        p = v @ self.M.T
        x = (p[:, 0] - self.lo[0] + self.margin) * self.s
        y = (self.hi[1] - p[:, 1] + self.margin) * self.s      # image y down
        return np.c_[x, y, p[:, 2]]

    def render(self):
        """z-buffer: depth, element id and the world normal (turned toward the camera) per pixel"""
        W, H = self.W, self.H
        cam = self.M[2]
        zb = np.full((H, W), -1e9); idb = np.full((H, W), -1, np.int32); nb = np.zeros((H, W, 3), np.float32)
        for k, e in enumerate(self.els):
            P = self.proj(e['v']); F = e['f']
            tri = P[F]                                        # (n,3,3)
            n = np.cross(e['v'][F[:, 1]] - e['v'][F[:, 0]], e['v'][F[:, 2]] - e['v'][F[:, 0]])
            nl = np.linalg.norm(n, axis=1); nl[nl == 0] = 1; n /= nl[:, None]
            n[(n @ cam) < 0] *= -1
            for t in range(len(F)):
                (x0, y0, z0), (x1, y1, z1), (x2, y2, z2) = tri[t]
                xmin, xmax = int(max(0, math.floor(min(x0, x1, x2)))), int(min(W - 1, math.ceil(max(x0, x1, x2))))
                ymin, ymax = int(max(0, math.floor(min(y0, y1, y2)))), int(min(H - 1, math.ceil(max(y0, y1, y2))))
                if xmin > xmax or ymin > ymax: continue
                det = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
                if abs(det) < 1e-9: continue
                xs, ys = np.meshgrid(np.arange(xmin, xmax + 1) + 0.5, np.arange(ymin, ymax + 1) + 0.5)
                w1 = ((xs - x0) * (y2 - y0) - (x2 - x0) * (ys - y0)) / det
                w2 = ((x1 - x0) * (ys - y0) - (xs - x0) * (y1 - y0)) / det
                w0 = 1 - w1 - w2
                m = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6)
                if not m.any(): continue
                z = w0 * z0 + w1 * z1 + w2 * z2
                sub = zb[ymin:ymax + 1, xmin:xmax + 1]
                upd = m & (z > sub)
                sub[upd] = z[upd]
                idb[ymin:ymax + 1, xmin:xmax + 1][upd] = k
                nb[ymin:ymax + 1, xmin:xmax + 1][upd] = n[t]
        self.zb, self.idb, self.nb = zb, idb, nb

    def groups(self):
        """(k, ys, xs): the visible pixels of each element, from one sort of the id buffer"""
        order = np.argsort(self.idb, axis=None, kind='stable'); ids = self.idb.ravel()[order]
        cuts = np.searchsorted(ids, np.arange(len(self.els) + 1))
        for k in range(len(self.els)):
            flat = order[cuts[k]:cuts[k + 1]]
            if len(flat): yield (k, *np.divmod(flat, self.W))

    def facing(self, n):
        """weights: facing up, facing down (the shadow side), facing screen-right"""
        return smooth(0.35, 0.7, n[:, 2]), smooth(0.35, 0.7, -n[:, 2]), smooth(-0.3, 0.3, n @ self.M[0])

    def rings(self, e, xs, ys, n, spacing):
        """ring number at each pixel and how many rings a one-pixel step crosses"""
        R, U, C = self.M; s = self.s
        xc = (xs + 0.5) / s + self.lo[0] - self.margin
        yc = self.hi[1] + self.margin - (ys + 0.5) / s
        P = np.outer(xc, R) + np.outer(yc, U) + np.outer(self.zb[ys, xs], C)
        phi, rate, radial = ring_phase(P, wood_frame(e), spacing)
        nC = np.maximum(n @ C, 0.05)                          # how much a pixel step moves on this face
        dPdx = R / s + np.outer(-(n @ R) / (s * nC), C)
        dPdy = -U / s + np.outer((n @ U) / (s * nC), C)
        g = rate * np.hypot(np.einsum('ij,ij->i', radial, dPdx), np.einsum('ij,ij->i', radial, dPdy)) + 1e-9
        return phi, g

    def image(self, dim_ids=()):
        """RGB image: three flat tones per species plus drawn grain; dimmed elements plain grey."""
        img = np.ones((self.H, self.W, 3))
        for k, ys, xs in self.groups():
            e = self.els[k]
            n = self.nb[ys, xs].astype(float)
            dim = k in dim_ids
            pal = GREY if dim else palette(e['mat'])
            top, left, right = (np.array(pal[x]) for x in ('top', 'left', 'right'))
            wt, wu, wr = (w[:, None] for w in self.facing(n))
            col = top * wt + (1 - wt) * (left * (1 - wr) + right * wr)
            col = col * (1 - wu) + right * wu
            if e.get('boards'):  # T&G roof decking: a V-joint line every board, along the eave
                b = e['boards']; R, U, C = self.M; s = self.s
                xc = (xs + 0.5) / s + self.lo[0] - self.margin
                yc = self.hi[1] + self.margin - (ys + 0.5) / s
                P = np.outer(xc, R) + np.outer(yc, U) + np.outer(self.zb[ys, xs], C)
                ph = (P - b['origin']) @ b['across'] / b['face']
                nC = np.maximum(n @ C, 0.05)
                dPdx = R / s + np.outer(-(n @ R) / (s * nC), C); dPdy = -U / s + np.outer((n @ U) / (s * nC), C)
                g = np.hypot(dPdx @ b['across'], dPdy @ b['across']) / b['face'] + 1e-9
                cov = np.clip(0.6 + 0.5 - np.abs(ph - np.round(ph)) / g, 0, 1) * np.clip((1 / g - 2.5) / 3, 0, 1)
                a = (0.55 * cov)[:, None]
                col = col * (1 - a) + np.array(pal['grain']) * a
            elif not dim:      # hairline ring lines, even width on the page, settling into tone where they crowd
                phi, g = self.rings(e, xs, ys, n, pal['ring'])
                dist = np.abs(phi - np.round(phi)) / g        # pixels to the nearest ring line
                cov = np.clip(LINE_HALF_PX + 0.5 - dist, 0, 1)
                fade = np.clip((1 / g - 2.5) / 3, 0, 1)
                a = (pal['alpha'] * cov * fade)[:, None]
                col = col * (1 - a) + np.array(pal['grain']) * a
            img[ys, xs] = col
        return img

    def pen(self, px_per_pt, dim_ids=(), light=()):
        """The same timber as vector pen lines, in image pixels, for the black-and-white set:
        outline (each timber's visible shape), grain (ring lines, White Pine / Doug Fir), the Doug Fir tone
        (lines along the grain, closer together on the shaded sides; none on the cut ends) and ghost
        (outlines of timber already placed)."""
        import contourpy
        from scipy.ndimage import gaussian_filter
        L = dict(outline=[], ghost=[], grain_wp=[], grain_df=[], tone=[])
        R, U, C = self.M
        def contours(Z, mask, levels, x0, y0, shortest=10):
            gen = contourpy.contour_generator(z=np.ma.array(Z, mask=~mask))
            out = []
            for lev in levels:          # fragments under ~1 mm would print as dots: leave them out
                out += [ln + (x0 + 0.5, y0 + 0.5) for ln in gen.lines(lev)
                        if len(ln) > 1 and np.hypot(*np.diff(ln, axis=0).T).sum() >= shortest]
            return out
        for k, ys, xs in self.groups():
            e = self.els[k]
            x0, y0 = max(xs.min() - 2, 0), max(ys.min() - 2, 0)
            x1, y1 = min(xs.max() + 3, self.W), min(ys.max() + 3, self.H)
            box = self.idb[y0:y1, x0:x1] == k
            soft = gaussian_filter(box.astype(float), 0.7)
            outline = [ln + (x0 + 0.5, y0 + 0.5) for ln in contourpy.contour_generator(z=soft).lines(0.5)]
            dim = k in dim_ids
            L['ghost' if dim else 'outline'] += outline
            if dim: continue
            pale = e['mat'] in light                       # the palest wood stays white paper
            n = self.nb[ys, xs].astype(float)
            iy, ix = ys - y0, xs - x0
            # grain: the ring lines themselves, left out where they would crowd. White Pine shows them on
            # every face; Doug Fir only on its cut ends, since its long faces carry the tone below
            ring, closest = PEN_RING['light' if pale else 'dark']
            a = wood_frame(e)['axis']
            phi, g = self.rings(e, xs, ys, n, ring)
            Z = np.zeros(box.shape); Z[iy, ix] = phi
            # whole faces in or out (a per-pixel cut would break lines into dashes, which read as hidden
            # edges): faces seen too edge-on carry no grain; the spacing test only catches the odd crowd
            ok = ((n @ C) >= 0.35) & ((1 / g) >= closest * px_per_pt * 0.5)
            if not pale: ok &= np.abs(n @ a) > 0.7
            keep = np.zeros(box.shape, bool); keep[iy, ix] = ok
            if keep.sum() > 8:
                lv = range(int(np.ceil(phi[keep[iy, ix]].min())), int(np.floor(phi[keep[iy, ix]].max())) + 1)
                L['grain_wp' if pale else 'grain_df'] += contours(Z, keep, lv, x0, y0)
            if pale: continue
            # Doug Fir tone: lines along the timber, at a set spacing on the page per side
            asx, asy = a @ R, -(a @ U)
            if math.hypot(asx, asy) < 0.25: continue          # looking straight down the timber
            nx, ny = -asy / math.hypot(asx, asy), asx / math.hypot(asx, asy)
            t = (xs + 0.5) * nx + (ys + 0.5) * ny
            T = np.zeros(box.shape); T[iy, ix] = t
            wt, wu, wr = self.facing(n)
            side = np.where(wt > 0.5, 0, np.where((wu > 0.5) | (wr > 0.5), 2, 1))
            side[np.abs(n @ a) > 0.7] = -1                    # cut ends keep their rings only
            for c, sp_pt in enumerate(TONE_PT):
                sel = side == c
                if sel.sum() < 30: continue
                M = np.zeros(box.shape, bool); M[iy[sel], ix[sel]] = True
                sp = sp_pt * px_per_pt
                lv = np.arange(np.ceil(t[sel].min() / sp) * sp, t[sel].max(), sp)
                L['tone'] += contours(T, M, lv, x0, y0)
        return L

    def visible_edges(self, crease_deg=25, step_px=2.0, tol=0.75):
        """Return list of (k, xs, ys) visible polyline segments of crease/silhouette edges."""
        import trimesh
        segs = []
        for k, e in enumerate(self.els):
            mesh = trimesh.Trimesh(e['v'], e['f'], process=False)
            ang = mesh.face_adjacency_angles
            edges = mesh.face_adjacency_edges[ang > math.radians(crease_deg)]
            # boundary edges (open meshes) too
            try:
                be = mesh.edges[trimesh.grouping.group_rows(mesh.edges_sorted, require_count=1)]
                edges = np.vstack([edges, be]) if len(be) else edges
            except Exception:
                pass
            if len(edges) == 0: continue
            P = self.proj(e['v'])
            A, B = P[edges[:, 0]], P[edges[:, 1]]
            for a, b in zip(A, B):
                L = math.hypot(b[0] - a[0], b[1] - a[1])
                if L < 1.0: continue
                n = max(2, int(L / step_px) + 1)
                t = np.linspace(0, 1, n)
                xs, ys, zs = a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]), a[2] + t * (b[2] - a[2])
                xi, yi = np.clip(xs.astype(int), 0, self.W - 1), np.clip(ys.astype(int), 0, self.H - 1)
                # visible where depth ~ zbuffer (own surface)
                zref = self.zb[yi, xi]
                vis = zs >= zref - tol
                # split into runs
                i = 0
                while i < n:
                    if vis[i]:
                        j = i
                        while j + 1 < n and vis[j + 1]: j += 1
                        if j > i: segs.append((k, xs[i:j + 1], ys[i:j + 1]))
                        i = j + 1
                    else: i += 1
        return segs

    def label_anchor(self, k):
        """Pixel (x,y) on the visible part of element k nearest its projected centroid, plus visible pixel count."""
        m = self.idb == k
        cnt = int(m.sum())
        if cnt == 0: return None, 0
        ys, xs = np.nonzero(m)
        c = self.proj(self.els[k]['v']).mean(0)
        d = (xs - c[0]) ** 2 + (ys - c[1]) ** 2
        i = d.argmin()
        return (xs[i], ys[i]), cnt
