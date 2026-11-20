"""Plans in the assembly set's look. The post layout: cut through the posts a yard up, each post in its tone with
its size and number beside it, grid lines and bubbles, strings from the outside of the frame to post centres then
centre to centre and overall, a post schedule, and the post base as modelled (a section with its parts named in a
column, as on the porch set). The roof framing: from above, every timber named along itself, the purlin lines
measured level."""
import math
import numpy as np
from matplotlib.patches import Polygon as MPoly, Circle
from ep_sheet import Paper, FIELD, STAMP, INK, MUTED, RULE, SERIF, ftin, frac, nominal
from eng_hlr import Scene
from ep_draw import View, Ink, along, beside, hstring, vstring, bubble, gridline, column_labels, PT
from ep_section import pick_scale, label_text

FX0, FY0, FX1, FY1 = FIELD
AXES = (np.array([1.0, 0, 0]), np.array([0, 1.0, 0]), np.array([0, 0, -1.0]))     # east right, north up, looking down

def north_arrow(pp, x, y, r=0.34):
    pp.ax.add_patch(Circle((x, y), r, fc='none', ec=INK, lw=0.7, zorder=8))
    pp.ax.add_patch(MPoly([[x, y + r * 0.95], [x - r * 0.32, y - r * 0.55], [x, y - r * 0.25], [x + r * 0.32, y - r * 0.55]],
                          closed=True, fc=INK, ec=INK, lw=0.4, zorder=9))
    pp.text(x, y + r + 0.1, 'N', size=11, ha='center', va='bottom', weight=600)

def base_parts(ctx, k):
    """the hardware under a post's foot"""
    E, X = ctx['E'], ctx['X']
    (x0, y0, z0), (x1, y1, _) = E[k]['bb']
    out = []
    for i, x in enumerate(X):
        v = x['v']; lo, hi = v.min(0), v.max(0)
        if hi[0] < x0 - 1 or lo[0] > x1 + 1 or hi[1] < y0 - 1 or lo[1] > y1 + 1: continue
        if lo[2] > z0 + 12 or hi[2] < z0 - 12: continue
        out.append(i)
    return out

def base_name(ctx, k):
    names = [(ctx['X'][i]['name'] or '').lower() for i in base_parts(ctx, k)]
    if any('cpt88z' in n for n in names): return 'CPT88Z on blocking'
    if any('cpt' in n for n in names): return 'CPT post base'
    return 'not modelled'

def plan_sheet(ctx, kind):
    E, F, JS, parts = ctx['E'], ctx['F'], ctx['JS'], ctx['parts']
    posts = F.posts
    zb = min(E[k]['bb'][0][2] for k in posts)
    if kind == 'posts':
        z_cut = zb + 36; slab = (-z_cut, -z_cut + 60); hidden = False
        title, sub = 'Post layout', f'Cut through the posts {ftin(36)} above their bottoms, looking down'
    else:
        slab = None; hidden = False
        title, sub = 'Roof framing plan', 'From above'
    sc = Scene(parts, AXES, slab=slab, px=10)
    segs = [s for s in sc.edges() if s[5]]
    lo, hi = sc.lo + 1.0, sc.hi - 1.0
    side = 9.5 if kind == 'posts' else 0.0                    # room on the right for the post base and schedule
    room_w, room_h = FX1 - FX0 - 4.0 - side, FY1 - FY0 - (2.6 + 0.9 + 0.2)
    scale, sname = pick_scale(hi[0] - lo[0], hi[1] - lo[1], room_w, room_h)
    pp = Paper(); ink = Ink()
    ink.rect(*STAMP[:2], *STAMP[2:], pad=0.1)
    w, h = (hi[0] - lo[0]) * scale, (hi[1] - lo[1]) * scale
    left, right = FX0 + 2.2, FX1 - 1.4 - side
    below = 2.6
    ox = left + (right - left - w) / 2
    oy = FY0 + 0.2 + below + ((FY1 - 0.9) - (FY0 + 0.2) - below - h) / 2
    V = View(sc, segs, scale, (lo[0], lo[1]), (ox, oy), parts)
    bx0, by0, bx1, by1 = ox, oy, ox + w, oy + h
    # grid: bubbles below and to the left
    gyb, gxl = by0 - 1.45, bx0 - 1.6
    for x in F.XL:
        X = float(V.P(x, 0)[0])
        gridline(pp, X, gyb + 0.21, X, by1 + 0.25, ink)
        bubble(pp, ink, X, gyb, F.XN[x])
    for y in F.YL:
        Y = float(V.P(0, y)[1])
        gridline(pp, gxl + 0.21, Y, bx1 + 0.25, Y, ink)
        bubble(pp, ink, gxl, Y, F.YN[y])
    V.draw(pp, ink, hidden=hidden, cut_outline=True)
    # strings: outside of the frame to post centres, centre to centre; and overall
    pv = np.concatenate([E[k]['v'] for k in posts])
    ox_l, ox_r = float(pv[:, 0].min()), float(pv[:, 0].max())
    oy_b, oy_t = float(pv[:, 1].min()), float(pv[:, 1].max())
    xs = sorted(set([round(ox_l, 3)] + [round(x, 3) for x in F.XL] + [round(ox_r, 3)]))
    ys = sorted(set([round(oy_b, 3)] + [round(y, 3) for y in F.YL] + [round(oy_t, 3)]))
    hstring(pp, ink, [float(V.P(x, 0)[0]) for x in xs], xs, by0 - 0.55, ext=by0 - 0.05,
            label='Grids ' + ', '.join(F.XN[x] for x in sorted(F.XL)), label_at='left')
    hstring(pp, ink, [float(V.P(ox_l, 0)[0]), float(V.P(ox_r, 0)[0])], [ox_l, ox_r], by0 - 1.0, ext=by0 - 0.62,
            label='Overall', label_at='left')
    vstring(pp, ink, [float(V.P(0, y)[1]) for y in ys], ys, bx1 + 0.6, ext=bx1 + 0.05, side='left')
    vstring(pp, ink, [float(V.P(0, oy_b)[1]), float(V.P(0, oy_t)[1])], [oy_b, oy_t], bx1 + 1.05, ext=bx1 + 0.67, side='left')
    pp.label(bx1 + 0.6, by1 + 0.3, 'Grids ' + ', '.join(F.YN[y] for y in sorted(F.YL, reverse=True)), ha='center', va='bottom')
    north_arrow(pp, FX0 + 0.5, FY1 - 0.6)
    bounds = (FX0, FY0, FX1 - side, FY1)
    from style_labels import name_inline, pixels
    def words(k): return f"{nominal(JS.P[k].T1, JS.P[k].T2)} {E[k]['name'].lower()}"
    if kind == 'posts':
        from shapely.affinity import affine_transform
        for i, polys in sc.sections:
            p = parts[i]
            if p['kind'] != 'timber' or p['k'] not in posts: continue
            g = max(polys, key=lambda g: g.area)
            gp = affine_transform(g, [scale, 0, 0, scale, ox - lo[0] * scale, oy - lo[1] * scale])
            X_, Y_ = pixels(V, i)
            name_inline(pp, ink, V, i, words(p['k']), str(E[p['k']]['pn']), X_, Y_, bounds, poly=gp)
        post_base(pp, ink, ctx, (FX1 - side + 0.4, FY1 - 9.5, FX1 - 0.1, FY1 - 0.4))
        post_schedule(pp, ctx, (FX1 - side + 0.4, FY1 - 10.3, FX1 - 0.1), zb)
    else:
        for i, p in enumerate(parts):
            if p['kind'] != 'timber' or not (sc.ids == i).any(): continue
            X_, Y_ = pixels(V, i)
            name_inline(pp, ink, V, i, words(p['k']), str(E[p['k']]['pn']), X_, Y_, bounds, sizes=(8.0, 7.2))
        # purlins and ridge across the roof, measured level, above the plan
        xr = []
        for x in sorted(float(E[k]['c'][0]) for k in range(len(E)) if E[k]['name'].lower() in ('purlin', 'ridge')):
            if not xr or x - xr[-1] > 0.5: xr.append(x)
        if xr:
            g = [x for x in F.XL if x < xr[0]][-1:] + xr + [x for x in F.XL if x > xr[-1]][:1]
            hstring(pp, ink, [float(V.P(x, 0)[0]) for x in g], g, by1 + 0.55, ext=by1 + 0.05,
                    label='Purlins and ridge, level', label_at='left')
    pp.text((bx0 + bx1) / 2, gyb - 0.62, title, size=24, family=SERIF, ha='center', va='center')
    pp.text((bx0 + bx1) / 2, gyb - 1.02, f'{sub}  ·  {sname}', size=10.5, color=MUTED, ha='center', va='center')
    return pp, dict(title=title, note=sub, scale=sname)

BLOCKING_DEPTH = 9.25                   # 2x10 solid blocking within the deck framing, by others
BASE_SCREW_MM = 140                     # (2) TBS 8 x 140 mm through the tie's base into the blocking

def post_base(pp, ink, ctx, box):
    """the post base, as on the Driebelbies porch (Kayle, 2026-10-27): the CPT88Z tie as modelled, sitting on solid
    blocking within the deck framing, fastened with (2) TBS 8 x 140 mm through its base into the blocking where the
    model has its anchor bolts. A section through a post's foot, its parts named in a column."""
    import trimesh
    from eng_screws import MM, HEAD_MM
    E, X, F, JS = ctx['E'], ctx['X'], ctx['F'], ctx['JS']
    ks = [k for k in F.posts if base_name(ctx, k) != 'not modelled']
    if not ks: return
    k = ks[0]
    hw = base_parts(ctx, k)
    bolts = [i for i in hw if 'anchor' in (X[i]['name'] or '').lower()]
    hw = [i for i in hw if i not in bolts]
    from eng_crop import crop
    e = E[k]
    (x0, y0, z0), (x1, y1, z1) = e['bb']
    c = e['c']
    v, f = crop(e['v'], e['f'], [x0 - 1, y0 - 1, z0 - 1], [x1 + 1, y1 + 1, z0 + 16])
    parts = [dict(v=v, f=f, kind='timber', mat=e['mat'], name=e['name'], pn=e['pn'], k=k)]
    for i in hw:
        parts.append(dict(v=X[i]['v'], f=X[i]['f'], kind='hardware', mat=X[i].get('mat') or '', name=X[i]['name'] or ''))
    tie = [i for i in hw if 'cpt88z' in (X[i]['name'] or '').lower()]
    zb = min(float(X[i]['v'][:, 2].min()) for i in tie) if tie else z0 - 1.0
    blk = trimesh.creation.box(extents=[x1 - x0 + 7, y1 - y0 + 7, BLOCKING_DEPTH])
    blk.apply_translation([(x0 + x1) / 2, (y0 + y1) / 2, zb - BLOCKING_DEPTH / 2])
    parts.append(dict(v=np.asarray(blk.vertices), f=np.asarray(blk.faces), kind='timber', mat=e['mat'], name='Blocking', pn=''))
    i_blk = len(parts) - 1
    # look north through the post's middle
    axes = (np.array([1.0, 0, 0]), np.array([0, 0, 1.0]), np.array([0, 1.0, 0]))
    sc = Scene(parts, axes, slab=(float(c[1]) - 0.01, float(c[1]) + 40), px=60)
    segs = sc.edges()
    bx0, by0, bx1, by1 = box
    scale = 3 / 12
    lo, hi = sc.lo + 1, sc.hi - 1
    w, h = (hi[0] - lo[0]) * scale, (hi[1] - lo[1]) * scale
    ox = bx0 + 0.3; oy = by1 - 1.1 - h
    Vb = View(sc, segs, scale, (lo[0], lo[1]), (ox, oy), parts)
    Vb.draw(pp, ink)
    # the two TBS where the model has anchor bolts: through the tie's base plate, down into the blocking
    from ep_draw import draw_screw
    screw_pts = []
    for i in bolts:
        bv = X[i]['v']
        head = np.array([(bv[:, 0].min() + bv[:, 0].max()) / 2, (bv[:, 1].min() + bv[:, 1].max()) / 2, float(bv[:, 2].max())])
        tip = head - np.array([0, 0, BASE_SCREW_MM * MM])
        draw_screw(pp, ink, Vb, dict(head=head, tip=tip))
        P = Vb.world(np.array([head + (tip - head) * t for t in np.linspace(0.35, 0.8, 6)]))
        screw_pts.append(P)
    yt = float(Vb.P(0, z0 + 16)[1])
    xa, xb = float(Vb.P(x0, 0)[0]), float(Vb.P(x1, 0)[0])
    pp.ax.plot([xa - 0.1, (xa + xb) / 2 - 0.08, (xa + xb) / 2, (xa + xb) / 2 + 0.08, xb + 0.1],
               [yt, yt, yt + 0.12, yt - 0.12, yt], color=INK, lw=0.6, zorder=12)
    items = [(0, f"{nominal(JS.P[k].T1, JS.P[k].T2)} post (see the post schedule)")]
    best = {}
    for j, p in enumerate(parts[1:], 1):
        n = (p['name'] or '').lower(); m = (p.get('mat') or '').lower()
        if 'cpt88z' in n and 'abs' in m: t = 'CPT88Z 1" standoff'
        elif 'cpt88z' in n: t = 'Simpson CPT88Z concealed post tie'
        elif n == 'peg': t = '(3) 5/8" pins through the post and the tie, as modelled'
        else: continue
        seen_px = int((sc.ids == j).sum())
        if seen_px and (t not in best or seen_px > best[t][0]): best[t] = (seen_px, j)
    items += [(j, t) for t, (_, j) in best.items()]
    if screw_pts:
        items.append((np.concatenate(screw_pts), f'({len(screw_pts)}) Rothoblaas TBS 8 × {BASE_SCREW_MM} mm through the base into the blocking'))
    items.append((i_blk, 'Solid blocking within the deck framing, by others'))
    column_labels(pp, ink, Vb, items, ox + w + 0.6, side='right', size=8.6)
    pp.text(bx0, by1, 'Post base, typical', size=16, family=SERIF, va='top')
    n = sum(1 for kk in F.posts if base_name(ctx, kk) != 'not modelled')
    pp.text(bx0, by1 - 0.32, f'At {n} posts  ·  3" = 1\'-0"  ·  deck framing and blocking by others', size=9, color=MUTED, va='top')

def post_schedule(pp, ctx, box, zb):
    E, F, JS = ctx['E'], ctx['F'], ctx['JS']
    x0, y1, x1 = box
    pp.text(x0, y1, 'Post schedule', size=14, family=SERIF, va='top')
    cols = [('No.', 0.0), ('Grid', 0.65), ('Size', 1.35), ('Species', 2.2), ('Length', 3.35), ('Base', 4.55)]
    y = y1 - 0.55
    for n, cx in cols: pp.label(x0 + cx, y, n, va='center')
    pp.line([x0, x1], [y - 0.12, y - 0.12], lw=0.5)
    y -= 0.32
    rows = sorted(F.posts, key=lambda k: (F.grid_of(E[k]).split('-')[1], F.grid_of(E[k])))
    for k in rows:
        e = E[k]; P = JS.P[k]
        vals = [str(e['pn']), F.grid_of(e), nominal(P.T1, P.T2), e['mat'], ftin(P.len), base_name(ctx, k)]
        for (n, cx), v in zip(cols, vals): pp.text(x0 + cx, y, v, size=9, va='center')
        pp.line([x0, x1], [y - 0.13, y - 0.13], lw=0.4, color=RULE)
        y -= 0.27
    pp.text(x0, y - 0.05, 'Lengths overall, with tenons. Sizes nominal: White Pine 1/2" under, Doug Fir 3/4" under.', size=8, color=MUTED, va='top')
