"""Joint details in the porch set's manner, four to a sheet. Each: the joint pulled apart in the assembly set's
colour and grain; an elevation square to the plane both timbers lie in, timber in its tone and the tenon, housing
and pegs dashed inside, the timbers and pegs named in a column with level leaders; a section through the pegs;
strings giving the mortise ends and peg centres along the timber and the housing, peg centres and tenon's end into
it; and a table of every variant with its numbers and where it is."""
import math
import numpy as np
from ep_sheet import Paper, FIELD, STAMP, INK, MUTED, RULE, SERIF, ftin, frac, nominal
from ep_draw import View, Ink, column_labels, tick, PT
from eng_views import JointViews, unit
from eng_joints2 import FACES, r16

FX0, FY0, FX1, FY1 = FIELD
STYLE = 'now'                                      # the style board's label systems: 'tags', 'inline'
DSCALES =[(3 / 12, '3" = 1\'-0"'), (1.5 / 12, '1 1/2" = 1\'-0"'), (1 / 12, '1" = 1\'-0"'), (0.75 / 12, '3/4" = 1\'-0"'),
           (0.5 / 12, '1/2" = 1\'-0"')]

def where(ctx, j):
    F = ctx['F']
    x = min(F.XL, key=lambda v: abs(v - j['at'][0])); y = min(F.YL, key=lambda v: abs(v - j['at'][1]))
    return F.XN[x] + F.YN[y]

def summary(j):
    k = j['kind']; pg = j['pegs']
    peg = f", ({len(pg)}) {frac(pg[0]['peg']['dia'])} oak peg{'s' if len(pg) > 1 else ''}" if pg else ''
    scr = f", ({len(j['screws'])}) screws" if j['screws'] else ''
    if k == 'tenon':
        t = f"{frac(j['thick'])} through tenon" if j['thru'] else \
            f"{frac(j['thick'])} × {frac(r16((j['depth'] or 0) - (j['housing'] or 0)))} tenon"
        if j.get('housing'): t += f", {frac(j['housing'])} housing"
    elif k in ('seat', 'lap'): t = f"{frac(j['depth'])} milled housing"
    elif k == 'dovetail': t = f"{frac(j['depth'])} dovetail housing"
    elif k == 'housed': t = f"{frac(j['depth'])} milled housing, no tenon"
    elif k == 'scarf': t = f"{ftin(j['length'])} scarf"
    else: t = k
    return t + peg + scr

def axon(pp, ink, els, look, box):
    """the assembly set's colour and grain: render.View into a paper box"""
    from render import View as RView
    lx, ly, lz = look
    azim = math.degrees(math.atan2(ly, lx)); elev = math.degrees(math.asin(max(-1, min(1, lz))))
    x0, y0, x1, y1 = box
    probe = RView(els, azim, elev, px_per_in=1.0, margin=2)
    s = min((x1 - x0) * 300 / max(probe.W, 1), (y1 - y0) * 300 / max(probe.H, 1))
    v = RView(els, azim, elev, px_per_in=max(4.0, s), margin=2)
    img = v.image()
    k = min((x1 - x0) / v.W, (y1 - y0) / v.H)
    w, h = v.W * k, v.H * k
    ox, oy = x0 + (x1 - x0 - w) / 2, y0 + (y1 - y0 - h) / 2
    pp.ax.imshow(img, extent=(ox, ox + w, oy, oy + h), interpolation='none', zorder=2)
    for kk, xs, ys in v.visible_edges():
        pp.line(ox + np.asarray(xs) * k, oy + h - np.asarray(ys) * k, lw=0.45, zorder=3)
    ink.rect(ox, oy, ox + w, oy + h, v=0.55)
    return v, (ox, oy, w, h, k)

def achain(pp, ink, pts, d, off, vals, size=8.4):
    """a string along paper direction d through pts, moved off by the vector off; vals: model positions"""
    d = unit(d)
    order = np.argsort([p @ d for p in pts])
    pts = [np.asarray(pts[i], float) for i in order]; vals = [vals[i] for i in order]
    ts = [(p - pts[0]) @ d for p in pts]
    keep = [0]
    for i in range(1, len(ts)):
        if ts[i] - ts[keep[-1]] > 0.02: keep.append(i)
    pts = [pts[i] for i in keep]; ts = [ts[i] for i in keep]; vals = [vals[i] for i in keep]
    if len(ts) < 2: return
    base = pts[0] + off
    a, b = base + d * ts[0], base + d * ts[-1]
    pp.ax.plot([a[0] - d[0] * 0.07, b[0] + d[0] * 0.07], [a[1] - d[1] * 0.07, b[1] + d[1] * 0.07], color=INK, lw=0.5, zorder=12)
    ink.line(a[0], a[1], b[0], b[1])
    on = unit(off)
    ang = math.degrees(math.atan2(d[1], d[0]))
    if ang > 90: ang -= 180
    if ang <= -90: ang += 180
    for p, t in zip(pts, ts):
        q = base + d * t
        tick(pp, q[0], q[1], deg=math.degrees(math.atan2(d[1], d[0])) + 45, size=0.05, lw=1.0)
        s0 = p + on * 0.05; s1 = q + on * 0.06
        pp.ax.plot([s0[0], s1[0]], [s0[1], s1[1]], color=INK, lw=0.35, zorder=12)
    up = on if (on[1] > 0.05 or (abs(on[1]) <= 0.05 and on[0] < 0)) else -on
    for k in range(len(ts) - 1):
        L = vals[k + 1] - vals[k]
        txt = frac(L) if abs(L) < 24 else ftin(L)
        w = len(txt) * size * 0.5 * PT
        mid = base + d * (ts[k] + ts[k + 1]) / 2
        q = mid + on * 0.11 if w < ts[k + 1] - ts[k] - 0.06 else mid + on * (0.11 + 0.15 * (k % 2 + 1))
        pp.text(q[0], q[1], txt, size=size, ha='center', va='center', rotation=ang, rotation_mode='anchor', zorder=13)
        ink.rect(q[0] - w / 2, q[1] - 0.08, q[0] + w / 2, q[1] + 0.08)

def place_view(sc, segs, box, scale, parts):
    lo, hi = sc.lo + 1, sc.hi - 1
    w, h = (hi[0] - lo[0]) * scale, (hi[1] - lo[1]) * scale
    ox = box[0] + (box[2] - box[0] - w) / 2; oy = box[1] + (box[3] - box[1] - h) / 2
    return View(sc, segs, scale, (lo[0], lo[1]), (ox, oy), parts)

def fit(sc, box):
    w, h = sc.hi[0] - sc.lo[0] - 2, sc.hi[1] - sc.lo[1] - 2
    for s, name in DSCALES:
        if w * s <= box[2] - box[0] and h * s <= box[3] - box[1]: return s, name
    s = min((box[2] - box[0]) / w, (box[3] - box[1]) / h)
    return s, 'not to scale'

def view_parts(V, j, E, JS):
    out = []
    for p in V.parts:
        q = dict(p)
        if p['kind'] in ('A', 'B'):
            k = j[p['kind']]
            q.update(kind='timber', mat=E[k]['mat'], k=k)
        else:
            q.update(kind='hardware', mat='Oak')
        out.append(q)
    return out

def detail_cell(pp, ink, ctx, fam, box):
    JS, E = ctx['JS'], ctx['E']
    x0, y0, x1, y1 = box
    kinds = fam['kinds']
    j = kinds[0][0]
    A, B = E[j['A']], E[j['B']]
    PA, PB = JS.P[j['A']], JS.P[j['B']]
    # ---- header
    pp.text(x0, y1 - 0.38, fam['id'], size=26, family=SERIF, va='baseline')
    pp.text(x0 + 0.95, y1 - 0.34, fam['name'][0].upper() + fam['name'][1:], size=15, family=SERIF, va='baseline')
    n = fam['count']
    pp.text(x0 + 0.95, y1 - 0.62, f"{n} place{'s' if n != 1 else ''}  ·  {summary(j)}", size=9.5, color=MUTED, va='baseline')
    if fam['kind'] == 'housed' and fam['B_name'].lower() == 'brace':
        used = {id(p['peg']) for jj in JS.joints for p in jj['pegs']}
        stray = [p for p in JS.pegs if id(p) not in used]
        hit = sorted({where(ctx, jj) for js_ in kinds for jj in js_ if any(np.linalg.norm(p['c'] - jj['at']) < 10 for p in stray)})
        if hit:
            pp.text(x1, y1 - 0.34, f"Check the model at {', '.join(hit)}: pegs run through the post where a tenon", size=9.5,
                    ha='right', va='baseline', weight=600)
            pp.text(x1, y1 - 0.6, 'would be, but the brace has none.', size=9.5, ha='right', va='baseline', weight=600)
    rows = min(len(kinds), 10)
    tb_h = 0.62 + 0.27 * rows
    vb = y0 + tb_h + 0.35
    W = x1 - x0
    top = y1 - 0.95
    ex_box = (x0, vb, x0 + W * 0.27, top)
    long_joint = j['kind'] == 'scarf'                     # a scarf is long and thin: the elevation takes the room
    el_box = (x0 + W * 0.30, vb + 0.45, (x1 if long_joint else x0 + W * 0.70), top - 0.35)
    se_box = (x0 + W * 0.74, vb + 0.45, x1, top - 0.35)
    V = JointViews(JS, j)
    # ---- pulled apart, in colour
    look = -np.asarray(V.iso_axes()[2])
    els = []
    expl = (j['depth'] or 0) + 5.0
    for p in V.parts:
        if p['kind'] in ('A', 'B'):
            v = p['v'] + (V.n * expl if p['kind'] == 'B' else 0)
            els.append(dict(v=v, f=p['f'], mat=E[j[p['kind']]]['mat'], id=int(j[p['kind']]) + 7))
        elif p['kind'] == 'peg':
            a = unit(p['peg']['peg']['axis'])
            if a @ look < 0: a = -a
            els.append(dict(v=p['v'] + a * p['peg']['peg']['len'] * 0.9, f=p['f'], mat='Oak', id=999 + len(els)))
    try:
        axon(pp, ink, els, look, (ex_box[0], ex_box[1], ex_box[2], ex_box[3] - 0.3))
    except Exception as ex:
        print('  axon failed:', ex)
    pp.label(ex_box[0], ex_box[3] - 0.05, 'Pulled apart', va='center')
    # ---- elevation, in tone with the joinery dashed
    axes = V.elevation_axes()
    sc, parts = V.scene(axes, px=40)
    segs = sc.edges()
    s_el, s_name = fit(sc, (el_box[0], el_box[1], el_box[2] - 2.4, el_box[3]))
    parts_t = view_parts(V, j, E, JS)
    Ve = place_view(sc, segs, (el_box[0], el_box[1], el_box[2] - 2.4, el_box[3]), s_el, parts_t)
    Ve.draw(pp, ink)
    pp.label(el_box[0], el_box[3] + 0.2, f'Elevation  ·  {s_name}', va='center')
    dims_elevation(pp, ink, ctx, j, Ve, axes)
    names = [(0, f"{nominal(PA.T1, PA.T2)} {(A.get('dname') or A['name']).lower()}  ·  {A['pn']}"),
             (1, f"{nominal(PB.T1, PB.T2)} {(B.get('dname') or B['name']).lower()}  ·  {B['pn']}")]
    if j['pegs']:
        pg = j['pegs'][0]['peg']
        names.append((2, f"({len(j['pegs'])}) {frac(pg['dia'])} oak peg{'s' if len(j['pegs']) > 1 else ''}, {frac(pg['len'])} long"))
    names = [(i, t) for i, t in names if i < len(parts_t)]
    xe = max(float(Ve.P(sc.hi[0] - 1, 0)[0]) + 0.35, el_box[2] - 2.3)
    if STYLE in ('now', 'level'):
        column_labels(pp, ink, Ve, names, xe, side='right', size=8.6, gap=0.3)
    else:
        import style_labels
        pns = {0: str(A['pn']), 1: str(B['pn'])}
        words = {0: f"{nominal(PA.T1, PA.T2)} {(A.get('dname') or A['name']).lower()}", 1: f"{nominal(PB.T1, PB.T2)} {(B.get('dname') or B['name']).lower()}"}
        items = [(i, pns.get(i), words.get(i, t)) for i, t in names]
        style_labels.label_detail(STYLE, pp, ink, Ve, items, xe, el_box)
    # ---- section through the pegs, at the same scale
    if long_joint:
        table(pp, ctx, fam, (x0, y0, x0 + W * 0.74, y0 + tb_h)); return
    axes = V.section_axes(); pt = V.section_point() @ axes[2]
    sc, parts = V.scene(axes, slab=(pt, pt + 60), px=40)
    segs = sc.edges()
    s_se = min(s_el, fit(sc, se_box)[0])
    Vs = place_view(sc, segs, se_box, s_se, view_parts(V, j, E, JS))
    Vs.draw(pp, ink)
    sn = [nm for s_, nm in DSCALES if abs(s_ - s_se) < 1e-9]
    pp.label(se_box[0], se_box[3] + 0.2, f"Section through {'the pegs' if j['pegs'] else 'the joint'}  ·  {sn[0] if sn else 'not to scale'}", va='center')
    dims_section(pp, ink, ctx, j, Vs, axes)
    table(pp, ctx, fam, (x0, y0, x0 + W * 0.74, y0 + tb_h))

def dims_elevation(pp, ink, ctx, j, Ve, axes):
    JS = ctx['JS']
    if j['tenon'] is None: return
    lo, hi = np.array(j['tenon'][0], float), np.array(j['tenon'][1], float)
    ax, sd = FACES[j['face']] if j['face'] in FACES else (1, 1)
    dims = JS.dims(j['A'])
    face = dims[ax] if sd > 0 else 0.0
    inward = -sd
    u = [i for i in range(3) if i != ax]
    R2 = np.array(axes[:2])
    paper = lambda q: Ve.world(JS.world(j['A'], np.asarray(q, float)))
    best = max(u, key=lambda i: np.linalg.norm(R2 @ JS.P[j['A']].R[i]))
    mid = (lo + hi) / 2
    far = face + inward * dims[ax]
    marks = [lo[best], hi[best]] + [p['local'][best] for p in j['pegs']]
    pts = []
    for m in marks:
        q = mid.copy(); q[best] = m; q[ax] = far; pts.append(q)
    P = paper(pts)
    if np.linalg.norm(P[1] - P[0]) < 1e-6: return
    nv = paper([np.where(np.arange(3) == ax, far + inward, mid)])[0] - paper([np.where(np.arange(3) == ax, far, mid)])[0]
    achain(pp, ink, list(P), P[1] - P[0], unit(nv) * 0.34, [m - min(marks) for m in marks])
    deps = [0.0] + ([j['housing']] if j.get('housing') else []) + sorted({p['edge'] for p in j['pegs'] if p['edge'] is not None}) + [j['depth']]
    pts = []
    for dp in deps:
        q = mid.copy(); q[best] = hi[best]; q[ax] = face + inward * dp; pts.append(q)
    P = paper(pts)
    if np.linalg.norm(P[-1] - P[0]) < 1e-6: return
    sv = paper([np.where(np.arange(3) == best, hi[best] + 1.0, mid)])[0] - paper([np.where(np.arange(3) == best, hi[best], mid)])[0]
    achain(pp, ink, list(P), P[-1] - P[0], unit(sv) * 0.4, deps)

def dims_section(pp, ink, ctx, j, Vs, axes):
    JS = ctx['JS']
    if j['tenon'] is None: return
    lo, hi = np.array(j['tenon'][0], float), np.array(j['tenon'][1], float)
    ax, sd = FACES[j['face']] if j['face'] in FACES else (1, 1)
    dims = JS.dims(j['A'])
    face = dims[ax] if sd > 0 else 0.0
    inward = -sd
    u = [i for i in range(3) if i != ax]
    R2 = np.array(axes[:2])
    paper = lambda q: Vs.world(JS.world(j['A'], np.asarray(q, float)))
    cross = max([i for i in u if i != 0] or u, key=lambda i: np.linalg.norm(R2 @ JS.P[j['A']].R[i]))
    mid = (lo + hi) / 2
    far = face + inward * dims[ax]
    marks = [0.0, lo[cross], hi[cross], dims[cross]]
    pts = []
    for m in marks:
        q = mid.copy(); q[cross] = m; q[ax] = far; pts.append(q)
    P = paper(pts)
    if np.linalg.norm(P[-1] - P[0]) < 1e-6: return
    nv = paper([np.where(np.arange(3) == ax, far + inward, mid)])[0] - paper([np.where(np.arange(3) == ax, far, mid)])[0]
    achain(pp, ink, list(P), P[-1] - P[0], unit(nv) * 0.32, marks)

def table(pp, ctx, fam, box):
    x0, y0, x1, y1 = box
    tenon = fam['kind'] == 'tenon'
    if tenon:
        cols = [('Type', 0.0), ('No.', 0.8), ('Tenon', 1.35), ('Wide', 2.75), ('Housing', 3.85), ('Pegs', 4.75),
                ('Edge', 6.0), ('Relish', 7.05), ('Spacing', 8.15), ('Where', 9.1)]
    else:
        cols = [('Type', 0.0), ('No.', 0.8), ('Joint', 1.35), ('Bearing', 3.35), ('Screws', 5.0), ('Where', 6.1)]
    y = y1 - 0.18
    for nme, cx in cols: pp.label(x0 + cx, y, nme, va='center')
    pp.line([x0, x1], [y - 0.13, y - 0.13], lw=0.5)
    y -= 0.36
    def uniq(vals):
        vs = sorted(set(v for v in vals if v is not None))
        return ', '.join(frac(v, '') for v in vs) + '"' if vs else '-'
    for js in fam['kinds'][:10]:
        j = js[0]
        locs = ', '.join(sorted({where(ctx, jj) for jj in js}))
        if tenon:
            pg = j['pegs']
            ten = f"{frac(j['thick'], '')} × {frac(r16((j['depth'] or 0) - (j['housing'] or 0)))}" if not j['thru'] else f"{frac(j['thick'])} through"
            row = [j['var'], str(len(js)), ten, frac(j['width']) if j['width'] < 12 else ftin(j['width']),
                   frac(j['housing']) if j.get('housing') else '-',
                   f"({len(pg)}) {frac(pg[0]['peg']['dia'], '')} × {frac(pg[0]['peg']['len'])}" if pg else '-',
                   uniq([p['edge'] for p in pg]), uniq([p['relish'] for p in pg]), uniq(j['spacing']) if j['spacing'] else '-', locs[:54]]
        else:
            row = [j['var'], str(len(js)), summary(j).split(',')[0],
                   f"{frac(j['thick'], '')} × {frac(j['width'])}" if j['thick'] else '-',
                   str(len(j['screws'])) if j['screws'] else '-', locs[:70]]
        for (nme, cx), v in zip(cols, row): pp.text(x0 + cx, y, v, size=9, va='center')
        pp.line([x0, x1], [y - 0.135, y - 0.135], lw=0.4, color=RULE)
        y -= 0.27
    if len(fam['kinds']) > 10:
        pp.text(x0, y, f"and {len(fam['kinds']) - 10} more in the joinery schedule", size=8.5, color=MUTED, va='center')
    if tenon:
        pp.text(x0, y0 - 0.05, 'Edge: peg centre to the face the tenon enters.  Relish: peg centre to the end of the tenon, '
                'along it.  Tenon: thick × long past any housing.', size=8, color=MUTED, va='top')

def detail_groups(ctx, per=4):
    fams = [f for f in ctx['fams'] if f['id']]
    return [fams[i:i + per] for i in range(0, len(fams), per)]

def detail_sheet(ctx, group):
    pp = Paper(); ink = Ink()
    ink.rect(*STAMP[:2], *STAMP[2:], pad=0.1)
    cw = (FX1 - FX0) / 2; ch = (FY1 - FY0) / 2
    for i, fam in enumerate(group):
        r, c = divmod(i, 2)
        box = [FX0 + c * cw + (0.0 if c == 0 else 0.35), FY1 - (r + 1) * ch + 0.35, FX0 + (c + 1) * cw - (0.35 if c == 0 else 0.0),
               FY1 - r * ch - 0.1]
        if r == 1 and c == 1: box[2] = STAMP[0] - 0.3              # keep clear of the stamp
        try:
            detail_cell(pp, ink, ctx, fam, tuple(box))
        except Exception as ex:
            import traceback; traceback.print_exc()
            pp.text(box[0], box[3] - 1, f"{fam['id']}: could not draw ({ex})", size=10, color=MUTED)
    pp.line([FX0 + cw, FX0 + cw], [FY0 + 0.2, FY1 - 0.1], lw=0.5, color=RULE)
    pp.line([FX0, FX1], [FY1 - ch + 0.1, FY1 - ch + 0.1], lw=0.5, color=RULE)
    ids = f"{group[0]['id']} to {group[-1]['id']}" if len(group) > 1 else group[0]['id']
    return pp, dict(title=f'Joint details {ids}', note='Pulled apart, elevation and section for each kind of joint, from the model.',
                    scale='As noted')
