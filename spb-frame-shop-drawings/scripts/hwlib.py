"""Kayle's cadwork 2025 fastener library (USERP.SDB, exported 11.19.26) -> hw.json for the drawing editor's hardware tool.
Read-only. The library's own folders, grouped by cadwork's element type; the type names are our reading of the items."""
import sqlite3, json, re, sys
src, fav, out = sys.argv[1], sys.argv[2], sys.argv[3]
c = sqlite3.connect(f'file:{src}?mode=ro', uri=True)
TYPES = {1: ('Nuts', 'nut'), 2: ('Washers', 'washer'), 4: ('Plate washers', 'washer'), 5: ('Wooden plugs', 'plug'),
         3: ('Timber connectors (bulldogs, split rings)', 'ring'), 10001: ('Bolts', 'bolt'), 10008: ('Carriage and dome head bolts', 'bolt'),
         10009: ('Countersunk bolts', 'csk'), 10002: ('Threaded rods', 'rod'), 10011: ('Hanger bolts', 'rod'),
         10004: ('Steel dowels and pins', 'pin'), 10006: ('Wooden dowels', 'pin'), 10005: ('Wood screws', 'screw'),
         10012: ('Connection screws', 'screw'), 10003: ('Hex head screws and lag bolts', 'lag'), 10010: ('Concrete screws', 'lag'),
         10007: ('Concrete anchors', 'anchor')}
ORDER = [10002, 1, 2, 4, 10001, 10008, 10009, 10003, 10005, 10012, 10007, 10010, 10011, 10004, 10006, 3, 5]
F = {r[0]: (r[1], (r[2] or r[3] or '').strip()) for r in c.execute('select ID, ELEMENT_TYPE, NAME_AN, NAME from VbaItemFolders')}
inF = dict(c.execute('select ITEM_ID, PARENT_ID from VbaItemFolderEntries'))
L = {}
for g, l in c.execute('select VBA_ITEM_GUID, LENGTH from VbaItemLengths where LENGTH > 0'):
    L.setdefault(g, set()).add(round(l, 2))
def num(s):
    m = re.search(r'[øØ]\s*(\d+(?:\.\d+)?)(?:\s+(\d+)/(\d+))?(?!\s*/)', s)
    m2 = re.search(r'[øØ]\s*(?:(\d+)\s+)?(\d+)/(\d+)', s)
    if m2: return (int(m2.group(1) or 0) + int(m2.group(2)) / int(m2.group(3))) * 25.4
    if m: return float(m.group(1)) * (25.4 if '"' in s[m.end():m.end() + 1] else 1)
    return None
items, skipped = {}, 0
q = '''select i.ID, i.ELEMENT_TYPE, coalesce(nullif(a.NAME_AN,''), i.NAME), i.MANUFACTURER, i.OUTER_DIAMETER, i.INNER_DIAMETER, i.THICKNESS
       from VbaItems i left join VbaItemsAttributes a on a.ITEM_ID = i.ID and a.ATTRIBUTE_TYPE = 1'''
for gid, t, name, mf, od, idia, th in c.execute(q):
    name = (name or '').strip()
    if not name or t not in TYPES: skipped += 1; continue
    cls = TYPES[t][1]
    d = idia or 0
    if cls in ('screw', 'lag'):                      # screws: the nominal thread from the name where it gives one (the library's inner is the core)
        n_ = num(name); d = n_ if n_ and n_ > d else (d / 0.7 if cls == 'screw' and d else d)
    it = {'n': name, 't': t, 'c': cls, 'd': round(d, 2), 'h': round(od or 0, 2), 'th': round(th or 0, 2)}
    if mf: it['mf'] = mf.strip()
    if gid in L: it['l'] = sorted(L[gid])
    it['f'] = inF.get(gid, '')
    items[gid] = it
types = []
for t in ORDER:
    fol = {}
    for gid, it in items.items():
        if it['t'] != t: continue
        f = it['f'] if it['f'] in F else ''
        fol.setdefault(f, []).append(gid)
    if not fol: continue
    fl = [{'id': f, 'n': F[f][1] if f else 'Not in a folder', 'i': sorted(g, key=lambda x: (items[x]['d'], items[x]['n']))} for f, g in fol.items()]
    fl.sort(key=lambda x: (x['id'] == '', x['n'].lower()))
    types.append({'t': t, 'n': TYPES[t][0], 'f': fl})
for it in items.values(): it.pop('f', None)
favs = [g for g in json.load(open(fav, encoding='utf-8-sig')) if g in items]
json.dump({'src': 'cadwork 2025 fastener library, exported 11.19.26', 'types': types, 'items': items, 'fav': favs}, open(out, 'w'), separators=(',', ':'))
print(len(items), 'items,', skipped, 'skipped (no name);', sum(len(t['f']) for t in types), 'folders; favs', [items[g]['n'] for g in favs])
