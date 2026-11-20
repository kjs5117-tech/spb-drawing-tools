"""Step 1: pull the numbered timbers out of a cadwork IFC.

    python extract_ifc.py <model.ifc>          (run inside the job folder)

Writes els.pkl (geometry in inches, Z up, plus production number, name, material), extras.pkl (the
unnumbered pieces worth drawing: post bases and other hardware, fasteners, roof decking) and model.json
(what the export says about itself). Pieces without a production number - pegs, bolts, post bases,
footings - carry 0 or nothing and are left out. Exits with a plain message if the export has no
production numbers at all, and says which way: the field missing (attributes were off in the export)
or there but 0 on every piece (the model wasn't numbered in cadwork yet). Timbers that carry no number
in a partly numbered model are listed too, so none drop out quietly."""
import sys, os, re, json, pickle
import numpy as np
import ifcopenshell, ifcopenshell.geom, ifcopenshell.util.element as ue

path = sys.argv[1]
f = ifcopenshell.open(path)
s = ifcopenshell.geom.settings(); s.set(s.USE_WORLD_COORDS, True)     # geometry comes back in metres

TIMBER = ('post', 'beam', 'plate', 'brace', 'rafter', 'girt', 'purlin', 'ridge', 'joist', 'tie', 'sill', 'king',
          'queen', 'strut', 'collar', 'chord', 'ledger', 'header', 'girder', 'summer', 'valley', 'hip', 'jack')

def production_number(psets):
    """cadwork writes 'No. production list' in Cadwork3dProperties; take any key naming production.
    Returns (number or None, whether the field is there at all)"""
    best, seen = None, False
    for name, ps in psets.items():
        for k, v in ps.items():
            if 'production' in k.lower():
                seen = True
                if v not in (None, '', 0, '0') and (k == 'No. production list' or best is None): best = v
    return best, seen

els, extras, unnumbered, failed, field_seen = [], [], 0, 0, False
SKIP = ('cutting block', 'drilling', 'extrusion')            # cadwork's cut volumes and helpers
bare = {}                                    # timber-like pieces with no number, by name
where = {}                                   # ... and what they're made of and how high they sit, to ask about them
import os
TMP = set()
_tf = os.path.join(os.path.dirname(os.path.abspath(path)), 'timber_ids.txt')
if os.path.exists(_tf): TMP = {int(x) for x in open(_tf).read().split()}
for e in f.by_type('IfcProduct'):
    if not e.Representation: continue
    psets = ue.get_psets(e)
    pn, seen = production_number(psets)
    if not pn and e.id() in TMP: pn = e.id()     # Debach: not numbered yet; IFC id stands in, never printed
    field_seen |= seen
    if not pn:
        unnumbered += 1
        n = (e.Name or '').strip()
        timber = re.search(r'\b(' + '|'.join(TIMBER) + r')', n.lower())    # whole words: not 'bloc-king'
        if timber: bare[n] = bare.get(n, 0) + 1
        if not any(w in n.lower() for w in SKIP):
            try:
                sh = ifcopenshell.geom.create_shape(s, e)
                m = ue.get_material(e); m = getattr(m, 'Name', None) if m else None
                v = np.array(sh.geometry.verts).reshape(-1, 3) * 39.3700787
                extras.append(dict(id=e.id(), name=n, mat=m or '', kind=e.is_a(), v=v,
                                   f=np.array(sh.geometry.faces).reshape(-1, 3)))
                if timber:
                    w = where.setdefault(n, dict(materials={}, z=[1e9, -1e9]))
                    w['materials'][m or 'no material'] = w['materials'].get(m or 'no material', 0) + 1
                    w['z'] = [min(w['z'][0], float(v[:, 2].min())), max(w['z'][1], float(v[:, 2].max()))]
            except Exception: pass
        continue
    try: pn = int(float(pn))
    except (TypeError, ValueError): pass                # keep text numbers as they are
    mat = ue.get_material(e); mat = getattr(mat, 'Name', None) if mat else None
    try: sh = ifcopenshell.geom.create_shape(s, e)
    except Exception:
        failed += 1; continue
    v = np.array(sh.geometry.verts).reshape(-1, 3) * 39.3700787
    fc = np.array(sh.geometry.faces).reshape(-1, 3)
    els.append(dict(id=e.id(), name=e.Name, pn=pn, mat=mat or 'Timber', v=v, f=fc))

def ftin(x):
    n = round(abs(x)); return f"{'-' if x < 0 else ''}{n // 12}'-{n % 12}\""

def described(n):
    """'Post x14: White Pine 14, 0'-2" to 8'-5" up' - enough to ask Kayle about them without digging"""
    w = where.get(n)
    if not w: return f'{n} x{bare[n]}'
    mats = ', '.join(f'{m} {c}' for m, c in sorted(w['materials'].items(), key=lambda mc: -mc[1]))
    return f"{n} x{bare[n]}: {mats}, {ftin(w['z'][0])} to {ftin(w['z'][1])} up"

hdr = f.header.file_name
meta = dict(file=os.path.basename(path), system=str(getattr(hdr, 'originating_system', '') or ''),
            exported=str(getattr(hdr, 'time_stamp', '') or '')[:10], numbered=len(els),
            without_number=unnumbered, geometry_failed=failed, unnumbered_timber=bare,
            unnumbered_timber_detail=[described(n) for n in sorted(bare)],
            numbering='ok' if els and not bare else ('partial' if els else ('all zero' if field_seen else 'field missing')))
json.dump(meta, open('model.json', 'w', encoding='utf-8'), indent=1)

if not els:
    if os.path.exists('els.pkl'): os.remove('els.pkl')     # never leave an older model's pieces behind
    print('NO PRODUCTION NUMBERS in this IFC (%d solids, none numbered).' % unnumbered)
    if field_seen:
        print('The production number field is in the export but 0 on every piece: the model has not been')
        print('numbered in cadwork (production list). Number it, then export the IFC again the same way.')
    else:
        print('The export carries no production number field: re-export from cadwork with element')
        print('attributes / properties included, so each piece carries "No. production list".')
    print('Nothing was written but model.json.')
    sys.exit(2)
pickle.dump(els, open('els.pkl', 'wb'))
pickle.dump(extras, open('extras.pkl', 'wb'))
if bare:
    print('  ! timbers with NO production number (left out, so the set would miss them):\n      ' +
          '\n      '.join(meta['unnumbered_timber_detail']) + '\n    Ask Kayle: unnumbered on purpose, or renumber?')
print(f"{len(els)} numbered pieces from {meta['file']} ({meta['system'][:40]}, exported {meta['exported']}); "
      f"{unnumbered} unnumbered left out" + (f", {failed} without readable geometry" if failed else ''))
