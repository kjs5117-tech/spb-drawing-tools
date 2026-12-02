"""Dump the Debach joinery, timbers and hardware to JSON for build18 to set as tables (no production numbers).
    python eng_lists_debach.py <job dir> <out json>"""
import sys, os, json, pickle
SC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HERE = os.path.join(SC, 'eng', 'scripts'); sys.path.insert(0, HERE); sys.dont_write_bytecode = True
import numpy as np
from collections import Counter, defaultdict
from frame import load, Frame, has
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import eng_joints2 as ej, eng_screws, plumb_patch
from ep_sheet import ftin, frac, nominal
from ep_details import summary
J, OUT = sys.argv[1], sys.argv[2]
job = json.load(open(os.path.join(J, 'job.json'), encoding='utf-8'))
E = [e for e in load(os.path.join(J, 'els.pkl')) if not has(e['name'], ('cutting block',))]
X = pickle.load(open(os.path.join(J, 'extras.pkl'), 'rb'))
X = [x for x in X if not has(x['name'], ('cutting block',)) and np.ptp(x['v'], axis=0).min() > 0.05]
Fr = Frame(E, dict(job, steps=job.get('steps', [{}])))
_BN = {-251.6: '1', -71.7: '2', 71.7: '3', 251.6: '4', -378.5: 'P'}
Fr.YL = sorted(_BN); Fr.YN = dict(_BN)
JS = pickle.load(open(os.path.join(J, 'joints.pkl'), 'rb')); JS.E = E
import kctx as _kc; _kc.set_display(E, JS)
screws = eng_screws.place_all(E, JS)
import kfix; print('D4 corner as tenon:', kfix.corner_tenon(JS))           # Dec 2 model: D4 read the other way round
fams = ej.families(JS)
import kfam; KF = kfam.bind(fams)                                              # numbering kept through a model change
import kfix; print('J3 as tenon:', kfix.j3_tenon(JS, fams))                    # Kayle's cloud 11.19.26 (TF11)
# Kayle 11.20.26: "can you just delete the screws on TF10": the ridge into king post screws are off
# print('ridge into king post screws:', kfix.ridge_kp_screws(E, JS, screws))
def where(p):
    x = min(Fr.XL, key=lambda v: abs(v - p[0])); y = min(Fr.YL, key=lambda v: abs(v - p[1]))
    return Fr.XN[x] + Fr.YN[y]
# Kayle's edits 11.19.26: the joints named as Kayle retyped them on the sheets ("milled housing" is what SP&B calls a
# short tenon with rounded edges, a locator tenon)
KAYLE_JOINT = {'J39': lambda t: '1" deep milled housing', 'J48': lambda t: '2" diminished housing with locator tenon',
               'J17': lambda t: '1/2" housing', 'J16': lambda t: t.replace(' tenon', ' bypass tenons', 1),
               'J11': lambda t: 'opposing birdsmouthed rafters', 'J49': lambda t: 'opposing birdsmouthed rafters'}
SPEC = {'<Beige>1': 'EWP', 'Material10': 'DF'}
out = dict(families=[], timbers=[], hardware=[], counts={})
for f in fams:
    F = dict(id=f['id'], name=f['name'][0].upper() + f['name'][1:], kind=f['kind'], count=f['count'], rows=[])
    for js in f['kinds']:
        j = js[0]; pg = j['pegs']
        tb = Counter(s['mm'] for jj in js for s in jj.get('tbs', []))
        F['rows'].append(dict(
            var=j['var'] or '', n=len(js), timber=E[j['B']]['dname'], into=sorted({E[jj['A']]['dname'] for jj in js}),
            joint=KAYLE_JOINT.get(next((o for o, n in KF.items() if n == f['id']), None), lambda t: t)(summary(j).split(', (')[0] if j['kind'] != 'bearing' else 'bears on'),
            pegs=(f"({len(pg)}) {frac(pg[0]['peg']['dia'], '')} oak" if pg else ''),
            edge=', '.join(sorted({frac(p['edge'], '') for p in pg if p['edge'] is not None})),
            relish=', '.join(sorted({frac(p['relish'], '') for p in pg if p['relish'] is not None})),
            tbs=', '.join(f"{n} × {mm}" for mm, n in sorted(tb.items())),
            at=sorted({where(jj['at']) for jj in js})))
    out['families'].append(F)
out['counts']['joints'] = len(JS.joints)
out['kayle_fams'] = KF
# timbers grouped: name, size, species, length
grp = defaultdict(list)
for k, e in enumerate(E):
    P = JS.P[k]; a, b = sorted((float(P.T1), float(P.T2)))
    key = (e['dname'][0].upper() + e['dname'][1:], nominal(a, b), SPEC.get(e['mat'], e['mat']), round(float(P.len) * 8) / 8, frac(a, ''), frac(b))
    grp[key].append(where(e['c']))
order = {n: i for i, n in enumerate(['Post', 'Queen post', 'King post', 'Bracket post', 'Beam', 'Girt', 'Joist', 'Plate', 'Bracket arm', 'Lookout', 'Brace', 'Collar',
                                     'Rafter', 'Rafter tail', 'Fly rafter', 'Purlin', 'Ridge'])}
for (name, nom, sp, L, a, b), ws in sorted(grp.items(), key=lambda t: (order.get(t[0][0], 99), t[0][2], t[0][1], -t[0][3])):
    out['timbers'].append(dict(name=name, size=nom, species=sp, dressed=f'{a} × {b}', len=ftin(L), qty=len(ws),
                               at=', '.join(sorted(set(ws)))))
out['counts']['timbers'] = len(E)
pegs = Counter((p['dia'], p['len']) for p in JS.pegs)
plugs = Counter((p['dia'], p['len']) for p in JS.plugs if not p.get('twin'))
out['pegs'] = [dict(n=n, dia=frac(d), len=frac(l)) for (d, l), n in sorted(pegs.items(), key=lambda t: -t[1])]
out['plugs'] = [dict(n=n, dia=frac(d), len=frac(l)) for (d, l), n in sorted(plugs.items(), key=lambda t: -t[1])]
out['tbs'] = dict(sorted(Counter(s['mm'] for s in screws if s['ok']).items()))
out['tbs_fail'] = sum(1 for s in screws if not s['ok'] and s.get('host') is not None)   # no stocked length fits: screwed, length to suit
out['tbs_fail_at'] = dict(Counter(where(JS.plugs[s['plug']]['c']) for s in screws if not s['ok'] and s.get('host') is not None))
out['plugs_loose'] = [where(JS.plugs[s['plug']]['c']) for s in screws if not s['ok'] and s.get('host') is None]   # a plug with no timber round it: a model slip, no screw
_lp = Counter((JS.plugs[s['plug']]['dia'], JS.plugs[s['plug']]['len']) for s in screws if not s['ok'] and s.get('host') is None)
for r in out['plugs']:                              # not cut, so not counted (Dec 2 model: 4 plugs in the air above the C2, C3 joists)
    r['n'] -= sum(n for (d, l), n in _lp.items() if frac(d) == r['dia'] and frac(l) == r['len'])
out['tbs_added'] = dict(Counter(s['added'] for s in screws if s['ok'] and s.get('added')))   # screws with no plug over them
out['other'] = [dict(name=n, dia=frac(d), len=frac(l), n=c) for (n, d, l), c in
                Counter((o['name'], o['dia'], o['len']) for o in JS.other).items()]
out['extras'] = dict(Counter((x['name'] or '') for x in X))
# Jeff's redline (Dec 2 model): oak splines at the plate to dormer post joints, as cadwork exports them (named "spline")
_sp = defaultdict(list)
for x in X:
    if has(x['name'] or '', ('spline',)):
        d = sorted(np.ptp(np.asarray(x['v'], float), axis=0)); _sp[tuple(round(v * 16) / 16 for v in d)].append(where(np.asarray(x['v'], float).mean(0)))
out['splines'] = [dict(n=len(w), size=' × '.join(frac(v, '') for v in k[:-1]) + ' × ' + frac(k[-1]), at=', '.join(sorted(set(w)))) for k, w in _sp.items()]
json.dump(out, open(OUT, 'w'), indent=1, default=str)
print('fams', len(fams), 'joints', len(JS.joints), 'timber rows', len(out['timbers']), 'tbs', out['tbs'], 'fail', out['tbs_fail'])
print(out['pegs'], out['plugs'], out['other'], out['extras'])
