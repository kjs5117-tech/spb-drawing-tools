"""Draw Debach bent and wall sections with the Kinter pipeline onto a virtual 17x11 sheet (scaled up by F so the
pipeline's text and line sizes come out right once shrunk), and save each as SVG for build17 to place.
    python eng_debach.py <job dir> <out dir> [bent 1,bent 2,...]"""
import sys, os, json, pickle, time
SC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HERE = os.path.join(SC, 'eng', 'scripts'); SKILL = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.dont_write_bytecode = True
F_ = 1.25                                  # virtual paper is F_ times the real 17x11
import ep_sheet
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import kfield; kfield.apply(ep_sheet)
import ep_draw as _epd; _epd.ALONG_OVER_LINES = True      # Kayle 11.19.26: names on the timber
import numpy as np, matplotlib
matplotlib.rcParams['svg.fonttype'] = 'none'
from frame import load, Frame, has
import eng_joints2 as ej
ep_sheet.setup_fonts(os.path.join(SKILL, 'assets', 'fonts'))
import ep_section
ep_section.DATUM = (11.25, 'Top of subfloor')   # Kayle 11.18.26: heights "should start from the subfloor"
ep_section.SCALES = [(0.25 * F_ / 12, '1/4" = 1\'-0"'), (0.1875 * F_ / 12, '3/16" = 1\'-0"')]
from ep_section import section_sheet, similar_groups
import klevels; ep_section.LEVELS = klevels.levels; ep_section.AFTER_LEVELS = klevels.clear_heights
ep_section.CHAIN_MIN = 6.0; ep_section.GRID_CC = True
ep_section.CHAIN_ONLY = lambda n: n.lower() in ('top of subfloor', 'top of deck framing', 'top of girt', 'top of joist', 'top of beam', 'top of plate', 'peak') or (n.lower().startswith('top of ') and n.lower().endswith(' plate')) or 'rafter tail' in n.lower()   # the chain: floor, plate, peak; the rest on level heads
import ep_draw as _epd, dimstyle; dimstyle.install(_epd, ep_section)
import cad13; cad13.install(ep_section, ep_sheet)
import style_labels as _SLk, klabels as _klk, kanno; kanno.install(ep_sheet.Paper, _klk, _SLk); kanno.install_dims(dimstyle, _epd, ep_section)   # editable annotations and dimensions
ep_section.LEVEL_OFF = 1.8                      # Kayle 11.19.26: callouts beside their joints, so room between the frame and the heights                  # v13: CAD capitals, commas, the 24x36 scale   # v13: one drafting dimension style, level heads   # reference sets: grids centre to centre, overall outside to outside
J, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True)
want = set(sys.argv[3].split(',')) if len(sys.argv) > 3 else None
job = json.load(open(os.path.join(J, 'job.json'), encoding='utf-8'))
E = [e for e in load(os.path.join(J, 'els.pkl')) if not has(e['name'], ('cutting block',))]
import kfix; print('TF9 mortise filled:', kfix.fill_mortise(E))          # Kayle's cloud 11.19.26 (TF9): the mortise as wide as its tenon
X = pickle.load(open(os.path.join(J, 'extras.pkl'), 'rb'))
X = [x for x in X if not has(x['name'], ('cutting block',)) and np.ptp(x['v'], axis=0).min() > 0.05]
Fr = Frame(E, dict(job, steps=job.get('steps', [{}])))
# bents numbered as on the approved key plan: 1 to 4 south to north, the south porch frame on its own (P)
_BN = {-251.6: '1', -71.7: '2', 71.7: '3', 251.6: '4', -378.5: 'P'}
Fr.YL = sorted(_BN); Fr.YN = dict(_BN)
cen = np.mean([e['c'][:2] for e in E], axis=0)
cache = os.path.join(J, 'joints.pkl')
JS = pickle.load(open(cache, 'rb')); JS.E = E
import kctx as _kc; _kc.set_display(E, JS)
import eng_screws, plumb_patch
screws = eng_screws.place_all(E, JS)
import kfix; print('D4 corner as tenon:', kfix.corner_tenon(JS))           # Dec 2 model: D4 read the other way round
fams = ej.families(JS)
import kfam; print('Kayle\'s joint types now:', kfam.bind(fams))               # numbering kept through a model change
import kfix; print('J3 as tenon:', kfix.j3_tenon(JS, fams))                    # Kayle's cloud 11.19.26 (TF11)
# Kayle 11.20.26: "can you just delete the screws on TF10": the ridge into king post screws are off
# print('ridge into king post screws:', kfix.ridge_kp_screws(E, JS, screws))
HW = ('all thread', 'sq washer', 'nut 3/4')
RODHW = [x for x in X if has(x['name'], HW)]
parts = [dict(v=e['v'], f=e['f'], pn=e['pn'], name=e['name'], mat=e['mat'], kind='timber', k=k) for k, e in enumerate(E)] + \
        [dict(v=x['v'], f=x['f'], pn='', name=x['name'], mat=x.get('mat') or '', kind='hardware') for x in X
         if not has(x['name'], HW)]                    # rods, washers and nuts drawn true size below instead
SUB = 11.25                                     # top of the subfloor: the interior posts stand here
STUB_D = 4.0                                     # 4" round stub tenon, 3/4" long, as modelled in Debach-111826
def _up(k): return abs(float(JS.P[k].L[2])) > 0.95
STUBS = [k for k, e in enumerate(E) if e['mat'] != 'Material10' and _up(k) and np.asarray(e['v'])[:, 2].min() < SUB + 3]
STUB_Z = {}                                      # post -> (bottom of its stub, its bearing face), both from the model
STUB_W = {}                                      # post -> the stub's size in x, y, z, from the model
STUB_C = {}                                      # post -> centre of its stub (Kayle's cloud 11.19.26: the mean of the post's vertices put it off centre)
for p in parts:                                  # the modelled stub drawn dashed (it is in the subfloor), the post above it solid
    if p['kind'] != 'timber' or p['k'] not in STUBS: continue
    v = np.asarray(p['v'], float).copy(); f = np.asarray(p['f'])
    zs = sorted(set(np.round(v[:, 2], 3))); z0 = zs[0]
    w0 = v[np.abs(v[:, 2] - z0) < 0.01]
    if len(zs) < 2 or np.ptp(w0[:, 0]) > STUB_D + 0.2 and np.ptp(w0[:, 1]) > STUB_D + 0.2: continue   # no stub: leave as is
    zb = zs[1]; STUB_Z[p['k']] = (z0, zb); STUB_C[p['k']] = (w0.min(0) + w0.max(0)) / 2   # the stub's own centre, as modelled
    STUB_W[p['k']] = np.ptp(w0, 0)
    f = f[~np.any(v[f][:, :, 2] < zb - 0.01, axis=1)]
    v[:, 2] = np.maximum(v[:, 2], zb); p['v'], p['f'] = v, f
print('stubs', {E[k]['pn']: tuple(round(z, 2) for z in zz) for k, zz in STUB_Z.items()})
MODE = os.environ.get('KMODE', 'int')            # int: the white pine frame only; ext: the Douglas fir, interior in grey
import kctx
EXT = {k for k, e in enumerate(E) if kctx.is_ext_el(e)}
if MODE == 'int':
    parts = [p for p in parts if (p['kind'] == 'timber' and p['k'] not in EXT) or
             (p['kind'] != 'timber' and kctx.hardware_owner_ok(p, E, lambda k: k not in EXT))]
else:
    kctx.PRED['grey'] = lambda p: p['kind'] == 'timber' and p['k'] not in EXT
    parts = [p for p in parts if p['kind'] == 'timber' or kctx.hardware_owner_ok(p, E, lambda k: k in EXT)]
    # the levels, clear heights and brace legs on an exterior sheet come from the Douglas fir only: the interior
    # frame is there in grey for reference, not to be dimensioned again
    class _ExtScene:
        def __init__(self, sc): self._sc = sc
        def __getattr__(self, a): return getattr(self._sc, a)
        @property
        def sections(self): return [(i, g) for i, g in self._sc.sections if parts[i]['kind'] != 'timber' or parts[i]['k'] in EXT]
    _lv0, _ah0, _bl0 = ep_section.LEVELS, ep_section.AFTER_LEVELS, ep_section.brace_legs
    ep_section.LEVELS = lambda ctx, l, V, sc, lp, zb, cut_top, axes: _lv0(ctx, l, V, _ExtScene(sc), [k for k in lp if k in EXT], zb, cut_top, axes)
    ep_section.AFTER_LEVELS = lambda pp, ink, ctx, l, V, sc, lp, zb, axes, box: _ah0(pp, ink, ctx, l, V, _ExtScene(sc), [k for k in lp if k in EXT], zb, axes, box)
    ep_section.brace_legs = lambda pp, ink, ctx, l, V, axes: _bl0(pp, ink, ctx, dict(l, pieces=[k for k in l['pieces'] if k in EXT]), V, axes)
lines = Fr.lines()
for l in lines:
    l['title'] = ('Porch frame, south' if l['name'] == 'P' else 'Porch frame, west' if (l['kind'], l['name']) == ('wall', 'A')
                  else f"{'Bent' if l['kind'] == 'bent' else 'Wall'} {l['name']}")
if MODE == 'int':
    for l in lines: l['pieces'] = [k for k in l['pieces'] if k not in EXT]; l['dropped'] = [k for k in l.get('dropped', []) if k not in EXT]
    RUN = [l for l in lines if l['pieces'] and not (l['kind'], l['name']) in (('bent', 'P'), ('wall', 'A'))]
else:
    # the porch frames, the eaves (bent 3 has every kind of rafter tail) and the south gable overhang
    def near_y(y, d): return [k for k in EXT if abs(float(E[k]['c'][1]) - y) < d]
    RUN = [l for l in lines if (l['kind'], l['name']) in (('bent', 'P'), ('wall', 'A'))]
    b3 = [l for l in lines if (l['kind'], l['name']) == ('bent', '3')][0]
    b3 = dict(b3, name='3', ext=near_y(71.7, 6.0)); b3['pieces'] = list(b3['pieces']) + [k for k in b3['ext'] if k not in b3['pieces']]
    b1 = [l for l in lines if (l['kind'], l['name']) == ('bent', '1')][0]
    gab = [k for k in EXT if float(E[k]['c'][1]) < -258 and float(E[k]['c'][2]) > 150]
    g1 = dict(b1, name='G', at=-275.0, pieces=list(b1['pieces']) + gab, ext=gab)
    lines.append(g1)
    RUN += [b3, g1]
    # v13: every exterior timber on a section (v12 left the porch side frames and the entry porch out)
    def ext_in(fx, fy, fz=lambda z: True):
        return [k for k in EXT if fx(np.asarray(E[k]['v'])[:, 0]) and fy(np.asarray(E[k]['v'])[:, 1]) and fz(float(E[k]['c'][2]))]
    wB = [l for l in lines if (l['kind'], l['name']) == ('wall', 'B')][0]
    wD = [l for l in lines if (l['kind'], l['name']) == ('wall', 'D')][0]
    for base, nm, x0, ttl in ((wB, 'PB', -139.6, 'Porch frame on grid B'), (wD, 'PD', 139.6, 'Porch frame on grid D')):
        pcs = ext_in(lambda x: x.min() - 0.5 < x0 < x.max() + 0.5, lambda y: y.max() < -262, lambda z: z < 180)
        pcs = [k for k in pcs if not (_kc.dn(E[k]) == 'brace' and abs(float(JS.P[k].L[0])) > 0.3)]   # braces across the line
        L_ = dict(base, name=nm, at=x0, pieces=pcs, ext=pcs, dropped=[], title=ttl, local=True)
        lines.append(L_); RUN.append(L_)
    b2 = [l for l in lines if (l['kind'], l['name']) == ('bent', '2')][0]
    ent = ext_in(lambda x: x.max() < -272, lambda y: (y.min() < -40) & (y.max() > -49) | (y.max() < -40) & (y.max() > -66) & (y.min() > -66))
    ent = [k for k in ent if float(np.asarray(E[k]['v'])[:, 1].min()) > -70]
    L_ = dict(b2, name='E', at=-44.4, pieces=ent, ext=ent, dropped=[], title='Entry porch, section at the bracket', local=True)
    lines.append(L_); RUN.append(L_)
    wA = [l for l in lines if (l['kind'], l['name']) == ('wall', 'A')][0]
    gt = ext_in(lambda x: x.min() - 0.5 < -331.4 < x.max() + 0.5, lambda y: (y.min() > -70) & (y.max() < 70))
    L_ = dict(wA, name='EG', at=-331.4, pieces=gt, ext=gt, dropped=[], title='Entry porch, gable frame', local=True)
    lines.append(L_); RUN.append(L_)
    print('extra ext lines', {l['name']: sorted(E[k]['pn'] for k in l['pieces']) for l in RUN[-4:]})
    for l in RUN:
        if 'ext' not in l: l['ext'] = [k for k in l['pieces'] if k in EXT]
json.dump({f"{l['kind']} {l['name']}": sorted(int(E[k]['pn'] or -1) for k in l['pieces']) for l in RUN},
          open(os.path.join(OUT, f'pieces_{MODE}.json'), 'w'))
json.dump({f"{l['kind']} {l['name']}": sorted(int(E[k]['pn'] or -1) for k in l['pieces']) for l in lines},
          open(os.path.join(OUT, f'pieces_all_{MODE}.json'), 'w'))
ctx = dict(E=E, X=X, F=Fr, JS=JS, fams=fams, parts=parts, lines=lines, project='The Debach Cottage', model='', screws=screws)
import csv
FLAGS = {}
from matplotlib.patches import Polygon as MPoly, Circle as MCirc
RODS = []
for x in RODHW:
    if not has(x['name'], ('all thread',)): continue
    v = x['v']; ax_ = int(np.argmax(np.ptp(v, 0))); c = v.mean(0)
    a = np.zeros(3); a[ax_] = 1.0
    t0, t1 = v[:, ax_].min(), v[:, ax_].max()
    ws = []
    for w in RODHW:
        if not has(w['name'], ('sq washer',)): continue
        wc = w['v'].mean(0); off = wc - c; off[ax_] = 0
        if np.linalg.norm(off) < 1.0 and t0 - 3 <= wc[ax_] <= t1 + 3: ws.append(wc[ax_])
    ws = sorted(ws)
    if len(ws) < 2: print('rod without two washers', x['id']); continue
    RODS.append(dict(id=x['id'], c=c, a=a, ax=ax_, w0=ws[0], w1=ws[-1]))
RD, WT, WW, NT, NC, NF = 0.75, 0.25, 3.0, 47 / 64, 1.443, 1.25     # Kayle: 3/4" rod, 3" x 1/4" washer, heavy hex nut
def poly(pp, pts, fc='white', lw=0.7, z=40, ls='-'):
    pp.ax.add_patch(MPoly(pts, closed=True, fc=fc, ec=ep_sheet.INK, lw=lw, zorder=z, ls=ls))
def seg(pp, a, b, lw=0.6, ls='-', z=41, color=None):
    pp.ax.plot([a[0], b[0]], [a[1], b[1]], color=color or ep_sheet.INK, lw=lw, ls=ls, zorder=z, solid_capstyle='butt')
def draw_rods(pp, V, ex, ey, ed, slab, ink=None):
    n = 0; at = []
    for r in RODS:
        c, a, k = r['c'], r['a'], r['ax']
        d = c @ ed
        av = np.array([a @ ex, a @ ey]); L = np.linalg.norm(av)
        def P(t, s_=0.0):                  # point at axis coordinate t, offset s_ across the rod in the view
            p = c.copy(); p[k] = t
            u, v_ = p @ ex, p @ ey
            q = np.array([float(x_) for x_ in V.P(u, v_)])
            return q + s_ * V.scale * nrm
        if L > 0.7:
            if not (slab[0] - 3 <= d <= slab[1] + 3): continue
            dv = av / L; nrm = np.array([-dv[1], dv[0]])
            # rod between the washers' inner faces: hidden in the timber
            for sgn in (1, -1):
                seg(pp, P(r['w0'] + WT / 2, sgn * RD / 2), P(r['w1'] - WT / 2, sgn * RD / 2), lw=0.55, ls=(0, (4, 2)))
            for t_w, out in ((r['w0'], -1), (r['w1'], 1)):
                wi, wo = t_w - out * WT / 2, t_w + out * WT / 2
                poly(pp, [P(wi, -WW / 2), P(wo, -WW / 2), P(wo, WW / 2), P(wi, WW / 2)], fc=ep_sheet.INK, lw=0.4)
                no = wo + out * NT; ch = 0.08
                poly(pp, [P(wo, -NC / 2), P(no - out * ch, -NC / 2), P(no, -NC / 2 + ch), P(no, NC / 2 - ch),
                          P(no - out * ch, NC / 2), P(wo, NC / 2)], lw=0.6)
                for f in (-0.36, 0.36): seg(pp, P(wo, f), P(no, f), lw=0.35)
                re_ = no + out * 0.3
                poly(pp, [P(no, -RD / 2), P(re_ - out * 0.04, -RD / 2), P(re_, -RD / 2 + 0.04), P(re_, RD / 2 - 0.04),
                          P(re_ - out * 0.04, RD / 2), P(no, RD / 2)], lw=0.5)
            seg(pp, P(r['w0'] - 2.2), P(r['w1'] + 2.2), lw=0.3, ls=(0, (10, 2, 2, 2)), color=ep_sheet.MUTED, z=39)
            n += 1
            q0, q1 = P(r['w0'] - WT / 2 - NT - 0.3), P(r['w1'] + WT / 2 + NT + 0.3)
            if ink is not None: ink.line(q0[0], q0[1], q1[0], q1[1], pad=0.03)
            at.append(tuple(P(r['w1'] + WT / 2 + NT / 2)))
        elif L < 0.3:
            t = np.array([r['w0'], r['w1']]); dd = []
            for tt in t:
                p = c.copy(); p[k] = tt; dd.append(p @ ed)
            if max(dd) < slab[0] or min(dd) > slab[1]: continue
            u, v_ = c @ ex, c @ ey; q = np.array([float(x_) for x_ in V.P(u, v_)])
            pp.ax.add_patch(MCirc(q, RD / 2 * V.scale, fc=ep_sheet.INK, ec=ep_sheet.INK, lw=0.4, zorder=41))
            n += 1; at.append(tuple(q))
    return n, at
import style_labels as SL, klabels, ep_draw
_ds = ep_draw.draw_screw
def draw_screw(pp, ink, V, s):
    """no screw in a timber the cut passes through or one seen end on (Kayle 11.18.26: "just the nice X")"""
    ed = V.sc.R[2]
    dbg = os.environ.get('DEBUGSCREW')
    def why(r):
        if dbg and (dbg == 'all' or s['host'] in EXT or s['into'] in EXT): print(CURV.get('v'), 'screw', E[s['host']]['pn'], '->', E[s['into']]['pn'], np.round(s['dir'], 2), r)
    if abs(np.asarray(s['dir']) @ ed) > 0.5: return why('end on')
    if MODE == 'int' and (s['host'] in EXT or s['into'] in EXT): return
    if MODE == 'ext' and not (s['host'] in EXT or s['into'] in EXT): return
    cut = {V.parts[i]['k'] for i, _ in V.sc.sections if V.parts[i]['kind'] == 'timber'}
    # Kayle's cloud 11.19.26 (TF15): the gable's plug screws into the lookouts show at every lookout, the lookout cut or not
    # Kayle's clouds 11.19.26 (TF8 "needs screws", TF15 the lookouts, TF17 rafter to ridge): a screw shows wherever the
    # timber it is driven from is seen, even where the one it goes into is cut or seen end on (a ridge, a plate)
    for k in (s['host'],):
        if k in cut or abs(np.asarray(JS.P[k].L) @ ed) > 0.7: return why('cut or end-on timber ' + str(E[k]['pn']))
    why('drawn')
    _ds(pp, ink, V, s)
CURV = {}
ep_draw.draw_screw = draw_screw
WALL_T = 0.75 + 7.25 + 0.625     # Slick S-3.2: 3/4" strapping on the frame, 2x8 framing, 5/8" CDX
ROOF_T = 0.75 + 14.0 + 0.625     # Slick S-3.2: 3/4" T&G on the frame, 14" TJI over-framing, 5/8" CDX
BAND = '#e4e4e4'
def draw_bands(pp, V, l):
    """the wall and roof build-ups as light grey bands, from the cut posts and rafters (Kayle 11.18.26, like Dan's sets)"""
    from shapely.geometry import LineString, Polygon, box as sbox
    from shapely.ops import unary_union
    from shapely.geometry import MultiPoint
    ex, ey = ep_section._SCENES[(l['kind'], l['name'])][1][:2]
    def hull(k):
        v = np.asarray(E[k]['v']); return MultiPoint(np.c_[v @ ex, v @ ey]).convex_hull
    pcs = [k for k in l['pieces'] if E[k]['mat'] != 'Material10']          # the interior frame carries the build-ups
    nm = lambda k: (E[k].get('name') or '').lower()
    posts = [hull(k) for k in pcs if 'post' in nm(k)]
    rafts = [hull(k) for k in pcs if 'rafter' in nm(k)]
    allp = [hull(k) for k in l['pieces']]
    if len(posts) < 2 or not rafts: return 0
    U = unary_union(rafts)
    # the outer faces: the outermost post or rafter end (a bent's end post can sit off the cut, bent 1 at B)
    ul = min([g.bounds[0] for g in posts] + [U.bounds[0]]); uh = max([g.bounds[2] for g in posts] + [U.bounds[2]])
    zb = min(g.bounds[1] for g in posts)
    us = np.linspace(U.bounds[0], U.bounds[2], 400); env = []
    for u in us:
        x = LineString([(u, U.bounds[1] - 1), (u, U.bounds[3] + 1)]).intersection(U)
        if not x.is_empty: env.append((u, x.bounds[3]))
    if len(env) < 10: return 0
    env = np.array(env)
    def ext_end(a, b, u):                          # carry the end slope out to the sheathing face
        m = (b[1] - a[1]) / (b[0] - a[0]); return (u, b[1] + m * (u - b[0]))
    wl, wh = ul - WALL_T, uh + WALL_T
    pts = [ext_end(env[5], env[0], wl - 2)] + [tuple(q) for q in env] + [ext_end(env[-6], env[-1], wh + 2)]
    # the peak: the two roof slopes carried to where they meet (the rafters stop short of it at the ridge or king post)
    P_ = np.array(pts); i_ = int(np.argmax(P_[:, 1])); xi = P_[i_, 0]
    Lm = (P_[:, 0] > xi - 36) & (P_[:, 0] < xi - 9); Rm = (P_[:, 0] > xi + 9) & (P_[:, 0] < xi + 36)
    if Lm.sum() > 3 and Rm.sum() > 3:
        a1, b1 = np.polyfit(P_[Lm, 0], P_[Lm, 1], 1); a2, b2 = np.polyfit(P_[Rm, 0], P_[Rm, 1], 1)
        if a1 > 0 > a2:
            xp = (b2 - b1) / (a1 - a2); yp = a1 * xp + b1
            pts = [tuple(q) for q in P_ if abs(q[0] - xi) >= 9]
            k_ = next(n for n, q in enumerate(pts) if q[0] > xp); pts.insert(k_, (xp, yp))
    solid = Polygon(pts + [(pts[-1][0], zb - 50), (pts[0][0], zb - 50)]).buffer(0)
    top = max(q[1] for q in pts) + ROOF_T + 20
    keep = sbox(wl, zb - 40, wh, top + 50)
    roofband = solid.buffer(ROOF_T, join_style=2, mitre_limit=10).difference(solid).intersection(keep)
    walls = [sbox(wl, zb, ul, top).intersection(solid), sbox(uh, zb, wh, top).intersection(solid)]
    band = unary_union([roofband] + walls).intersection(sbox(wl, zb, wh, top + 50)).difference(unary_union(allp).intersection(solid))   # a piece poking above the frame's outline (a rafter's tip) doesn't notch the band
    from matplotlib.patches import PathPatch
    from ep_draw import poly_path
    from shapely.affinity import affine_transform
    g = affine_transform(band, [V.scale, 0, 0, V.scale, V.op[0] - V.om[0] * V.scale, V.op[1] - V.om[1] * V.scale])
    for gg in getattr(g, 'geoms', [g]):
        if gg.geom_type == 'Polygon' and gg.area > 1e-4:
            pp.ax.add_patch(PathPatch(poly_path(gg), fc=BAND, ec='#b8b8b8', lw=0.25, zorder=1.2))
    return 1
MUD_X = -285.12; MUD_YS, MUD_YN = -72.0, 240.0      # the mudroom's west face and corners (Slick S-1.1, S-2.0; Kayle 11.18.26: brackets against the sheathing)
def draw_mud_elev(pp, V, l, ex, ey, ink=None):
    """the mudroom's west wall seen beyond the entry porch, its corners where in view (Kayle 11.19.26, "so we can tell where the brackets sit")"""
    from shapely.geometry import MultiPoint, box as sbox
    from shapely.ops import unary_union
    from shapely.affinity import affine_transform
    from matplotlib.patches import PathPatch
    from ep_draw import poly_path
    def hull(k):
        v = np.asarray(E[k]['v']); return MultiPoint(np.c_[v @ ex, v @ ey]).convex_hull
    H = [hull(k) for k in l['pieces']]
    U = unary_union(H); u0, z0, u1, z1 = U.bounds
    ua, ub = sorted(float(np.array([MUD_X, y, 0.0]) @ ex) for y in (MUD_YS, MUD_YN))
    lo, hi = max(ua, u0 - 24), min(ub, u1 + 24)
    wall = sbox(lo, 0.0, hi, z1 + 8).difference(U)
    g = affine_transform(wall, [V.scale, 0, 0, V.scale, V.op[0] - V.om[0] * V.scale, V.op[1] - V.om[1] * V.scale])
    # Kayle's cloud 11.19.26 (TF17): "why on gray background, fix this to match". The wall's face is the whole
    # background here, so it is left white like the other elevations; its corners show where they are in view
    from shapely.geometry import LineString
    for u in (ua, ub):                                # a corner of the mudroom in view: its edge, full height
        if u0 - 24 <= u <= u1 + 24:
            seen = LineString([(u, 0.0), (u, z1 + 8)]).difference(U)     # hidden where the porch's timbers stand in front
            for g_ in getattr(seen, 'geoms', [seen]):
                if g_.is_empty or g_.length < 0.5: continue
                (xa, za), (xb, zb) = list(g_.coords)[0], list(g_.coords)[-1]
                a = V.P(xa, za); b = V.P(xb, zb)
                seg(pp, (float(a[0]), float(a[1])), (float(b[0]), float(b[1])), lw=0.5)
                if ink is not None: ink.line(float(a[0]), float(a[1]), float(b[0]), float(b[1]))   # so labels keep off it
    bp = [k for k in l['pieces'] if _kc.dn(E[k]) == 'bracket post']        # the callout points at a bracket post
    if bp:
        g_ = hull(min(bp, key=lambda k: hull(k).centroid.x)); c_ = g_.centroid
        m = V.P(g_.bounds[0], c_.y)
    else: m = V.P((lo + u0) / 2 if lo < u0 - 6 else (u1 + hi) / 2, z1 * 0.35)
    return (float(m[0]), float(m[1]))
def scarf_gaps(y):
    """closed gaps between timbers in the plane y (x, z corners): a scarf's key slot, as the model leaves it"""
    import trimesh
    from shapely.geometry import Polygon
    from shapely.ops import unary_union
    ps = []
    for e in E:
        if not (e['bb'][0][1] < y < e['bb'][1][1]): continue
        s_ = trimesh.Trimesh(e['v'], e['f'], process=False).section(plane_origin=[0, y, 0], plane_normal=[0, 1, 0])
        if s_ is None: continue
        for ent in s_.entities:
            P = s_.vertices[ent.points][:, [0, 2]]
            if len(P) >= 3: ps.append(Polygon(P).buffer(0))
    out = []
    U = unary_union([q.buffer(0.02, join_style=2) for q in ps]).buffer(-0.02, join_style=2)   # closes the seams where faces touch
    for g in getattr(U, 'geoms', [U]):
        for r in getattr(g, 'interiors', []):
            h = Polygon(r)
            if not 1.0 < h.area < 12: continue
            mr = h.minimum_rotated_rectangle; c_ = np.asarray(mr.exterior.coords)[:4]
            if min(np.linalg.norm(c_[1] - c_[0]), np.linalg.norm(c_[2] - c_[1])) < 1.0: continue   # a sliver, not a key
            if h.area / mr.area < 0.95: continue                                              # a peg hole, not a key
            out.append([tuple(map(float, p)) for p in np.asarray(h.simplify(0.02).exterior.coords)[:-1]])
    print('scarf keys at y', y, [np.round(np.mean(k, 0), 2).tolist() for k in out])
    return out
DONE = {}
def label_section(style, pp, ink, ctx, l, V, sc, lp, slab, bounds, box):
    sc_, axes, look, slab_, segs = ep_section._SCENES[(l['kind'], l['name'])]
    ex, ey, ed = axes
    nr, at = draw_rods(pp, V, ex, ey, ed, slab, ink) if MODE == 'int' else (0, [])
    if l['kind'] == 'bent' and l['name'] in ('1', '2', '3', '4'):
        try: DONE['bands'] = draw_bands(pp, V, l)
        except Exception as e_: print('bands failed', l['name'], e_)
    if MODE == 'int':                            # the modelled 4" round stub tenon, 3/4" long, under every interior post
        # Kayle's cloud 11.19.26 (TF5, "missing tenon"): a post drawn in the section but not listed among its pieces
        # still gets its stub; it is in the section when its stub lies in the plane of the posts that are listed
        _pl = [float(STUB_C[q] @ ed) for q in STUB_Z if q in l['pieces']]
        for k, (z0, zb) in STUB_Z.items():
            if k not in l['pieces'] and not (_pl and min(abs(float(STUB_C[k] @ ed) - d) for d in _pl) < 1.0): continue
            c = STUB_C[k]; u = float(c @ ex); hw = STUB_W[k] @ np.abs(ex) / 2   # its own width across the view, from the model
            x0, y0 = [float(t) for t in V.P(u - hw, z0)]; x1, y1 = [float(t) for t in V.P(u + hw, zb)]
            for a, b in (((x0, y1), (x0, y0)), ((x0, y0), (x1, y0)), ((x1, y0), (x1, y1))): seg(pp, a, b, lw=0.55, ls=(0, (4, 2)))
            if ink is not None: ink.rect(x0, y0, x1, y1)
    extra = [dict(at=q, text='3/4" threaded rod, 3" plate washer, heavy hex nut each end, detail 1 on TF12', ats=list(at)) for q in at[:1]]
    if (l['kind'], l['name']) == ('bent', 'P'):      # porch plate scarf key, filled with (2) opposing oak wedges (Kayle 11.18.26)
        # the key is the gap the model leaves between the two plates where they lap, read from the model (11.19.26)
        for key in scarf_gaps(-378.5):
            q = [np.array([float(c) for c in V.P(np.array([x, -378.5, z]) @ ex, np.array([x, -378.5, z]) @ ey)]) for x, z in key]
            poly(pp, q, fc=ep_sheet.INK, lw=0.3, z=42)
            m = np.mean(q, axis=0)
            if ink is not None: ink.rect(m[0] - 0.05, m[1] - 0.05, m[0] + 0.05, m[1] + 0.05)
            extra.append(dict(at=(float(m[0]), float(m[1])), text='Scarf key, (2) opposing oak wedges, (8) TBS 8 from the top, detail 4 on TF18'))
        # Kayle's cloud 11.19.26 (TF14): "add 4 screws in each scarf blade from the top side", placed as detail 4 draws them
        for xm, L_mm in __import__('details14').SCARF_X:      # one per pair (Kayle 11.19.26: driven in pairs across from each other)
            pa = np.array([xm, -378.5, 115.0]); pb = np.array([xm, -378.5, 115.0 - L_mm / 25.4])
            a = V.P(pa @ ex, pa @ ey); b = V.P(pb @ ex, pb @ ey)
            a = (float(a[0]), float(a[1])); b = (float(b[0]), float(b[1]))
            seg(pp, a, b, lw=0.8, ls=(0, (4, 1.6)), z=43)
            seg(pp, (a[0] - 0.02, a[1]), (a[0] + 0.02, a[1]), lw=1.2, z=43)
    if (l['kind'], l['name']) == ('bent', 'G'):     # Kayle's cloud 11.19.26 (TF15): the plug screws into every lookout
        lk = [q for q in screws if q and q.get('ok') and q['host'] in l['pieces'] and q['into'] in l['pieces'] and _kc.dn(E[q['into']]) == 'lookout']
        if lk:
            mms = sorted({int(q['mm']) for q in lk}); q0 = max(lk, key=lambda q: float(np.asarray(q['head']) @ ex))
            mid = (np.asarray(q0['head']) + np.asarray(q0['tip'])) / 2; a = V.P(mid @ ex, mid @ ey)
            per = len(lk) // max(1, len({q['into'] for q in lk}))
            extra.append(dict(at=(float(a[0]), float(a[1])), text=f"({per}) TBS {'/'.join(map(str, mms))}, from the plugs into the lookout, every lookout"))
        print('gable lookout screws', len(lk), sorted({int(q['mm']) for q in lk}))
    rk = [q for q in screws if q and q.get('ok') and q.get('added') == 'ridge into king post' and q['host'] in l['pieces'] and q['into'] in l['pieces']]
    if rk:                                           # Kayle's clouds 11.19.26 (TF10): screws from the ridge into the king post
        q0 = min(rk, key=lambda q: float(np.asarray(q['head']) @ ex))
        mid = (np.asarray(q0['head']) + np.asarray(q0['tip'])) / 2; a = V.P(mid @ ex, mid @ ey)
        mms = '/'.join(map(str, sorted({int(q['mm']) for q in rk})))
        ats = []
        for q in rk:
            m_ = (np.asarray(q['head']) + np.asarray(q['tip'])) / 2; b = V.P(m_ @ ex, m_ @ ey); b = (float(b[0]), float(b[1]))
            if all(abs(b[0] - c[0]) + abs(b[1] - c[1]) > 0.05 for c in ats): ats.append(b)
        extra.append(dict(at=(float(a[0]), float(a[1])), ats=ats, text=f'(2) TBS 8 x {mms} toed in at 45°, from the top of the ridge into the king post, each ridge end, to confirm'))
        print('ridge into king post screws drawn', len(rk))
    if (l['kind'], l['name']) == ('wall', 'EG'):
        try: extra.append(dict(at=draw_mud_elev(pp, V, l, ex, ey, ink), text='Bracket post against the mudroom wall beyond, 2x8 and 5/8" CDX per Slick S-2.0'))
        except Exception as e_: print('mudroom failed', e_)
    if MODE == 'ext':                            # porch posts: a Timberlinx down into the PSL beam (detail 5, TF18)
        tl = []
        for x in X:
            if x['name'] != 'TL B175': continue
            v = np.asarray(x['v']); c = v.mean(0); d = float(c @ ed)
            if not (slab[0] - 3 <= d <= slab[1] + 3): continue
            # its whole length, top to bottom, and its width, as modelled (it was cut off at the beam's top, 11", before 11.19.26)
            u = float(c @ ex); zt = float(v[:, 2].max()); zb = float(v[:, 2].min()); hw = float(np.ptp(v @ ex)) / 2
            pa = V.P(u - hw, zb); pb = V.P(u + hw, zt)
            x0, y0 = float(pa[0]), float(pa[1]); x1, y1 = float(pb[0]), float(pb[1])
            for a, b in (((x0, y0), (x0, y1)), ((x0, y1), (x1, y1)), ((x1, y1), (x1, y0))): seg(pp, a, b, lw=0.55, ls=(0, (4, 2)))
            q = V.P(u, zb); tl.append((float(q[0]), float(q[1])))
        if tl: extra.append(dict(at=tl[0], ats=tl, text='Post into the PSL beam with a Timberlinx, detail 5 on TF18 typ.'))
        klabels.TAIL_NOTE = 'butts the sheathing, screwed in place from the roof side'
    if MODE == 'ext': lp = [k for k in lp if k in EXT]
    klabels.ONLY = EXT if MODE == 'ext' else None
    bounds = (max(bounds[0], box[0] - 0.5), bounds[1], bounds[2], bounds[3])   # no callout out past the height string
    klabels.label_cols(pp, ink, ctx, l, V, sc, lp, slab, bounds, box, extra)
    DONE['n'] = dict(rods=nr)
SL.label_section = label_section
SCALE = (0.25 * F_ / 12, '1/4" = 1\'-0"')
for l in RUN:
    kind = l['kind']
    key = f"{kind} {l['name']}"
    if want and key not in want: continue
    t = time.time()
    sc_l = None if kind == 'wall' and l['name'] != 'A' else SCALE
    ep_section._SCENES.pop((kind, l['name']), None)
    CURV['v'] = (kind, l['name'])
    # Kayle's clouds 11.19.26 (TF14): the porch frames' heights run from the top of the deck framing, the bottom of the 1 1/2" HDPE base
    ep_section.DATUM = (9.5, 'Top of deck framing') if MODE == 'ext' and (kind, l['name']) in (('bent', 'P'), ('wall', 'A')) else (11.25, 'Top of subfloor')
    ctx_l = ctx
    if l.get('local'):                           # a small frame: only its own timbers, and the house within 6" of them, drawn
        bb = np.concatenate([np.asarray(E[k]['v']) for k in l['pieces']]); lo_, hi_ = bb.min(0) - 6, bb.max(0) + 6
        def near_(p):
            v = np.asarray(p['v']); return np.all(v.max(0) >= lo_) and np.all(v.min(0) <= hi_)
        ctx_l = dict(ctx, parts=[p for p in parts if (p['kind'] == 'timber' and (p['k'] in l['pieces'] or near_(p))) or
                                 (p['kind'] != 'timber' and near_(p))])
    import matplotlib.pyplot as plt
    def _run():
        klabels.LENS.clear(); r = section_sheet(ctx_l, [l], sc_l, style='inline', keep=True)
        ls = list(klabels.LENS); klabels.LENS.clear()
        return r, ls, (sum(x > 1.0 for x, _ in ls), sum(x > 0.8 for x, _ in ls), max([x for x, _ in ls] or [0]))
    # Kayle 11.19.26, "shorten them up": a note that ended far away is placed first on a second try; the better kept
    klabels.PRIO = set(); (pp, tb), _ls, _sc = _run()
    _far = {t for x, t in _ls if x > 0.8 and t}
    if _far:
        klabels.PRIO = _far; (pp2, tb2), _ls2, _sc2 = _run(); klabels.PRIO = set()
        if _sc2 < _sc: plt.close(pp.fig); pp, tb, _ls, _sc = pp2, tb2, _ls2, _sc2
        else: plt.close(pp2.fig)
    print(f"  leaders {len(_ls)}: max {_sc[2]:.2f}, over 0.8: {_sc[1]}, over 1.0: {_sc[0]}  " +
          '; '.join(f"{t[:28]} {x:.2f}" for x, t in sorted(_ls, key=lambda q: -q[0])[:4] if x > 0.8), flush=True)
    FLAGS[key] = DONE.pop('n', None)
    if os.environ.get('DUMPHID'):
        _V = ep_section.LAST['V']; _sc = ep_section._SCENES[(kind, l['name'])]
        pickle.dump(dict(hid=_V.hid, vis=_V.vis, segs=_sc[4], axes=_sc[1], slab=_sc[3], parts=[(p['kind'], p.get('k'), p.get('name')) for p in _V.parts]),
                    open(os.path.join(OUT, f"hid_{MODE}_{kind}_{l['name']}.pkl"), 'wb'))
    fn = os.path.join(OUT, f"{'ext_' if MODE == 'ext' else ''}{kind}_{l['name']}.svg")
    pp.fig.savefig(fn, format='svg', transparent=True)
    pp.fig.savefig(fn[:-4] + '.png', dpi=float(os.environ.get('DPI', 110)) / F_, facecolor='white')
    kanno.export(pp, fn, view=os.path.basename(fn)[:-4])
    import matplotlib.pyplot as plt; plt.close(pp.fig)
    json.dump(tb, open(fn[:-4] + '.json', 'w'))
    print(key, FLAGS.get(key), tb.get('title'), f'{time.time() - t:.0f}s', flush=True)
