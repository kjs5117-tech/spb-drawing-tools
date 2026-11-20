"""Draw a sheet's editable annotations as SVG, with Kayle's edits applied. The editor page (editor.js) draws them
by the same rules, so what Kayle sees there is what prints.

An annotation, in sheet units (y down):
  id      stable name, kept through rebuilds: "<sheet>/<view>/<words>#<n>"
  lines   the text, one string a line; drawn through words(): capitals, commas for dots, x for sizes
  at      the text's anchor point; ha left|right|center, va center|top|bottom|baseline; rot degrees, counter-clockwise
  size    letter size in sheet units; ls line spacing (0 = matplotlib's 'normal'); color; weight; ko knockout pad
  leader  {pts: [[x, y], ...] dot on the first, dot, lw, ms}, or absent
An edit (from the editor): {id, lines?, at?, ha?, anchor?, deleted?, noleader?}; an added one carries a whole annotation.
A change for every sheet: {id: '*/every/<words>', every: true, match: [old lines], lines?: [new lines], deleted?}.
"""
import math, re, json
from xml.sax.saxutils import escape

INK = '#313731'
GAP, SHOULDER = 4.0, 14.4                     # text to shoulder, shoulder length, sheet units (0.05", 0.18" virtual)

def words(s):
    s = s.replace('×', 'x')
    s = re.sub(r'[ \t]*·[ \t]*', ', ', s)
    return s.upper()

# baselines in em (y down), measured from matplotlib with osifont (kanno calibration, 11.19.26)
P1 = 1.0913                                   # line pitch at line spacing 1
def baselines(n, va, ls):
    p = P1 * (ls or 1.0)
    if ls: t0, b0 = 0.9136 + (ls - 1) * P1 / 2, -0.1777 - (ls - 1) * P1 / 2
    else: t0, b0 = 0.7529, -0.3384
    if va == 'top': first = t0
    elif va == 'bottom': first = b0 - (n - 1) * p
    elif va == 'baseline': first = -(n - 1) * p
    else: first = (t0 + b0 - (n - 1) * p) / 2
    return [first + i * p for i in range(n)], t0, b0

KO_T, KO_B, KO_X = 0.80, 0.10, 0.06          # white behind words, in em: above the baseline, below it, each side
def ko_rect(x, yb, w, sz, anc):
    """a white box the size of one line of capitals: cap height plus a hair, commas just covered"""
    x0 = x - (0 if anc == 'start' else w if anc == 'end' else w / 2)
    return (f'<rect x="{x0 - KO_X * sz:.2f}" y="{yb - KO_T * sz:.2f}" width="{w + 2 * KO_X * sz:.2f}" '
            f'height="{(KO_T + KO_B) * sz:.2f}" fill="#ffffff"/>')

_TP = None
def text_w(s, size):
    """width of one line in osifont, sheet units"""
    global _TP
    from matplotlib.textpath import TextToPath
    from matplotlib.font_manager import FontProperties
    if _TP is None:
        from matplotlib import font_manager as fm
        import spbpaths as _P; f = _P.FONTS + 'osifont.ttf'
        _TP = (TextToPath(), FontProperties(fname=f, size=100))
    w, h, d = _TP[0].get_text_width_height_descent(s or ' ', _TP[1], ismath=False)
    return w / 100.0 * size

def leader_for(a, anchor=None):
    """the leader after a move: from the dot, a straight leg to a short level shoulder into the text"""
    L = a.get('leader')
    if not L: return None
    A = anchor or L['pts'][0]
    x, y = a['at']; sx = 1 if a['ha'] == 'left' else -1
    T = (x - sx * GAP, y); S = (T[0] - sx * SHOULDER, y)
    if (S[0] - A[0]) * sx < 0: return [A, T]          # the dot is past the shoulder: one straight line
    return [A, S, T]

def match_key(lines):
    return '\n'.join(re.sub(r'\s+', ' ', words(t)).strip() for t in lines if t.strip())

def apply(items, edits, sheet=None):
    """items with edits applied; deleted ones dropped; added ones (this sheet's) appended"""
    E = {e['id']: e for e in edits or [] if not e.get('every') and not e.get('setting')}
    # the white behind the words (Kayle 11.19.26): the item's own switch, then the sheet's, then as built
    SB = next((e.get('bg') for e in edits or [] if e.get('setting') == 'bg' and sheet and e.get('sheet') == sheet), None)
    def bg(b, e):
        if b.get('kind') in ('dim', 'pitch', 'cloud', 'screw', 'hw', 'axis'): return b
        v = (e or {}).get('bg') or SB
        if v == 'on' and b.get('ko') is None: b = dict(b, ko=0.3)
        elif v == 'off' and b.get('ko') is not None: b = dict(b, ko=None)
        return b
    # a change made once for every sheet (Kayle 11.19.26: "fix a typical note once, matching ones follow"): it finds
    # each callout whose words match, on any sheet and through rebuilds; a callout's own edit wins over it
    R = {}
    for e in edits or []:
        if e.get('every') and e.get('match'): R[match_key(e['match'])] = e
    out = []
    for a in items:
        e = E.get(a['id'])
        r = R.get(match_key(a.get('lines') or [])) if R and a.get('kind') not in ('dim', 'pitch', 'cloud') else None
        if r:
            if r.get('deleted'): continue
            if 'lines' in r and not (e and 'lines' in e): e = dict(e or {}, lines=r['lines'])
        if not e: out.append(bg(a, None)); continue
        if e.get('deleted'): continue
        b = json.loads(json.dumps(a)); moved = False
        if a.get('kind') == 'dim':
            for f in ('line', 'pos', 'vals', 'ext', 'texts', 'side'):
                if f in e: b[f] = e[f]
            out.append(b); continue
        if a.get('kind') == 'pitch':
            for f in ('at', 'slope', 'd'):
                if f in e: b[f] = e[f]
            out.append(b); continue
        if 'lines' in e: b['lines'] = e['lines']
        if 'size' in e: b['size'] = e['size']
        if 'at' in e: b['at'] = e['at']; moved = True
        if 'ha' in e: b['ha'] = e['ha']; moved = True
        if b.get('leader'):
            if e.get('noleader'): b.pop('leader')
            elif moved or 'anchor' in e:
                b['leader'] = dict(b['leader'], pts=leader_for(b, e.get('anchor')))
        out.append(bg(b, e))
    for e in edits or []:
        if not (e.get('added') and not e.get('deleted') and e.get('item')): continue
        if sheet and e.get('sheet', e['id'].split('/')[0]) != sheet: continue
        b = json.loads(json.dumps(e['item']))
        if b.get('kind') == 'cloud': continue          # a note to Claude; never printed
        if e.get('noleader'): b.pop('leader', None)
        out.append(bg(b, e))
    return out

# ---- dimension strings, drawn as dimstyle draws them (constants in paper inches; u = sheet units an inch) ----
D_TXT, D_EXT_OVER, D_TICK, D_LW, D_LW_TICK, D_KO = 0.05, 0.09, 0.045, 0.45, 1.1, 0.08

def ftin(x, zero='0"'):
    from fractions import Fraction
    sign = '-' if x < -1e-9 else ''
    x = abs(x); n = round(x * 16); ft, rem = divmod(n, 192); inch, six = divmod(rem, 16)
    if n == 0: return zero
    t = ((f'{inch}' if inch or ft or not six else '') + (f' {Fraction(six, 16)}' if six else '')).strip()
    return f'{sign}{ft}\'-{t}"' if ft else f'{sign}{t}"'

def dim_texts(d):
    """each span's words: Kayle's own where typed, else the measured length"""
    T = d.get('texts') or []
    return [(T[k] if k < len(T) and T[k] else ftin(d['vals'][k + 1] - d['vals'][k])) for k in range(len(d['pos']) - 1)]

def dim_layout(d):
    """what a string draws, in sheet units: line [(x, y), (x, y)], ticks [(x, y)], ext [((x, y), (x, y))], texts
    [dict(t, x, y, ha, va, rot)]. Worked in the string's own frame: a along it, c across it, both increasing as paper
    does (right, up), as dimstyle does."""
    u, sz, h = d.get('u', 72.0) * d.get('k', 1.0), d['size'], d['dir'] == 'h'
    if h: A = list(d['pos']); C = -d['line']; E = [None if e is None else -e for e in d['ext']]
    else: A = [-v for v in d['pos']]; C = d['line']; E = list(d['ext'])
    o = sorted(range(len(A)), key=lambda i: A[i]); A = [A[i] for i in o]; E = [E[i] for i in o]
    T = dim_texts(d)                                  # strings are kept in order along their frame; one kept the other way round reads back
    if len(o) > 1 and o[0] > o[-1]: T = T[::-1]
    W = lambda t: len(t) * sz * 0.5                  # dimstyle's estimate of a line's width, sheet units
    lo, hi = A[0], A[-1]; texts = []
    if h:
        for k in range(len(A) - 1):
            a, b, t = A[k], A[k + 1], T[k]; w = W(t)
            if w + 0.12 * u < b - a: texts.append(dict(t=t, a=(a + b) / 2, c=C + D_TXT * u, ha='center', va='baseline'))
            elif k == len(A) - 2: texts.append(dict(t=t, a=b + 0.08 * u, c=C + D_TXT * u, ha='left', va='baseline')); hi = max(hi, b + 0.08 * u + w)
            elif k == 0: texts.append(dict(t=t, a=a - 0.08 * u, c=C + D_TXT * u, ha='right', va='baseline')); lo = min(lo, a - 0.08 * u - w)
            else: texts.append(dict(t=t, a=(a + b) / 2, c=C - D_TXT * u, ha='center', va='top'))
    else:
        s_ = -1 if (d.get('side') or 'left') == 'left' else 1
        cap = 0.72 * sz
        def put(aa, t, on): texts.append(dict(t=t, a=aa, c=C - D_TXT * u if on < 0 else C + D_TXT * u + cap, ha='center', va='baseline'))
        for k in range(len(A) - 1):
            a, b, t = A[k], A[k + 1], T[k]; w = W(t)
            if w + 0.12 * u < b - a: put((a + b) / 2, t, s_)
            elif k == len(A) - 2: put(b + 0.08 * u + w / 2, t, s_); hi = max(hi, b + 0.08 * u + w)
            elif k == 0: put(a - 0.08 * u - w / 2, t, s_); lo = min(lo, a - 0.08 * u - w)
            else: put((a + b) / 2, t, -s_)
    if h: P = lambda a, c: (a, -c)
    else: P = lambda a, c: (c, -a)
    out = dict(line=[P(lo, C), P(hi, C)], ticks=[P(a, C) for a in A], ext=[], texts=[], u=u)
    for a, e in zip(A, E):
        if e is None: continue
        far = C - (1 if e > C else -1) * D_EXT_OVER * u
        out['ext'].append((P(a, e), P(a, far)))
    for t in texts:
        x, y = P(t['a'], t['c'])
        out['texts'].append(dict(t=t['t'], x=x, y=y, ha=t['ha'], va=t['va'], rot=0 if h else 90))
    return out

def dim_svg(d):
    L = dim_layout(d); u = L['u']; s = d.get('k', 1.0) * d.get('u', 72.0) / 72.0; sz = d['size']
    o = ['<g>']
    (x0, y0), (x1, y1) = L['line']
    o.append(f'<line x1="{x0:.2f}" y1="{y0:.2f}" x2="{x1:.2f}" y2="{y1:.2f}" stroke="{INK}" stroke-width="{D_LW * s:.3f}"/>')
    for (a, b) in L['ext']:
        o.append(f'<line x1="{a[0]:.2f}" y1="{a[1]:.2f}" x2="{b[0]:.2f}" y2="{b[1]:.2f}" stroke="{INK}" stroke-width="{D_LW * s:.3f}"/>')
    for t in L['texts']:
        bl, t0, b0 = baselines(1, t['va'], 0)
        anc = {'left': 'start', 'right': 'end', 'center': 'middle'}[t['ha']]
        w = text_w(words(t['t']), sz)
        tr = f' transform="rotate(-90 {t["x"]:.2f} {t["y"]:.2f})"' if t['rot'] else ''
        o.append(f'<g{tr}>' + ko_rect(t['x'], t['y'] + bl[0] * sz, w, sz, anc) +
                 f'<text x="{t["x"]:.2f}" y="{t["y"] + bl[0] * sz:.2f}" font-family="osifont" font-size="{sz:.3f}" fill="{INK}" '
                 f'text-anchor="{anc}">{escape(words(t["t"]))}</text></g>')
    T = D_TICK * u
    for (x, y) in L['ticks']:
        o.append(f'<line x1="{x - T:.2f}" y1="{y + T:.2f}" x2="{x + T:.2f}" y2="{y - T:.2f}" stroke="{INK}" stroke-width="{D_LW_TICK * s:.3f}"/>')
    o.append('</g>')
    return ''.join(o)

def frac(x):
    from fractions import Fraction
    n = round(abs(x) * 16); inch, six = divmod(n, 16)
    return ((f'{inch}' if inch or not six else '') + (f' {Fraction(six, 16)}' if six else '')).strip()

def pitch_svg(p):
    """ep_draw.pitch: 12 along, the rise up, the long side on the roof line"""
    u = p.get('u', 72.0) * p.get('k', 1.0); s = u / 72.0; sz = p['size']
    X, Y = p['at']; d = p['d']; run = p['run'] * u; h = run * p['slope']
    rise = round(p['slope'] * 12 * 4) / 4
    ln = lambda a, b, c, e: f'<line x1="{a:.2f}" y1="{b:.2f}" x2="{c:.2f}" y2="{e:.2f}" stroke="{INK}" stroke-width="{0.5 * s:.3f}"/>'
    o = ['<g>', ln(X, Y, X + d * run, Y - h), ln(X, Y, X, Y - h), ln(X, Y - h, X + d * run, Y - h)]
    bl, t0, b0 = baselines(1, 'bottom', 0)
    o.append(f'<text x="{X + d * run / 2:.2f}" y="{Y - h - 0.05 * u + bl[0] * sz:.2f}" font-family="osifont" font-size="{sz:.3f}" fill="{INK}" text-anchor="middle">12</text>')
    bl, t0, b0 = baselines(1, 'center', 0)
    o.append(f'<text x="{X - d * 0.06 * u:.2f}" y="{Y - h / 2 + bl[0] * sz:.2f}" font-family="osifont" font-size="{sz:.3f}" fill="{INK}" '
             f'text-anchor="{"end" if d > 0 else "start"}">{escape(frac(rise))}</text>')
    o.append('</g>')
    return ''.join(o)

SCREW_HEAD = {6: 15.5, 8: 19, 10: 25}             # TBS wafer head across, mm
def screw_svg(s):
    """a screw Kayle added in the editor (11.19.26), drawn as ep_draw.draw_screw draws the set's: dashed shank, head bar"""
    import math
    ipu = s.get('ipu') or 0.48; t = math.radians(s['ang']); c, n = math.cos(t), math.sin(t)
    L = s['mm'] / 25.4 / ipu; hw = SCREW_HEAD.get(s.get('dia', 8), 19) / 25.4 / ipu / 2
    x0, y0 = s['at']; x1, y1 = x0 + L * c, y0 + L * n; nx, ny = -n, c
    w = 0.9 * s.get('k', 1.0)
    return (f'<g><line x1="{x0:.2f}" y1="{y0:.2f}" x2="{x1:.2f}" y2="{y1:.2f}" stroke="{INK}" stroke-width="{w:.3f}" '
            f'stroke-dasharray="{2.4 * w:.3f} {1.3 * w:.3f}"/><line x1="{x0 - nx * hw:.2f}" y1="{y0 - ny * hw:.2f}" '
            f'x2="{x0 + nx * hw:.2f}" y2="{y0 + ny * hw:.2f}" stroke="{INK}" stroke-width="{w:.3f}"/></g>')

# hardware from Kayle's cadwork fastener library, placed with the editor's hardware tool (Kayle 11.20.26),
# drawn as the editor draws it (index.html hwShape): solid heads, nuts and washers, dashed shanks, centre line on rods
HW_FIXED = ('nut', 'washer', 'ring', 'plug')
def hw_t(s): return s.get('th') or max((s.get('d') or 10) * 0.6, 2)
def hw_shape(s):
    c, d, T = s.get('c'), max(s.get('d') or 0, 1), hw_t(s)
    L = T if c in HW_FIXED else s['mm']
    H = s.get('h') or (d * 1.9 if c == 'screw' else d * 1.6)
    S, D, C = [], [], []
    rect = lambda u0, u1, v: [(u0, -v), (u1, -v), (u1, v), (u0, v), (u0, -v)]
    def shank(u0, u1, r): D.extend([[(u0, -r), (u1, -r)], [(u0, r), (u1, r)], [(u1, -r), (u1, r)]])
    if c == 'screw': D.append([(0, 0), (L, 0)]); S.append([(0, -H / 2), (0, H / 2)])
    elif c in ('lag', 'bolt', 'anchor'): S.append(rect(-T, 0, H / 2)); shank(0, L, d / 2)
    elif c == 'csk':
        t = min(T, L); S.append([(0, -H / 2), (0, H / 2)]); D.extend([[(0, -H / 2), (t, -d / 2)], [(0, H / 2), (t, d / 2)]]); shank(t, L, d / 2)
    elif c in ('rod', 'pin'):
        shank(0, L, d / 2); D.append([(0, -d / 2), (0, d / 2)])
        if c == 'rod': C.append([(-0.4 * d, 0), (L + 0.4 * d, 0)])
    elif c == 'ring':
        S.append(rect(0, T, H / 2)); n = max(4, round(H / max(T, 4) / 1.2) * 2)
        S.append([(T * 0.8 if i % 2 else T * 0.2, -H / 2 + H * i / n) for i in range(n + 1)])
    else:
        S.append(rect(0, T, H / 2))
        if c != 'plug' and s.get('d'): D.extend([[(0, -s['d'] / 2), (T, -s['d'] / 2)], [(0, s['d'] / 2), (T, s['d'] / 2)]])
    return S, D, C

def hw_svg(s):
    import math
    k = 1 / 25.4 / (s.get('ipu') or 0.48); t = math.radians(s['ang']); c, n = math.cos(t), math.sin(t); x, y = s['at']
    X = lambda p: (x + (p[0] * c - p[1] * n) * k, y + (p[0] * n + p[1] * c) * k)
    K = s.get('k', 1.0); dm = min(s.get('d') or 99, s.get('h') or 99) * k
    w = 0.9 * K if s.get('c') == 'screw' else min(0.9, max(0.12, 0.12 * dm)) * K; dw = 0.9 * K   # as the editor's drawHw
    def pth(pl, st): return '<path d="' + ''.join(('L' if i else 'M') + '%.2f %.2f' % X(p) for i, p in enumerate(pl)) + f'" fill="none" stroke="{INK}" stroke-linejoin="miter" stroke-linecap="butt" {st}/>'
    S, D, C = hw_shape(s)
    return ('<g>' + ''.join(pth(p, f'stroke-width="{w:.3f}"') for p in S) +
            ''.join(pth(p, f'stroke-width="{w:.3f}" stroke-dasharray="{2.4 * dw:.3f} {1.3 * dw:.3f}"') for p in D) +
            ''.join(pth(p, f'stroke-width="{min(0.4 * dw, w):.3f}" stroke-dasharray="{7 * dw:.3f} {1.6 * dw:.3f} {1.2 * dw:.3f} {1.6 * dw:.3f}"') for p in C) + '</g>')

def frac16(x):
    from math import gcd
    n = round(abs(x) * 16); inch, six = n // 16, n % 16
    fr = f'{six // gcd(six, 16)}/{16 // gcd(six, 16)}' if six else ''
    return ((str(inch) if inch or not six else '') + (' ' + fr if fr else '')).strip()
def hw_len(mm, imp):
    if not imp: return f'{round(mm)} mm'
    inch = mm / 25.4
    if inch >= 24:
        nn = round(inch * 16) / 16; ft = int(nn // 12); return f"{ft}'-{frac16(nn - ft * 12)}\""
    return frac16(inch) + '"'
def hw_name(s): return s['name'] if s.get('c') in HW_FIXED else f"{s['name']} × {hw_len(s['mm'], s.get('imp'))}"

# a rod set from the editor (Kayle 11.20.26, like cadwork's connector axis): rod, washer and nut at each end, countersunk
def _stk(e, proj): return ((e['w'].get('th') or 0) if e.get('w') else 0) + ((e['n'].get('th') or 0) if e.get('n') else 0) + proj
def ax_cs(e, proj): return 0 if e.get('kind') == 'pocket' else _stk(e, proj) if e.get('cs') is None else e['cs']
# the same sizes as the editor: from the nut's across corners (h), so a socket or an open-end wrench fits
def _ax_imp(e): return bool((e.get('n') or e.get('w') or {}).get('imp'))
def _ax_ac(e):
    if e.get('n'): return e['n'].get('h') or (e['n'].get('d') or 19) * 1.9
    return (e['w'].get('h') or 30) * 0.9 if e.get('w') else 30
def _ax_rup(mm, imp, in_step, mm_step):
    import math
    return math.ceil(mm / 25.4 / in_step - 1e-6) * in_step * 25.4 if imp else math.ceil(mm / mm_step - 1e-6) * mm_step
def ax_bore(e):
    if e.get('bore') is not None: return e['bore']
    return _ax_rup(max((e['w'].get('h') or 0) if e.get('w') else 0, 1.25 * _ax_ac(e) if e.get('n') else 0) + 6.35, _ax_imp(e), 1 / 16, 1)
def ax_pocket(e, proj):
    import math
    imp = _ax_imp(e); af = _ax_ac(e) * 0.866; head = 2.1 * af; wo = (e['w'].get('h') or 0) if e.get('w') else 0
    g = lambda k: e.get(k)
    reach = g('reach') if g('reach') is not None else g('rauto') if g('rauto') is not None else 88.9
    L = g('plen') if g('plen') is not None else _ax_rup(_stk(e, proj) + 12.7, imp, 0.25, 5)
    W = g('pw') if g('pw') is not None else _ax_rup(max(wo, head, 0.8 * af + 2 * reach * math.tan(math.radians(15))) + 6.35, imp, 0.25, 5)
    past = g('past') if g('past') is not None else _ax_rup(max(wo, head) / 2 + 3.2, imp, 0.25, 5)
    return dict(L=L, W=W, past=past, reach=reach, dep=reach + past, side=e.get('dir') not in ('near', 'far'))
def ax_sg(e, ang):
    import math
    t = math.radians(ang); v = (-math.sin(t), math.cos(t)); w = {'up': (0, -1), 'down': (0, 1), 'left': (-1, 0), 'right': (1, 0)}.get(e.get('dir'), (0, -1))
    d = v[0] * w[0] + v[1] * w[1]
    if abs(d) < 0.3: w2 = (-1, -1) if e.get('dir') in ('up', 'left') else (1, 1); d = v[0] * w2[0] + v[1] * w2[1]
    return 1 if d >= 0 else -1
def ax_cuts(s):                    # each countersink and each wrench pocket, rod-local mm: (points, dashed)
    proj = s.get('proj') or 0; o = []
    for i, e in enumerate(s['ends']):
        if e.get('kind') == 'pocket':
            P = ax_pocket(e, proj); u0, u1 = (s['D'], s['D'] + P['L']) if i else (-P['L'], 0)
            if P['side']: g = ax_sg(e, s['ang']); a, b = g * P['reach'], -g * P['past']; o.append(([(u0, a), (u0, b), (u1, b), (u1, a)], False))
            else: h = P['W'] / 2; o.append(([(u0, -h), (u1, -h), (u1, h), (u0, h), (u0, -h)], e.get('dir') == 'far'))
            continue
        cv = ax_cs(e, proj); b = ax_bore(e) / 2
        if cv <= 0.01: continue
        f = s['D'] if i else 0; u = s['D'] - cv if i else cv
        o.append(([(f, -b), (u, -b), (u, b), (f, b)], False))
    return o
def ax_parts(s):
    D, proj = s['D'], s.get('proj') or 0; E = s['ends']; cs = [ax_cs(e, proj) for e in E]
    need = D - sum(cs[i] - _stk(e, proj) for i, e in enumerate(E)); rod_mm = s.get('rodmm') or need; extra = (rod_mm - need) / 2
    P = [dict(s['rod'], u=cs[0] - _stk(E[0], proj) - extra, mm=rod_mm)]
    pos = cs[0]
    for p in (E[0].get('w'), E[0].get('n')):
        if p: t = hw_t(p); P.append(dict(p, u=pos - t, mm=t)); pos -= t
    pos = D - cs[1]
    for p in (E[1].get('w'), E[1].get('n')):
        if p: t = hw_t(p); P.append(dict(p, u=pos, mm=t)); pos += t
    return P
def ax_count(s): return [dict(p, mm=round(p['mm'], 2)) for p in ax_parts(s)]
def axis_svg(s):
    import math
    t = math.radians(s['ang']); k = 1 / 25.4 / (s.get('ipu') or 0.48); x, y = s['at']; c, n = math.cos(t), math.sin(t)
    o = ['<g>']
    for p in ax_parts(s):
        o.append(hw_svg(dict(p, ang=s['ang'], ipu=s.get('ipu'), k=s.get('k', 1.0), at=(x + c * p['u'] * k, y + n * p['u'] * k))))
    X = lambda p: (x + (p[0] * c - p[1] * n) * k, y + (p[0] * n + p[1] * c) * k); K = s.get('k', 1.0); proj = s.get('proj') or 0
    w = min(0.9, max(0.12, 0.12 * (s['rod'].get('d') or 20) * k)) * K   # the bore and pocket at the rod's own line weight
    for pl, dash in ax_cuts(s):
        da = f' stroke-dasharray="{2.4 * 0.9 * K:.2f} {1.3 * 0.9 * K:.2f}"' if dash else ''
        o.append('<path d="' + ''.join(('L' if j else 'M') + '%.2f %.2f' % X(q) for j, q in enumerate(pl)) + f'" fill="none" stroke="{INK}" stroke-width="{w:.3f}" stroke-linejoin="miter" stroke-linecap="butt"{da}/>')
    return ''.join(o) + '</g>'

def svg(items, cls='anno'):
    o = [f'<g class="{cls}">']
    for d in items:
        if d.get('kind') == 'dim': o.append(dim_svg(d))
        elif d.get('kind') == 'pitch': o.append(pitch_svg(d))
        elif d.get('kind') == 'screw': o.append(screw_svg(d))
        elif d.get('kind') == 'hw': o.append(hw_svg(d))
        elif d.get('kind') == 'axis': o.append(axis_svg(d))
    for a in items:
        if a.get('kind') in ('dim', 'pitch', 'screw', 'hw', 'axis', 'cloud'): continue
        sz = a['size']; col = a.get('color') or INK
        L = a.get('leader')
        if L and L.get('pts'):
            k = L.get('k', 1.0)
            pts = ' '.join(f'{p[0]:.2f},{p[1]:.2f}' for p in L['pts'])
            o.append(f'<polyline points="{pts}" fill="none" stroke="{INK}" stroke-width="{L.get("lw", 0.45) * k:.3f}" '
                     f'stroke-linecap="round" stroke-linejoin="round"/>')
            if L.get('dot', True):
                p = L['pts'][0]
                o.append(f'<circle cx="{p[0]:.2f}" cy="{p[1]:.2f}" r="{L.get("ms", 2.4) * k / 2:.3f}" fill="{INK}"/>')
        lines = [words(t) for t in a['lines']]
        bl, t0, b0 = baselines(len(lines), a.get('va', 'baseline'), a.get('ls', 0))
        anc = {'left': 'start', 'right': 'end', 'center': 'middle'}[a.get('ha', 'left')]
        x, y = a['at']; rot = a.get('rot', 0) or 0
        tr = f' transform="rotate({-rot:.3f} {x:.2f} {y:.2f})"' if abs(rot) > 0.01 else ''
        o.append(f'<g{tr}>')
        if a.get('ko') is not None:                  # Kayle 11.19.26: the white only as big as the letters, one box a line
            for t, b in zip(lines, bl):
                o.append(ko_rect(x, y + b * sz, text_w(t, sz), sz, anc))
        wt = ' font-weight="bold"' if str(a.get('weight', '')) in ('bold', '600', '700', 'semibold') else ''
        for t, b in zip(lines, bl):
            o.append(f'<text x="{x:.2f}" y="{y + b * sz:.2f}" font-family="osifont" font-size="{sz:.3f}" fill="{col}" '
                     f'text-anchor="{anc}"{wt}>{escape(t)}</text>')
        o.append('</g>')
    o.append('</g>')
    return '\n'.join(o)

def to_sheet(ann, x, y, w, h, crop=None):
    """a view's annotations (its SVG's points) placed where the page builder put the view: x, y, w, h in sheet
    units, the view's viewBox fitted in it (xMidYMid meet)"""
    vx, vy, vw, vh = crop or ann['viewBox']
    s = min(w / vw, h / vh); ox = x + (w - vw * s) / 2 - vx * s; oy = y + (h - vh * s) / 2 - vy * s
    T = lambda p: [round(ox + p[0] * s, 3), round(oy + p[1] * s, 3)]
    out = []
    for a in ann['items']:
        if a.get('kind') == 'dim':
            if a['dir'] == 'h': fp, fl = (lambda v: round(ox + v * s, 3)), (lambda v: round(oy + v * s, 3))
            else: fp, fl = (lambda v: round(oy + v * s, 3)), (lambda v: round(ox + v * s, 3))
            out.append(dict(a, pos=[fp(v) for v in a['pos']], line=fl(a['line']), ext=[None if e is None else fl(e) for e in a['ext']],
                            at=T(a['at']), size=round(a['size'] * s, 4), k=a.get('k', 1.0) * s))
            continue
        if a.get('kind') == 'pitch':
            out.append(dict(a, at=T(a['at']), size=round(a['size'] * s, 4), k=a.get('k', 1.0) * s)); continue
        b = dict(a, at=T(a['at']), size=round(a['size'] * s, 4))
        if a.get('leader'): b['leader'] = dict(a['leader'], pts=[T(p) for p in a['leader']['pts']], k=s)
        out.append(b)
    return out

def name_ids(items, sheet):
    """stable names: the sheet, the view, the words, and which of the same words, counted left to right"""
    seen = {}
    for a in sorted(items, key=lambda a: (a.get('view', ''), a.get('kind', ''), ' '.join(a.get('lines') or []), a['at'][0], a['at'][1])):
        nm = ('DIM ' + a['dir'].upper() + ' ' + ' '.join(dim_texts(a))) if a.get('kind') == 'dim' else \
             ('PITCH ' + frac(round(a['slope'] * 48) / 4) + ' 12') if a.get('kind') == 'pitch' else ' '.join(a['lines'])
        key = f"{sheet}/{a.get('view', '')}/{re.sub(r'[^A-Z0-9]+', '-', words(nm))[:48].strip('-')}"
        n = seen.get(key, 0); seen[key] = n + 1
        a['id'] = f'{key}#{n}'
    return items
