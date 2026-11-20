"""Build the engineering set in the assembly look for a job folder (els.pkl, extras.pkl, model.json, job.json).

    python ep_build.py <job dir> [TF5,TF6,...]      only those sheets, for proofing

Writes <job>/<Name>_Frame_Engineering.pdf (or ..._proof.pdf)."""
import sys, os, json, pickle, datetime, time
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.environ.get('SPB_SKILL', os.path.dirname(HERE))
sys.path.insert(0, HERE)
sys.stdout.reconfigure(encoding='utf-8')
import numpy as np
from frame import load, Frame, has
from render import swatch
from matplotlib.backends.backend_pdf import PdfPages
from ep_sheet import setup_fonts, FIELD
import eng_joints2 as ej
from ep_section import section_sheet, scene_for, pick_scale, similar_groups, SCALES

T0 = time.time()
J = sys.argv[1]
only = set(sys.argv[2].split(',')) if len(sys.argv) > 2 else None
job = json.load(open(os.path.join(J, 'job.json'), encoding='utf-8')) if os.path.exists(os.path.join(J, 'job.json')) else {}
meta = json.load(open(os.path.join(J, 'model.json'), encoding='utf-8'))
setup_fonts(os.path.join(SKILL, 'assets', 'fonts'))
LOGO = os.path.join(SKILL, 'assets', 'settlement-horizontal-small-ink.pdf')

E = [e for e in load(os.path.join(J, 'els.pkl')) if not has(e['name'], ('cutting block',))]
X = pickle.load(open(os.path.join(J, 'extras.pkl'), 'rb')) if os.path.exists(os.path.join(J, 'extras.pkl')) else []
X = [x for x in X if not has(x['name'], ('cutting block',)) and np.ptp(x['v'], axis=0).min() > 0.05]   # flat: cadwork grid marks
F = Frame(E, dict(job, steps=job.get('steps', [{}])))
cen = np.mean([e['c'][:2] for e in E], axis=0)
cache = os.path.join(J, 'joints.pkl')
if os.path.exists(cache) and os.path.getmtime(cache) > max(os.path.getmtime(os.path.join(HERE, 'eng_joints2.py')),
                                                           os.path.getmtime(os.path.join(J, 'els.pkl'))):
    JS = pickle.load(open(cache, 'rb')); JS.E = E
else:
    JS = ej.Joints(E, X, cen); JS._mesh = {}
    pickle.dump(JS, open(cache, 'wb'))
import eng_screws                                     # a TBS screw under every plug (not modelled: placed here)
screws = eng_screws.place_all(E, JS)
print(f"{sum(s['ok'] for s in screws)} of {len(screws)} plugs have a TBS screw")
fams = ej.families(JS)
print(f'{len(JS.joints)} joints, {len(fams)} details; {time.time() - T0:.0f}s')

parts = [dict(v=e['v'], f=e['f'], pn=e['pn'], name=e['name'], mat=e['mat'], kind='timber', k=k) for k, e in enumerate(E)] + \
        [dict(v=x['v'], f=x['f'], pn='', name=x['name'], mat=x.get('mat') or '', kind='hardware') for x in X]
lines = F.lines()
for l in lines: l['title'] = f"{'Bent' if l['kind'] == 'bent' else 'Wall'} {l['name']}"
project = job.get('project', meta.get('project', 'Frame'))
model = job.get('model', meta.get('file', ''))
ctx = dict(E=E, X=X, F=F, JS=JS, fams=fams, parts=parts, lines=lines, project=project, model=model, screws=screws)

from collections import Counter
roles = job.get('species_roles') or {}
species = [(m, roles.get(m, '')) for m, _ in Counter(e['mat'] for e in E).most_common()]
today = datetime.date.today()
# the engineer in the title strip: Fire Tower Engineered Timber unless job.json names another ("engineer":
# {"logo": a file in assets/ or a path, "contact": [lines]} or {"name": ...}; null for none)
FIRE_TOWER = dict(logo='fire-tower-engineered-timber-ink.png',
                  contact=['Delran, NJ  ·  Calumet, MI  ·  Laramie, WY', 'www.ftet.com  ·  401.654.4600'])
engineer = job.get('engineer', FIRE_TOWER) or {}
if engineer.get('logo') and not os.path.isabs(engineer['logo']):
    engineer = dict(engineer, logo=os.path.join(SKILL, 'assets', engineer['logo']))
tb_base = dict(project=project, set='Timber frame drawings for engineering review', date=f'{today:%B} {today.day}, {today.year}',
               model=model, status='For review. Not for construction until stamped.', engineer=engineer)

def kind_scale(groups):
    ws, hs = [], []
    for g in groups:
        sc, *_ = scene_for(ctx, g[0])
        ws.append(sc.hi[0] - sc.lo[0] - 2); hs.append(sc.hi[1] - sc.lo[1] - 2)
    return pick_scale(max(ws), max(hs), FIELD[2] - FIELD[0] - 5.2, FIELD[3] - FIELD[1] - 5.2)

sheets = []
from ep_lists import cover_sheet, joinery_sheet, timber_sheet
sheets.append(('TF1', 'Notes and index', lambda: cover_sheet(ctx, [(s[0], s[1]) for s in sheets])))
from ep_plans import plan_sheet
sheets.append(('TF2', 'Post layout', lambda: plan_sheet(ctx, 'posts')))
sheets.append(('TF3', 'Roof framing plan', lambda: plan_sheet(ctx, 'roof')))
n = 0
bent_groups = similar_groups(ctx, 'bent'); wall_groups = similar_groups(ctx, 'wall')
sb = kind_scale(bent_groups) if bent_groups else None
sw = kind_scale(wall_groups) if wall_groups else None
first = 4
for g in bent_groups + wall_groups:
    n += 1
    s = sb if g[0]['kind'] == 'bent' else sw
    sim = f" ({', '.join(x['kind'] + ' ' + x['name'] for x in g[1:])} similar)" if len(g) > 1 else ''
    sheets.append((f'TF{first + n - 1}', f"Section at {g[0]['kind']} {g[0]['name']}{sim}",
                   lambda g=g, s=s: section_sheet(ctx, g, s, style='inline_tags')))

from ep_section import ridge_line
rl = ridge_line(ctx)
if rl:
    n += 1
    sheets.append((f'TF{first + n - 1}', 'Section along the ridge', lambda: section_sheet(ctx, [rl], sw, style='inline_tags')))

# joint details (ep_details) are left out: the sections and the joinery schedule carry it; a job that needs a
# detail talks it through (Kayle, 2026-10-27)

n += 1; sheets.append((f'TF{first + n - 1}', 'Joinery schedule', lambda: joinery_sheet(ctx)))
n += 1; sheets.append((f'TF{first + n - 1}', 'Timber and hardware', lambda: timber_sheet(ctx)))

name = project.replace(' frame', '').replace(' ', '_')
out = os.path.join(J, f'{name}_Frame_Engineering.pdf' if not only else f'{name}_Frame_Engineering_proof.pdf')
logo_boxes = []
todo = [s for s in sheets if not only or s[0] in only]
with PdfPages(out) as pdf:
    for num, title, build in todo:
        t = time.time()
        pp, tb = build()
        from ep_draw import MONO
        pp.strip(dict(tb_base, **tb, number=num, total=len(sheets)), species, None if MONO else swatch)
        logo_boxes.append(pp.logo_box)
        pp.save(pdf)
        print(f'{num} {tb["title"]}: {time.time() - t:.0f}s')

from pypdf import PdfReader, PdfWriter, Transformation
logo = PdfReader(LOGO).pages[0]
Lx, Ly = float(logo.mediabox.left), float(logo.mediabox.bottom)
lw, lh = float(logo.mediabox.width), float(logo.mediabox.height)
src = PdfReader(out); w = PdfWriter()
for page, (x, y, bw, bh) in zip(src.pages, logo_boxes):
    s = min(bw * 72 / lw, bh * 72 / lh)
    page.merge_transformed_page(logo, Transformation().translate(-Lx, -Ly).scale(s).translate(x * 72, y * 72))
    w.add_page(page)
w.add_metadata({'/Title': f"{project} · Timber frame drawings for engineering review", '/Author': 'Settlement Post & Beam'})
for pg in w.pages: pg.compress_content_streams(level=9)
w.compress_identical_objects(remove_duplicates=True, remove_unreferenced=True)
with open(out + '.tmp', 'wb') as fh: w.write(fh)
os.replace(out + '.tmp', out)
print(f'{len(todo)} sheets -> {out} ({os.path.getsize(out) / 1e6:.1f} MB, {time.time() - T0:.0f}s)')
