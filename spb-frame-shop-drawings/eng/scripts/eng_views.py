"""The views of one joint: the two timbers cut down to the joint (in their own frames, so the cut ends are square),
the joint's pegs and plugs, and three cameras: an exploded view from above and to one side, an elevation square to
the plane both timbers lie in (hidden lines show the tenon in its mortise and the pegs), and a section across the
mortised timber through the pegs."""
import math
import numpy as np
from eng_crop import crop, cylinder
from eng_hlr import Scene
from eng_joints2 import FACES

def unit(v):
    v = np.asarray(v, float); n = np.linalg.norm(v)
    return v / n if n > 1e-12 else v

class JointViews:
    def __init__(self, JS, j, reach_a=None, reach_b=None):
        self.JS, self.j = JS, j
        E = JS.E
        A, B = JS.P[j['A']], JS.P[j['B']]
        self.A, self.B = A, B
        dims = JS.dims(j['A'])
        lo, hi = j['tenon'] if j['tenon'] is not None else (None, None)
        ax, sd = FACES[j['face']] if j['face'] in FACES else (1, 1)
        self.ax, self.sd = ax, sd
        # A: its full section, along it from the tenon out to each side
        w = (hi[0] - lo[0]) if lo is not None else 6.0
        ra = reach_a or max(5.0, 0.35 * w + 3.0)
        s0 = max(0.0, (lo[0] if lo is not None else 0) - ra); s1 = min(dims[0], (hi[0] if hi is not None else dims[0]) + ra)
        self.a_cut = (s0 > 0.01, s1 < dims[0] - 0.01)
        va = crop(E[j['A']]['v'], E[j['A']]['f'], A.origin + np.array([s0, -1, -1]), A.origin + np.array([s1, dims[1] + 1, dims[2] + 1]), A.R)
        # B: from the joint back along B
        cB = B.to_local(np.asarray(j['at'])[None])[0]
        dB = JS.dims(j['B'])
        rb = reach_b or max(7.0, (j['depth'] or 0) + 5.5)
        b0, b1 = cB[0] - rb, cB[0] + rb
        self.b_cut = (b0 > 0.01, b1 < dB[0] - 0.01)
        vb = crop(E[j['B']]['v'], E[j['B']]['f'], B.origin + np.array([max(b0, -1), -1, -1]),
                  B.origin + np.array([min(b1, dB[0] + 1), dB[1] + 1, dB[2] + 1]), B.R)
        self.parts = []
        if va: self.parts.append(dict(v=va[0], f=va[1], kind='A'))
        if vb: self.parts.append(dict(v=vb[0], f=vb[1], kind='B'))
        for p in j['pegs']:
            pg = p['peg']; v, f = cylinder(pg['c'], pg['axis'], pg['len'], pg['dia'])
            self.parts.append(dict(v=v, f=f, kind='peg', peg=p))
        for pl in j['screws']:
            v, f = cylinder(pl['c'], pl['axis'], pl['len'], pl['dia'])
            self.parts.append(dict(v=v, f=f, kind='plug', plug=pl))
        # directions
        self.n = unit(j['normal'])                     # out of A's face, toward B
        self.LA, self.LB = A.L, B.L
        cr = np.cross(self.LA, self.LB)
        if np.linalg.norm(cr) < 0.15:                  # in line (a scarf): look at A's side
            cr = np.cross(self.LA, self.n)
            if np.linalg.norm(cr) < 0.15: cr = A.n2 if abs(A.n2[2]) < abs(A.n1[2]) else A.n1
        self.plane_n = unit(cr)                        # square to the plane both timbers lie in

    # ---- cameras: (ex, ey, ed) with ey as near world-up as the view allows
    @staticmethod
    def camera(ed, up=(0, 0, 1.0), alt=None):
        ed = unit(ed)
        up = np.asarray(up, float)
        if abs(up @ ed) > 0.95: up = np.asarray(alt if alt is not None else (0, 1.0, 0))
        ex = unit(np.cross(ed, up)); ey = np.cross(ex, ed)
        return ex, ey, ed

    def elevation_axes(self):
        """square to the timbers' plane, from the side that sees B coming in from the left or top"""
        ed = self.plane_n
        if ed @ np.array([0, 1.0, 0.3]) < 0: ed = -ed  # from the south-ish side, like the bent sections
        up = (0, 0, 1.0)
        if abs(ed[2]) > 0.9: up = self.LA              # a plan view: A runs up the page
        return self.camera(ed, up)

    def section_axes(self):
        """across A: looking along A, cut through the first peg (or the tenon's middle)"""
        ed = unit(self.LA)
        if abs(ed[2]) > 0.9:                           # A upright: look down
            ed = np.array([0, 0, -1.0]); up = -self.n if abs(self.n[2]) < 0.9 else (0, 1.0, 0)
            return self.camera(ed, up)
        if ed @ np.array([1.0, 1.0, 0]) < 0: ed = -ed
        return self.camera(ed, (0, 0, 1.0))

    def section_point(self):
        if self.j['pegs']: return np.asarray(self.j['pegs'][0]['at'])
        return np.asarray(self.j['at'])

    def iso_axes(self, azim=None, elev=30):
        """from above and to the side, turned so the face B enters is in view"""
        n = self.n
        h = unit(np.array([n[0], n[1], 0])) if np.linalg.norm(n[:2]) > 0.2 else unit(np.cross(self.LA, [0, 0, 1.0]) + 1e-9)
        side = unit(np.cross([0, 0, 1.0], h))
        look = unit(h * 1.0 + side * 0.75 + np.array([0, 0, 0.8]))      # from where the eye is
        return self.camera(-look, (0, 0, 1.0))

    def scene(self, axes, slab=None, explode=0.0, px=40):
        parts = []
        for p in self.parts:
            q = dict(p)
            if explode and p['kind'] == 'B': q['v'] = p['v'] + self.n * explode
            if explode and p['kind'] == 'peg':
                a = unit(p['peg']['peg']['axis'])
                if a @ axes[2] > 0: a = -a                              # pull the peg toward the eye
                q['v'] = p['v'] + a * (p['peg']['peg']['len'] * 0.85)
            parts.append(q)
        return Scene(parts, axes, slab=slab, px=px), parts
