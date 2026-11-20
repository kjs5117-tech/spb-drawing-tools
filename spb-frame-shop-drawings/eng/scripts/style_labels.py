"""Three ways to label a bent or wall section, for the style board.

level   every word level: names and joint notes in the open beside their timber, on a level leader, lined up
        on a few shared edges (the porch details' manner, everywhere)
tags    each timber's production number in a small box on it, one bubble per kind of joint, a key beside the
        drawing saying what they are
inline  names written along their timbers (no production numbers), joint notes on one line with a leader that
        runs only level or at 45 degrees"""
import math
import numpy as np
from scipy import ndimage
from matplotlib.patches import Circle, FancyBboxPatch
from ep_sheet import INK, MUTED, nominal
from ep_draw import PT, along, beside

NAME_PT, NOTE_PT = 8.6, 8.2

def text_w(s, size):
    return len(s) * size * 0.5 * PT

def line_h(size):
    return size * 1.3 * PT

def clear(ink, x0, y0, x1, y1, bounds, pad=0.05):
    if bounds and (x0 < bounds[0] or y0 < bounds[1] or x1 > bounds[2] or y1 > bounds[3]): return False
    return ink.covered(x0 - pad, y0 - pad, x1 + pad, y1 + pad) <= 0.01

def leader(pp, ink, pts, dot=True):
    xs, ys = zip(*pts)
    pp.ax.plot(xs, ys, color=INK, lw=0.45, zorder=11, solid_capstyle='round', solid_joinstyle='round')
    if dot: pp.ax.plot(xs[0], ys[0], 'o', ms=2.4, color=INK, zorder=11)
    for a, b in zip(pts[:-1], pts[1:]): ink.line(a[0], a[1], b[0], b[1])

# ---- what there is to label
def joint_words(j):
    from ep_section import short
    s = short(j, 1)
    if not s: return None
    extra = ', '.join(b for b in s[1].split('  ·  ') if not b.startswith('detail'))
    return s[0].strip() + (f', {extra}' if extra else '')

def gather(ctx, l, V, sc, lp, slab, ink, box):
    from ep_section import axes_for
    E, JS, parts = ctx['E'], ctx['JS'], ctx['parts']
    names = []
    for i, p in enumerate(parts):
        if p['kind'] != 'timber': continue
        k = p['k']
        cut = any(ii == i for ii, _ in sc.sections)
        if not cut and k not in lp: continue
        m = sc.ids == i
        if m.sum() < 30: continue
        P = JS.P[k]
        names.append(dict(i=i, k=k, pn=str(E[k]['pn']), size=nominal(P.T1, P.T2), name=E[k]['name'].lower(), cut=cut))
    (ex, ey, ed), _ = axes_for(ctx['F'], ctx['lines'], l)
    pcs = set(lp)
    here = [j for j in JS.joints if j.get('fam') and j['kind'] != 'bearing'
            and slab[0] - 1.0 <= np.asarray(j['at']) @ ed <= slab[1] + 1.0 and (j['A'] in pcs or j['B'] in pcs)]
    by_fam = {}
    for j in here: by_fam.setdefault(j['fam'], []).append(j)
    bx0, by0, bx1, by1 = box
    joints = []
    for fam, js in sorted(by_fam.items(), key=lambda t: -len(t[1])):
        def free(j):
            a = V.world(np.asarray(j['at']))[0]
            return ink.busy(a[0] - 0.6, a[1] - 0.6, a[0] + 0.6, a[1] + 0.6) + (0 if bx0 <= a[0] <= bx1 else 1)
        j = min(js, key=free)
        words = joint_words(j)
        if not words: continue
        a = V.world(np.asarray(j['at']))[0]
        joints.append(dict(fam=fam, n=len(js), at=(float(a[0]), float(a[1])), words=words))
    # screws where the timbers only bear (purlin on rafter, plate on chord): no joint type, so named by the screws
    from eng_screws import tbs_text
    by_screw = {}
    for j in JS.joints:
        if j.get('fam') or not j.get('tbs') or not (j['A'] in pcs or j['B'] in pcs): continue
        s0 = j['tbs'][0]
        if not slab[0] - 1.0 <= float(np.asarray(s0['head']) @ ed) <= slab[1] + 1.0: continue
        key = (E[s0['host']]['name'].lower(), E[s0['into']]['name'].lower(), tbs_text(j))
        by_screw.setdefault(key, []).append(j)
    for (host, into, t), js in sorted(by_screw.items(), key=lambda kv: -len(kv[1])):
        j = min(js, key=lambda j: ink.busy(*(V.world(np.asarray(j['tbs'][0]['head']))[0] - 0.6),
                                            *(V.world(np.asarray(j['tbs'][0]['head']))[0] + 0.6)))
        a = V.world(np.asarray(j['tbs'][0]['head']))[0]
        joints.append(dict(fam='', n=len(js), at=(float(a[0]), float(a[1])), words=f"{t}, {host} into {into}"))
    return names, joints

def pixels(V, i):
    """a timber's visible pixels on paper"""
    sc = V.sc
    yy, xx = np.nonzero(sc.ids == i)
    X, Y = V.P(sc.lo[0] + (xx + 0.5) / sc.px, sc.lo[1] + (yy + 0.5) / sc.px)
    return np.asarray(X, float), np.asarray(Y, float)

def note_text(jt):
    if not jt['fam']: return f"{jt['words']}{'  typ.' if jt['n'] > 1 else ''}"
    return f"{jt['words']}  ·  {jt['fam']}{' typ.' if jt['n'] > 1 else ''}"

# ---- level: every word level, beside its timber, lined up
def level_candidates(ink, it, bounds):
    """(score, side, y, x_edge_of_text, leader points) for each way this label could sit"""
    size = it['size_pt']; w = text_w(it['text'], size); h = line_h(size)
    out = []
    if it['kind'] == 'name':
        X, Y = it['X'], it['Y']
        y0, y1 = Y.min() + 0.06, Y.max() - 0.06
        ym = (y0 + y1) / 2
        rows = np.linspace(y0, y1, max(2, min(24, int((y1 - y0) / 0.1) + 1))) if y1 > y0 else np.array([ym])
        for y in rows:
            near = np.abs(Y - y) < 0.03
            if not near.any(): continue
            for side in (1, -1):
                xe = X[near].max() if side > 0 else X[near].min()
                for d in np.arange(0.22, 5.0, 0.08):
                    xt = xe + side * d
                    bx0, bx1 = (xt, xt + w) if side > 0 else (xt - w, xt)
                    if clear(ink, bx0, y - h / 2, bx1, y + h / 2, bounds):
                        cr = ink.crossings(xe, y, xt, y)
                        pts = [(xe - side * 0.12, y), (xt - side * 0.06, y)]
                        out.append((d + 2.0 * cr + 0.15 * abs(y - ym), side, y, xt, pts, False))
                        break
    else:
        ax_, ay_ = it['at']
        for dy in (0.0, 0.22, -0.22, 0.45, -0.45, 0.7, -0.7):
            y = ay_ + dy
            for side in (1, -1):
                kx = ax_ + side * abs(dy)
                for d in np.arange(0.3, 4.0, 0.08):
                    xt = kx + side * d
                    bx0, bx1 = (xt, xt + w) if side > 0 else (xt - w, xt)
                    if clear(ink, bx0, y - h / 2, bx1, y + h / 2, bounds):
                        cr = ink.crossings(ax_, ay_, kx, y) + ink.crossings(kx, y, xt, y)
                        pts = [(ax_, ay_), (kx, y), (xt - side * 0.06, y)] if dy else [(ax_, ay_), (xt - side * 0.06, y)]
                        out.append((d + 0.6 * abs(dy) + 2.0 * cr, side, y, xt, pts, True))
                        break
    out.sort(key=lambda c: c[0])
    return out

def label_level(pp, ink, names, joints, bounds):
    items = []
    for jt in joints:
        items.append(dict(kind='joint', text=note_text(jt), size_pt=NOTE_PT, at=jt['at']))
    for nm in names:
        X, Y = nm['X'], nm['Y']
        items.append(dict(kind='name', text=f"{nm['size']} {nm['name']}  ·  {nm['pn']}", size_pt=NAME_PT, X=X, Y=Y))
    # first pass: where each would go alone; the edges they share become rails
    for it in items:
        it['cands'] = level_candidates(ink, it, bounds)
    rails = {1: [], -1: []}
    for it in items:
        if it['cands']: rails[it['cands'][0][1]].append(it['cands'][0][3])
    snap = {}
    for side, xs in rails.items():
        xs = sorted(xs, reverse=side < 0)
        groups = []
        for x in xs:
            if groups and abs(x - groups[-1][-1]) < 0.9: groups[-1].append(x)
            else: groups.append([x])
        for g in groups:
            r = max(g) if side > 0 else min(g)
            for x in g: snap[(side, round(x, 4))] = r
    # second pass: placed in turn, each on its rail where it fits, else where it fits best
    for it in items:
        size = it['size_pt']; w = text_w(it['text'], size); h = line_h(size)
        chosen = None
        for sc_, side, y, xt, pts, is_joint in it['cands'][:40]:
            for x_try in (snap.get((side, round(xt, 4)), xt), xt):
                bx0, bx1 = (x_try, x_try + w) if side > 0 else (x_try - w, x_try)
                if not clear(ink, bx0, y - h / 2, bx1, y + h / 2, None): continue
                p = list(pts[:-1]) + [(x_try - side * 0.06, y)]
                if ink.crossings(*p[-2], *p[-1]) > ink.crossings(*pts[-2], *pts[-1]): continue
                chosen = (side, y, x_try, p, is_joint); break
            if chosen: break
        if not chosen:
            fresh = level_candidates(ink, it, None)
            if not fresh: continue
            _, side, y, x_try, p, is_joint = fresh[0]; chosen = (side, y, x_try, p, is_joint)
        side, y, x_try, p, is_joint = chosen
        leader(pp, ink, p, dot=is_joint)
        pp.text(x_try, y, it['text'], size=size, ha='left' if side > 0 else 'right', va='center', zorder=12)
        bx0, bx1 = (x_try, x_try + w) if side > 0 else (x_try - w, x_try)
        ink.rect(bx0, y - h / 2, bx1, y + h / 2, pad=0.04)

# ---- tags: numbers on the timbers, bubbles at the joints, a key
def tag_box(pp, ink, x, y, s, size=7.4):
    w = text_w(s, size) * 1.12 + 0.13; h = 0.21
    pp.ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle='round,pad=0,rounding_size=0.06',
                                   fc='white', ec=INK, lw=0.55, zorder=12))
    pp.text(x, y - 0.004, s, size=size, ha='center', va='center', weight=600, zorder=13)
    ink.rect(x - w / 2, y - h / 2, x + w / 2, y + h / 2, pad=0.04)
    return w, h

def tag_spot(V, i, ink, w, h):
    """the roomiest spot inside a timber's visible face that line work leaves free, towards its middle"""
    sc = V.sc
    m = sc.ids == i
    ys, xs = np.nonzero(m)
    r0, r1, c0, c1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    sub = np.pad(m[r0:r1, c0:c1], 1)
    dist = ndimage.distance_transform_edt(sub)[1:-1, 1:-1] * V.scale / sc.px      # paper inches to the edge
    need = math.hypot(w / 2, h / 2) * 0.82
    rr, cc = np.nonzero(dist >= need)
    if not len(rr): rr, cc = np.unravel_index(np.argsort(dist, axis=None)[-40:], dist.shape)
    if len(rr) > 600:
        pick = np.linspace(0, len(rr) - 1, 600).astype(int); rr, cc = rr[pick], cc[pick]
    X, Y = V.P(sc.lo[0] + (cc + c0 + 0.5) / sc.px, sc.lo[1] + (rr + r0 + 0.5) / sc.px)
    X, Y = np.asarray(X, float), np.asarray(Y, float)
    mx, my = X.mean(), Y.mean()
    span = max(np.ptp(X), np.ptp(Y), 0.5)
    best = None
    H, W_ = ink.g.shape
    for x, y in zip(X, Y):
        i0, i1 = int((y - h / 2) * ink.px), int((y + h / 2) * ink.px) + 1
        j0, j1 = int((x - w / 2) * ink.px), int((x + w / 2) * ink.px) + 1
        sub_g = ink.g[max(0, i0):min(H, i1), max(0, j0):min(W_, j1)]
        lines = float((sub_g >= 0.99).mean()) if sub_g.size else 1.0
        sc_ = lines * 6 + math.hypot(x - mx, y - my) / span * 0.8
        if best is None or sc_ < best[0]: best = (sc_, x, y)
    return best[1], best[2]

def bubble(pp, ink, at, label, typ, bounds, r=0.16):
    tw = 0.34 if typ else 0
    best = None
    for rad in (0.5, 0.7, 0.95, 1.25, 1.6, 2.0):
        for k in range(24):
            a = 2 * math.pi * k / 24 + 0.13
            cx, cy = at[0] + rad * math.cos(a), at[1] + rad * math.sin(a)
            if not clear(ink, cx - r, cy - r, cx + r + tw, cy + r, bounds, pad=0.06): continue
            cr = ink.crossings(at[0], at[1], cx, cy)
            sc_ = rad + 1.2 * cr + 0.15 * abs(math.sin(a))
            if best is None or sc_ < best[0]: best = (sc_, cx, cy)
        if best and best[0] < rad + 0.3: break
    if not best: return
    _, cx, cy = best
    d = math.hypot(cx - at[0], cy - at[1])
    ex, ey = cx - (cx - at[0]) / d * r, cy - (cy - at[1]) / d * r
    leader(pp, ink, [at, (ex, ey)])
    pp.ax.add_patch(Circle((cx, cy), r, fc='white', ec=INK, lw=0.6, zorder=12))
    pp.text(cx, cy - 0.004, label, size=7.4, ha='center', va='center', weight=600, zorder=13)
    if typ: pp.text(cx + r + 0.05, cy, 'typ.', size=7.4, color=MUTED, ha='left', va='center', zorder=13)
    ink.rect(cx - r, cy - r, cx + r + tw, cy + r, pad=0.05)

def find_room(ink, w, h, bounds, prefer):
    best = None
    x0b, y0b, x1b, y1b = bounds
    for y in np.arange(y1b - h, y0b, -0.2):
        for x in np.arange(x0b, x1b - w, 0.2):
            if ink.covered(x - 0.25, y - 0.25, x + w + 0.25, y + h + 0.25, level=0.3) > 0.0: continue
            d = math.hypot(x + w / 2 - prefer[0], y + h / 2 - prefer[1])
            if best is None or d < best[0]: best = (d, x, y)
    return (best[1], best[2]) if best else None

def label_tags(pp, ink, V, names, joints, bounds, box):
    seen = {}
    for nm in names:
        w = text_w(nm['pn'], 7.4) * 1.12 + 0.13
        x, y = tag_spot(V, nm['i'], ink, w, 0.21)
        tag_box(pp, ink, x, y, nm['pn'])
        seen.setdefault(nm['pn'], f"{nm['size']} {nm['name']}")
    for jt in joints:
        bubble(pp, ink, jt['at'], jt['fam'], jt['n'] > 1, bounds)
    # the key
    rows_t = sorted(seen.items(), key=lambda t: (len(t[0]), t[0]))
    rows_j = [(jt['fam'], jt['words']) for jt in sorted(joints, key=lambda t: int(t['fam'][1:]))]
    step = 0.27
    w = max([text_w(t, 8.6) for _, t in rows_t] + [text_w(t, 8.2) for _, t in rows_j] + [1.0]) + 0.75
    h = (len(rows_t) + len(rows_j)) * step + 0.95
    at = find_room(ink, w, h, bounds, (box[2] + 1.5, box[3]))
    if not at: return
    x, y = at[0], at[1] + h
    pp.label(x, y - 0.1, 'Timbers', va='center'); y -= 0.38
    for pn, t in rows_t:
        tag_box(pp, ink, x + 0.24, y, pn)
        pp.text(x + 0.62, y, t, size=8.6, va='center', zorder=12); y -= step
    y -= 0.12
    pp.label(x, y - 0.02, 'Joints', va='center'); y -= 0.32
    for fam, t in rows_j:
        pp.ax.add_patch(Circle((x + 0.24, y), 0.14, fc='white', ec=INK, lw=0.6, zorder=12))
        pp.text(x + 0.24, y - 0.004, fam, size=6.8, ha='center', va='center', weight=600, zorder=13)
        pp.text(x + 0.62, y, t, size=8.2, va='center', zorder=12); y -= step
    ink.rect(at[0], at[1], at[0] + w, at[1] + h, pad=0.1)

# ---- inline: names along the timbers, one-line notes, leaders level or at 45 degrees
TAG_PT, TAG_GAP = 7.6, 0.1
KNOCKOUT = dict(boxstyle='square,pad=0.12', fc='white', ec='none')   # a grid line or arris breaks under a name

def tag_w(pn):
    return text_w(pn, TAG_PT) * 1.12 + 0.16

def name_and_tag(pp, x, y, ang, name, pn, size, centre=True):
    """the name, then its production number in a box, on one line through (x, y) at ang degrees; centre: (x, y) is
    the middle of the pair, else the left end of it"""
    wn, wt = text_w(name, size), tag_w(pn)
    d = np.array([math.cos(math.radians(ang)), math.sin(math.radians(ang))])
    start = np.array([x, y]) - (d * (wn + TAG_GAP + wt) / 2 if centre else 0)
    cn, ct = start + d * wn / 2, start + d * (wn + TAG_GAP + wt / 2)
    pp.text(cn[0], cn[1], name, size=size, ha='center', va='center', rotation=ang, rotation_mode='anchor', zorder=12,
            bbox=KNOCKOUT)
    pp.text(ct[0], ct[1], pn, size=TAG_PT, ha='center', va='center', rotation=ang, rotation_mode='anchor', weight=600,
            zorder=13, bbox=dict(boxstyle='round,pad=0.3,rounding_size=0.45', fc='white', ec=INK, lw=0.5))

def note45(pp, ink, at, text, size, bounds, tag=None):
    w = text_w(text, size) + (TAG_GAP + tag_w(tag) if tag else 0); h = line_h(size) * (1.3 if tag else 1)
    best = None
    tries = []
    for L in (0.4, 0.6, 0.85, 1.15, 1.5, 2.0, 2.6):
        for sx in (1, -1):
            for sy in (1, -1):
                tries.append((L, sx, sy, L * 0.7071, L * 0.7071))
            tries.append((L, sx, 0, L, 0.0))
    for L, sx, sy, dx, dy in tries:
        ex, ey = at[0] + sx * dx, at[1] + sy * dy
        lx = ex + sx * (0.2 if sy else 0.0)
        tx = lx + sx * 0.05
        bx0, bx1 = (tx, tx + w) if sx > 0 else (tx - w, tx)
        if not clear(ink, bx0, ey - h / 2, bx1, ey + h / 2, bounds): continue
        cr = ink.crossings(at[0], at[1], ex, ey) + (ink.crossings(ex, ey, lx, ey) if sy else 0)
        sc_ = L + 1.6 * cr + (0.15 if sy < 0 else 0) + (0.1 if sy == 0 else 0)
        if best is None or sc_ < best[0]: best = (sc_, ex, ey, lx, tx, sx, sy)
    if not best: return False
    _, ex, ey, lx, tx, sx, sy = best
    leader(pp, ink, [at, (ex, ey), (lx, ey)] if sy else [at, (lx, ey)])
    bx0, bx1 = (tx, tx + w) if sx > 0 else (tx - w, tx)
    if tag: name_and_tag(pp, bx0, ey, 0, text, tag, size, centre=False)
    else: pp.text(tx, ey, text, size=size, ha='left' if sx > 0 else 'right', va='center', zorder=12)
    ink.rect(bx0, ey - h / 2, bx1, ey + h / 2, pad=0.04)
    return True

def name_inline(pp, ink, V, i, t, pn, X, Y, bounds, poly=None, sizes=(NAME_PT, 7.6)):
    """a timber's name (and its number in a box, given pn): along it, beside its cut face, or on a short note"""
    if poly is not None:
        width = text_w(t, NAME_PT) + (TAG_GAP + tag_w(pn) if pn else 0)
        r = beside(pp, ink, poly, t, size=NAME_PT * (1.25 if pn else 1), bounds=bounds, width=width, draw=not pn,
                   strict=bool(pn))
        if r:
            if pn: name_and_tag(pp, r[0], r[1], 0, t, pn, NAME_PT, centre=False)
            return
    for sz in sizes:
        width = text_w(t, sz) + (TAG_GAP + tag_w(pn) if pn else 0)
        r = along(pp, ink, V, i, t, size=sz * (1.3 if pn else 1), width=width, draw=not pn)
        if r:
            if pn: name_and_tag(pp, r[0], r[1], r[2], t, pn, sz)
            return
    if pn:                                        # no room on one line: the number in its box under the name
        for sz in sizes:
            hn, ht = line_h(sz), 0.2
            r = along(pp, ink, V, i, t, size=(hn + ht + 0.03) / (1.2 * PT), width=max(text_w(t, sz), tag_w(pn)), draw=False)
            if r:
                x, y, ang = r
                n = np.array([-math.sin(math.radians(ang)), math.cos(math.radians(ang))])
                off = (hn + ht + 0.03) / 2
                a, b = np.array([x, y]) + n * (off - hn / 2), np.array([x, y]) - n * (off - ht / 2)
                pp.text(a[0], a[1], t, size=sz, ha='center', va='center', rotation=ang, rotation_mode='anchor', zorder=12,
                        bbox=KNOCKOUT)
                pp.text(b[0], b[1], pn, size=TAG_PT, ha='center', va='center', rotation=ang, rotation_mode='anchor',
                        weight=600, zorder=13, bbox=dict(boxstyle='round,pad=0.3,rounding_size=0.45', fc='white', ec=INK, lw=0.5))
                return
    if len(X):
        k = int(np.argmin((X - X.mean()) ** 2 + (Y - Y.mean()) ** 2))
        note45(pp, ink, (X[k], Y[k]), t, NAME_PT, bounds, tag=pn)

def label_inline(pp, ink, V, names, joints, bounds, tags=False):
    from shapely.affinity import affine_transform
    sc = V.sc
    for jt in joints:                             # notes first: the names then keep off their leaders
        note45(pp, ink, jt['at'], note_text(jt), NOTE_PT, bounds)
    for nm in sorted(names, key=lambda n: n['cut']):
        gp = None
        if nm['cut']:
            polys = [p for ii, p in sc.sections if ii == nm['i']][0]
            g = max(polys, key=lambda g: g.area)
            gp = affine_transform(g, [V.scale, 0, 0, V.scale, V.op[0] - V.om[0] * V.scale, V.op[1] - V.om[1] * V.scale])
        name_inline(pp, ink, V, nm['i'], f"{nm['size']} {nm['name']}", nm['pn'] if tags else None, nm['X'], nm['Y'],
                    bounds, poly=gp)

def label_detail(style, pp, ink, V, items, x_col, box):
    """a joint detail's elevation. items: [(part index, production number or None for the pegs, words)]"""
    bounds = (box[0], box[1] - 0.4, box[2], box[3])
    if style == 'tags':
        rows = []
        for i, pn, words in items:
            if pn is None: rows.append((None, words)); continue
            w = text_w(pn, 7.4) * 1.12 + 0.13
            x, y = tag_spot(V, i, ink, w, 0.21)
            tag_box(pp, ink, x, y, pn)
            rows.append((pn, words))
        y = (box[1] + box[3]) / 2 + len(rows) * 0.14
        for pn, words in rows:
            if pn: tag_box(pp, ink, x_col + 0.22, y, pn)
            pp.text(x_col + (0.58 if pn else 0.0), y, words, size=NAME_PT, va='center', zorder=12)
            y -= 0.29
    elif style in ('inline', 'inline_tags'):
        for i, pn, words in sorted(items, key=lambda t: t[1] is not None):     # the pegs' note first
            X, Y = pixels(V, i)
            if pn is None:
                if len(X):
                    k = int(np.argmin((X - X.mean()) ** 2 + (Y - Y.mean()) ** 2))
                    note45(pp, ink, (X[k], Y[k]), words, NAME_PT, bounds)
                continue
            name_inline(pp, ink, V, i, words, pn if style == 'inline_tags' else None, X, Y, bounds)
    else:
        raise ValueError(style)

def label_section(style, pp, ink, ctx, l, V, sc, lp, slab, bounds, box):
    names, joints = gather(ctx, l, V, sc, lp, slab, ink, box)
    for nm in names:
        nm['X'], nm['Y'] = pixels(V, nm['i'])
    if style == 'level': label_level(pp, ink, names, joints, bounds)
    elif style == 'tags': label_tags(pp, ink, V, names, joints, bounds, box)
    elif style == 'inline': label_inline(pp, ink, V, names, joints, bounds)
    elif style == 'inline_tags': label_inline(pp, ink, V, names, joints, bounds, tags=True)
    else: raise ValueError(style)
