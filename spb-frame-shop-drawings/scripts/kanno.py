"""Editable annotations (Kayle 11.19.26: "a simple editor ... change text on callouts, move or nudge callouts and
eventually add dimensions ... delete", "a tool that I can use on any set of shop drawings or schematic drawings").

Every word a matplotlib drawing writes through Paper.text, and every leader drawn just before it, is tagged as it is
drawn. After the SVG is saved, those are taken out of it (the drawing that's left is the base) and written beside
it as data, <name>.ann.json, in the SVG's own points (y down). The page builder places them on the sheet, the editor
lets Kayle change them, and annorender draws them back, edits applied, for the PDF.

    import kanno; kanno.install(ep_sheet.Paper, klabels, style_labels)     # before drawing
    kanno.export(pp, 'bent_3.svg')                                         # after pp.fig.savefig('bent_3.svg')
"""
import json, re

_REG = {}                                     # id(fig) -> {'items': [...], 'pending': leader or None}

def _reg(pp):
    r = _REG.get(id(pp.fig))
    if r is None or r['fig'] is not pp.fig: r = _REG[id(pp.fig)] = {'fig': pp.fig, 'items': [], 'pending': None}
    return r

def install(Paper, *leader_mods):
    if getattr(Paper, '_kanno', False): return
    Paper._kanno = True
    _text0 = Paper.text
    def text(self, x, y, s, size=9, **kw):
        a = _text0(self, x, y, s, size=size, **kw)
        r = _reg(self)
        if not str(s).strip(): return a
        n = len(r['items']); a.set_gid(f'kt{n}')
        ld = r['pending']; r['pending'] = None
        if ld:
            for j, ar in enumerate(ld['artists']): ar.set_gid(f'kt{n}L{j}')
        r['items'].append(dict(artist=a, leader=ld))
        return a
    Paper.text = text
    for m in leader_mods:
        f0 = m.leader
        if getattr(f0, '_kanno', False): continue
        def leader(pp, ink, pts, dot=True, _f0=f0):
            n0 = len(pp.ax.lines)
            out = _f0(pp, ink, pts, dot)
            _reg(pp)['pending'] = dict(pts=[(float(p[0]), float(p[1])) for p in pts], dot=bool(dot),
                                       artists=list(pp.ax.lines[n0:]))
            return out
        leader._kanno = True
        m.leader = leader

def _strip(svg, gids):
    """take the tagged groups out of matplotlib's SVG text (nested groups allowed)"""
    out = svg
    for g in gids:
        m = re.search(r'<g id="%s"[^>]*>' % re.escape(g), out)
        if not m: continue
        i, depth, j = m.end(), 1, m.end()
        for t in re.finditer(r'<g\b[^>]*?(/?)>|</g>', out[i:]):
            if t.group(0) == '</g>': depth -= 1
            elif not t.group(1): depth += 1
            if depth == 0: j = i + t.end(); break
        out = out[:m.start()] + out[j:]
    return out

def _lsp(a):
    v = getattr(a, '_linespacing', 'normal')
    try: return float(v)
    except (TypeError, ValueError): return 0.0     # 0 = matplotlib's 'normal'

def export(pp, svg_path, view=''):
    """write <svg>.ann.json and strip the annotations from the saved SVG"""
    r = _REG.pop(id(pp.fig), {'items': []})
    W, H = pp.fig.get_figwidth(), pp.fig.get_figheight()
    P = lambda x, y: [round(float(x) * 72, 3), round((H - float(y)) * 72, 3)]
    items, gids = [], []
    for k, it in enumerate(r['items']):
        a = it['artist']
        if not a.get_visible() or a.figure is None: continue
        t = a.get_text()
        if not t.strip(): continue
        x, y = a.get_position()
        bp = a.get_bbox_patch()
        ko = None
        if bp is not None and bp.get_facecolor()[3] > 0 and bp.get_edgecolor()[3] == 0:
            m = re.search(r'pad=([\d.]+)', str(bp.get_boxstyle()))
            ko = float(m.group(1)) if m else 0.3
        rec = dict(gid=a.get_gid(), lines=t.split('\n'), at=P(x, y), size=round(float(a.get_fontsize()), 3),
                   ha=a.get_horizontalalignment(), va=a.get_verticalalignment(), rot=round(float(a.get_rotation()), 3),
                   ls=_lsp(a), color=a.get_color() if isinstance(a.get_color(), str) else '#313731',
                   weight=str(a.get_fontweight()), ko=ko, view=view)
        if it['leader']:
            ars = it['leader']['artists']
            lw = float(ars[0].get_linewidth()) if ars else 0.45
            ms = float(ars[1].get_markersize()) if len(ars) > 1 else (2.4 if it['leader']['dot'] else 0)
            rec['leader'] = dict(pts=[P(*p) for p in it['leader']['pts']], dot=it['leader']['dot'], lw=lw, ms=ms)
            gids += [ar.get_gid() for ar in it['leader']['artists']]
        items.append(rec); gids.append(a.get_gid())
    svg = open(svg_path).read()
    open(svg_path, 'w').write(_strip(svg, gids))
    vb = [0, 0, W * 72, H * 72]
    json.dump(dict(units='pt', viewBox=vb, items=items), open(svg_path[:-4] + '.ann.json', 'w'), indent=0)
    return items


# ---- dimension strings (Kayle 11.19.26: "the dimension editor", "delete dimensions from your set") ----
# A string drawn by dimstyle.hstring / vstring is kept whole: where its points are, their model values (inches),
# where its line sits, and where each extension line starts at the object. Its words, line, ticks and extension
# lines come out of the base SVG; annorender draws them back from this, with any edits.
_CAP = []

def install_dims(dimstyle, *mods):
    if getattr(dimstyle, '_kanno', False): return
    dimstyle._kanno = True
    _l0 = dimstyle._line
    def _line(pp, xs, ys, lw=dimstyle.LW, **kw):
        if _CAP: _CAP[-1]['segs'].append(([float(v) for v in xs], [float(v) for v in ys]))
        return _l0(pp, xs, ys, lw=lw, **kw)
    dimstyle._line = _line
    for name, d in (('hstring', 'h'), ('vstring', 'v')):
        f0 = getattr(dimstyle, name)
        def f(pp, ink, pos, vals, at, *a, _f0=f0, _d=d, **kw):
            r = _reg(pp); r.setdefault('dims', [])
            n_it, n_ln = len(r['items']), len(pp.ax.lines)
            rec = {'segs': []}; _CAP.append(rec)
            try: out = _f0(pp, ink, pos, vals, at, *a, **kw)
            finally: _CAP.pop()
            texts = [it['artist'] for it in r['items'][n_it:]]; del r['items'][n_it:]
            arts = texts + list(pp.ax.lines[n_ln:])
            k = len(r['dims'])
            for j, ar in enumerate(arts): ar.set_gid(f'kd{k}_{j}')
            o = sorted(range(len(pos)), key=lambda i: float(pos[i]))
            P = [float(pos[i]) for i in o]; Vv = [float(vals[i]) for i in o]
            ext = [None] * len(P)
            for xs, ys in rec['segs'][1:]:                 # the first is the dimension line; the rest are extension lines
                if _d == 'h' and abs(xs[0] - xs[1]) < 1e-9:
                    i = min(range(len(P)), key=lambda i: abs(P[i] - xs[0]))
                    if abs(P[i] - xs[0]) < 1e-6: ext[i] = ys[0]
                elif _d == 'v' and abs(ys[0] - ys[1]) < 1e-9:
                    i = min(range(len(P)), key=lambda i: abs(P[i] - ys[0]))
                    if abs(P[i] - ys[0]) < 1e-6: ext[i] = xs[0]
            size = kw.get('size', dimstyle.DIM_PT)
            side = kw.get('side', 'left') if _d == 'v' else None
            r['dims'].append(dict(dir=_d, pos=P, vals=Vv, line=float(at), ext=ext, size=float(size), side=side,
                                  gids=[ar.get_gid() for ar in arts]))
            return out
        for m in (dimstyle,) + mods:
            if getattr(m, name, None) is f0: setattr(m, name, f)
    # the roof pitch symbol: kept as its place, slope and side
    for m in mods:
        p0 = getattr(m, 'pitch', None)
        if p0 is None or getattr(p0, '_kanno', False): continue
        def pitch(pp, ink, X, Y, slope, rising_right, run=0.6, _p0=p0):
            r = _reg(pp); r.setdefault('pitches', [])
            n_it, n_ln = len(r['items']), len(pp.ax.lines)
            out = _p0(pp, ink, X, Y, slope, rising_right, run)
            texts = [it['artist'] for it in r['items'][n_it:]]; del r['items'][n_it:]
            arts = texts + list(pp.ax.lines[n_ln:]); k = len(r['pitches'])
            for j, ar in enumerate(arts): ar.set_gid(f'kp{k}_{j}')
            r['pitches'].append(dict(X=float(X), Y=float(Y), slope=float(slope), d=1 if rising_right else -1, run=float(run),
                                     gids=[ar.get_gid() for ar in arts]))
            return out
        pitch._kanno = True
        for mm in mods:
            if getattr(mm, 'pitch', None) is p0: setattr(mm, 'pitch', pitch)

def _snaps(pp, skip):
    """corners and centres in the drawing (paper inches): every vertex of the line work, and each straight
    segment's middle"""
    import numpy as np
    from matplotlib.collections import LineCollection, PathCollection, PolyCollection
    pts = []
    def add(v):
        v = np.asarray(v, float)
        if v.ndim != 2 or len(v) < 1: return
        v = v[np.isfinite(v).all(1)]
        if not len(v): return
        pts.append(v)
        if len(v) > 1: pts.append((v[1:] + v[:-1]) / 2)
    tD = pp.ax.transData
    for ln in pp.ax.lines:
        if ln.get_gid() in skip or str(ln.get_gid() or '').startswith('kt') or not ln.get_visible(): continue
        if ln.get_transform() != tD and not ln.get_transform().contains_branch(tD): continue
        add(ln.get_xydata())
    for c in pp.ax.collections:
        if not c.get_visible(): continue
        try:
            if c.get_transform() != tD and not c.get_transform().contains_branch(tD): continue
            for p in c.get_paths():
                for seg in p.to_polygons(closed_only=False): add(seg)
        except Exception: pass
    for p in pp.ax.patches:
        try:
            if not p.get_visible(): continue
            path = p.get_path().transformed(p.get_patch_transform()) if hasattr(p, 'get_patch_transform') else p.get_path()
            for seg in path.to_polygons(closed_only=False): add(seg)
        except Exception: pass
    if not pts: return []
    a = np.concatenate(pts)
    x0, x1 = pp.ax.get_xlim(); y0, y1 = pp.ax.get_ylim()
    a = a[(a[:, 0] >= x0) & (a[:, 0] <= x1) & (a[:, 1] >= y0) & (a[:, 1] <= y1)]
    a = np.unique(np.round(a, 3), axis=0)
    return a.tolist()

_export0 = export
def export(pp, svg_path, view=''):
    r = _REG.get(id(pp.fig)) or {}
    dims = r.get('dims', []); pits = r.get('pitches', [])
    skip = set(g for d in dims for g in d['gids']) | set(g for p in pits for g in p['gids'])
    snaps = _snaps(pp, skip)
    items = _export0(pp, svg_path, view)               # writes the texts and strips them
    W, H = pp.fig.get_figwidth(), pp.fig.get_figheight()
    X = lambda v: round(v * 72, 3); Y = lambda v: round((H - v) * 72, 3)
    out = []
    for d in dims:
        if d['dir'] == 'h':
            pos = [X(v) for v in d['pos']]; line = Y(d['line']); ext = [None if e is None else Y(e) for e in d['ext']]
            at = [(pos[0] + pos[-1]) / 2, line]
        else:
            pos = [Y(v) for v in d['pos']]; line = X(d['line']); ext = [None if e is None else X(e) for e in d['ext']]
            at = [line, (pos[0] + pos[-1]) / 2]
        out.append(dict(kind='dim', dir=d['dir'], pos=pos, vals=d['vals'], line=line, ext=ext, size=d['size'],
                        side=d['side'], at=at, u=72.0, k=1.0, view=view, lines=[]))
    for p in pits:
        out.append(dict(kind='pitch', at=[X(p['X']), Y(p['Y'])], slope=p['slope'], d=p['d'], run=p['run'], size=8.5,
                        u=72.0, k=1.0, view=view, lines=[]))
    svg = open(svg_path).read()
    open(svg_path, 'w').write(_strip(svg, skip))
    af = svg_path[:-4] + '.ann.json'
    A = json.load(open(af)); A['items'] = out + A['items']
    A['snaps'] = [[X(x), Y(y)] for x, y in snaps]
    json.dump(A, open(af, 'w'), separators=(',', ':'))
    return A['items']
