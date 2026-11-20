"""Place the TBS screws on a job and report: python probe_screws.py <job>"""
import sys, os, json, pickle, time
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.stdout.reconfigure(encoding='utf-8')
import numpy as np
from collections import Counter
from frame import load, Frame, has
import eng_screws
J = sys.argv[1]
job = json.load(open(os.path.join(J, 'job.json'), encoding='utf-8'))
E = [e for e in load(os.path.join(J, 'els.pkl')) if not has(e['name'], ('cutting block',))]
F = Frame(E, dict(job, steps=job.get('steps', [{}])))
JS = pickle.load(open(os.path.join(J, 'joints.pkl'), 'rb')); JS.E = E
t0 = time.time()
S = eng_screws.place_all(E, JS)
print(f'{len(S)} plugs, {sum(s["ok"] for s in S)} screws placed in {time.time() - t0:.0f}s')
ok = [s for s in S if s['ok']]
print('lengths:', dict(sorted(Counter(s['mm'] for s in ok).items())))
print('tilt:', dict(sorted(Counter(s['tilt'] for s in ok).items())))
pairs = Counter((E[s['host']]['name'], E[s['into']]['name'], s['mm'], s['tilt'] > 0) for s in ok)
for (h, i, mm, tilted), n in sorted(pairs.items(), key=lambda t: (t[0][0], t[0][1], t[0][2])):
    em = [s['embed'] for s in ok if (E[s['host']]['name'], E[s['into']]['name'], s['mm'], s['tilt'] > 0) == (h, i, mm, tilted)]
    print(f"  {n:3d}  {h:13s} -> {i:13s}  TBS {mm}{'  tilted' if tilted else ''}   in the next timber {min(em):.2f} to {max(em):.2f} in")
for s in S:
    if not s['ok']:
        pl = JS.plugs[s['plug']]
        h = s.get('host')
        print('  NOT PLACED:', E[h]['name'] if h is not None else '?', E[h]['pn'] if h is not None else '', F.grid_of(E[h]) if h is not None else '',
              s['why'])
pickle.dump(S, open(os.path.join(J, 'screws_probe.pkl'), 'wb'))
