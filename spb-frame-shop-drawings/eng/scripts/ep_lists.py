"""The cover, in the stamped sets' order (notes beside the frame) and the assembly set's look (the frame in colour
and grain), and the schedules as the assembly set sets its tables: a Newsreader title, small capitals heads, a
rule, hairlines between rows."""
import math
import numpy as np
from ep_sheet import Paper, FIELD, STAMP, INK, MUTED, RULE, SERIF, ftin, frac, nominal
from ep_draw import Ink, PT

FX0, FY0, FX1, FY1 = FIELD

def where(F, p):
    x = min(F.XL, key=lambda v: abs(v - p[0])); y = min(F.YL, key=lambda v: abs(v - p[1]))
    return F.XN[x] + F.YN[y]

def wrap(t, n):
    words, out, line = t.split(), [], ''
    for w in words:
        if len(line) + len(w) + 1 > n: out.append(line); line = w
        else: line = (line + ' ' + w).strip()
    if line: out.append(line)
    return out

def table(pp, x0, y, title, cols, rows, width, size=9, step=0.27, cont=False):
    """the assembly set's table; returns the y below it. rows of None draw a gap, tuples a group heading."""
    if title:
        pp.text(x0, y, title + (', continued' if cont else ''), size=14, family=SERIF, va='top'); y -= 0.52
    for n, cx in cols: pp.label(x0 + cx, y, n, va='center')
    pp.line([x0, x0 + width], [y - 0.13, y - 0.13], lw=0.5)
    y -= 0.36
    for r in rows:
        if r is None: y -= step * 0.4; continue
        if isinstance(r, tuple):
            pp.text(x0, y, r[0], size=size + 1.5, family=SERIF, va='center')
            if len(r) > 1: pp.text(x0 + 0.62, y, r[1], size=size, color=MUTED, va='center')
            y -= step
            continue
        for (n, cx), v in zip(cols, r): pp.text(x0 + cx, y, str(v), size=size, va='center')
        pp.line([x0, x0 + width], [y - step / 2, y - step / 2], lw=0.35, color=RULE)
        y -= step
    return y

def flow(pp, x0, x1, y_top, y_bot, title, cols, rows, width, gap=0.6, size=9, step=0.27):
    """a long table down as many columns as it takes (a column over the stamp stops above it)"""
    ncols = max(1, int((x1 - x0 + gap) // (width + gap)))
    while rows and rows[-1] is None: rows = rows[:-1]                          # the spacer after the last group
    i = 0; c = 0
    while i < len(rows) and c < ncols:
        cx = x0 + c * (width + gap)
        bot = STAMP[3] + 0.35 if cx + width > STAMP[0] else y_bot
        per = int((y_top - bot - 0.9) / step)
        chunk = rows[i:i + per]
        while chunk and (chunk[-1] is None or isinstance(chunk[-1], tuple)):      # no heading left at a column's foot
            chunk = chunk[:-1]
        table(pp, cx, y_top, title, cols, chunk, width, size=size, step=step, cont=c > 0)
        i += max(1, len(chunk)); c += 1
    return sum(1 for r in rows[i:] if isinstance(r, list))

# ---- the cover
def cover_sheet(ctx, index):
    E, F, JS = ctx['E'], ctx['F'], ctx['JS']
    pp = Paper(); ink = Ink()
    pp.text(FX0, FY1 - 0.55, ctx['project'], size=44, family=SERIF, va='baseline')
    pp.text(FX0, FY1 - 1.0, 'Timber frame drawings for engineering review', size=14, color=MUTED, va='baseline')
    # the frame from the southwest, in the assembly set's colour and grain
    from render import View as RView
    els = [dict(e, id=k + 1) for k, e in enumerate(E)]
    box = (FX0 + 12.4, FY0 + 3.6, FX1 - 0.2, FY1 - 0.4)
    probe = RView(els, -125, 28, px_per_in=1.0, margin=6)
    s = min((box[2] - box[0]) * 220 / probe.W, (box[3] - box[1]) * 220 / probe.H)
    v = RView(els, -125, 28, px_per_in=s, margin=6)
    img = v.image()
    k = min((box[2] - box[0]) / v.W, (box[3] - box[1]) / v.H)
    w, h = v.W * k, v.H * k
    ox, oy = box[0] + (box[2] - box[0] - w) / 2, box[1] + (box[3] - box[1] - h) / 2
    from ep_draw import MONO
    if not MONO: pp.ax.imshow(img, extent=(ox, ox + w, oy, oy + h), interpolation='none', zorder=2)
    for kk, xs, ys in v.visible_edges():
        pp.line(ox + np.asarray(xs) * k, oy + h - np.asarray(ys) * k, lw=0.4, zorder=3)
    pp.label(ox + w / 2, oy - 0.15, 'The frame from the southwest', ha='center', va='top')
    # notes, in a column
    x, y = FX0, FY1 - 1.75
    def head(t):
        nonlocal y
        pp.text(x, y, t, size=15, family=SERIF, va='top'); y -= 0.5
    def para(items, width=78, size=9.6):
        nonlocal y
        for i, t in enumerate(items, 1):
            for kk, line in enumerate(wrap(t, width)):
                if kk == 0: pp.text(x, y, f'{i}.', size=size, va='top')
                pp.text(x + 0.32, y, line, size=size, va='top')
                y -= 0.215
            y -= 0.08
        y -= 0.25
    head('Drawing notes')
    para(drawing_notes(ctx))
    head('Design criteria')
    para(['Loads, codes, grades, design values and connection design are by the engineer of record.',
          'Screws are Rothoblaas TBS 8 mm, one under every oak plug, placed in these drawings (the model has the plugs, '
          'not the screws): square to the face it starts in where it can be, tilted where it would come out of its '
          'own timber; the shortest of 140, 240, 300, 340 and 440 mm that reaches at least 3" into the timber it '
          'fastens. Drawn dashed, with a bar at the head.'])
    head('For a second look in the model')
    para(model_checks(ctx))
    head('Sheets')
    for num, title in index:
        pp.text(x, y, num, size=9.6, weight=600, va='top'); pp.text(x + 0.75, y, title, size=9.6, va='top')
        y -= 0.235
    return pp, dict(title='Notes and index', note='The frame, the drawing notes, what to check in the model, the sheets.',
                    scale='Not to scale')

def drawing_notes(ctx):
    E, JS = ctx['E'], ctx['JS']
    species = sorted({e['mat'] for e in E})
    pegs = sorted({p['dia'] for p in JS.pegs})
    return [
        f"Drawn from the cadwork model ({ctx['model']}). Every size, cut, peg and plug is read from the model's "
        'solids; nothing is redrawn by hand.',
        'Sizes are nominal: White Pine is 1/2" under (8x10 is 7 1/2 × 9 1/2), Doug Fir 3/4" under (8x10 is 7 1/4 × '
        '9 1/4), as modelled. Species: ' + ', '.join(species) + '.',
        f"Pegs are {', '.join(frac(d) for d in pegs)} oak, lengths as noted. Holes are drawn as modelled; any drawbore "
        'offset is not shown.',
        'Sections are cut just in front of each line and look at it. The joinery inside the timbers is dashed; '
        'timbers the cut passes through carry an X.',
        'Each timber is named along itself with its production number boxed. Each kind of joint is called out once '
        'on a section with its type (J1, J2...), "typ." where it repeats. The joinery schedule lists every joint by type.',
        'Tenons are given thick × long past any housing. Edge: peg centre to the face the tenon enters. Relish: '
        'peg centre to the end of the tenon, along it.',
        'Post bases: the Simpson CPT88Z concealed post tie, as modelled, on solid blocking within the deck framing, '
        'fastened to the blocking with (2) Rothoblaas TBS 8 × 140 mm through its base. Deck framing and blocking by others.',
        'Bents are numbered from north to south, walls lettered from west to east. North is +Y in the model.',
        'For review. Not for construction until the engineer has stamped.',
    ]

def model_checks(ctx):
    E, F, JS = ctx['E'], ctx['F'], ctx['JS']
    out = []
    used = {id(p['peg']) for j in JS.joints for p in j['pegs']}
    stray_all = [p for p in JS.pegs if id(p) not in used]
    housed = [j for j in JS.joints if j['kind'] == 'housed' and E[j['B']]['name'].lower() == 'brace']
    pegged = [j for j in housed if any(np.linalg.norm(p['c'] - j['at']) < 10 for p in stray_all)]
    if pegged:
        out.append(f"Braces {', '.join(sorted({str(E[j['B']]['pn']) for j in pegged}))} at "
                   f"{', '.join(sorted({where(F, j['at']) for j in pegged}))} sit 3/4\" into a housing with no tenon, yet "
                   f"the post has pegs where a tenon would be (type {pegged[0].get('fam', '')}).")
    other = [j for j in housed if j not in pegged]
    if other:
        pns = sorted({str(E[j['B']]['pn']) for j in other})
        out.append(f"{'Brace' if len(pns) == 1 else 'Braces'} {', '.join(pns)} at {', '.join(sorted({where(F, j['at']) for j in other}))} "
                   f"{'is' if len(pns) == 1 else 'are'} let into a housing with no tenon and no peg.")
    near = {id(p) for j in pegged for p in stray_all if np.linalg.norm(p['c'] - j['at']) < 10}
    stray = [p for p in stray_all if id(p) not in near]
    if stray:
        out.append(f"{len(stray)} pegs pass through no joint (at {', '.join(sorted({where(F, p['c']) for p in stray}))}); "
                   'they are drawn where modelled.')
    from eng_screws import clashes
    hit = clashes(ctx.get('screws', []))
    if hit:
        groups = {}
        for s1, s2 in hit:                            # named by the timber they'd meet in
            key = (E[s1['host']]['name'].lower(), E[s2['host']]['name'].lower(), E[s1['into']]['name'].lower())
            groups.setdefault(key, set()).add(str(E[s1['into']]['pn']))
        kinds = [f"from {h1} and {h2} into {into} {', '.join(sorted(pns))}" for (h1, h2, into), pns in sorted(groups.items())]
        out.append(f"{len(hit)} pairs of screws would hit each other ({'; '.join(kinds)}): each needs 3\" in the same "
                   "timber from opposite sides. Stagger the plugs or angle the screws.")
    twins = [p for p in JS.plugs if p.get('twin')]
    if twins:
        out.append(f"{'An oak plug is' if len(twins) == 1 else f'{len(twins)} oak plugs are'} modelled twice, one on the "
                   f"other (in {', '.join(sorted({E[p['host']]['name'].lower() + ' ' + str(E[p['host']]['pn']) for p in twins if p.get('host') is not None}))}); "
                   "drawn and counted once.")
    un = [p for p in JS.plugs if not (p.get('tbs') or {}).get('ok') and not p.get('twin')]
    for p in un:
        h = p.get('host')
        at = where(F, p['c'])
        if h is None: out.append(f"An oak plug at {at} sits in no timber, so it has no screw.")
        else: out.append(f"The oak plug in {E[h]['name'].lower()} {E[h]['pn']} at {at} has no TBS that reaches 3\" into "
                         'the next timber without coming out: check it.')
    return out

# ---- schedules
def joinery_sheet(ctx):
    from eng_screws import tbs_text
    E, F, JS = ctx['E'], ctx['F'], ctx['JS']
    pp = Paper()
    cols = [('Type', 0.0), ('At', 0.62), ('Timber', 1.05), ('Into', 2.55), ('Joint', 4.05), ('Pegs', 6.75),
            ('Edge', 7.85), ('Relish', 8.85), ('Screws', 9.95)]
    rows = []
    for f in ctx['fams']:
        js = sorted([j for k in f['kinds'] for j in k], key=lambda j: (j['var'], where(F, j['at'])))
        rows.append((f['id'] or '-', f['name'][0].upper() + f['name'][1:] + (' (bearing only)' if not f['id'] else '')))
        for j in js:
            pg = j['pegs']
            lst = lambda vals: ', '.join(frac(v, '') for v in vals if v is not None) or '-'
            from ep_details import summary
            rows.append([j['var'] or '-', where(F, j['at']), f"{E[j['B']]['pn']} {E[j['B']]['name'].lower()}",
                         f"{E[j['A']]['pn']} {E[j['A']]['name'].lower()}",
                         (summary(j).split(', (')[0] if j['kind'] != 'bearing' else 'bears on')[:40],
                         f"({len(pg)}) {frac(pg[0]['peg']['dia'], '')} × {frac(pg[0]['peg']['len'])}" if pg else '-',
                         lst([p['edge'] for p in pg]), lst([p['relish'] for p in pg]),
                         tbs_text(j, long=False) or (str(len(j['screws'])) if j['screws'] else '-')])
        rows.append(None)
    left = flow(pp, FX0, FX1, FY1 - 0.2, FY0 + 0.3, 'Joinery schedule', cols, rows, 10.7, gap=0.5, size=7.8, step=0.198)
    if left: pp.text(FX0, FY0 + 0.1, f"{left} more {'row' if left == 1 else 'rows'}", size=8, color=MUTED)
    return pp, dict(title='Joinery schedule', note=f"Every joint in the frame: {len(JS.joints)}, by type.", scale='-')

def timber_sheet(ctx):
    E, F, JS = ctx['E'], ctx['F'], ctx['JS']
    pp = Paper()
    by = {}
    for k, e in sorted(enumerate(E), key=lambda t: str(t[1]['pn']).zfill(6)):
        by.setdefault(str(e['pn']), []).append(k)
    cols = [('No.', 0.0), ('Name', 0.7), ('Qty', 2.0), ('Size', 2.5), ('Species', 3.4), ('Section', 4.55), ('Length', 6.05),
            ('Where', 7.2)]
    rows = []
    for pn, ks in by.items():
        e = E[ks[0]]; P = JS.P[ks[0]]
        lines = sorted({l['title'] for l in ctx['lines'] for k in ks if k in l['pieces']})
        a, b = sorted((P.T1, P.T2))
        rows.append([pn, e['name'], str(len(ks)), nominal(P.T1, P.T2), e['mat'], f"{frac(a, '')} × {frac(b)}", ftin(P.len),
                     ', '.join(lines)[:30]])
    flow(pp, FX0, FX0 + 22.5, FY1 - 0.2, FY0 + 0.3, 'Timber schedule', cols, rows, 10.6, gap=0.6, size=8.6, step=0.25)
    # hardware
    x = FX0 + 23.0
    pegs = {}
    for p in JS.pegs: pegs[(p['dia'], p['len'])] = pegs.get((p['dia'], p['len']), 0) + 1
    hrows = [[str(n), f"Oak peg, {frac(d)} × {frac(l)}"] for (d, l), n in sorted(pegs.items(), key=lambda t: -t[1])]
    plugs = {}
    for p in JS.plugs:
        if not p.get('twin'): plugs[(p['dia'], p['len'])] = plugs.get((p['dia'], p['len']), 0) + 1
    for (d, l), n in sorted(plugs.items(), key=lambda t: -t[1]):
        hrows.append([str(n), f'Oak plug, {frac(d)} × {frac(l)} (over a screw)'])
    from collections import Counter
    for mm, n in sorted(Counter(s_['mm'] for s_ in ctx.get('screws', []) if s_['ok']).items()):
        hrows.append([str(n), f'Rothoblaas TBS 8 × {mm} mm (placed under the plugs, not modelled)'])
    oth = {}
    for o in JS.other: oth[(o['name'], o['dia'], o['len'])] = oth.get((o['name'], o['dia'], o['len']), 0) + 1
    for (n, d, l), c in oth.items():
        if 'anchor' in (n or '').lower():             # the model's anchor bolts stand for the base's TBS screws
            hrows.append([str(c), 'Rothoblaas TBS 8 × 140 mm, through a post base into the blocking'])
            continue
        nm = 'Pin through a post base' if (n or '').lower() == 'peg' else n
        hrows.append([str(c), f"{nm}, {frac(d)} × {frac(l)}"])
    cpt = sum(1 for xx in ctx['X'] if 'cpt88z' in (xx['name'] or '').lower() and xx['kind'] == 'IfcBuildingElementProxy')
    if cpt: hrows.append([str(cpt), 'Simpson CPT88Z concealed post tie'])
    table(pp, x, FY1 - 0.2, 'Hardware in the model', [('Qty', 0.0), ('Item', 0.7)], hrows, 7.0, size=9)
    return pp, dict(title='Timber and hardware', note='Every timber by production number, as modelled; what the model holds besides.',
                    scale='-')
