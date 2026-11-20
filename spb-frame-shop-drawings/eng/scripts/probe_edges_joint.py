"""The raw edges near a joint on a bent section, and whether the receiving timber's pocket reaches its front face.
python probe_edges_joint.py <job> <bent> pnA-pnB [...]"""
import sys, os, json, pickle
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import numpy as np
from frame import load, Frame, has
import eng_joints2 as ej
import ep_section
J, BENT = sys.argv[1], sys.argv[2]
pairs = [tuple(p.split('-')) for p in sys.argv[3:]]
job = json.load(open(os.path.join(J, 'job.json'), encoding='utf-8'))
E = [e for e in load(os.path.join(J, 'els.pkl')) if not has(e['name'], ('cutting block',))]
X = pickle.load(open(os.path.join(J, 'extras.pkl'), 'rb'))
X = [x for x in X if not has(x['name'], ('cutting block',)) and np.ptp(x['v'], axis=0).min() > 0.05]
F = Frame(E, dict(job, steps=job.get('steps', [{}])))
JS = pickle.load(open(os.path.join(J, 'joints.pkl'), 'rb')); JS.E = E
parts = [dict(v=e['v'], f=e['f'], pn=e['pn'], name=e['name'], mat=e['mat'], kind='timber', k=k) for k, e in enumerate(E)] + \
        [dict(v=x['v'], f=x['f'], pn='', name=x['name'], mat=x.get('mat') or '', kind='hardware') for x in X]
lines = F.lines()
ctx = dict(E=E, X=X, F=F, JS=JS, parts=parts, lines=lines)
l = [l for l in lines if l['kind'] == 'bent' and l['name'] == BENT][0]
sc, axes, look, slab = ep_section.scene_for(ctx, l)
segs = sc.edges()
R = np.array(axes)
lp = set(l['pieces'])
for a, b in pairs:
    js = [j for j in JS.joints if {str(E[j['A']]['pn']), str(E[j['B']]['pn'])} == {a, b} and (j['A'] in lp or j['B'] in lp)]
    j = js[0]
    c = np.asarray(j['at']) @ R.T
    print(f"\n== {a}-{b}: {j['kind']} A={E[j['A']]['name']} {E[j['A']]['pn']}  B={E[j['B']]['name']} {E[j['B']]['pn']}"
          f"  depth={j.get('depth')} housing={j.get('housing')}  at (u,v,d)={np.round(c, 2)}")
    # does the pocket in A reach A's front and back faces?
    qa = E[j['A']]['v'] @ R.T; qb = E[j['B']]['v'] @ R.T
    print(f"   A front/back d: {qa[:, 2].min():.3f} / {qa[:, 2].max():.3f}    B front/back d: {qb[:, 2].min():.3f} / {qb[:, 2].max():.3f}")
    near = np.hypot(qa[:, 0] - c[0], qa[:, 1] - c[1]) < 6
    ds = np.round(np.unique(np.round(qa[near, 2], 3)), 3)
    print(f"   A's vertex depths within 6in of the joint: {ds[:20]}")
    for i, x0, y0, x1, y1, seen in segs:
        if parts[i]['kind'] != 'timber': continue
        mx, my = (x0 + x1) / 2, (y0 + y1) / 2
        if abs(mx - c[0]) > 7 or abs(my - c[1]) > 7: continue
        ln = np.hypot(x1 - x0, y1 - y0)
        if ln < 0.05: continue
        print(f"   {'seen  ' if seen else 'hidden'} {parts[i]['name']:12s} {str(parts[i]['pn']):4s} "
              f"({x0 - c[0]:6.2f},{y0 - c[1]:6.2f}) -> ({x1 - c[0]:6.2f},{y1 - c[1]:6.2f})  {ln:5.2f}in")
