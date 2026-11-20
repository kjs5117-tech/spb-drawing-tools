"""Oak pieces that pass through no joint, with the timber they sit in and what lies along their axis:
python probe_stray_pegs.py <job>"""
import sys, os, json, pickle
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.stdout.reconfigure(encoding='utf-8')
import numpy as np
from frame import load, Frame, has
from eng_screws import Placer
J = sys.argv[1]
job = json.load(open(os.path.join(J, 'job.json'), encoding='utf-8'))
E = [e for e in load(os.path.join(J, 'els.pkl')) if not has(e['name'], ('cutting block',))]
F = Frame(E, dict(job, steps=job.get('steps', [{}])))
JS = pickle.load(open(os.path.join(J, 'joints.pkl'), 'rb')); JS.E = E
used = {id(p['peg']) for j in JS.joints for p in j['pegs']}
stray = [p for p in JS.pegs if id(p) not in used]
P = Placer(E)
for p in stray:
    c, a = np.asarray(p['c']), np.asarray(p['axis'])
    inside = [k for k in range(len(E)) if JS.mesh(k).contains([c])[0]] if hasattr(JS, 'mesh') else []
    host = inside[0] if inside else None
    along = []
    for sgn in (1, -1):
        d = a * sgn
        hits = []
        for k in P.near(c, d, 20):
            for r0, r1 in P.runs(k, c, d):
                if r1 > 0: hits.append((round(max(r0, 0), 2), round(r1, 2), E[k]['name'], str(E[k]['pn'])))
        along.append(sorted(hits)[:3])
    print(f"{p['dia']}x{p['len']}  at {F.grid_of(dict(c=c, bb=(c, c)) ) if False else ''}{np.round(c, 1)}  in {E[host]['name'] + ' ' + str(E[host]['pn']) if host is not None else 'nothing'}")
    print('    +axis:', along[0])
    print('    -axis:', along[1])
