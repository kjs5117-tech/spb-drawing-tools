"""Read every joint from the model's solids once and save it as job/joints.pkl, which the section, plan and list
scripts load. Run after extract_ifc and survey, and again whenever the IFC changes.
    python3 make_joints.py <job dir>"""
import os, sys, pickle, time
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'eng', 'scripts'))
from frame import load, has
import eng_joints2 as ej
J = sys.argv[1]; T0 = time.time()
E = [e for e in load(os.path.join(J, 'els.pkl')) if not has(e['name'], ('cutting block',))]
X = pickle.load(open(os.path.join(J, 'extras.pkl'), 'rb')) if os.path.exists(os.path.join(J, 'extras.pkl')) else []
X = [x for x in X if not has(x['name'], ('cutting block',)) and np.ptp(x['v'], axis=0).min() > 0.05]   # flat: cadwork grid marks
cen = np.mean([e['c'][:2] for e in E], axis=0)
JS = ej.Joints(E, X, cen); JS._mesh = {}
pickle.dump(JS, open(os.path.join(J, 'joints.pkl'), 'wb'))
print(f'{len(JS.joints)} joints, {len(ej.families(JS))} kinds; {time.time() - T0:.0f}s')
