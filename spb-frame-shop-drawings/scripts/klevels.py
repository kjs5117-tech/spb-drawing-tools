"""Heights the way the reference sets give them (Stas TF6/TF10, Kacin TF5), Kayle 11.18.26: "Elevations need to go
from subfloor to top of plates and ridges and peak and also shoe heal heights on rafters."

Running heights up the right from the top of the subfloor (0"): the floor (top of girt or joist), top of plate, the
rafter heel at the plate, top of collar, top of purlin, top of ridge and the peak. Inside the frame, clear heights:
subfloor to the underside of the floor framing, and floor to the underside of the collar."""
import numpy as np
import ep_section, ep_draw
from ep_sheet import ftin

def _dn(e): return (e.get('dname') or e['name']).lower()

def _uz(E, k, ex, ey):
    v = np.asarray(E[k]['v'], float); return np.c_[v @ ex, v @ ey]

def _level(JS, k): return abs(float(JS.P[k].L[2])) < 0.2

def levels(ctx, l, V, sc, lp, zb, cut_top, axes):
    E, JS, parts = ctx['E'], ctx['JS'], ctx['parts']
    ex, ey, ed = axes
    cut = {parts[i]['k'] for i, _ in sc.sections if parts[i]['kind'] == 'timber'}
    pcs = set(lp) | cut
    import ep_section as _eps
    items = [((_eps.DATUM or (0, 'Top of subfloor'))[1], zb, 0)]
    def top(k): return float(np.asarray(E[k]['v'])[:, 2].max())
    # the floor: level girts, joists and beams between 5' and 13' up; their top
    fl = [k for k in pcs if _level(JS, k) and _dn(E[k]) in ('girt', 'joist', 'beam') and zb + 60 < top(k) < zb + 156]
    if fl:
        zt = max(top(k) for k in fl)
        nm = 'girt' if any(_dn(E[k]) == 'girt' and abs(top(k) - zt) < 0.3 for k in fl) else \
             'joist' if any(_dn(E[k]) == 'joist' and abs(top(k) - zt) < 0.3 for k in fl) else 'beam'
        items.append((f'Top of {nm}', zt, 1))
    plates = [k for k in pcs if _dn(E[k]) == 'plate']
    if not plates:       # a gable bent looks away from the plates; take the plates its own posts carry
        F = ctx['F']
        for k in range(len(E)):
            if _dn(E[k]) != 'plate': continue
            v = np.asarray(E[k]['v'], float); lo_, hi_ = v.min(0), v.max(0)
            for p in lp:
                if p not in F.posts: continue
                w = np.asarray(E[p]['v'], float); c = w.mean(0)
                if np.all(c[:2] >= lo_[:2] - 0.5) and np.all(c[:2] <= hi_[:2] + 0.5) and abs(lo_[2] - w[:, 2].max()) < 8:
                    plates.append(k); break
    pt = max((top(k) for k in plates), default=None)
    tiers = {}
    for k in plates: tiers.setdefault(round(top(k)), []).append(k)
    if len(tiers) > 1:          # a wall with a low and a high plate gets both, named by size
        from ep_sheet import nominal
        for z_, ks in sorted(tiers.items()):
            k = ks[0]; items.append((f'Top of {nominal(JS.P[k].T1, JS.P[k].T2)} plate', max(top(q) for q in ks), 2))
    elif pt is not None: items.append(('Top of plate', pt, 2))
    # rafter heel: the top of the rafter's plumb cut at its foot, on a plate
    heels = []
    for k in lp:
        if _dn(E[k]) != 'rafter' or _level(JS, k) or k in cut: continue
        q = _uz(E, k, ex, ey)
        lo = q[:, 1].min()
        if pt is None or not (pt - 12 < lo < pt + 18): continue
        foot = q[q[:, 1] < lo + 0.5]
        side = -1 if foot[:, 0].mean() < q[:, 0].mean() else 1
        uo = q[:, 0].max() if side > 0 else q[:, 0].min()
        end = q[np.abs(q[:, 0] - uo) < 0.3]
        heels.append(float(end[:, 1].max()))
    if heels: items.append(('Rafter heel at plate', max(heels), 3))
    for nm, lab, pr in (('collar', 'Top of collar', 4), ('purlin', 'Top of purlin', 5), ('ridge', 'Top of ridge', 6)):
        ks = [k for k in pcs if _dn(E[k]) == nm]
        if ks: items.append((lab, max(top(k) for k in ks), pr))
    # eave rafter tails (the eaves sheet): the top of each tier of tails
    tails = [k for k in lp if 'rafter tail' in _dn(E[k])]
    tz = sorted({round(top(k)) for k in tails})
    for n_, z_ in enumerate(tz):
        nm = 'Top of rafter tail' + ('' if len(tz) == 1 else (', lower' if n_ == 0 else ', upper' if n_ == len(tz) - 1 else f', {n_ + 1}'))
        items.append((nm, max(top(k) for k in tails if round(top(k)) == z_), 3))
    # the peak is the frame's highest point: the king post's top where it comes up between the rafters, not where
    # the rafters stop against it (Kayle 11.19.26: "its not at the top of the kingpost")
    raf = [k for k in pcs if _dn(E[k]) in ('rafter', 'fly rafter', 'king post', 'kingpost', 'ridge', 'ridge post')]
    if raf:
        pk = max(top(k) for k in raf)
        items.append(('Peak', pk, 7))
    # one height per level; where two meet, the higher-priority name (peak over ridge, plate over heel)
    out = {}
    for n, z, pr in items:
        key = round(z * 4) / 4
        hit = [kk for kk in out if abs(kk - key) < 0.13]
        if hit:
            if pr > out[hit[0]][2]: out[hit[0]] = (n, out[hit[0]][1], pr)
            continue
        out[key] = (n, z, pr)
    return sorted([(n, z) for n, z, _ in out.values()], key=lambda t: t[1])

def clear_heights(pp, ink, ctx, l, V, sc, lp, zb, axes, box):
    """subfloor to the underside of the floor framing, then floor to the underside of the collar, in a clear bay"""
    if l['kind'] != 'bent': return
    E, JS, F = ctx['E'], ctx['JS'], ctx['F']
    ex, ey, ed = axes
    posts = sorted([k for k in lp if k in F.posts], key=lambda k: float(np.asarray(E[k]['v']).mean(0) @ ex))
    if len(posts) < 2: return
    def span(k):
        q = _uz(E, k, ex, ey); return q[:, 0].min(), q[:, 0].max(), q[:, 1].min(), q[:, 1].max()
    lvl = [k for k in lp if _level(JS, k) and k not in posts]
    cuts = []
    for i, polys in sc.sections:
        for g in polys:
            c = np.asarray(g.exterior.coords); cuts.append((c[:, 0].min(), c[:, 0].max(), c[:, 1].min(), c[:, 1].max()))
    # braces and rafters in the way: the timber's axis crosses the spot between the floor and the collar
    diag = []
    for k in lp:
        if k in posts or _level(JS, k): continue
        q = _uz(E, k, ex, ey); c = q.mean(0); L = np.array([float(JS.P[k].L @ ex), float(JS.P[k].L @ ey)])
        if abs(L[0]) < 0.05: continue
        diag.append((q[:, 0].min(), q[:, 0].max(), c, L[1] / L[0], max(float(JS.P[k].T1), float(JS.P[k].T2))))
    def blocked(u, z0, z1):
        for a, b, c, m, d in diag:
            if a - 2 < u < b + 2:
                z = c[1] + (u - c[0]) * m
                if z0 - d < z < z1 + d: return True
        return False
    # try spots a third and two thirds across each bay; keep the first with clear room
    pu = [float(np.asarray(E[k]['v']).mean(0) @ ex) for k in posts]
    for a, b in zip(pu, pu[1:]):
        for f in (0.3, 0.7, 0.5):
            u = a + (b - a) * f
            if any(c0 - 4 < u < c1 + 4 and z1 > zb + 6 for c0, c1, z0, z1 in cuts): continue
            over = sorted([span(k) for k in lvl if span(k)[0] < u - 3 and span(k)[1] > u + 3], key=lambda s: s[2])
            if not over: continue
            fl = [s for s in over if zb + 60 < s[3] < zb + 156]
            if not fl: continue
            u1 = fl[0][2]                               # underside of the floor framing
            up = [s for s in over if s[2] > fl[0][3] + 24]
            zs = [zb, u1]
            if blocked(u, zb, u1): continue
            X = float(V.P(u, 0)[0])
            ep_draw.vstring(pp, ink, [float(V.P(0, z)[1]) for z in zs], zs, X, ext=None, side='right')
            if up and blocked(u, max(s[3] for s in fl), up[0][2]): up = []
            if up:
                f0 = max(s[3] for s in fl); c0 = up[0][2]
                zz = [f0, c0]
                ep_draw.vstring(pp, ink, [float(V.P(0, z)[1]) for z in zz], zz, X, ext=None, side='right')
            return
