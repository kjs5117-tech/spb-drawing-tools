"""Every joint in the frame, read from where one timber's solid enters another's stock.

In a cadwork model the mortised timber (A) has the void cut out and the tenoned timber (B) fills it, so a joint is
wherever B's vertices lie inside A's uncut stock (the box of A's own frame: s along it, a and b across). From those
vertices: the face B enters (the one the box touches, on B's side), how deep, the tenon's thickness and width past
any housing, the housing depth, through or not. Where B only touches a face it bears on it. Pegs are the model's
pins whose length passes through the tenon; for each: edge distance (the face B enters to the peg's centre), end
distance in A (to A's nearer end, when close) and relish (the peg's centre to the tenon's end along B's grain, by a
ray cast in B's solid). Plugs (1" long, oak) sit over screws, which aren't modelled: each is traced from the timber
it's set in to the next timber along its axis and counted on that joint. Joints alike in every number share a type."""
import math
import numpy as np
from shop_geom import Piece, canon

FACES = {1: (1, +1), 2: (2, +1), 3: (1, -1), 4: (2, -1), 'A': (0, -1), 'B': (0, +1)}   # face -> (axis, side)
RANK = ['Post', 'Plate', 'Bottom Chord', 'Tie', 'Girt', 'Beam', 'Sill', 'King Post', 'Queen Post', 'Rafter',
        'Ridge', 'Purlin', 'Strut', 'Brace']

def r16(x): return None if x is None else round(x * 16) / 16
def r8(x): return None if x is None else round(x * 8) / 8

def j_wide(past):
    """a sloping tenon (a brace's) moves along the face as it goes in: its mortise is longer than any one slice"""
    return True

def solid_volume(e):
    t = e['v'][e['f']]
    return abs(np.einsum('ij,ij->i', t[:, 0], np.cross(t[:, 1], t[:, 2])).sum()) / 6

def axis_of(v, f):
    """a cylinder's axis: the direction its flat ends face. Each end is a disc of many triangles sharing one
    normal, each side facet only two, so the normal shared by the most triangles is the axis (area can't tell:
    a long peg's side facets outweigh its ends)"""
    t = v[f]
    n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    ar = np.linalg.norm(n, axis=1); ok = ar > 1e-12
    count, area = {}, {}
    for nn, a in zip(n[ok] / ar[ok, None], ar[ok]):
        k = tuple(np.round(canon(nn), 2)); count[k] = count.get(k, 0) + 1; area[k] = area.get(k, 0) + a
    k = max(count, key=lambda k: (count[k], area[k]))
    a = np.array(k, float); return a / np.linalg.norm(a)

def fasteners(X):
    """pegs (oak pins), plugs (1" oak plugs over screws) and other fasteners: dict(c, axis, len, dia, name)"""
    pegs, plugs, other = [], [], []
    for x in X:
        if x['kind'] not in ('IfcMechanicalFastener', 'IfcFastener'): continue
        v = x['v']; c = (v.min(0) + v.max(0)) / 2
        ax = axis_of(v, x['f'])
        p = v - c
        ln = float(np.ptp(p @ ax))
        perp = p - np.outer(p @ ax, ax)
        dia = float(2 * np.linalg.norm(perp, axis=1).max())
        d = dict(c=c, axis=ax, len=r16(ln), dia=r16(dia), name=x['name'], mat=x.get('mat') or '')
        if 'oak' in d['mat'].lower() and ln <= 1.25: plugs.append(d)
        elif 'oak' in d['mat'].lower() or (x['name'] or '').lower() == 'peg' and ln > 1.5 and dia >= 0.75: pegs.append(d)
        else: other.append(d)
    return pegs, plugs, other

def seg_box(p0, p1, lo, hi):
    """parameter range (t0, t1) of the segment p0-p1 inside the box, or None"""
    t0, t1 = 0.0, 1.0
    for i in range(3):
        d = p1[i] - p0[i]
        if abs(d) < 1e-9:
            if p0[i] < lo[i] or p0[i] > hi[i]: return None
            continue
        u0, u1 = (lo[i] - p0[i]) / d, (hi[i] - p0[i]) / d
        t0, t1 = max(t0, min(u0, u1)), min(t1, max(u0, u1))
        if t1 <= t0: return None
    return t0, t1

class Joints:
    def __init__(self, E, X, centroid, log=print):
        self.E = E
        self.P = [Piece(e, centroid) for e in E]
        self.vol = [solid_volume(e) for e in E]
        self.ratio = [self.vol[i] / max(p.len * p.T1 * p.T2, 1e-9) for i, p in enumerate(self.P)]
        self.pegs, self.plugs, self.other = fasteners(X)
        self._mesh = {}
        self.joints = []
        self._find()
        self._screws()
        self._types()
        log(f'{len(self.joints)} joints, {len(self.kinds)} kinds; {len(self.pegs)} pegs, {len(self.plugs)} plugs '
            f'({sum(1 for p in self.plugs if p.get("joint") is not None)} traced to a joint)')

    def mesh(self, i):
        if i not in self._mesh:
            import trimesh
            self._mesh[i] = trimesh.Trimesh(self.E[i]['v'], self.E[i]['f'], process=True)
        return self._mesh[i]

    def dims(self, i):
        p = self.P[i]; return np.array([p.len, p.T1, p.T2])

    def world(self, i, q):
        p = self.P[i]; return (np.asarray(q) + p.origin) @ p.R

    def inside(self, i, pt, tol=0.0):
        q = self.P[i].to_local(np.asarray(pt)[None])[0]; d = self.dims(i)
        return bool(np.all(q > -tol) and np.all(q < d + tol))

    # ---- finding them
    def holes(self, i):
        """which of a timber's vertices lie round a peg or plug hole (they'd read as tenon corners)"""
        if not hasattr(self, '_holes'): self._holes = {}
        if i in self._holes: return self._holes[i]
        v = self.E[i]['v']; lo, hi = self.E[i]['bb']
        m = np.zeros(len(v), bool)
        for pg in self.pegs + self.plugs + self.other:
            c, a, r = pg['c'], pg['axis'], pg['dia'] / 2
            if np.any(c + pg['len'] / 2 + 1 < lo) or np.any(c - pg['len'] / 2 - 1 > hi): continue
            d = v - c; t = d @ a
            rad = np.linalg.norm(d - np.outer(t, a), axis=1)
            m |= (np.abs(rad - r) < 0.04) & (np.abs(t) <= pg['len'] / 2 + 0.6)
        self._holes[i] = m
        return m

    def centres(self, i):
        if not hasattr(self, '_centres'): self._centres = {}
        if i not in self._centres:
            e = self.E[i]; self._centres[i] = e['v'][e['f']].mean(1)
        return self._centres[i]

    def on_holes(self, pts):
        """which points lie round a peg or plug hole"""
        m = np.zeros(len(pts), bool)
        lo, hi = pts.min(0) - 1, pts.max(0) + 1
        for pg in self.pegs + self.plugs + self.other:
            c, a, r = pg['c'], pg['axis'], pg['dia'] / 2
            if np.any(c + pg['len'] / 2 < lo) or np.any(c - pg['len'] / 2 > hi): continue
            d = pts - c; t = d @ a
            rad = np.linalg.norm(d - np.outer(t, a), axis=1)
            m |= (np.abs(rad - r) < 0.04) & (np.abs(t) <= pg['len'] / 2 + 0.6)
        return m

    def inside_part(self, ia, ib):
        """B's material inside A's stock box, as a solid, and how much of its surface sits against A (a tenon in a
        mortise sits against A all round; a timber that only crosses A's box, beside a curved A, doesn't)"""
        import trimesh
        from eng_crop import crop
        A = self.P[ia]; dims = self.dims(ia)
        r = crop(self.E[ib]['v'], self.E[ib]['f'], A.origin + 0.02, A.origin + dims - 0.02, A.R)
        if r is None: return None
        vI, fI = r
        m = trimesh.Trimesh(vI, fI, process=False)
        vol = abs(float(m.volume))
        if vol < 0.05: return None
        tri = vI[fI]; cen = tri.mean(1)
        nrm = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]); ar = np.linalg.norm(nrm, axis=1) / 2
        ok = ar > 1e-6
        nrm, cen, ar = nrm[ok] / (2 * ar[ok, None]), cen[ok], ar[ok]
        qc = A.to_local(cen)
        onbox = np.any((np.abs(qc - 0.02) < 0.01) | (np.abs(qc - (dims - 0.02)) < 0.01), axis=1)
        test = ~onbox
        if not test.any(): return dict(v=vI, f=fI, vol=vol, enclosed=0.0)
        ins = self.mesh(ia).contains(cen[test] + nrm[test] * 0.04)
        enclosed = float((ar[test] * ins).sum() / ar[test].sum())
        return dict(v=vI, f=fI, vol=vol, enclosed=enclosed)

    def _find(self):
        E, P = self.E, self.P
        bb = [e['bb'] for e in E]
        for ia, A in enumerate(P):
            if self.ratio[ia] < 0.76: continue          # curved or shaped: its box isn't its stock
            dims = self.dims(ia)
            for ib, B in enumerate(P):
                if ib == ia: continue
                if np.any(bb[ia][0] - 0.1 > bb[ib][1]) or np.any(bb[ib][0] - 0.1 > bb[ia][1]): continue
                q = A.to_local(E[ib]['v'][~self.holes(ib)])
                near = np.all((q > -0.03) & (q < dims + 0.03), axis=1)
                qc = A.to_local(self.centres(ib))
                cin = np.all((qc > 0.03) & (qc < dims - 0.03), axis=1).any()
                if near.sum() < 3 and not cin: continue
                j = None
                I = self.inside_part(ia, ib) if (cin or np.all((q > 0.06) & (q < dims - 0.06), axis=1).any()) else None
                if I is not None and I['vol'] > 0.25 and I['enclosed'] > 0.2:
                    j = self._penetration(ia, ib, I)
                if j is None and near.sum() >= 3:
                    qn = q[near]
                    lo_, hi_ = qn.min(0), qn.max(0)
                    flat = int(np.argmin(hi_ - lo_))
                    inner = lo_[flat] > 0.06 and hi_[flat] < dims[flat] - 0.06
                    j = self._shoulder(ia, ib, qn, flat) if (hi_[flat] - lo_[flat] < 0.05 and inner) else                         self._contact(ia, ib, q, near)
                if j: self.joints.append(j)
        self._settle()

    def _settle(self):
        """A's own tenon, seen from the timber it goes into, also looks like that timber inside A's box: there
        B's material wraps round A's (A's box at its tenon is mostly B). Where A's material wraps B's it's a
        real mortise, even one open at A's end. Two timbers in line, each round the other's end, are a scarf,
        kept once. Then one record per pair: a cut beats plain bearing; two bearings are kept as the lesser
        timber bearing on the greater."""
        from eng_crop import crop
        import trimesh
        E = self.E
        def rank(name):
            for i, r in enumerate(RANK):
                if r.lower() == name.lower(): return i
            return len(RANK)
        def wrap(j):
            if j.get('I_box') is None: return 0.0
            A = self.P[j['A']]; dims = self.dims(j['A'])
            lo, hi = np.array(j['I_box'][0], float), np.array(j['I_box'][1], float)
            for i in range(3):
                if i != j['ax']: lo[i] -= 1.5; hi[i] += 1.5
            lo, hi = np.maximum(lo, 0), np.minimum(hi, dims)
            r = crop(E[j['A']]['v'], E[j['A']]['f'], A.origin + lo, A.origin + hi, A.R)
            va = abs(float(trimesh.Trimesh(r[0], r[1], process=False).volume)) if r else 0.0
            return j['I_vol'] / max(va + j['I_vol'], 1e-9)
        for j in self.joints: j['wrap'] = wrap(j) if j['kind'] not in ('bearing',) else 0.0
        # a tenon is at the end of the timber that goes in: of a pair's two readings, the one where B's end is
        # inside A is the joint; both ends inside, in line, is a scarf; neither, the one A wraps more
        cut = [j for j in self.joints if j['kind'] != 'bearing']
        pairs = {}
        for j in cut: pairs.setdefault(frozenset((j['A'], j['B'])), []).append(j)
        keep = [j for j in self.joints if j['kind'] == 'bearing']
        for key, rs in pairs.items():
            if len(rs) == 1:
                j = rs[0]
                if not (j['wrap'] > 0.6 and not j.get('end_b')): keep.append(j)
                continue
            r1, r2 = rs[0], rs[1]
            e1, e2 = r1.get('end_b'), r2.get('end_b')
            parallel = abs(float(self.P[r1['A']].L @ self.P[r1['B']].L)) > 0.98
            n1, n2 = r1.get('enclosed', 0), r2.get('enclosed', 0)
            if abs(n1 - n2) > 0.25 and not parallel:     # a seat sits against A all round; the other reading
                keep.append(r1 if n1 > n2 else r2)       # (A's box sweeping through B) mostly faces air
            elif e1 and not e2: keep.append(r1)
            elif e2 and not e1: keep.append(r2)
            elif e1 and e2 and parallel:
                j = min(rs, key=lambda r: r['A'])
                lo, hi = j['box']; j['kind'] = 'scarf'; j['length'] = r16(float(hi[0] - lo[0])); keep.append(j)
            else: keep.append(min(rs, key=lambda r: r['wrap']))
        best = {}
        for j in keep:
            key = frozenset((j['A'], j['B']))
            o = best.get(key)
            if o is None: best[key] = j; continue
            jb, ob = j['kind'] == 'bearing', o['kind'] == 'bearing'
            if ob and not jb: best[key] = j
            elif jb and ob and rank(E[j['A']]['name']) < rank(E[o['A']]['name']): best[key] = j
            elif not jb and not ob and j['wrap'] < o['wrap']: best[key] = j
        self.joints = list(best.values())

    def _entry(self, ia, q, lo, hi):
        """the face of A that B comes in through: on the side where B's body lies, the one the vertices' box
        comes nearest (a housed brace has no vertex on the face itself: its shoulder sits down in the housing)"""
        dims = self.dims(ia)
        cB = q.mean(0)
        best = None
        for k, (ax, sd) in FACES.items():
            out = cB[ax] - dims[ax] if sd > 0 else -cB[ax]
            if out <= 0: continue
            gap = dims[ax] - hi[ax] if sd > 0 else lo[ax]
            key = (round(gap, 2), -out)
            if best is None or key < best[0]: best = (key, k)
        return best[1] if best else None

    def _penetration(self, ia, ib, I):
        A, B = self.P[ia], self.P[ib]
        dims = self.dims(ia)
        keep = ~self.on_holes(I['v'])
        qa = A.to_local(I['v'])
        q = qa[keep] if keep.sum() >= 4 else qa
        lo, hi = q.min(0), q.max(0)
        k = self._entry(ia, A.to_local(self.E[ib]['v']), lo, hi)
        if k is None: return None
        ax, sd = FACES[k]
        dep = lambda v: (dims[ax] - v[..., ax]) if sd > 0 else v[..., ax]
        u = [i for i in range(3) if i != ax]             # the two axes in the face
        do = np.maximum(dep(q) - 0.02, 0) * (dims[ax] / max(dims[ax] - 0.04, 1e-9))   # undo the 0.02 shrink
        qo = q
        D = float(do.max())
        thru = D > dims[ax] - 0.06
        if thru: D = float(dims[ax])
        if D < 0.06: return None
        # slices across the solid, parallel to the face, every 1/16": the area steps in at a housing; the
        # slices past the housing give the tenon's own section (exact, whatever the solid's vertices are)
        prof = self.slices(I, ia, ax, sd, u, D)
        if not prof: return None
        ds = np.array([p[0] for p in prof]); ar = np.array([p[1] for p in prof])
        h = 0.0
        top = ar[0]
        for i in range(1, len(ds)):
            if ds[i] > 0.6 * D: break
            if ar[i] < top / 1.3 - 0.05:
                h = float(ds[i - 1] + ds[i]) / 2; break
            top = max(top, ar[i])
        # a diminished housing steps in gradually: its depth is where the bottom of the beam goes in, the deepest slice
        # still wider than the tenon (Kayle 11.18.26: "measure the housing at the bottom of the beam ... at the widest point")
        # Only a level timber square into the face (a beam, girt, joist or collar end into a post): a brace or rafter
        # comes in at an angle, so its slices change area without any housing.
        nB = np.asarray(B.L, float); nB = nB / np.linalg.norm(nB)
        inline = np.linalg.norm(np.cross(np.asarray(A.L, float), nB)) < 0.15     # a scarf, not a housing
        square = abs(float(nB @ A.R[ax])) > 0.97 and abs(float(nB[2])) < 0.2 and not inline
        if h > 0 and square and not thru:
            deep = ar[(ds > 0.6 * D) & (ds < D - 0.1)]
            ta = float(np.median(deep)) if len(deep) else float(ar[-1])
            i = int(np.searchsorted(ds, h)); last = None
            while i < len(ds) and ds[i] < 0.9 * D and ar[i] > ta * 1.12 + 0.05:
                last = i; i += 1
            # past half the joint's depth it is not a diminished housing but something else: keep the step
            if last is not None and float(ds[last]) + 1 / 32 <= 0.5 * D: h = max(h, float(ds[last]) + 1 / 32)
        h = round(h * 16) / 16
        if h < 0.06: h = 0.0
        past = [p for p in prof if p[0] > h + 0.03] or prof
        f_lo = np.min([p[2] for p in past], axis=0); f_hi = np.max([p[3] for p in past], axis=0)
        mid = min(past, key=lambda p: abs(p[0] - (h + D) / 2))
        # thickness is across the frame (square to the plane both timbers lie in), width along it
        pn = np.cross(A.L, B.L)
        if np.linalg.norm(pn) < 0.15: pn = A.n2 if abs(A.n2[2]) < abs(A.n1[2]) else A.n1   # in line: a scarf
        pn = pn / np.linalg.norm(pn)
        iu = int(np.argmax([abs(A.R[uu] @ pn) for uu in u])); ju = 1 - iu
        thick = float(mid[3][iu] - mid[2][iu])
        width = float(f_hi[ju] - f_lo[ju])
        b_thick = float(np.ptp(self.E[ib]['v'] @ pn))
        qn = qo; dn = do
        kind = 'tenon'
        if thick >= b_thick - 0.2 or (D <= 1.6 and not thru):   # in its full thickness, or barely: let in
            kind = 'seat' if self.ratio[ib] > 0.76 else 'housed'
        # a dovetail flares: its slices widen going in
        if D <= 2.5 and len(past) >= 3:
            w0 = past[0][3][ju] - past[0][2][ju]; w1 = past[-1][3][ju] - past[-1][2][ju]
            if w1 > w0 + 0.1: kind = 'dovetail'
        # the box of the joint in A's frame
        box_lo, box_hi = lo.copy(), hi.copy()
        ten_lo, ten_hi = np.zeros(3), np.zeros(3)
        for i_, uu in enumerate(u): ten_lo[uu], ten_hi[uu] = f_lo[i_], f_hi[i_]
        if sd > 0: ten_lo[ax], ten_hi[ax] = dims[ax] - D, dims[ax] - h
        else: ten_lo[ax], ten_hi[ax] = h, D
        j = dict(A=ia, B=ib, kind=kind, face=k, depth=r16(D), housing=r16(h), thick=r16(thick), width=r16(width),
                 thru=bool(thru), box=(box_lo, box_hi), tenon=(ten_lo, ten_hi), screws=[], others=[],
                 I_box=(qa.min(0), qa.max(0)), I_vol=I['vol'], ax=ax, enclosed=I['enclosed'])
        sB = B.to_local(I['v'])[:, 0]; LB = self.dims(ib)[0]
        j['end_b'] = bool(sB.min() < 0.08 or sB.max() > LB - 0.08)      # B's end is what goes in
        j['normal'] = A.R[ax] * sd                       # out of A's face, toward B
        j['at'] = self.world(ia, (ten_lo + ten_hi) / 2)
        j['face_pt'] = self.world(ia, np.where(np.arange(3) == ax, dims[ax] if sd > 0 else 0.0, (ten_lo + ten_hi) / 2))
        self._pegs(j)
        return j

    def slices(self, I, ia, ax, sd, u, D):
        """[(depth, area, lo(u), hi(u))] of the solid cut parallel to A's face"""
        import trimesh
        from shapely.geometry import Polygon
        A = self.P[ia]; dims = self.dims(ia)
        m = trimesh.Trimesh(I['v'], I['f'], process=True)
        n = A.R[ax]
        out = []
        for d in np.arange(1 / 32, D, 1 / 16):
            off = (dims[ax] - d) if sd > 0 else d          # local coordinate along ax
            origin = A.origin.copy(); origin[ax] += off
            o_w = origin @ A.R
            try: sec = m.section(plane_normal=n, plane_origin=o_w)
            except Exception: sec = None
            if sec is None: continue
            reg = None
            for loop in sec.discrete:
                if len(loop) < 3: continue
                pg = Polygon(A.to_local(loop)[:, u]).buffer(0)
                if pg.is_empty: continue
                reg = pg if reg is None else reg.symmetric_difference(pg)
            if reg is None or reg.is_empty or reg.area < 0.01: continue
            x0, y0, x1, y1 = reg.bounds
            solid = reg.convex_hull.area           # a peg hole can cut a tenon's slice in two: the hull mends it
            out.append((float(d), float(solid), np.array([x0, y0]), np.array([x1, y1])))
        return out

    def _shoulder(self, ia, ib, qn, ax):
        u = [i for i in range(3) if i != ax]
        e = np.ptp(qn[:, u], axis=0)
        if e[0] * e[1] < 1.0: return None
        lo, hi = qn.min(0), qn.max(0)
        cB = self.E[ib]['v'].mean(0)
        sd = 1 if (self.P[ia].to_local(cB[None])[0][ax] > lo[ax]) else -1
        d0 = float(lo[ax]); dims = self.dims(ia)
        hd = min(d0, dims[ax] - d0) if ax else 0.0
        j = dict(A=ia, B=ib, kind='bearing', face={0: 'B', 1: 1, 2: 2}[ax] if sd > 0 else {0: 'A', 1: 3, 2: 4}[ax],
                 depth=0.0, housing=r16(hd) if hd > 0.06 else 0.0, thick=r16(float(e.min())), width=r16(float(e.max())), thru=False,
                 box=(lo, hi), tenon=(lo, hi), screws=[], others=[], pegs=[], spacing=[], shoulder=True)
        j['normal'] = self.P[ia].R[ax] * sd
        j['at'] = self.world(ia, (lo + hi) / 2); j['face_pt'] = j['at']
        return j

    def _contact(self, ia, ib, q, near):
        """B lies on a face of A over some area: it bears there"""
        dims = self.dims(ia)
        qn = q[near]
        best = None
        for k, (ax, sd) in FACES.items():
            on = np.abs((qn[:, ax] - dims[ax]) if sd > 0 else qn[:, ax]) < 0.03
            if on.sum() < 3: continue
            u = [i for i in range(3) if i != ax]
            e = np.ptp(qn[on][:, u], axis=0)
            area = e[0] * e[1]
            if area > 1.0 and (best is None or area > best[0]): best = (area, k, on, u, e)
        if best is None: return None
        area, k, on, u, e = best
        ax, sd = FACES[k]
        qo = qn[on]
        lo, hi = qo.min(0), qo.max(0)
        j = dict(A=ia, B=ib, kind='bearing', face=k, depth=0.0, housing=0.0, thick=r16(float(e.min())),
                 width=r16(float(e.max())), thru=False, box=(lo, hi), tenon=(lo, hi), screws=[], others=[], pegs=[],
                 spacing=[])
        j['normal'] = self.P[ia].R[ax] * sd
        j['at'] = self.world(ia, (lo + hi) / 2); j['face_pt'] = j['at']
        return j

    # ---- pegs
    def _pegs(self, j):
        ia, ib = j['A'], j['B']
        A = self.P[ia]
        k = j['face']; ax, sd = FACES[k]
        dims = self.dims(ia)
        lo, hi = j['tenon']
        lo, hi = lo - 0.05, hi + 0.05
        out = []
        for pg in self.pegs:
            cl = A.to_local(pg['c'][None])[0]; al = pg['axis'] @ A.R.T
            p0, p1 = cl - al * pg['len'] / 2, cl + al * pg['len'] / 2
            r = seg_box(p0, p1, lo, hi)
            if r is None: continue
            if abs(al[ax]) > 0.5: continue                 # along the tenon, not across it
            mid = p0 + (p1 - p0) * (r[0] + r[1]) / 2
            edge = (dims[ax] - mid[ax]) if sd > 0 else mid[ax]
            end_a = None
            if k not in ('A', 'B'):
                e_ = min(mid[0], dims[0] - mid[0])
                if e_ < 18: end_a = r16(e_)
            mw = self.world(ia, mid)
            out.append(dict(peg=pg, at=mw, local=mid, edge=r16(edge), end_a=end_a, relish=self._relish(j, mw)))
        # the same peg found twice (it can't be), or two pegs at one spot
        uniq = []
        for p in out:
            if all(np.linalg.norm(p['at'] - q['at']) > 0.5 for q in uniq): uniq.append(p)
        # order along the tenon's width
        if len(uniq) > 1:
            d = uniq[-1]['at'] - uniq[0]['at']
            uniq.sort(key=lambda p: float(p['at'] @ d))
        j['pegs'] = uniq
        j['spacing'] = [r16(float(np.linalg.norm(b['at'] - a['at']))) for a, b in zip(uniq, uniq[1:])]

    def _relish(self, j, mw):
        """peg centre to the end of the tenon along B's grain"""
        B = self.P[j['B']]
        d = B.L if (j['at'] - self.E[j['B']]['c']) @ B.L > 0 else -B.L
        m = self.mesh(j['B'])
        try:
            locs, _, _ = m.ray.intersects_location([mw], [d])
        except Exception:
            return None
        if len(locs) == 0: return None
        t = (locs - mw) @ d
        t = t[(t > 0.3) & (t < 30)]
        return r16(float(t.max())) if len(t) else None

    # ---- screws under plugs, and other fasteners
    def _screws(self):
        n = len(self.E)
        bb = [e['bb'] for e in self.E]
        def hits(seg0, seg1):
            lo, hi = np.minimum(seg0, seg1), np.maximum(seg0, seg1)
            return [i for i in range(n) if np.all(hi > bb[i][0]) and np.all(lo < bb[i][1])]
        for pl in self.plugs:
            pl['joint'] = None
            c, a = pl['c'], pl['axis']
            cand = hits(c - a * 2, c + a * 2)
            host = None
            for i in cand:
                ins = self.mesh(i).contains([c + a * 1.0, c - a * 1.0])
                if ins[0] != ins[1]:
                    host = i; a = a if ins[0] else -a; break
            if host is None: continue
            pl['dir'] = a; pl['host'] = host
            ts = np.arange(0.75, 18, 0.25)
            pts = c[None] + a[None] * ts[:, None]
            target, first = None, None
            for i in hits(pts[0], pts[-1]):
                if i == host: continue
                ins = self.mesh(i).contains(pts)
                if ins.any():
                    t = ts[int(np.argmax(ins))]
                    if first is None or t < first: first, target = t, i
            if target is None: continue
            pl['target'] = target
            self._attach(host, target, 'screws', pl, c + a * first)
        for o in self.other:
            c, a = o['c'], o['axis']
            pts = c[None] + a[None] * np.linspace(-o['len'] / 2, o['len'] / 2, 25)[:, None]
            inn = [i for i in hits(pts[0], pts[-1]) if self.ratio[i] > 0.76 and any(self.inside(i, p_) for p_ in pts)]
            o['in'] = inn
            if len(inn) >= 2: self._attach(inn[0], inn[1], 'others', o, c)

    def _attach(self, h, t, what, item, at):
        for jj, j in enumerate(self.joints):
            if {j['A'], j['B']} == {h, t}:
                j[what].append(item); item['joint'] = jj; return
        j = dict(A=t, B=h, kind='screwed', face=None, depth=0.0, housing=0.0, thick=0.0, width=0.0, thru=False,
                 box=None, tenon=None, screws=[], others=[], pegs=[], spacing=[], normal=-item['axis'], at=at, face_pt=at)
        j[what].append(item)
        self.joints.append(j); item['joint'] = len(self.joints) - 1

    # ---- types
    def _types(self):
        E = self.E
        def rank(name):
            for i, r in enumerate(RANK):
                if r.lower() == name.lower(): return i
            return len(RANK)
        def sig(j):
            pg = j['pegs']
            return (E[j['A']]['name'], E[j['B']]['name'], j['kind'], j['depth'], j['thick'], j['width'], j['housing'],
                    j['thru'], len(pg), tuple(sorted(p['peg']['dia'] for p in pg)),
                    tuple(r8(p['edge']) for p in pg), len(j['screws']))
        groups = {}
        for j in self.joints: groups.setdefault(sig(j), []).append(j)
        order = sorted(groups.values(), key=lambda js: (rank(E[js[0]['B']]['name']), rank(E[js[0]['A']]['name']),
                                                        js[0]['kind'], -len(js), -(js[0]['width'] or 0)))
        for n, js in enumerate(order, 1):
            for j in js: j['type'] = f'J{n}'
        self.kinds = order

def describe(j, E=None):
    """'1 9/16" x 8 11/16" tenon, 4 1/16" deep, 13/16" housing, (1) 1" peg'"""
    from shop_paper import frac, ftin
    def L(x): return frac(x) if x < 12 else ftin(x)
    k = j['kind']
    if k == 'tenon':
        s = f'{frac(j["thick"])} x {L(j["width"])} tenon, ' + ('through' if j['thru'] else f'{frac(j["depth"])} deep')
    elif k == 'dovetail':
        s = f'dovetail, {frac(j["depth"])} deep'
    elif k in ('lap', 'seat'):
        s = f'let in {frac(j["depth"])}'
    elif k == 'housed':
        s = f'let in {frac(j["depth"])}, no tenon'
    elif k == 'scarf':
        s = f'scarf, {L(j["length"])} long'
    elif k == 'bearing':
        s = f'bears in a {frac(j["housing"])} housing' if j.get('housing') else 'bears on face'
    else:
        s = 'screwed'
    if j.get('housing') and k != 'bearing': s += f', {frac(j["housing"])} housing'
    if j['pegs']:
        d = j['pegs'][0]['peg']['dia']
        s += f', ({len(j["pegs"])}) {frac(d)} peg{"s" if len(j["pegs"]) > 1 else ""}'
    if j['screws']: s += f', ({len(j["screws"])}) screw{"s" if len(j["screws"]) > 1 else ""} (plugged)'
    return s

def families(JS):
    """joint types gathered into the details that draw them: the same timber going in the same way (tenon, seat,
    dovetail...) with the same number of pegs, into timbers lying the same way (upright, level, sloped). Each
    family is one detail; its types are its rows (J12a, J12b...). Sets j['fam'], j['var'] on every joint and
    returns [dict(id, name, kinds [[joint...] per type], A_names)] in drawing order."""
    E = JS.E
    def rank(name):
        for i, r in enumerate(RANK):
            if r.lower() == name.lower(): return i
        return len(RANK)
    def orient(i):
        z = abs(JS.P[i].L[2])
        return 'upright' if z > 0.95 else ('level' if z < 0.2 else 'sloped')
    DN = lambda i: E[i].get('dname') or E[i]['name']
    ON = {}
    for e in E: ON.setdefault(e.get('dname') or e['name'], e['name'])
    _rank = rank
    rank = lambda name: _rank(ON.get(name, name))
    groups = {}
    for js in JS.kinds:
        j = js[0]
        key = (DN(j['B']), j['kind'], len(j['pegs']), orient(j['A']), bool(j['screws']), j['thru'])
        groups.setdefault(key, []).append(js)
    fams = []
    for key, kinds in groups.items():
        kinds.sort(key=lambda js: -len(js))
        a_names = sorted({DN(js[0]['A']) for js in kinds}, key=lambda x: (rank(x), x))   # ties by name, so the order is the same every build
        fams.append(dict(key=key, kinds=kinds, A_names=a_names, B_name=key[0], kind=key[1],
                         count=sum(len(js) for js in kinds)))
    fams.sort(key=lambda f: (f['kind'] == 'bearing', rank(f['B_name']), rank(f['A_names'][0]), f['kind'] != 'tenon', -f['count']))
    n = 0
    for f in fams:
        a = f['A_names']
        f['name'] = f"{f['B_name']} into {' or '.join(x.lower() for x in a) if len(a) < 3 else ', '.join(x.lower() for x in a[:-1]) + ' or ' + a[-1].lower()}"
        if f['kind'] == 'bearing':                      # plain bearing has no joinery to detail
            f['id'] = ''
            for js in f['kinds']:
                for j in js: j['fam'], j['var'] = '', ''
            continue
        n += 1
        f['id'] = f'J{n}'
        for v, js in enumerate(f['kinds']):
            var = f['id'] + ('abcdefghijklmnopqrstuvwxyz'[v] if len(f['kinds']) > 1 else '')
            for j in js: j['fam'], j['var'] = f['id'], var
    return fams
