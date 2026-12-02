"""Fixes from Kayle's clouds of 11.19.26 that the drawings make ahead of the model.
Each is read from the model's own geometry; each one is flagged to Kayle."""
import numpy as np

def fill_mortise(E):
    """TF9: "this mortise should be the same width as the tenon! can you fix here and ill change on my model?"
    Plate 86's mortise for post 167's tenon runs about 2" past the tenon's end (the tenon ends at y -67.0, the
    mortise at -65.125). Fill that part of the mortise so the plate is drawn as Kayle will remodel it."""
    import trimesh, manifold3d as m3
    pl = next((e for e in E if str(e['pn']) == '86'), None)
    po = next((e for e in E if str(e['pn']) == '167'), None)
    if pl is None or po is None: return False
    vp = np.asarray(po['v'], float); vb = np.asarray(pl['v'], float)
    zb = float(vb[:, 2].min()); ten = vp[vp[:, 2] > zb + 0.01]
    x0, x1 = float(ten[:, 0].min()), float(ten[:, 0].max()); yend = float(ten[:, 1].max())
    box = trimesh.creation.box(bounds=[[x0 - 0.4, yend, zb], [x1 + 0.4, yend + 2.3, zb + 4.05]])
    def man(v, f): return m3.Manifold(m3.Mesh(vert_properties=np.asarray(v, np.float32), tri_verts=np.asarray(f, np.uint32)))
    r = man(vb, pl['f']) + man(box.vertices, box.faces)
    mm = r.to_mesh(); v = np.asarray(mm.vert_properties)[:, :3].astype(float); f = np.asarray(mm.tri_verts)
    if len(f) == 0: return False
    pl['v'], pl['f'] = v, f
    return True

def j3_tenon(JS, fams):
    import kfam
    """TF11: "THIS IS A TENON THOUGH". The plates sit on the posts at B2, B3, D2, D3 and each post has a tenon
    up into the plate's end: 2" x 5", 4" long, from the post's own solid. Call J3 that, not a milled housing."""
    E = JS.E; n = 0
    for f in fams:
        if f['id'] != kfam.cur('J3'): continue
        for js in f['kinds']:
            for j in js:
                vA = np.asarray(E[j['A']]['v'], float); zb = float(np.asarray(E[j['B']]['v'])[:, 2].min())
                t = vA[vA[:, 2] > zb + 0.01]
                if not len(t): continue
                a, b = sorted(np.ptp(t[:, :2], 0)); L = float(t[:, 2].max()) - zb
                j.update(kind='tenon', thick=round(a * 16) / 16, width=round(b * 16) / 16, depth=round(L * 16) / 16, housing=0, thru=False)
                n += 1
    return n

def ridge_kp_screws(E, JS, screws, gap=2.0):
    """TF10: "these should be called diminished housings with locator tenon. they also need screws into the kingpost".
    Each ridge end seated in a king post gets (2) TBS 8 toed in at 45 degrees from the top of the ridge, side by side
    across it, crossing the king post's face and running at least 3" past the ridge's end into the king post: the
    shortest stocked length that does it. Not in the model: placed here, flagged to confirm."""
    import kctx as _kc
    from eng_screws import STOCK_MM, MM
    add = []
    for j in JS.joints:
        if j['kind'] != 'seat' or _kc.dn(E[j['A']]) != 'king post' or _kc.dn(E[j['B']]) != 'ridge': continue
        kp, rg = np.asarray(E[j['A']]['v'], float), np.asarray(E[j['B']]['v'], float)
        sgn = 1.0 if kp[:, 1].mean() > rg[:, 1].mean() else -1.0          # the way from the ridge to the king post
        face = kp[:, 1].min() if sgn > 0 else kp[:, 1].max()
        yend = rg[:, 1].max() if sgn > 0 else rg[:, 1].min()
        ztop = float(rg[:, 2].max()); xc = float((rg[:, 0].min() + rg[:, 0].max()) / 2)
        d = np.array([0.0, sgn * 0.70711, -0.70711])
        # the shortest stocked length, its head set back from the king post's face as far as that length allows
        # (1 1/2" at the least), so no screw length is wasted (Kayle 10.27)
        mm = setback = None
        for m in STOCK_MM:
            sb = m * MM - 3.0 - abs(yend - face) * 2 ** 0.5
            if sb / 2 ** 0.5 >= 1.5: mm, setback = m, min(3.0, round(sb / 2 ** 0.5 * 8 - 0.5) / 8); break
        if mm is None: continue
        run = (abs(yend - face) + setback) * 2 ** 0.5                    # head to the ridge's end, along the screw
        j.setdefault('tbs', [])
        off = 2.75 if sgn > 0 else 0.75                                   # the two ridges' pairs pass each other in the king post
        for dx in (-off, off):
            head = np.array([xc + dx, face - sgn * setback, ztop]); tip = head + d * mm * MM
            ok = kp[:, 1].min() < tip[1] < kp[:, 1].max() and kp[:, 2].min() < tip[2] < kp[:, 2].max()
            s = dict(ok=bool(ok), head=head, tip=tip, dir=d, mm=mm, into=j['A'], host=j['B'], tilt=45, embed=mm * MM - run,
                     added='ridge into king post')
            add.append(s)
            if ok: j['tbs'].append(s)
    screws.extend(add)
    return [(E[s['host']]['pn'], E[s['into']]['pn'], s['mm'], round(s['embed'], 2), s['ok']) for s in add]

def corner_tenon(JS):
    """Corner post tops B1, B4, D1, D4 (Dec 2 model): each plate end has a 2" x 3 3/4" half tenon, 4" long, down into
    its corner post, with one peg. The joint reader read D4 the other way round (the post seated into the plate, a
    through housing). Its geometry matches the other three, so draw it as they are drawn: a copy of its mirror twin's
    reading at B4 (same plate, same numbers), kept on D4's own timbers and its own peg."""
    import copy
    E = JS.E
    nm = lambda i: (E[i].get('dname') or E[i]['name']).lower()
    ten = [j for js in JS.kinds for j in js if j['kind'] == 'tenon' and nm(j['A']) == 'plate' and nm(j['B']) == 'post'
           and len(j['pegs']) == 1 and abs(j['thick'] - 2) < .01 and j['depth'] == 4.0]
    if not ten: return 0
    n = 0
    for ki, js in enumerate(list(JS.kinds)):
        for j in list(js):
            if not (j['kind'] == 'seat' and j['thru'] and nm(j['A']) == 'post' and nm(j['B']) == 'plate' and len(j['pegs']) == 1): continue
            at = np.asarray(j['pegs'][0]['at'], float)                       # matched by the peg: the same at all four
            d = lambda t: np.linalg.norm(np.asarray(t['pegs'][0]['at'], float) * [-1, 1, 1] - at)
            twin = min(ten, key=d)
            if d(twin) > 0.25: continue
            if E[twin['A']].get('pn') != E[j['B']].get('pn'): continue
            new = copy.deepcopy(twin)
            new['A'], new['B'] = j['B'], j['A']
            for k in ('at', 'face_pt'):
                new[k] = np.asarray(twin[k], float) * [-1, 1, 1]
            pg = new['pegs'][0]; own = j['pegs'][0]
            pg['peg'], pg['at'] = own['peg'], own['at']
            j.clear(); j.update(new)
            del js[next(i for i, x in enumerate(js) if x is j)]
            home = next(k for k in JS.kinds if any(x is twin for x in k))
            home.append(j)
            n += 1
    JS.kinds[:] = [js for js in JS.kinds if js]
    return n
