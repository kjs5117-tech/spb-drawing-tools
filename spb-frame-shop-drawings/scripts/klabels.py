import os
"""Joint notes set in tidy columns either side of the drawing, each on a leader that runs at 45 degrees and then
level (Kayle 11.18.26: the callouts were sloppy, with no hierarchy). Timber names stay along their timbers."""
import numpy as np
import style_labels as SL
from style_labels import joint_words, pixels, note_text, name_inline, leader, clear, text_w, line_h, NOTE_PT

STEP = 0.30                                   # row pitch of the note columns, virtual inches
LENS = []                                     # every leader's run, virtual inches (1 = 2" on the 24x36 sheet)
_leader0 = SL.leader
def leader(pp, ink, pts, dot=True):
    import math
    LENS.append((sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts[:-1], pts[1:])), CUR[0]))
    return _leader0(pp, ink, pts, dot)
SL.leader = leader
# Kayle 11.19.26: "there are still a lot of long leaders in this set, shorten them up". Each note tries the shortest
# leader first, accepting a crossing or two before it accepts a longer run.
TRIES = ((0.75, 2), (1.0, 3), (1.0, 6), (1.3, 6), (1.7, 8), (2.2, 8))
CUR = [None]                                  # the text being placed, for LENS
PRIO = set()                                  # texts that got a long leader last time: placed first on a second try
TAIL_NOTE = None                              # set by eng_debach_k on exterior sections: how the eave tails fasten
def place_short(pp, ink, anchors, text, size, bounds, wrap_at=30, tries=TRIES):
    CUR[0] = text
    for L, c in tries:
        if near_note(pp, ink, anchors, text, size, bounds, maxL=L, wrap_at=wrap_at, max_cross=c): return True
    return False
ONLY = None                                   # on an exterior sheet: the exterior timbers, the only ones named

import numpy as np
def gather_near(ctx, l, V, sc, lp, slab, ink, box):
    from ep_section import axes_for
    from ep_sheet import nominal
    E, JS, parts = ctx['E'], ctx['JS'], ctx['parts']
    names = []
    for i, p in enumerate(parts):
        if p['kind'] != 'timber': continue
        k = p['k']
        if ONLY is not None and k not in ONLY: continue
        cut = any(ii == i for ii, _ in sc.sections)
        if not cut and k not in lp: continue
        m = sc.ids == i
        if m.sum() < 30: continue
        P = JS.P[k]
        names.append(dict(i=i, k=k, pn=str(E[k]['pn']), size=nominal(P.T1, P.T2), name=(E[k].get('dname') or E[k]['name']).lower(), cut=cut))
    (ex, ey, ed), _ = axes_for(ctx['F'], ctx['lines'], l)
    pcs = set(lp)
    # Kayle 11.18.26: call out only the connections of timbers seen in elevation, running across the page; never one
    # where a timber's end faces the viewer or the cut passes through it
    flat = lambda k: abs(float(np.dot(JS.P[k].L, ed))) < 0.5
    here = [j for j in JS.joints if j.get('fam') and j['kind'] != 'bearing'
            and slab[0] - 1.0 <= np.asarray(j['at']) @ ed <= slab[1] + 1.0 and (j['A'] in pcs or j['B'] in pcs)
            and flat(j['A']) and flat(j['B'])]
    by_fam = {}
    for j in here: by_fam.setdefault(j['fam'], []).append(j)
    bx0, by0, bx1, by1 = box
    joints = []
    for fam, js in sorted(by_fam.items(), key=lambda t: -len(t[1])):
        def free(j):
            a = V.world(np.asarray(j['at']))[0]
            edge = min(a[0] - bx0, bx1 - a[0]) / max(bx1 - bx0, 1e-6)
            return ink.busy(a[0] - 0.6, a[1] - 0.6, a[0] + 0.6, a[1] + 0.6) + (0 if bx0 <= a[0] <= bx1 else 1) + 3.0 * edge
        js_ = sorted(js, key=free); j = js_[0]
        words = joint_words(j)
        if not words: continue
        import kfam
        if fam in (kfam.cur('J11'), kfam.cur('J49')):         # Kayle 11.19.26: "those are just opposing birdsmouthed rafters"
            words = ', '.join(['opposing birdsmouthed rafters'] + words.split(', ')[1:])
        a = V.world(np.asarray(j['at']))[0]
        ats = [tuple(float(c) for c in V.world(np.asarray(q['at']))[0]) for q in js_]
        ats = [q for q in ats if bx0 - 0.2 <= q[0] <= bx1 + 0.2 and by0 - 0.2 <= q[1] <= by1 + 0.2] or [(float(a[0]), float(a[1]))]
        joints.append(dict(fam=fam, n=len(js), at=(float(a[0]), float(a[1])), ats=ats, words=words))
    # screws where the timbers only bear (purlin on rafter, plate on chord): no joint type, so named by the screws
    from eng_screws import tbs_text
    by_screw = {}
    for j in JS.joints:
        if not j.get('tbs') or not (j['A'] in pcs or j['B'] in pcs): continue
        s0 = j['tbs'][0]
        if not slab[0] - 1.0 <= float(np.asarray(s0['head']) @ ed) <= slab[1] + 1.0: continue
        if j.get('fam'):
            # Kayle's clouds 11.19.26 (TF8 "needs screws", TF17 rafter to ridge): a joint whose timber it goes into is seen
            # end on (a ridge, a plate) gets no joint callout, so its screws get their own note, as where timbers only bear
            if not (flat(s0['host']) and not flat(s0['into'])) or j.get('added'): continue
        elif not flat(s0['host']): continue
        key = ((E[s0['host']].get('dname') or E[s0['host']]['name']).lower(), (E[s0['into']].get('dname') or E[s0['into']]['name']).lower(), tbs_text(j))
        by_screw.setdefault(key, []).append(j)
    for (host, into, t), js in sorted(by_screw.items(), key=lambda kv: -len(kv[1])):
        def free2(j):
            a = V.world(np.asarray(j['tbs'][0]['head']))[0]
            return ink.busy(*(a - 0.6), *(a + 0.6)) + 3.0 * min(a[0] - bx0, bx1 - a[0]) / max(bx1 - bx0, 1e-6)
        js_ = sorted(js, key=free2); j = js_[0]
        a = V.world(np.asarray(j['tbs'][0]['head']))[0]
        ats = [tuple(float(c) for c in V.world(np.asarray(q['tbs'][0]['head']))[0]) for q in js_]
        joints.append(dict(fam='', n=len(js), at=(float(a[0]), float(a[1])), ats=ats, words=f"{t}, {host} into {into}"))
    return names, joints


def textrun(ink, x0, y0, x1, y1, skip=0.1, lim=0.12):
    """1 if a leader would run through lettering or along a line: a solid stretch longer than lim inches"""
    import math, numpy as np
    L = math.hypot(x1 - x0, y1 - y0)
    if L < 2 * skip + lim: return 0
    n = max(3, int(L * ink.px * 1.5))
    t = np.linspace(skip / L, 1 - skip / L, n)
    H, W = ink.g.shape
    i = np.clip(((y0 + (y1 - y0) * t) * ink.px).astype(int), 0, H - 1)
    j = np.clip(((x0 + (x1 - x0) * t) * ink.px).astype(int), 0, W - 1)
    on = ink.g[i, j] >= 0.9
    run = best = 0
    for v in on:
        run = run + 1 if v else 0; best = max(best, run)
    return 1 if best * (L / n) > lim else 0

def columns(pp, ink, items, box, bounds, xl=None, xr=None):
    bx0, by0, bx1, by1 = box
    cx = (bx0 + bx1) / 2
    h = line_h(NOTE_PT)
    if xl is None:                            # left column: text ends here, left of anything drawn there (the heights)
        xl = bx0 - 1.05
        x = bx0 - 0.2
        while x > bounds[0] + 2.0:
            if ink.busy(x - 0.1, by0, x, by1) > 0: xl = min(xl, x - 0.25)
            x -= 0.1
    if xr is None:                            # right column: text starts here, right of anything drawn there
        xr = bx1 + 0.62
        x = bx1 + 0.2
        while x < bounds[2] - 2.0:
            if ink.busy(x, by0, x + 0.1, by1) > 0: xr = max(xr, x + 0.35)
            x += 0.1
    left = sorted([it for it in items if it['at'][0] < cx], key=lambda it: -it['at'][1])
    right = sorted([it for it in items if it['at'][0] >= cx], key=lambda it: -it['at'][1])
    missed = []
    passes = [((-1, left), xl), ((1, right), xr)]
    for (side, its), xcol in passes:
        prev = None
        for it in its:
            ax, ay = it['at']; t = it['text']; w = text_w(t, NOTE_PT); CUR[0] = t
            run = (ax - xcol) if side < 0 else (xcol - ax)
            if run < 0.3:
                missed.append(it); continue
            g0 = round(ay / STEP) * STEP
            best = None
            for reach in (min(run - 0.25, 0.9), run - 0.25):       # a short knee first; a long one only if nothing else
                for k in range(-16, 17):
                    ys = g0 + k * STEP
                    dy = abs(ys - ay)
                    if dy > reach: continue
                    tx0, tx1 = (xcol - w, xcol) if side < 0 else (xcol, xcol + w)
                    if not clear(ink, tx0, ys - h / 2, tx1, ys + h / 2, bounds): continue
                    knee = (ax + (-dy if side < 0 else dy), ys)
                    end = (xcol + 0.08, ys) if side < 0 else (xcol - 0.08, ys)
                    cr = ink.crossings(ax, ay, *knee) + ink.crossings(*knee, *end)
                    cr += 12 * (textrun(ink, ax, ay, *knee) + textrun(ink, *knee, *end))
                    mono = 0 if prev is None or ys < prev - 0.01 else 1
                    sc = 2.0 * dy + 0.6 * cr + 1.0 * mono
                    if best is None or sc < best[0]: best = (sc, ys, knee, end, tx0, tx1)
                if best is not None: break
            if best is None:
                missed.append(it); continue
            _, ys, knee, end, tx0, tx1 = best
            pts = [(ax, ay), knee, end] if abs(knee[1] - ay) > 0.02 else [(ax, ay), end]
            leader(pp, ink, pts)
            pp.text(xcol, ys, t, size=NOTE_PT, ha='right' if side < 0 else 'left', va='center', zorder=12)
            ink.rect(tx0, ys - h / 2, tx1, ys + h / 2, pad=0.04)
            prev = ys
    if missed and not getattr(columns, '_retry', False):
        again = list(missed)
        columns._retry = True
        try:
            columns(pp, ink, again, box, bounds, xl=xl - 0.55, xr=xr + 0.55)
        finally:
            columns._retry = False
        return
    for it in missed:
        print('  note fell back to a 45 degree leader:', it['text'][:50]); CUR[0] = it['text']
        SL.note45(pp, ink, it['at'], it['text'], NOTE_PT, bounds)

def _far_from_dims(pp, ink, V, g, tt):
    """the braces in the order their name would sit farthest from a dimension string (a brace leg runs along one)"""
    try:
        import kanno, numpy as _np
        from ep_draw import along
        from style_labels import NAME_PT
        dims = kanno._reg(pp).get('dims') or []
    except Exception: return g
    if not dims: return g
    segs = []
    for d in dims:
        a, b = min(d['pos']), max(d['pos'])
        segs.append(((a, d['line']), (b, d['line'])) if d['dir'] == 'h' else ((d['line'], a), (d['line'], b)))
    def dist(x, y):
        best = 1e9
        for (x0, y0), (x1, y1) in segs:
            px, py = min(max(x, min(x0, x1)), max(x0, x1)), min(max(y, min(y0, y1)), max(y0, y1))
            best = min(best, ((x - px) ** 2 + (y - py) ** 2) ** 0.5)
        return best
    sc = []
    for k, nm in enumerate(g):
        keep = ink.g.copy()
        r = False
        for sz in (NAME_PT, 7.6):
            r = along(pp, ink, V, nm['i'], tt, size=sz, width=text_w(tt, sz), draw=False)
            if r: break
        ink.g[:] = keep
        sc.append((-(dist(r[0], r[1]) if r else -1.0), k))
    return [g[k] for _, k in sorted(sc)]

def label_cols(pp, ink, ctx, l, V, sc, lp, slab, bounds, box, extra=()):
    """v13: the cut timbers are named first, beside their section where the paper is clear; one that can't be gets a
    note with a leader in the columns, never text laid over a line (v12 put "8x10 plate typ." over a string)"""
    from shapely.affinity import affine_transform
    names, joints = gather_near(ctx, l, V, sc, lp, slab, ink, box)
    def poly_of(nm):
        polys = [p for ii, p in V.sc.sections if ii == nm['i']][0]
        g = max(polys, key=lambda g: g.area)
        return affine_transform(g, [V.scale, 0, 0, V.scale, V.op[0] - V.om[0] * V.scale, V.op[1] - V.om[1] * V.scale])
    for nm in names: nm['X'], nm['Y'] = pixels(V, nm['i'])
    groups = {}
    for nm in [n for n in names if n['cut']]: groups.setdefault(f"{nm['size']} {nm['name']}", []).append(nm)
    items = [dict(at=jt['at'], ats=jt.get('ats') or [jt['at']], text=note_text(jt)) for jt in joints] + list(extra)
    # v13 (Kayle 11.19.26, "fix all of these"): each note beside its joint on a short leader, the leaders crossing no
    # timber but the joint's own and no other leader; the hardest placed first. A note with nowhere near goes to a column.
    # the note with the fewest places left goes first (Kayle 11.19.26: no note left to a long leader)
    rest2 = []
    from style_labels import NAME_PT as _NP
    for it in items: it.update(size=NOTE_PT, wrap=30)
    for t, g in groups.items():               # a cut timber that repeats is named once, "typ."
        tt = t + (' typ.' if len(g) > 1 else '')
        polys = [(nm, poly_of(nm)) for nm in g]
        cx = np.mean([p.centroid.x for _, p in polys]); cy = np.mean([p.centroid.y for _, p in polys])
        polys.sort(key=lambda q: (q[1].centroid.x - cx) ** 2 + (q[1].centroid.y - cy) ** 2)
        # Kayle 11.19.26: every name on a leader or on its timber, never floating beside it
        # the dot on the timber itself: its centre, or a point inside it where the centre falls outside (an L or a notch)
        anch = [((float(p.centroid.x), float(p.centroid.y)) if p.contains(p.centroid) else
                 (float(p.representative_point().x), float(p.representative_point().y))) for _, p in polys]
        items.append(dict(at=anch[0], ats=anch, text=tt, size=_NP, wrap=99))
    todo = list(items)
    while todo:                               # a note that was far last time first, then the one with the fewest short places
        pr = [it for it in todo if it['text'] in PRIO]
        notes_ = [it for it in todo if it['wrap'] != 99]
        cand = pr or notes_ or todo           # joint notes before the cut timbers' names
        n = [near_note(pp, ink, it.get('ats') or [it['at']], it['text'], it['size'], bounds, maxL=1.0, max_cross=6, wrap_at=it['wrap'], count=True) for it in cand]
        it = cand[int(np.argmin(n))]; todo.remove(it)
        if not place_short(pp, ink, it.get('ats') or [it['at']], it['text'], it['size'], bounds, wrap_at=it['wrap']): rest2.append(it)
    if rest2: columns(pp, ink, rest2, box, bounds)
    from style_labels import NAME_PT
    from ep_draw import along
    seen = {}
    for nm in [n for n in names if not n['cut']]: seen.setdefault(f"{nm['size']} {nm['name']}", []).append(nm)
    for t, g in seen.items():
        # Kayle 11.19.26 (a cloud on wall D): "you dont have to call out every brace... show one per page maybe?":
        # braces that repeat are named once, "typ.", on the brace with the clearest room for it
        if 'brace' in t.lower() and len(g) > 1:
            tt = t + ' typ.'
            # the brace with nothing under the words first (a brace leg string runs along one of them), then any
            import ep_draw as _epd; _ov = _epd.ALONG_OVER_LINES
            g = _far_from_dims(pp, ink, V, g, tt)
            ok = False
            for over in ((False, True) if _ov else (False,)):
                _epd.ALONG_OVER_LINES = over
                ok = any(along(pp, ink, V, nm['i'], tt, size=sz, width=text_w(tt, sz)) for sz in (NAME_PT, 7.6) for nm in g)
                if ok: break
            _epd.ALONG_OVER_LINES = _ov
            if not ok:
                name_plain(pp, ink, V, g[0]['i'], tt, g[0]['X'], g[0]['Y'], bounds, sizes=(NAME_PT, 7.6))
            continue
        # a seen timber too short to carry its name (a rafter tail) is named once, "typ.", when it repeats
        failed = [nm for nm in g if not any(along(pp, ink, V, nm['i'], t, size=sz, width=text_w(t, sz)) for sz in (NAME_PT, 7.6))]
        if len(failed) == 1 or 'tail' not in t.lower():
            for nm in failed: name_plain(pp, ink, V, nm['i'], t, nm['X'], nm['Y'], bounds, sizes=(NAME_PT, 7.6))
        elif False:
            nm = failed[0]; name_plain(pp, ink, V, nm['i'], t, nm['X'], nm['Y'], bounds, sizes=(NAME_PT, 7.6))
        elif failed:
            anch = [(float(np.mean(nm['X'])), float(np.mean(nm['Y']))) for nm in failed if len(nm['X'])]
            tt = t + ' typ.'; wr = 99
            if TAIL_NOTE: tt += ', ' + TAIL_NOTE; wr = 30      # Kayle 11.18.26: tails butt the sheathing, screwed from the roof side
            if anch and not place_short(pp, ink, anch, tt, NAME_PT, bounds, wrap_at=wr):
                SL.note45(pp, ink, anch[0], tt, NAME_PT, bounds)

def beside_clear(pp, ink, poly, text, bounds, tol=0.03):
    from style_labels import NAME_PT
    P = np.asarray(poly.exterior.coords)
    x0, y0 = P.min(0); x1, y1 = P.max(0); cy = (y0 + y1) / 2
    w = text_w(text, NAME_PT); h = line_h(NAME_PT)
    cands = [(x1 + 0.08, cy - h / 2), (x0 - 0.08 - w, cy - h / 2), ((x0 + x1) / 2 - w / 2, y1 + 0.06),
             ((x0 + x1) / 2 - w / 2, y0 - 0.06 - h), (x1 + 0.06, y1 + 0.04), (x1 + 0.06, y0 - 0.04 - h),
             (x0 - 0.06 - w, y1 + 0.04), (x0 - 0.06 - w, y0 - 0.04 - h)]
    for bx, by in cands:
        if bounds and (bx < bounds[0] or by < bounds[1] or bx + w > bounds[2] or by + h > bounds[3]): continue
        if ink.covered(bx - 0.03, by - 0.03, bx + w + 0.03, by + h + 0.03, level=0.3) > tol: continue
        pp.text(bx, by + h / 2, text, size=NAME_PT, ha='left', va='center', zorder=9)
        ink.rect(bx, by, bx + w, by + h, pad=0.03)
        return True
    return False


def note45_best(pp, ink, anchors, text, size, bounds, maxL=2.0):
    """a name on a short 45 degree note from whichever point along the timber gives the shortest clean leader"""
    w = text_w(text, size); h = line_h(size)
    best = None
    for at in anchors:
        for L in (0.35, 0.5, 0.7, 0.95, 1.3, 1.7, 2.0):
            if L > maxL: break
            for sx in (1, -1):
                for sy in (1, -1, 0):
                    dx, dy = (L * 0.7071, L * 0.7071) if sy else (L, 0.0)
                    ex, ey = at[0] + sx * dx, at[1] + sy * dy
                    lx = ex + sx * (0.2 if sy else 0.0); tx = lx + sx * 0.05
                    bx0, bx1 = (tx, tx + w) if sx > 0 else (tx - w, tx)
                    if not clear(ink, bx0, ey - h / 2, bx1, ey + h / 2, bounds): continue
                    cr = ink.crossings(at[0], at[1], ex, ey) + (ink.crossings(ex, ey, lx, ey) if sy else 0)
                    sc_ = L + 1.6 * cr + (0.15 if sy < 0 else 0) + (0.1 if sy == 0 else 0)
                    if best is None or sc_ < best[0]: best = (sc_, at, ex, ey, lx, tx, sx, sy)
    if not best: return False
    _, at, ex, ey, lx, tx, sx, sy = best
    leader(pp, ink, [at, (ex, ey), (lx, ey)] if sy else [at, (lx, ey)])
    bx0, bx1 = (tx, tx + w) if sx > 0 else (tx - w, tx)
    pp.text(tx, ey, text, size=size, ha='left' if sx > 0 else 'right', va='center', zorder=12)
    ink.rect(bx0, ey - h / 2, bx1, ey + h / 2, pad=0.04)
    return True


def name_plain(pp, ink, V, i, t, X, Y, bounds, sizes=(8.0, 7.2), size_note=None):
    """along the timber if it fits; else a short note from the best point along it"""
    from ep_draw import along
    for sz in sizes:
        if along(pp, ink, V, i, t, size=sz, width=text_w(t, sz)): return True
    if not len(X): return False
    o = np.argsort(X + Y * 1e-3) if (X.max() - X.min()) >= (Y.max() - Y.min()) else np.argsort(Y + X * 1e-3)
    pick = o[np.linspace(0, len(o) - 1, 11).astype(int)[1:-1]]
    anchors = [(float(X[k]), float(Y[k])) for k in pick]
    from style_labels import NAME_PT
    if note45_best(pp, ink, anchors, t, size_note or NAME_PT, bounds, maxL=0.95): return True
    if place_short(pp, ink, anchors, t, size_note or NAME_PT, bounds, wrap_at=99): return True
    return SL.note45(pp, ink, anchors[len(anchors) // 2], t, size_note or NAME_PT, bounds)


def overrun(ink, x0, y0, x1, y1):
    """how far a leader runs over timber or line work, in inches"""
    import math, numpy as np
    L = math.hypot(x1 - x0, y1 - y0)
    if L <= 0: return 0.0
    n = max(3, int(L * ink.px * 1.5))
    t = np.linspace(0, 1, n)
    H, W = ink.g.shape
    i = np.clip(((y0 + (y1 - y0) * t) * ink.px).astype(int), 0, H - 1)
    j = np.clip(((x0 + (x1 - x0) * t) * ink.px).astype(int), 0, W - 1)
    return float((ink.g[i, j] >= 0.3).mean() * L)


def wrap(text, n=34):
    """a long note on two or three lines, broken after a comma"""
    import re as _re
    text = _re.sub(r'\s*·\s*', ', ', text)            # the CAD lettering writes "·" as a comma; break there too
    if len(text) <= n: return [text]
    parts = [p for p in text.split(', ')]
    lines, cur = [], ''
    for i, p in enumerate(parts):
        add = p + (',' if i < len(parts) - 1 else '')
        if cur and len(cur) + 1 + len(add) > n: lines.append(cur); cur = add
        else: cur = (cur + ' ' + add).strip()
    if cur: lines.append(cur)
    return lines


def wrap_words(text, n=12):
    """narrower still: broken between words, for a note that has to fit a tight bay"""
    import re as _re
    text = _re.sub(r'\s*·\s*', ', ', text)            # "·" is drawn as a comma; never left to start a line
    t = _re.sub(r'(\(\d+\)) ', '\\1\u00a0', text)          # keep "(2) 1"" together
    t = t.replace(' × ', '\u00a0×\u00a0').replace(' x ', '\u00a0x\u00a0')
    t = _re.sub(r'(\d) (\d+/\d+)', '\\1\u00a0\\2', t)      # keep "2 5/8"" whole
    out, cur = [], ''
    for w in t.split(' '):
        if cur and len(cur) + 1 + len(w) > n: out.append(cur); cur = w
        else: cur = (cur + ' ' + w).strip()
    if cur: out.append(cur)
    return [o.replace('\u00a0', ' ') for o in out]

def near_note(pp, ink, anchors, text, size, bounds, maxL=1.7, wrap_at=34, max_cross=2, count=False):
    """a note close to its joint: a leader at 45 degrees with a short level shoulder, from whichever instance of the
    joint gives the shortest leader crossing the fewest lines; refused when every way crosses more than max_cross
    lines (leaving the joint's own timber) or runs along a line"""
    shapes = []                               # the note on fewer lines first, narrower where it has to fit a gap
    for n in (wrap_at, 24, 18, 13, 10, -14, -11):
        ls_ = wrap(text, n) if n > 0 else wrap_words(text, -n)
        if any(ls_ == q[0] for q in shapes): continue
        shapes.append((ls_, max(text_w(x, size) for x in ls_), line_h(size) * len(ls_)))
    best = None; nfree = 0
    for at in anchors[:40]:
        for L in (0.3, 0.35, 0.4, 0.45, 0.5, 0.55, 0.6, 0.65, 0.7, 0.75, 0.81, 0.88, 0.94, 1.0, 1.15, 1.3, 1.5, 1.7, 2.0, 2.2):
            if L > maxL: break
            for sx, sy, ca, sa in [(a, b, c, d) for a in (1, -1) for b in (1, -1) for c, d in ((0.7071, 0.7071), (0.5, 0.866))]:
                if True:
                    steep = ca < 0.6
                    ex, ey = at[0] + sx * L * ca, at[1] + sy * L * sa
                    lx = ex + sx * 0.18; tx = lx + sx * 0.05
                    for si, (lines, w, h) in enumerate(shapes):
                        bx0, bx1 = (tx, tx + w) if sx > 0 else (tx - w, tx)
                        if not clear(ink, bx0, ey - h / 2, bx1, ey + h / 2, bounds, pad=0.035): continue
                        a0, a1 = at[0] + sx * 0.226 * ca, at[1] + sy * 0.226 * sa      # the joint's own lines and dashes don't count
                        cr = ink.crossings(a0, a1, ex, ey) + ink.crossings(ex, ey, lx, ey)
                        tr = textrun(ink, a0, a1, ex, ey) + textrun(ink, ex, ey, lx, ey)
                        if cr > max_cross or tr: continue
                        ov = overrun(ink, a0, a1, ex, ey)            # never a leader laid along inside a timber
                        if ov > 0.6: continue
                        sc_ = 1.6 * L + 0.5 * cr + 1.5 * ov + (0.1 if sy < 0 else 0) + 0.2 * si + (0.35 if steep else 0)
                        nfree += 1
                        if best is None or sc_ < best[0]: best = (sc_, at, ex, ey, lx, tx, sx, bx0, bx1, lines, h)
                        break
    if count: return nfree
    if not best: return False
    _, at, ex, ey, lx, tx, sx, bx0, bx1, lines, h = best
    t = '\n'.join(lines)
    leader(pp, ink, [at, (ex, ey), (lx, ey)])
    pp.text(tx, ey, t, size=size, ha='left' if sx > 0 else 'right', va='center', zorder=12, linespacing=1.25,
            multialignment='left' if sx > 0 else 'right')
    ink.rect(bx0, ey - h / 2, bx1, ey + h / 2, pad=0.05)
    return True
