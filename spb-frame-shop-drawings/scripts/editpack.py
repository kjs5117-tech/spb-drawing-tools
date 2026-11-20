"""Pack sheets for the drawing editor (Kayle 11.19.26).
    KENG=engsvg_k15 python3 editpack.py <out dir> <job name> bent-3[,tf12,...]
Writes, in <out dir>: set.json (the job and its sheets), sheets/<NUM>.svg (the sheet with its editable words and
leaders taken out) and sheets/<NUM>.json (those words and leaders, as annorender draws them), fonts/osifont.ttf.
The editor page draws the words back over the sheet by annorender's rules; Kayle's edits live in the page's
store, and the PDF is rebuilt from them with KEDITS."""
import sys, os, json, re, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kbuild13 as K
out, job, keys = sys.argv[1], sys.argv[2], sys.argv[3].split(',')
os.makedirs(out + '/sheets', exist_ok=True); os.makedirs(out + '/fonts', exist_ok=True)

def builders():
    B = {'tf1': K.cover_page, 'tf12': K.int_details_page, 'tf18': K.ext_details_page, 'tf21': K.timber_page,
         'tf15': lambda: K.porch_page()[0], 'tf19': lambda: K.joinery_pages()[0], 'tf20': lambda: K.joinery_pages()[1],
         'tf2': lambda: K.plan_page('all_plan_posts', 'TF2', 'Post layout', 'Every post'),
         'tf3': lambda: K.plan_page('plan_floor', 'TF3', 'Floor framing plan', 'Second floor, looking down'),
         'tf4': lambda: K.plan_page('plan_roof', 'TF4', 'Roof framing plan', 'Looking down on the roof framing'),
         'tf14': lambda: K.plan_page('ext_plan_frame', 'TF14', 'Exterior framing plan', K.EXT_NOTE),
         'tf16': lambda: K.section_page('ext_bent_G', 'TF16', 'Exterior gable overhang', [('y', -6.985)], 'south gable',
                                        'South gable, looking north (north gable similar)  ·  the interior frame in grey'),
         'tf17': lambda: K.section_page('ext_bent_3', 'TF17', 'Exterior eaves', [('y', K.BENTS_M[2])], 'bent 3',
                                        'At bent 3, looking north  ·  the interior frame in grey', K.BAND_NOTE)}
    for fn, num, t in (('bent_1', 'TF5', 'Section at bent 1'), ('bent_2', 'TF6', 'Section at bent 2'), ('bent_3', 'TF7', 'Section at bent 3'),
                       ('bent_4', 'TF8', 'Section at bent 4'), ('wall_B', 'TF9', 'Section at wall B'),
                       ('wall_C', 'TF10', 'Section at the ridge, grid C'), ('wall_D', 'TF11', 'Section at wall D')):
        B[fn.replace('_', '-')] = (lambda fn=fn, num=num, t=t: K.section_page(fn, num, t, field_note=K.BAND_NOTE if fn.startswith('bent') else None))
    return B

def base(v):
    """the sheet as a standalone SVG for the browser, with the editable layer cut out"""
    s = v[v.index('<svg class="sheet"'):]; s = s[:s.rindex('</svg>') + 6]
    s = s.replace('var(--sheet)', '#ffffff').replace('var(--serif)', "'Newsreader'").replace('var(--sans)', "'Hanken Grotesk'").replace('var(--cad)', 'osifont')
    s = K.SHIFT(s)
    i = s.rfind('<g class="anno">')
    if i > 0: s = s[:i] + '</svg>'
    return s.replace('<svg class="sheet"', '<svg class="sheet-base"', 1)

B = builders(); sheets = []
for k in keys:
    K.ANNS.clear(); K.SNAPS.clear()
    v = B[k]()
    num = list(K.ANNS)[0] if K.ANNS else K.SHIFT(k.upper())
    items = K.ANNS.get(num, [])
    title = re.search(r'aria-label="([^"]*)"', v[v.index('<svg class="sheet"'):])
    s = base(v)
    vb = [float(x) for x in re.search(r'viewBox="([^"]+)"', s).group(1).split()]
    open(f'{out}/sheets/{num}.svg', 'w').write(s)
    json.dump(dict(sheet=num, viewBox=vb, items=items, snaps=K.SNAPS.get(num, {})), open(f'{out}/sheets/{num}.json', 'w'), separators=(',', ':'))
    sheets.append(dict(id=num, key=k, title=(title.group(1) if title else num), count=len(items)))
    print(num, len(items), 'items', round(len(s) / 1e6, 2), 'MB', flush=True)
import spbpaths as _P; shutil.copy(_P.FONTS + 'osifont.ttf', out + '/fonts/osifont.ttf')
# the same words on more than one callout, across the set: the editor offers to change them all at once
import annorender as AR
T = {}
for sh in sheets:
    for a in json.load(open(f"{out}/sheets/{sh['id']}.json"))['items']:
        if a.get('kind') in ('dim', 'pitch') or not a.get('lines'): continue
        k = AR.match_key(a['lines'])
        if k: T.setdefault(k, {}); T[k][sh['id']] = T[k].get(sh['id'], 0) + 1
texts = {k: [sum(v.values()), len(v)] for k, v in T.items() if sum(v.values()) > 1}
json.dump(dict(job=job, units='sheet', inch=50.0, sheets=sheets, texts=texts), open(out + '/set.json', 'w'), indent=1)
print('ok')
