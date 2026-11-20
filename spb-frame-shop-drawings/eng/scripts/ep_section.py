"""A bent or wall as the engineer reads it, in the assembly set's look: a section cut just in front of the line,
timber in its species tone with the joinery inside dashed, each timber named along itself ("8x10 rafter · 133"),
the timbers the cut passes through shaded deeper and named beside, each kind of joint called out once in plain
words with one short leader ("typ." where it repeats), grid strings below from the outside of the frame to post
centres then centre to centre, heights on the right, brace legs and the roof pitch, the title beneath."""
import math
import numpy as np
from ep_sheet import Paper, FIELD, STAMP, INK, MUTED, RULE, SERIF, ftin, frac, nominal
from eng_hlr import Scene
from ep_draw import (View, Ink, along, beside, callout, hstring, vstring, bubble, gridline, levels, pitch, tick, PT)

SCALES = [(1.5 / 12, '1 1/2" = 1\'-0"'), (1 / 12, '1" = 1\'-0"'), (0.75 / 12, '3/4" = 1\'-0"'),
          (0.5 / 12, '1/2" = 1\'-0"'), (0.375 / 12, '3/8" = 1\'-0"'), (0.25 / 12, '1/4" = 1\'-0"')]
FX0, FY0, FX1, FY1 = FIELD

LEVELS = None       # f(ctx, l, V, sc, lp, zb, cut_top, axes) -> [(name, z)], replaces the default heights
AFTER_LEVELS = None # f(pp, ink, ctx, l, V, sc, lp, zb, axes, box): clear heights and the like
CHAIN_MIN = None
CHAIN_ONLY = None   # f(level name) -> keep it on the chained string    # inches
GRID_CC = False     # grid string centre to centre only (the overall string still runs outside to outside)
DATUM = None        # (z, label): heights measured from here instead of the posts' bottoms

def pick_scale(w, h, room_w, room_h):
    for s, name in SCALES:
        if w * s <= room_w and h * s <= room_h: return s, name
    return SCALES[-1]

def axes_for(F, lines, l):
    far = max(ll['at'] for ll in lines if ll['axis'] == l['axis'])
    azim = F.view_azim(l, l['at'] == far)
    if l['axis'] == 1: ed = np.array([0, 1.0, 0]) if azim == -90 else np.array([0, -1.0, 0])
    else: ed = np.array([-1.0, 0, 0]) if azim == 0 else np.array([1.0, 0, 0])
    ez = np.array([0, 0, 1.0]); ex = np.cross(ed, ez)
    look = {(0, 1): 'north', (0, -1): 'south', (-1, 0): 'west', (1, 0): 'east'}[(int(round(ed[0])), int(round(ed[1])))]
    return (ex, ez, ed), look

def scene_for(ctx, l):
    E = ctx['E']
    axes, look = axes_for(ctx['F'], ctx['lines'], l)
    dv = np.concatenate([E[k]['v'] for k in l['pieces']]) @ axes[2]
    slab = (float(dv.min()) - 0.5, float(dv.max()) + 0.5)
    return Scene(ctx['parts'], axes, slab=slab, px=12), axes, look, slab

def signature(ctx, l, mirror=False):
    """what a line is made of, by position, for spotting lines alike ('bent 3 similar')"""
    E, JS = ctx['E'], ctx['JS']
    axes, _ = axes_for(ctx['F'], ctx['lines'], l)
    ex = axes[0]
    xs = [E[k]['c'] @ ex for k in l['pieces']]
    x0, x1 = min(xs), max(xs)
    mem = []
    for k in l['pieces']:
        u = E[k]['c'] @ ex - x0
        if mirror: u = (x1 - x0) - u
        P = JS.P[k]
        mem.append((E[k]['name'], nominal(P.T1, P.T2), E[k]['mat'], round(u / 4), round(E[k]['c'][2] / 4)))
    pcs = set(l['pieces'])
    fam = sorted(j['fam'] for j in JS.joints if j.get('fam') and j['A'] in pcs and j['B'] in pcs)
    return tuple(sorted(mem)), tuple(fam)

def similar_groups(ctx, kind):
    lines = [l for l in ctx['lines'] if l['kind'] == kind]
    groups = []
    for l in lines:
        s, sm = signature(ctx, l), signature(ctx, l, mirror=True)
        for g in groups:
            if signature(ctx, g[0]) in (s, sm): g.append(l); break
        else: groups.append([l])
    return groups

def ridge_line(ctx):
    """the ridge with its king posts and the braces between them, as a line like a wall's (Kayle, 2026-10-27:
    "a section at the ridge, parallel with the ridge")"""
    E, F = ctx['E'], ctx['F']
    rid = [k for k, e in enumerate(E) if e['name'].lower() == 'ridge']
    if not rid: return None
    axis = 0 if F.ridge == 'y' else 1                     # the plane along the ridge
    at = float(np.mean([E[k]['c'][axis] for k in rid]))
    keep, drop = F.joined(F.plane(axis, at))
    if not keep: return None
    return dict(kind='ridge', name='ridge', axis=axis, at=at, pieces=keep, dropped=drop, title='Ridge')

def short(j, n_here):
    """the joint in the engineer's words, two lines"""
    from eng_joints2 import r16
    k = j['kind']
    typ = '  typ.' if n_here > 1 else ''
    pegs = j['pegs']; scr = j['screws']
    second = []
    if pegs:
        d = pegs[0]['peg']['dia']; second.append(f"({len(pegs)}) {frac(d)} oak peg{'s' if len(pegs) > 1 else ''}")
    if j.get('tbs'):
        from eng_screws import tbs_text
        second.append(tbs_text(j))
    elif scr: second.append(f"({len(scr)}) TBS 8 mm under an oak plug, length to suit")   # Kayle 11.19.26: "We will screw and plug this brace"   # never guess a fastener: J18 at D-4 in the 8:20 model
    second.append(f"detail {j['fam']}")
    if k == 'tenon':
        if j['thru']: first = f"{frac(j['thick'])} through tenon"
        else:
            tl = r16((j['depth'] or 0) - (j['housing'] or 0))
            if 3.0 < tl < 4.0: tl = 4.0           # Kayle 11.19.26: "tenons that are 3 and change should be spec'd as 4\""
            first = f"{frac(j['thick'])} × {frac(tl)} tenon"
        if j.get('housing'): first += f", {frac(j['housing'])} housing"
    elif k in ('seat', 'lap'): first = f"{frac(j['depth'])} milled housing"
    elif k == 'dovetail': first = f"{frac(j['depth'])} dovetail housing"
    elif k == 'housed': first = f"{frac(j['depth'])} milled housing, no tenon"
    elif k == 'scarf': first = f"{ftin(j['length'])} scarf"
    else: return None
    return [first + typ, '  ·  '.join(second)]

def label_text(e, P, with_pn=True):
    t = f"{nominal(P.T1, P.T2)} {(e.get('dname') or e['name']).lower()}"
    return t + (f"  ·  {e['pn']}" if with_pn else '')

_SCENES = {}                                         # (kind, name) -> scene, for drawing one line several ways
LAST = {}                                            # the last sheet's view, for looking closely at it

def section_sheet(ctx, group, scale=None, style='now', keep=False):
    """style: 'now', or for the style board 'level' (names and notes level, lined up beside the timbers),
    'tags' (numbers on the timbers, joint bubbles, a key) or 'inline' (names along the timbers, one-line notes
    with level or 45° leaders)"""
    l = group[0]
    E, F, JS, parts = ctx['E'], ctx['F'], ctx['JS'], ctx['parts']
    key = (l['kind'], l['name'])
    if keep and key in _SCENES:
        sc, axes, look, slab, segs = _SCENES[key]
    else:
        sc, axes, look, slab = scene_for(ctx, l)
        segs = sc.edges()
        if keep: _SCENES[key] = (sc, axes, look, slab, segs)
    ex, ey, ed = axes
    lo, hi = sc.lo + 1.0, sc.hi - 1.0
    room_w, room_h = FX1 - FX0 - 5.2, FY1 - FY0 - 5.2
    scale, sname = scale or pick_scale(hi[0] - lo[0], hi[1] - lo[1], room_w, room_h)
    pp = Paper(); ink = Ink()
    w, h = (hi[0] - lo[0]) * scale, (hi[1] - lo[1]) * scale
    left, right = FX0 + 1.8, FX1 - 3.2
    below = 3.0                                          # strings, bubbles and the title under the drawing
    ox = left + (right - left - w) / 2
    oy = FY0 + 0.2 + below + ((FY1 - 0.8) - (FY0 + 0.2) - below - h) / 2
    V = View(sc, segs, scale, (lo[0], lo[1]), (ox, oy), parts)
    LAST['V'] = V
    bx0, by0, bx1, by1 = ox, oy, ox + w, oy + h
    ink.rect(*STAMP[:2], *STAMP[2:], pad=0.1)
    # grid lines crossing this line
    if l['axis'] == 1: crossing = [(F.XN[x], float(np.array([x, l['at'], 0.0]) @ ex)) for x in F.XL]
    else: crossing = [(F.YN[y], float(np.array([l['at'], y, 0.0]) @ ex)) for y in F.YL]
    crossing = sorted([(n, u) for n, u in crossing if lo[0] - 1 <= u <= hi[0] + 1], key=lambda t: t[1])
    gy = by0 - 1.45
    for n, u in crossing:
        X = float(V.P(u, 0)[0])
        gridline(pp, X, gy + 0.21, X, by1 + 0.25)
        bubble(pp, ink, X, gy, n)
    V.draw(pp, ink)
    from ep_draw import draw_screw
    for s in ctx.get('screws', []):                      # the TBS screws in this line, dashed in the timber
        if not s['ok']: continue
        dh, dt = float(np.asarray(s['head']) @ ed), float(np.asarray(s['tip']) @ ed)
        if slab[0] - 0.5 <= dh <= slab[1] + 0.5 or slab[0] - 0.5 <= dt <= slab[1] + 0.5:
            draw_screw(pp, ink, V, s)
    lp = list(l['pieces']) + list(l.get('dropped', []))
    posts = [k for k in lp if k in F.posts]
    bounds = (FX0, FY0, FX1, FY1)
    # ---- grid strings: outside of the frame to post centres, centre to centre; then overall
    if posts:
        pq = np.concatenate([E[k]['v'] for k in posts]) @ ex
        out_l, out_r = float(pq.min()), float(pq.max())
        zb = min(E[k]['bb'][0][2] for k in posts)
        if DATUM: zb = DATUM[0]
        pts = sorted(set(([] if GRID_CC else [round(out_l, 3)]) + [round(u, 3) for _, u in crossing if out_l - 1 < u < out_r + 1] + ([] if GRID_CC else [round(out_r, 3)])))
        if len(pts) < 2: pts = sorted(set([round(out_l, 3), round(out_r, 3)] + pts))
        foot = float(V.P(0, zb)[1])
        hstring(pp, ink, [float(V.P(u, 0)[0]) for u in pts], pts, by0 - 0.5,
                ext=[foot - 0.05 if u in (round(out_l, 3), round(out_r, 3)) else None for u in pts],
                label='Grids ' + ', '.join(n for n, _ in crossing), label_at='left')
        hstring(pp, ink, [float(V.P(out_l, 0)[0]), float(V.P(out_r, 0)[0])], [out_l, out_r], by0 - 0.875,
                ext=[foot - 0.05, foot - 0.05] if GRID_CC else [by0 - 0.57, by0 - 0.57], label='Overall', label_at='left')
    else:                                                # a line with no posts (the ridge): grid to grid
        zb = min(E[k]['bb'][0][2] for k in F.posts) if F.posts else lo[1]
        if DATUM: zb = DATUM[0]
        us = [u for _, u in crossing]
        if len(us) > 1:
            hstring(pp, ink, [float(V.P(u, 0)[0]) for u in us], us, by0 - 0.55,
                    label='Grids ' + ', '.join(n for n, _ in crossing), label_at='left')
    # ---- heights: a string on the left, the running heights on the right
    def tops(names):
        zs = [E[k]['bb'][1][2] for k in lp if E[k]['name'].lower() in names]
        return max(zs) if zs else None
    cut_top = {}
    for i, polys in sc.sections:
        p = parts[i]
        if p['kind'] != 'timber': continue
        zt = max(float(np.asarray(g.exterior.coords)[:, 1].max()) for g in polys)
        cut_top[p['name'].lower()] = max(cut_top.get(p['name'].lower(), -1e9), zt)
    lv = [(DATUM[1] if DATUM else 'Bottom of post', zb)] if posts or DATUM else []       # heights still run from the posts' bottoms
    for nm, label in (('bottom chord', 'Top of bottom chord'), ('tie beam', 'Top of tie beam'), ('girt', 'Top of girt')):
        t = tops({nm}) or (cut_top.get(nm) if not posts else None)
        if t: lv.append((label, t))
    if 'plate' in cut_top: lv.append(('Top of plate', cut_top['plate']))
    elif tops({'plate'}): lv.append(('Top of plate', tops({'plate'})))
    if 'ridge' in cut_top: lv.append(('Top of ridge', cut_top['ridge']))
    elif tops({'ridge'}): lv.append(('Top of ridge', tops({'ridge'})))
    else: lv.append(('Top', hi[1]))
    if LEVELS: lv = LEVELS(ctx, l, V, sc, lp, zb, cut_top, axes) or lv
    lv = sorted({round(z, 2): (n, z) for n, z in lv}.values(), key=lambda t: t[1])
    zs = [z for n, z in lv if not CHAIN_ONLY or CHAIN_ONLY(n)] if len([1 for n, _ in lv if not CHAIN_ONLY or CHAIN_ONLY(n)]) > 1 else [z for _, z in lv]
    if CHAIN_MIN:                                        # the chain skips levels closer than this; the running heights give them
        keep = [zs[0]]
        for z in zs[1:]:
            if z - keep[-1] >= CHAIN_MIN: keep.append(z)
            elif z == zs[-1]: keep[-1] = z
        zs = keep
    vstring(pp, ink, [float(V.P(0, z)[1]) for z in zs], zs, bx0 - 0.6, ext=bx0 - 0.1)
    import ep_sheet as _es                              # v13: the heights stand off the frame, leaving room for notes beside it
    lx_ = bx1 + max(0.55, min(LEVEL_OFF, _es.FIELD[2] - bx1 - 2.7))
    levels(pp, ink, lx_, [(f"{n}  {'+' if z - zb > 0.01 else ''}{ftin(z - zb)}", float(V.P(0, z)[1]), bx1 + 0.05) for n, z in lv])
    if AFTER_LEVELS: AFTER_LEVELS(pp, ink, ctx, l, V, sc, lp, zb, axes, (bx0, by0, bx1, by1))
    # ---- the roof pitch: once for every slope of roof the section shows (the main roof and a shed each get theirs),
    # above the left-most rafter of that slope, where the paper above it is clear
    rafters = [k for k in l['pieces'] if E[k]['name'].lower() == 'rafter']
    by_pitch = {}
    for k in rafters:
        Lv = np.array([JS.P[k].L @ ex, JS.P[k].L @ ey])
        if abs(Lv[0]) <= 0.05 * np.linalg.norm(Lv): continue
        rise = round(abs(Lv[1] / Lv[0]) * 12 * 4) / 4
        if rise < 0.25: continue
        by_pitch.setdefault(rise, []).append(k)
    for rise, ks_ in sorted(by_pitch.items()):
        k = min(ks_, key=lambda k: E[k]['c'] @ ex)
        Lv = np.array([JS.P[k].L @ ex, JS.P[k].L @ ey])
        q = E[k]['v'] @ np.array([ex, ey]).T
        d = Lv / np.linalg.norm(Lv)
        if d[0] < 0: d = -d
        nrm = np.array([-d[1], d[0]])
        c0 = q[int(np.argmax(q @ nrm))]
        slope = abs(d[1] / d[0]); run = 0.6; h = run * slope
        best = None
        for t in (0.35, 0.5, 0.65, 0.25, 0.75, 0.2, 0.8):
            u = q[:, 0].min() + t * np.ptp(q[:, 0])
            v_at = c0[1] + (u - c0[0]) * d[1] / d[0]
            X, Y = V.P(u, v_at); X, Y = float(X), float(Y) + 0.22
            x0, x1 = (X, X + run) if d[1] > 0 else (X - run, X)
            b_ = ink.busy(x0 - 0.3, Y + 0.02, x1 + 0.3, Y + h + 0.25)
            if best is None or b_ < best[0] - 1e-9: best = (b_, X, Y)
            if b_ <= 0: break
        pitch(pp, ink, best[1], best[2], slope, d[1] > 0)
    # ---- brace legs, once for each kind of brace (before the names, which then keep clear of them)
    brace_legs(pp, ink, ctx, l, V, axes)
    if style != 'now':
        import style_labels
        style_labels.label_section(style, pp, ink, ctx, l, V, sc, lp, slab, bounds, (bx0, by0, bx1, by1))
        return finish_section(pp, l, group, gy, look, sname, (bx0, by0, bx1, by1))
    # ---- names: along each timber; the cut ones beside their section
    from shapely.affinity import affine_transform
    named = set()
    for i, p in enumerate(parts):
        if p['kind'] != 'timber': continue
        k = p['k']
        cut = [polys for ii, polys in sc.sections if ii == i]
        if cut:
            g = max(cut[0], key=lambda g: g.area)
            gp = affine_transform(g, [scale, 0, 0, scale, ox - lo[0] * scale, oy - lo[1] * scale])
            beside(pp, ink, gp, label_text(E[k], JS.P[k]), bounds=bounds)
            continue
        if k not in lp: continue
        e, P = E[k], JS.P[k]
        for t in (label_text(e, P), label_text(e, P, with_pn=False), str(e['pn'])):
            if along(pp, ink, V, i, t, size=8.6 if len(t) > 4 else 8): break
    # ---- joinery: each kind called out once, at its clearest instance
    pcs = set(lp)
    here = [j for j in JS.joints if j.get('fam') and j['kind'] != 'bearing'
            and slab[0] - 1.0 <= np.asarray(j['at']) @ ed <= slab[1] + 1.0 and (j['A'] in pcs or j['B'] in pcs)]
    by_fam = {}
    for j in here: by_fam.setdefault(j['fam'], []).append(j)
    order = sorted(by_fam.items(), key=lambda t: -len(t[1]))
    for fam, js in order:
        def free(j):
            a = V.world(np.asarray(j['at']))[0]
            return ink.busy(a[0] - 0.6, a[1] - 0.6, a[0] + 0.6, a[1] + 0.6) + (0 if bx0 <= a[0] <= bx1 else 1)
        j = min(js, key=free)
        a = V.world(np.asarray(j['at']))[0]
        text = short(j, len(js))
        if text: callout(pp, ink, (float(a[0]), float(a[1])), text, bounds=bounds)
    return finish_section(pp, l, group, gy, look, sname, (bx0, by0, bx1, by1))

LEVEL_OFF = 0.55

def finish_section(pp, l, group, gy, look, sname, box):
    bx0, by0, bx1, by1 = box
    # ---- title beneath
    names = [g['title'].split()[-1] for g in group[1:]]
    kind = 'bent' if l['kind'] == 'bent' else 'wall'
    sim = f"  ·  {kind.capitalize()}{'s' if len(names) > 1 else ''} {', '.join(names)} similar" if names else ''
    ty = gy - 0.75
    head = 'Section along the ridge' if l['kind'] == 'ridge' else f"Section at {l['kind']} {l['name']}"
    pp.text((bx0 + bx1) / 2, ty, head, size=24, family=SERIF, ha='center', va='center')
    pp.text((bx0 + bx1) / 2, ty - 0.42, f"Looking {look}  ·  {sname}{sim}", size=10.5, color=MUTED, ha='center', va='center')
    title = head + (f" ({', '.join(g['kind'] + ' ' + g['name'] for g in group[1:])} similar)" if names else '')
    return pp, dict(title=title, note=f'Looking {look}, cut just in front of the line. Joinery inside the timber dashed.', scale=sname)

def brace_legs(pp, ink, ctx, l, V, axes):
    """for one brace of each kind: how far down the post and along the beam it lands, from the inside corner"""
    E, JS = ctx['E'], ctx['JS']
    ex, ey, ed = axes
    pcs = set(l['pieces'])
    done = set()
    for k in sorted(pcs, key=lambda k: E[k]['c'] @ ex):
        if E[k]['name'].lower() != 'brace': continue
        js = [j for j in JS.joints if j['B'] == k and j['A'] in pcs and j['kind'] != 'bearing']
        up = [j for j in js if abs(JS.P[j['A']].L[2]) > 0.9]
        lev = [j for j in js if abs(JS.P[j['A']].L[2]) < 0.3]
        if not up or not lev: continue
        sig = (round(np.ptp(E[k]['v'] @ ex)), round(np.ptp(E[k]['v'] @ ey)))
        if sig in done: continue
        done.add(sig)
        A1, A2 = up[0]['A'], lev[0]['A']
        q = E[k]['v'] @ np.array([ex, ey]).T
        p1 = E[A1]['v'] @ np.array([ex, ey]).T; p2 = E[A2]['v'] @ np.array([ex, ey]).T
        bc = q.mean(0)
        fx = p1[:, 0].max() if bc[0] > p1[:, 0].mean() else p1[:, 0].min()       # the post face toward the brace
        fy = p2[:, 1].min() if bc[1] < p2[:, 1].mean() else p2[:, 1].max()       # the beam face toward the brace
        on_post = q[np.abs(q[:, 0] - fx) < 1.6]                                  # shoulder, in its housing
        on_beam = q[np.abs(q[:, 1] - fy) < 1.6]
        if not len(on_post) or not len(on_beam): continue
        y_low = on_post[:, 1].min() if fy > on_post[:, 1].mean() else on_post[:, 1].max()
        x_far = on_beam[:, 0].max() if bc[0] > fx else on_beam[:, 0].min()
        s = 1 if bc[0] > fx else -1
        # along the post, just inside the bay; along the beam, just below it
        # Debach 11x17: the leg down the post goes on the post's outer face, so its words never meet the leg
        # along the beam in the inside corner
        fo = p1[:, 0].min() if s > 0 else p1[:, 0].max()
        X = float(V.P(fo, 0)[0]) - s * 0.35
        Ya, Yb = float(V.P(0, fy)[1]), float(V.P(0, y_low)[1])
        vstring(pp, ink, [Yb, Ya], [y_low, fy], X, ext=float(V.P(fo, 0)[0]), side='left' if s > 0 else 'right')
        Y = float(V.P(0, fy)[1]) - 0.35
        Xa, Xb = float(V.P(fx, 0)[0]), float(V.P(x_far, 0)[0])
        hstring(pp, ink, [Xa, Xb], [fx, x_far], Y)
