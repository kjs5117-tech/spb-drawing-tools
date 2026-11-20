"""Debach plans with the Kinter pipeline onto the virtual 17x11 sheet: post layout, floor framing, roof framing.
    python eng_plans_debach.py <job dir> <out dir> [posts,floor,roof]"""
import sys, os, json, pickle, time
SC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HERE = os.path.join(SC, 'eng', 'scripts'); SKILL = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.dont_write_bytecode = True
F_ = 1.25
import ep_sheet
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import kfield; kfield.apply(ep_sheet)
import ep_draw as _epd; _epd.ALONG_OVER_LINES = True      # Kayle 11.19.26: names on the timber
import types, cad13; cad13.install(types.SimpleNamespace(), ep_sheet)
import numpy as np, matplotlib
matplotlib.rcParams['svg.fonttype'] = 'none'
from frame import load, Frame, has
ep_sheet.setup_fonts(os.path.join(SKILL, 'assets', 'fonts'))
from ep_sheet import Paper, INK, MUTED, SERIF, ftin, nominal
from eng_hlr import Scene
from ep_draw import View, Ink, bubble, gridline
from dimstyle import hstring, vstring             # v14: the plans take the sections' dimension look (Kayle 11.18.26)
from ep_plans import north_arrow
from style_labels import name_inline, pixels
import kanno, klabels as _klk, style_labels as _SLk, dimstyle as _dsk   # the editor (Kayle 11.19.26): words, leaders and strings as data
kanno.install(ep_sheet.Paper, _klk, _SLk); kanno.install_dims(_dsk, sys.modules[__name__], _klk, _SLk)
J, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True)
want = set(sys.argv[3].split(',')) if len(sys.argv) > 3 else {'posts', 'floor', 'roof', 'frame'}
job = json.load(open(os.path.join(J, 'job.json'), encoding='utf-8'))
E = [e for e in load(os.path.join(J, 'els.pkl')) if not has(e['name'], ('cutting block',))]
import kfix; print('TF9 mortise filled:', kfix.fill_mortise(E))          # Kayle's cloud 11.19.26 (TF9): the mortise as wide as its tenon
X = pickle.load(open(os.path.join(J, 'extras.pkl'), 'rb'))
X = [x for x in X if not has(x['name'], ('cutting block',)) and np.ptp(x['v'], axis=0).min() > 0.05]
Fr = Frame(E, dict(job, steps=job.get('steps', [{}])))
_BN = {-251.6: '1', -71.7: '2', 71.7: '3', 251.6: '4', -378.5: 'P'}
Fr.YL = sorted(_BN); Fr.YN = dict(_BN)
JS = pickle.load(open(os.path.join(J, 'joints.pkl'), 'rb')); JS.E = E
import kctx as _kc; _kc.set_display(E, JS)
HW = ('all thread', 'sq washer', 'nut 3/4')
parts = [dict(v=e['v'], f=e['f'], pn=e['pn'], name=e['name'], mat=e['mat'], kind='timber', k=k) for k, e in enumerate(E)] + \
        [dict(v=x['v'], f=x['f'], pn='', name=x['name'], mat=x.get('mat') or '', kind='hardware') for x in X]
MODE = os.environ.get('KMODE', 'int')            # int: the white pine frame only; ext: the Douglas fir, interior in grey
import kctx
EXT = {k for k, e in enumerate(E) if kctx.is_ext_el(e)}
if MODE == 'int':
    parts = [p for p in parts if (p['kind'] == 'timber' and p['k'] not in EXT) or
             (p['kind'] != 'timber' and kctx.hardware_owner_ok(p, E, lambda k: k not in EXT))]
    POSTS = [k for k in Fr.posts if k not in EXT]
elif MODE == 'all':
    # one post layout for the whole building, interior and exterior in full ink, the exterior posts hatched
    POSTS = sorted(set(Fr.posts) | {k for k in range(len(E)) if k in EXT and E[k]['name'] == 'Post'})
else:
    kctx.PRED['grey'] = lambda p: p['kind'] == 'timber' and p['k'] not in EXT
    # no pegs or plugs of the interior on the exterior sheets (Kayle 11.18.26: "It's really distracting seeing all the plugs")
    parts = [p for p in parts if p['kind'] == 'timber' or kctx.hardware_owner_ok(p, E, lambda k: k in EXT)]
    POSTS = [k for k in range(len(E)) if k in EXT and E[k]['name'] == 'Post']
FX0, FY0, FX1, FY1 = ep_sheet.FIELD
AXES = (np.array([1.0, 0, 0]), np.array([0, 1.0, 0]), np.array([0, 0, -1.0]))
SCALE = (0.125 * F_ / 12, '1/8" = 1\'-0"')

def mark(c):
    """a post's mark from the grids: B-1 on both lines, B/C-2 or D-1/P between them"""
    def near(v, L, N):
        L = sorted(L); d = [abs(v - g) for g in L]; i = int(np.argmin(d))
        if d[i] <= 4.5: return N[L[i]]
        lo = [g for g in L if g < v]; hi = [g for g in L if g > v]
        return '/'.join(N[g] for g in (lo[-1:] + hi[:1]))
    yn = near(c[1], Fr.YL, Fr.YN)
    if '/' in yn: yn = '/'.join(reversed(yn.split('/'))) if yn.startswith('P') else yn
    return f"{near(c[0], Fr.XL, Fr.XN)}-{yn}"

def hatch(pp, g, step=None):
    """the exterior posts on the combined post layout are filled solid: at 1/8" = 1'-0" a hatch is too fine to read"""
    from matplotlib.patches import Polygon as MP
    for gg in getattr(g, 'geoms', [g]):
        pp.ax.add_patch(MP(list(gg.exterior.coords), closed=True, fc=INK, ec=INK, lw=0.3, zorder=5))

WALL_T = 0.75 + 7.25 + 0.625     # Slick S-3.2: 3/4" strapping on the frame, 2x8 framing, 5/8" CDX, as on the sections
# the mudroom (Kayle 11.19.26: "i need the mudroom walls shown ... so we can tell where the brackets sit ... and on the plans").
# Not in the model. Slick S-1.1/S-2.0: the wing on the west wall, 26'-0" wide to the face of the sheathing, its north face 2'-0"
# in from the house's north face; walls 2x8 with 5/8" CDX (S-2.0 wall schedule). Its west face is where the entry porch
# bracket posts sit against the sheathing (Kayle 11.18.26), x -285.12; S-1.1's 10'-6" would put it 3 1/8" further in.
MUD_X = -285.12; MUD_T = 7.25 + 0.625
def mudroom_box(x_house):
    """the mudroom's outside faces of sheathing: x from its west face to the house, y south to north"""
    yn = 255.375 + WALL_T - 24.0
    return MUD_X, yn - 312.0, x_house, yn
def mudroom_walls(x_house):
    from shapely.geometry import box as sbox
    xa, ya, xb, yb = mudroom_box(x_house)
    return sbox(xa, ya, xb, yb).difference(sbox(xa + MUD_T, ya + MUD_T, xb + 1.0, yb - MUD_T))

def wall_band(pp, V):
    """the walls in plan: a grey band WALL_T thick outside the interior frame's outer post faces, read from the posts.
    The model has no doors or windows, so the band runs unbroken."""
    from shapely.geometry import box as sbox
    from matplotlib.patches import PathPatch
    from ep_draw import poly_path
    ks = [k for k in POSTS if k not in EXT]
    if ks:
        v = np.concatenate([np.asarray(E[k]['v'])[:, :2] for k in ks])
        x0, y0 = v.min(0); x1, y1 = v.max(0)
    else:                                         # the exterior plan has no interior posts: the frame's outer faces, as measured
        x0, y0, x1, y1 = -147.375, -255.375, 147.375, 255.375
    band = sbox(x0 - WALL_T, y0 - WALL_T, x1 + WALL_T, y1 + WALL_T).difference(sbox(x0, y0, x1, y1))
    band = band.union(mudroom_walls(x0 - WALL_T))
    pts = np.array([V.P(float(x), float(y)) for x, y in band.exterior.coords]), [np.array([V.P(float(x), float(y)) for x, y in r.coords]) for r in band.interiors]
    from shapely.geometry import Polygon
    g = Polygon(pts[0], pts[1])
    pp.ax.add_patch(PathPatch(poly_path(g), fc='#e4e4e4', ec='#b8b8b8', lw=0.25, zorder=1.2))
    xa, ya, xb, yb = mudroom_box(x0 - WALL_T)
    cx, cy = V.P((xa + xb) / 2, (ya + yb) / 2 + 60)
    pp.text(float(cx), float(cy), 'MUDROOM', size=7.2, ha='center', va='center', zorder=12)
    pp.text(float(cx), float(cy) - 0.17, '2X8 WALLS,', size=7.2, ha='center', va='center', zorder=12)
    pp.text(float(cx), float(cy) - 0.34, 'PER SLICK S-2.0', size=7.2, ha='center', va='center', zorder=12)

def plan(kind):
    posts = POSTS
    zb = min(E[k]['bb'][0][2] for k in Fr.posts)
    if kind == 'posts':
        z_cut = zb + 36; slab = (-z_cut, -z_cut + 40)
        title, sub = ('Exterior post layout' if MODE == 'ext' else 'Post layout'), f'Cut through the posts {ftin(36)} above their bottoms, looking down'
        side = 8.8
    elif kind == 'floor':
        z_cut = 125.0; slab = (-z_cut, -98.0)
        title, sub = 'Floor framing plan', f'Second floor, cut at {ftin(z_cut - zb)} above the post bottoms, looking down'
        side = 0.0
    elif kind == 'frame':
        slab = (-400.0, -40.0); title, sub = 'Exterior framing plan', 'The exterior timbers from above, the frame in grey'; side = 0.0
    else:
        slab = (-400.0, -150.0); title, sub = 'Roof framing plan', 'Roof timbers from above, the floor framing left off'; side = 0.0
    sc = Scene(parts, AXES, slab=slab, px=8)
    segs = [s for s in sc.edges() if s[5]]
    lo, hi = sc.lo + 1.0, sc.hi - 1.0
    scale, sname = SCALE if kind in ('posts', 'frame') else (0.1875 * F_ / 12, '3/16" = 1\'-0"')   # floor and roof fit at 3/8" on the 24x36
    pp = Paper(); ink = Ink(w=ep_sheet.W, h=ep_sheet.H)
    w, h = (hi[0] - lo[0]) * scale, (hi[1] - lo[1]) * scale
    left, right = FX0 + 2.4, FX1 - 1.6 - side
    below = 2.25
    ox = left + (right - left - w) / 2
    oy = FY0 + 0.2 + below + max(0.0, ((FY1 - 0.35) - (FY0 + 0.2) - below - h) / 2)
    V = View(sc, segs, scale, (lo[0], lo[1]), (ox, oy), parts)
    bx0, by0, bx1, by1 = ox, oy, ox + w, oy + h
    gyb, gxl = by0 - 1.45, bx0 - 1.6
    # the interior sheets show only the lines that have interior posts on them (Kayle 11.18.26: drop line P)
    XL = [x for x in Fr.XL if MODE != 'int' or any(abs(float(E[k]['c'][0]) - x) < 6 for k in POSTS)]
    YL = [y for y in Fr.YL if MODE != 'int' or any(abs(float(E[k]['c'][1]) - y) < 6 for k in POSTS)]
    for x in XL:
        X_ = float(V.P(x, 0)[0]); gridline(pp, X_, gyb + 0.21, X_, by1 + 0.25, ink); bubble(pp, ink, X_, gyb, Fr.XN[x])
    for y in YL:
        Y_ = float(V.P(0, y)[1]); gridline(pp, gxl + 0.21, Y_, bx1 + 0.25, Y_, ink); bubble(pp, ink, gxl, Y_, Fr.YN[y])
    V.draw(pp, ink, hidden=False, cut_outline=True)
    if (kind == 'posts' and MODE == 'all') or kind == 'frame': wall_band(pp, V)          # Kayle's cloud 11.19.26 (TF2): the wall enclosure as a shaded wall section
    pv = np.concatenate([E[k]['v'] for k in (POSTS if MODE in ('int', 'all') else Fr.posts)])
    ox_l, ox_r = float(pv[:, 0].min()), float(pv[:, 0].max())
    oy_b, oy_t = float(pv[:, 1].min()), float(pv[:, 1].max())
    xs = sorted(set([round(ox_l, 3)] + [round(x, 3) for x in XL] + [round(ox_r, 3)]))
    ys = sorted(set([round(oy_b, 3)] + [round(y, 3) for y in YL] + [round(oy_t, 3)]))
    hstring(pp, ink, [float(V.P(x, 0)[0]) for x in xs], xs, by0 - 0.55, ext=by0 - 0.05,
            label='Grids ' + ', '.join(Fr.XN[x] for x in sorted(XL)), label_at='left')
    hstring(pp, ink, [float(V.P(ox_l, 0)[0]), float(V.P(ox_r, 0)[0])], [ox_l, ox_r], by0 - 1.0, ext=by0 - 0.62,
            label='Overall', label_at='left')
    vstring(pp, ink, [float(V.P(0, y)[1]) for y in ys], ys, bx1 + 0.6, ext=bx1 + 0.05, side='left')
    vstring(pp, ink, [float(V.P(0, oy_b)[1]), float(V.P(0, oy_t)[1])], [oy_b, oy_t], bx1 + 1.05, ext=bx1 + 0.67, side='left')
    north_arrow(pp, FX0 + 0.55, FY1 - 0.9)
    bounds = (FX0, FY0, FX1 - side, FY1)
    def words(k): return f"{nominal(JS.P[k].T1, JS.P[k].T2)} {(E[k].get('dname') or E[k]['name']).lower()}"
    info = []
    from shapely.affinity import affine_transform
    if kind == 'posts':
        for i, polys in sc.sections:
            p = parts[i]
            if p['kind'] != 'timber': continue
            nm = E[p['k']]['name']
            if p['k'] not in posts and nm not in ('Kingpost', 'T-X'): continue
            if MODE == 'ext' and p['k'] not in EXT: continue
            g = max(polys, key=lambda g: g.area)
            gp = affine_transform(g, [scale, 0, 0, scale, ox - lo[0] * scale, oy - lo[1] * scale])
            X_, Y_ = pixels(V, i)
            k = p['k']; m = mark(E[k]['c'])
            if nm == 'T-X': m = 'bracket post'
            if MODE == 'all' and k in EXT: hatch(pp, gp)
            name_inline(pp, ink, V, i, m, '', X_, Y_, bounds, poly=gp)
            e = E[k]
            info.append(dict(k=k, mark=m, size=nominal(JS.P[k].T1, JS.P[k].T2), mat=e['mat'],
                             dressed=sorted([round(float(JS.P[k].T1), 3), round(float(JS.P[k].T2), 3)]),
                             len=float(e['bb'][1][2] - e['bb'][0][2]), x=float(e['c'][0]), y=float(e['c'][1]),
                             top=float(e['bb'][1][2] - zb), name=nm, bot=float(e['bb'][0][2] - zb), ext=bool(k in EXT)))
    else:
        groups = {}
        for i, p in enumerate(parts):
            if p['kind'] != 'timber': continue
            n = int((sc.ids == i).sum())
            if not n: continue
            if kind in ('floor', 'roof') and p['k'] in posts: continue   # posts are on TF2
            if MODE == 'ext' and p['k'] not in EXT: continue
            groups.setdefault(words(p['k']), []).append((n, i))
        for wd, its in sorted(groups.items(), key=lambda t: -max(t[1])[0]):
            its.sort(reverse=True)
            for n, i in its[:1]:                          # each kind named once, typ.
                X_, Y_ = pixels(V, i)
                import klabels
                klabels.name_plain(pp, ink, V, i, wd + (' typ.' if len(its) > 1 else ''), X_, Y_, bounds)
        if kind == 'roof':
            xr = []
            for x in sorted(float(E[k]['c'][0]) for k in range(len(E)) if E[k]['name'].lower() in ('purlin', 'ridge')):
                if not xr or x - xr[-1] > 0.5: xr.append(x)
            if xr:
                g = [x for x in XL if x < xr[0]][-1:] + xr + [x for x in XL if x > xr[-1]][:1]
                hstring(pp, ink, [float(V.P(x, 0)[0]) for x in g], g, by1 + 0.55, ext=by1 + 0.05,
                        label='Purlins and ridge, level', label_at='left')
    cad13.view_title(pp, (bx0 + bx1) / 2, gyb - 0.72, title, sname)
    return pp, dict(title=title, note=sub, scale=cad13.full(sname), box=[bx0 / F_, by0 / F_, bx1 / F_, by1 / F_], posts=info)

for kind in ('posts', 'floor', 'roof', 'frame'):
    if kind not in want: continue
    if MODE == 'ext' and kind in ('floor', 'roof'): continue
    if MODE == 'int' and kind == 'frame': continue
    if MODE == 'all' and kind != 'posts': continue
    t = time.time()
    pp, tb = plan(kind)
    fn = os.path.join(OUT, f"{dict(ext='ext_', all='all_').get(MODE, '')}plan_{kind}.svg")
    pp.fig.savefig(fn, format='svg', transparent=True)
    pp.fig.savefig(fn[:-4] + '.png', dpi=float(os.environ.get('DPI', 110)) / F_, facecolor='white')
    kanno.export(pp, fn, view=os.path.basename(fn)[:-4])
    import matplotlib.pyplot as plt; plt.close(pp.fig)
    json.dump(tb, open(fn[:-4] + '.json', 'w'))
    print(kind, f'{time.time() - t:.0f}s', len(tb['posts']), flush=True)
