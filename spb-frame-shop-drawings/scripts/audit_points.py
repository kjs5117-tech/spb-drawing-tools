"""Kayle 11.19.26 ("should i be worried about other errors?"): every place the drawings put a part from a worked-out
point, checked against the model's own geometry. Prints each check and the worst difference in inches.
    python3 audit_points.py <job dir>"""
import sys, os, pickle, json
import numpy as np
SC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(SC, 'eng', 'scripts'))
from frame import load, Frame, has
import trimesh
J = sys.argv[1]
E = [e for e in load(os.path.join(J, 'els.pkl')) if not has(e['name'], ('cutting block',))]
X = pickle.load(open(os.path.join(J, 'extras.pkl'), 'rb'))
job = json.load(open(os.path.join(J, 'job.json')))
F = Frame(E, dict(job, steps=job.get('steps', [{}])))
JS = pickle.load(open(os.path.join(J, 'joints.pkl'), 'rb'))
R = []
def rep(name, worst, n, note=''):
    R.append((name, worst, n, note)); print(f'{name:58s} n={n:3d}  worst {worst:6.3f} in  {note}', flush=True)

# 1. posts: the centre the grids, strings, post schedule and plan marks use (the post's box) against the centre of
#    the post's own cross-section a third and two thirds up, clear of the joinery at its ends
up = [k for k, e in enumerate(E) if abs(float(JS.P[k].L[2])) > 0.95]
worst, bad = 0.0, []
for k in up:
    e = E[k]; m = trimesh.Trimesh(e['v'], e['f'], process=False)
    z0, z1 = e['bb'][0][2], e['bb'][1][2]; cs = []
    for f in (0.33, 0.5, 0.67):
        s = m.section(plane_origin=[0, 0, z0 + (z1 - z0) * f], plane_normal=[0, 0, 1])
        if s is None: continue
        p, _ = s.to_2D(); pg = p.polygons_full
        if not pg: continue
        g = max(pg, key=lambda q: q.area); b = g.bounds
        # back to world xy: to_2D's transform
        T = _[0] if isinstance(_, tuple) else _
        c2 = np.array([(b[0] + b[2]) / 2, (b[1] + b[3]) / 2, 0, 1.0]); cw = (T @ c2)[:3]
        cs.append(cw[:2])
    if not cs: continue
    c = np.mean(cs, 0); d = float(np.linalg.norm(c - e['c'][:2]))
    if d > worst: worst = d
    if d > 1 / 16: bad.append((e['pn'], e['name'], round(d, 3)))
rep('Posts: centre used for grids and strings vs the shaft', worst, len(up), f'off by more than 1/16": {bad[:8]}')

# 2. threaded rods and washers: drawn from the mean of their vertices
def vm(v): return np.asarray(v).mean(0)
def bc(v): v = np.asarray(v); return (v.min(0) + v.max(0)) / 2
rods = [x for x in X if has(x['name'], ('all thread', 'sq washer', 'nut 3/4'))]
w = max([float(np.linalg.norm((vm(x['v']) - bc(x['v']))[[i for i in range(3) if i != int(np.argmax(np.ptp(x['v'], 0)))]])) for x in rods], default=0)
rep('Rods, washers, nuts: drawn centre vs their box', w, len(rods), 'across the rod (the length comes from the washers)')

# 3. Timberlinx: drawn from the mean of its vertices, 1.06" wide, down to 11" (fixed)
tl = [x for x in X if x['name'] == 'TL B175']
w = max([float(np.linalg.norm((vm(x['v']) - bc(x['v']))[:2])) for x in tl], default=0)
zb = [round(float(np.asarray(x['v'])[:, 2].min()), 3) for x in tl]; wd = [round(float(np.ptp(np.asarray(x['v'])[:, :2], 0).min()), 3) for x in tl]
rep('Timberlinx: drawn centre vs its box', w, len(tl), f'model bottoms {sorted(set(zb))} (drawn at 11.0); widths {sorted(set(wd))} (drawn 1.06)')

# 4. stub tenons: centre and size as drawn now, against the post above
st = [k for k in up if E[k]['mat'] != 'Material10' and E[k]['bb'][0][2] < 11.25 + 3]
worst, info = 0.0, []
for k in st:
    v = np.asarray(E[k]['v']); z0 = v[:, 2].min(); w0 = v[np.abs(v[:, 2] - z0) < 0.01]
    if np.ptp(w0[:, 0]) > 4.2 and np.ptp(w0[:, 1]) > 4.2: continue
    c = (w0.min(0) + w0.max(0)) / 2
    d = float(np.linalg.norm(c[:2] - E[k]['c'][:2])); worst = max(worst, d)
    info.append((E[k]['pn'], round(float(np.ptp(w0[:, 0])), 3), round(float(np.ptp(w0[:, 1])), 3), round(d, 3)))
rep('Stub tenons: centre vs the post (drawn 4" round)', worst, len(info), f'sizes {sorted(set((a, b) for _, a, b, _ in info))}')
bear = sorted(set(round(float(sorted(set(np.round(np.asarray(E[k]['v'])[:, 2], 3)))[1]), 3) for k in st))
rep('Interior posts: bearing face (drawn subfloor top 11.25)', 0, len(st), f'model bearing faces {bear}')

# 5. pegs and plugs: their box centre and axis (used for joint notes, edge distances, screws)
pg = [x for x in X if x['kind'] in ('IfcMechanicalFastener', 'IfcFastener')]
w = max([float(np.linalg.norm(vm(x['v']) - bc(x['v']))) for x in pg], default=0)
rep('Pegs and plugs: box centre vs vertex mean (symmetry)', w, len(pg), 'a large number would mean an odd-shaped peg')

# 6. porch scarf key: four corners typed into the drawing script
key = [(-110.83, 111.51), (-108.38, 111.01), (-108.75, 109.24), (-111.19, 109.74)]
kc = np.mean(key, 0)
near = []
for x in list(X) + E:
    v = np.asarray(x['v']); c = bc(v)
    if abs(c[1] + 378.5) < 12 and abs(c[0] - kc[0]) < 6 and abs(c[2] - kc[1]) < 6 and np.ptp(v, 0).max() < 14:
        near.append((x['name'], x.get('pn', ''), np.round(c, 2).tolist(), np.round(np.ptp(v, 0), 2).tolist()))
rep('Porch scarf key: typed corners, centre (x, z)', 0, len(key), f'centre {np.round(kc, 2).tolist()}; model parts there: {near}')
json.dump([list(r) for r in R], open('audit_points.json', 'w'), indent=1, default=str)
