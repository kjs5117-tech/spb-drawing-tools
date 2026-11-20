"""Close looks at joints on a bent section: python probe_joints_close.py <job> <out dir> <bent> pnA-pnB [pnA-pnB...]"""
import sys, os, json, pickle
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import numpy as np
from PIL import Image
from frame import load, Frame, has
from ep_sheet import setup_fonts, H as PAPER_H
import eng_joints2 as ej
import ep_section
J, OUT, BENT = sys.argv[1], sys.argv[2], sys.argv[3]
pairs = [tuple(p.split('-')) for p in sys.argv[4:]]
os.makedirs(OUT, exist_ok=True)
setup_fonts(os.path.join(SKILL, 'assets', 'fonts'))
job = json.load(open(os.path.join(J, 'job.json'), encoding='utf-8'))
E = [e for e in load(os.path.join(J, 'els.pkl')) if not has(e['name'], ('cutting block',))]
X = pickle.load(open(os.path.join(J, 'extras.pkl'), 'rb'))
X = [x for x in X if not has(x['name'], ('cutting block',)) and np.ptp(x['v'], axis=0).min() > 0.05]
F = Frame(E, dict(job, steps=job.get('steps', [{}])))
JS = pickle.load(open(os.path.join(J, 'joints.pkl'), 'rb')); JS.E = E
fams = ej.families(JS)
parts = [dict(v=e['v'], f=e['f'], pn=e['pn'], name=e['name'], mat=e['mat'], kind='timber', k=k) for k, e in enumerate(E)] + \
        [dict(v=x['v'], f=x['f'], pn='', name=x['name'], mat=x.get('mat') or '', kind='hardware') for x in X]
lines = F.lines()
for l in lines: l['title'] = f"{'Bent' if l['kind'] == 'bent' else 'Wall'} {l['name']}"
ctx = dict(E=E, X=X, F=F, JS=JS, fams=fams, parts=parts, lines=lines)
g = [g for g in ep_section.similar_groups(ctx, 'bent') if g[0]['name'] == BENT][0]
style = os.environ.get('STYLE', 'inline_tags')
pp, tb = ep_section.section_sheet(ctx, g, ep_section.SCALES[1], style=style)
V = ep_section.LAST['V']
DPI = 400
tmp = os.path.join(OUT, '_full.png')
pp.fig.savefig(tmp, dpi=DPI, facecolor='white')
im = Image.open(tmp)
lp = set(g[0]['pieces'])
for a, b in pairs:
    js = [j for j in JS.joints if {str(E[j['A']]['pn']), str(E[j['B']]['pn'])} == {a, b} and (j['A'] in lp or j['B'] in lp)]
    for n, j in enumerate(js):
        x, y = V.world(np.asarray(j['at']))[0]
        r = 1.6
        box = (int((x - r) * DPI), int((PAPER_H - y - r) * DPI), int((x + r) * DPI), int((PAPER_H - y + r) * DPI))
        name = f'{BENT}_{a}-{b}_{n}_{style}.png'
        im.crop(box).save(os.path.join(OUT, name))
        print(name, j['kind'], 'A', E[j['A']]['name'], E[j['A']]['pn'], 'B', E[j['B']]['name'], E[j['B']]['pn'],
              'depth', j.get('depth'), 'housing', j.get('housing'))
os.remove(tmp)
