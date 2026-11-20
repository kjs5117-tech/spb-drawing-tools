"""Interior and exterior on their own sheets (Kayle 11.18.26: "separate exterior sheets so that it's easy to
differentiate between interior and exterior"). Exterior is the Douglas fir (cadwork Material10).

On an exterior sheet the interior frame it hangs on is drawn in light grey, seen lines only, with no names or notes:
the exterior timbers, their joinery and their fasteners stay in full ink."""
import numpy as np
import ep_draw
from ep_draw import View, LineCollection, PathPatch, poly_path

EXT_MAT = 'Material10'
GREY = '#c9ccc9'                           # faint (Kayle 11.18.26: "Make the interior stuff faint")
PRED = {'grey': None}                      # part dict -> True where the part is context (drawn grey)

def is_ext_el(e): return e.get('mat') == EXT_MAT

def hardware_owner_ok(x, E, keep):
    """a peg or plug is kept where it sits inside a timber that is kept"""
    c = np.asarray(x['v']).mean(0)
    inside = [k for k, e in enumerate(E) if np.all(c >= np.asarray(e['v']).min(0) - 0.1) and np.all(c <= np.asarray(e['v']).max(0) + 0.1)]
    if inside: return any(keep(k) for k in inside)
    # not in any timber: a post base's parts (anchors, the HDPE pad) go with the timber standing over them
    over = [(float(np.asarray(e['v'])[:, 2].min() - c[2]), k) for k, e in enumerate(E)
            if np.all(c[:2] >= np.asarray(e['v']).min(0)[:2] - 0.5) and np.all(c[:2] <= np.asarray(e['v']).max(0)[:2] + 0.5)
            and np.asarray(e['v'])[:, 2].min() >= c[2] - 1.0]
    return keep(min(over)[1]) if over else True

_init, _draw = View.__init__, View.draw
def __init__(self, sc, segs, scale, origin_model, origin_paper, parts):
    self._segs = list(segs)
    _init(self, sc, segs, scale, origin_model, origin_paper, parts)
    g = PRED['grey']
    if g is not None:
        main = [s for s in self._segs if not g(parts[s[0]])]
        ctx = [s for s in self._segs if g(parts[s[0]])]
        self.vis, self.hid = ep_draw.merge(main)
        self._cvis, _ = ep_draw.merge(ctx)
def draw(self, pp, ink, hidden=True, z=3, fills=True, cut_outline=True):
    g = PRED['grey']
    if g is None: return _draw(self, pp, ink, hidden=hidden, z=z, fills=fills, cut_outline=cut_outline)
    secs = self.sc.sections
    self.sc.sections = [(i, p) for i, p in secs if not g(self.parts[i])]
    _draw(self, pp, ink, hidden=hidden, z=z, fills=fills, cut_outline=cut_outline)
    self.sc.sections = secs
    from shapely.affinity import affine_transform
    for i, polys in secs:
        if not g(self.parts[i]): continue
        for poly in polys:
            q = affine_transform(poly, [self.scale, 0, 0, self.scale, self.op[0] - self.om[0] * self.scale,
                                        self.op[1] - self.om[1] * self.scale])
            pp.ax.add_patch(PathPatch(poly_path(q), fc='none', ec=GREY, lw=ep_draw.VIS_LW, zorder=z - 0.2))
    if self._cvis:
        V = np.array(self._cvis)
        X0, Y0 = self.P(V[:, 0], V[:, 1]); X1, Y1 = self.P(V[:, 2], V[:, 3])
        pp.ax.add_collection(LineCollection(np.stack([np.c_[X0, Y0], np.c_[X1, Y1]], 1), colors=GREY,
                                            linewidths=ep_draw.VIS_LW * 0.85, zorder=z - 0.3, capstyle='round'))
        for a, b, c, d in zip(X0, Y0, X1, Y1): ink.line(a, b, c, d)
View.__init__, View.draw = __init__, draw

def dn(e): return e.get('dname') or e['name']

def set_display(E, JS):
    """the names printed on the sheets (Kayle 11.18.26: "I see a lot of like 10 by 10 T. We need that to say 10 by 10
    post ... I trust your judgment naming these things"). The model's own names still drive the drawing logic."""
    for k, e in enumerate(E):
        n = e['name']; P = JS.P[k]; z = abs(float(P.L[2])); L = float(P.len)
        lo = np.asarray(e['v']).min(0); up = z > 0.95; level = z < 0.2
        if n in ('T-B', 'Brace'): d = 'brace'
        elif n == 'Rafter' and is_ext_el(e) and L > 200: d = 'fly rafter'   # Debach-111826 renamed the gable Deco Rafter Tails
        elif n == 'Kingpost': d = 'king post'
        elif n == 'Deco Rafter Tail': d = 'fly rafter' if L > 100 else 'rafter tail'
        elif n == 'T': d = 'queen post' if up else 'beam'
        elif n == 'T-X':
            ew = abs(float(P.L[0])) > abs(float(P.L[1]))
            if up: d = 'bracket post' if lo[2] < 60 else 'king post'
            elif not level: d = 'rafter'
            elif L < 30: d = 'lookout'
            elif ew and lo[2] > 125 and lo[0] < -275: d = 'ridge'
            elif ew and lo[2] > 250: d = 'collar'
            elif ew and lo[0] < -280 and L < 60: d = 'bracket arm'
            else: d = 'beam'
        else: d = n.lower()
        e['dname'] = d
