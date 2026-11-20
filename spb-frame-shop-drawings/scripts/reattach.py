"""Keep Kayle's edits through a model change (Kayle 11.19.26: "edits that survive a model change").
    python3 reattach.py <edits.json> <editor dir> <out.json>

An edit is kept by its callout's name: sheet, view, words and which of the same words. When the model changes,
a callout's words can change (a new size, a new production number) and its name with it, so its edit no longer
finds it. This matches each such edit to the callout now in its place: same sheet and view, same kind, nearest to
where it was (the editor keeps that as `was`), with words alike. Writes out.json:
    {"moved": [[old id, new id, why]], "lost": [[id, words]], "edits": [every edit, renamed where moved]}
Claude writes the moved ones back to the editor's store (new doc, old one deleted) and tells Kayle about the lost."""
import sys, os, json, glob, re, difflib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import annorender as AR

edits = json.load(open(sys.argv[1])); D = sys.argv[2]; out = sys.argv[3]
items = {}
for f in glob.glob(os.path.join(D, 'sheets', '*.json')):
    for a in json.load(open(f))['items']: items[a['id']] = a

def kind(a): return a.get('kind') or 'text'
def words_of(a):
    if kind(a) == 'dim': return ' '.join(AR.dim_texts(a))
    if kind(a) == 'pitch': return 'pitch'
    return AR.match_key(a.get('lines') or [])
def stem(i): return re.sub(r'#\d+$', '', i)
def id_words(i): return stem(i).split('/', 2)[-1].replace('-', ' ')

taken = {e['id'] for e in edits if e['id'] in items}
moved, lost, res = [], [], []
for e in edits:
    i = e['id']
    if e.get('added') or e.get('every') or e.get('setting') or i in items: res.append(e); continue
    sh, vw = i.split('/')[:2]
    w = e.get('was') or {}
    k = w.get('kind') or ('dim' if i.split('/', 2)[-1].startswith('DIM-') else 'pitch' if '/PITCH-' in i else 'text')
    old = (' '.join(w['texts']) if k == 'dim' and w.get('texts') else AR.match_key(w['lines']) if w.get('lines') else id_words(i))
    best = None
    for j, a in items.items():
        if j in taken or not j.startswith(sh + '/' + vw + '/') or kind(a) != k: continue
        r = difflib.SequenceMatcher(None, AR.words(old), AR.words(words_of(a) if w else id_words(j))).ratio()
        if w.get('at') and a.get('at'):
            d = ((a['at'][0] - w['at'][0]) ** 2 + (a['at'][1] - w['at'][1]) ** 2) ** 0.5
            ok = d < 25 or (r >= 0.6 and d < 150)      # within half an inch, or alike words within 3"
            sc = d / 50 + (1 - r) * 3
        else:
            ok = stem(j) == stem(i) or r >= 0.8          # no place kept: the same words, or nearly
            d = None; sc = (0 if stem(j) == stem(i) else 1) + (1 - r)
        if ok and (best is None or sc < best[0]): best = (sc, j, d, r)
    if best:
        _, j, d, r = best; taken.add(j)
        why = (f'{d / 50:.2f} in from where it was' if d is not None else 'same words') + (f', words {r:.0%} alike' if r < 0.999 else '')
        moved.append([i, j, why]); res.append(dict(e, id=j, sheet=e.get('sheet', sh)))
    else:
        lost.append([i, old]); res.append(e)
json.dump(dict(moved=moved, lost=lost, edits=res), open(out, 'w'), indent=1)
print(len(edits), 'edits:', len(moved), 'matched to a changed callout,', len(lost), 'lost')
for m in moved: print('  moved', m)
for l in lost: print('  lost ', l)
