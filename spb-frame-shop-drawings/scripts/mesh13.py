"""the cover's mesh from the 8:20 model (engjob3), interior and exterior marked for the two timber colours"""
import sys, pickle, numpy as np
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import spbpaths as _P
sys.path.insert(0, _P.SKILL + 'eng/scripts')
from frame import load, has
import kctx
E = [e for e in load(_P.JOB + 'els.pkl') if not has(e['name'], ('cutting block',))]
Vs, Fs, IDs, GRP = [], [], [], []; n = 0
for i, e in enumerate(E):
    v = np.asarray(e['v'], float); f = np.asarray(e['f'], int)
    Vs.append(v); Fs.append(f + n); IDs.append(np.full(len(f), i)); n += len(v)
    GRP.append((e['name'], 'Exterior' if kctx.is_ext_el(e) else 'Interior'))
V = np.concatenate(Vs); print('new V range', V.min(0), V.max(0), 'ext', sum(g[1] == 'Exterior' for g in GRP), 'of', len(GRP))
k = 16.891 / (V.max(0) - V.min(0)).max()        # the render's lighting and grain were tuned at this size (Debach v9)
pickle.dump(dict(V=V * k, F=np.concatenate(Fs), ID=np.concatenate(IDs), GRP=GRP), open(_P.work('mesh.pkl'), 'wb'))
print('scale', k)
