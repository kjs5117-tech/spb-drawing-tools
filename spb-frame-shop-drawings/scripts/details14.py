# v14 details (Kayle 11.19.26: "the tf12 details look pretty bad now. leaders are crazy long and the detail is weak
# for post base especially ... add a detail for the porch post timberlinx into psl ... tf 17 details could use some
# love too- make them match"). exec'd by kbuild13 after build18's helpers. Every callout sits beside what it names on
# a short leader, level or at 45 degrees, with its text in the same CAD lettering as the sections.
import math, json
import numpy as _np14
CS = 4.9                          # callout text size
LH = 9.6                          # callout line height (CAD capitals stand taller than the serif)

def call(s, pt, tx, ty, lines, anchor='start', size=CS, elbow=True):
    """a dot on the part, a leader to (tx, ty), a short shoulder, then the text lines, first line level with the shoulder"""
    if isinstance(lines, str): lines = [lines]
    sg = 1 if anchor == 'start' else -1
    yl = ty - 2; dy_ = abs(yl - pt[1])
    knee = (pt[0] + sg * dy_, yl)                      # leaders run at 45 degrees, then level (Kayle's standard)
    if (tx - knee[0]) * sg < 4: tx = knee[0] + sg * 4
    pts = ([pt] if dy_ < 0.5 else [pt, knee]) + [(tx, yl)] + ([(tx + sg * 5, yl)] if elbow else [])
    x0 = pts[-1][0] + sg * 2.5
    # the editor (Kayle 11.19.26): the callout is data, drawn by annorender with any edits, not baked into the sheet
    sz = size * PT
    CUR_ANN.append(dict(gid='', lines=list(lines), at=[round(x0, 3), round(ty, 3)], size=round(sz, 4), ha='left' if sg > 0 else 'right',
                        va='baseline', rot=0, ls=round(LH / (AR.P1 * sz), 4) if len(lines) > 1 else 0, color=INK, weight='normal', ko=None,
                        view='details', leader=dict(pts=[[round(a, 3), round(b, 3)] for a, b in pts], dot=True, lw=0.35, ms=2.0, k=1.0)))
    LEADERS.append(pts)

def dv(s, x, y0, y1, txt, side='right', ext_from=None, size=4.6):
    """vertical dimension with the sections' slash ticks; text beside the line, on the side given"""
    s.line(x, y0, x, y1, w=0.35)
    for yy in (y0, y1):
        s.line(x - 2, yy + 2, x + 2, yy - 2, w=0.6)
        if ext_from is not None: s.line(ext_from, yy, x + (2 if ext_from > x else -2), yy, w=0.3)
    if side == 'right': s.t(x + 4, (y0 + y1) / 2 + 1.8, txt, size=size, fam='serif')
    else: s.t(x - 4, (y0 + y1) / 2 + 1.8, txt, size=size, fam='serif', anchor='end')

def screw(s, h, t, sw=0.9):
    """a TBS seen from the side: dashed shank, a bar across the head"""
    s.line(h[0], h[1], t[0], t[1], w=sw, dash='4 1.6')
    a = math.atan2(t[1] - h[1], t[0] - h[0]); nx, ny = -math.sin(a), math.cos(a)
    s.line(h[0] - 3 * nx, h[1] - 3 * ny, h[0] + 3 * nx, h[1] + 3 * ny, w=1.3)

TBS_HEAD, TBS_D, TBS_CORE, TBS_PITCH = 20.0, 8.0, 5.4, 4.0     # Rothoblaas TBS 8: 20 mm wafer head, 8 mm thread
def tbs_real(s, h, t, L_mm, thread_mm=100.0, ppmm=None, fore=1.0, sw=0.45, fill='var(--sheet)'):
    """a TBS drawn as the screw looks: the wafer head, a smooth shank, the thread to a point. h is the middle of the
    head's underside, t the tip, on the sheet; fore < 1 foreshortens it along its axis (a sloped screw seen in plan)"""
    ax = (t[0] - h[0], t[1] - h[1]); Ls = math.hypot(*ax)
    if Ls < 1e-6: return
    a = math.degrees(math.atan2(ax[1], ax[0]))
    k = Ls / L_mm                                     # sheet units along the axis per mm of screw
    q = (ppmm or k / max(fore, 1e-3))                 # sheet units across the axis per mm
    hw, sh, co, tw_ = TBS_HEAD / 2 * q, 5.8 / 2 * q, TBS_CORE / 2 * q, TBS_D / 2 * q
    ht = 2.6 * k if fore >= 0.99 else TBS_HEAD * q * math.sqrt(max(0.0, 1 - fore ** 2)) / 2 + 1.3 * k
    s0 = (L_mm - thread_mm) * k; tip = 6.0 * k; L = Ls
    o = []
    # head: the wafer, its underside flat on the timber, a slight bevel up to the shank
    o.append(f'<path d="M{-ht:.2f},{-hw:.2f} L0,{-hw:.2f} L{0.9*k:.2f},{-sh:.2f} L{0.9*k:.2f},{sh:.2f} L0,{hw:.2f} L{-ht:.2f},{hw:.2f} Z" fill="{fill}" stroke="{INK}" stroke-width="{sw}"/>')
    o.append(f'<line x1="{-ht*0.5:.2f}" y1="{-hw*0.45:.2f}" x2="{-ht*0.5:.2f}" y2="{hw*0.45:.2f}" stroke="{INK}" stroke-width="{sw*0.6:.2f}"/>')
    # shank, then the thread: a zigzag each side about the core, then the point
    o.append(f'<path d="M{0.9*k:.2f},{-sh:.2f} L{s0:.2f},{-sh:.2f} L{s0:.2f},{sh:.2f} L{0.9*k:.2f},{sh:.2f} Z" fill="{fill}" stroke="{INK}" stroke-width="{sw}"/>')
    pts_u, pts_l = [], []
    n = max(2, int((L - tip - s0) / (TBS_PITCH * k)))
    for i in range(n + 1):
        x = s0 + (L - tip - s0) * i / n
        pts_u.append((x, -(tw_ if i % 2 else co))); pts_l.append((x + (L - tip - s0) / n / 2, tw_ if i % 2 else co))
    body = [(s0, -co)] + pts_u + [(L, 0.0)] + list(reversed(pts_l)) + [(s0, co)]
    o.append('<path d="M' + ' L'.join(f'{x:.2f},{y:.2f}' for x, y in body) + f' Z" fill="{fill}" stroke="{INK}" stroke-width="{sw}" stroke-linejoin="round"/>')
    o.append(f'<line x1="{s0:.2f}" y1="0" x2="{L - tip:.2f}" y2="0" stroke="{INK}" stroke-width="{sw*0.4:.2f}" stroke-dasharray="1.2 1.2"/>')
    s.add(f'<g transform="translate({h[0]:.2f},{h[1]:.2f}) rotate({a:.3f})">' + ''.join(o) + '</g>')

def brk_h(s, x0, x1, y, w=0.4):
    m = (x0 + x1) / 2
    s.add(f'<path d="M{x0:.1f},{y:.1f} H{m-4:.1f} L{m-1.5:.1f},{y-5:.1f} L{m+1.5:.1f},{y+5:.1f} L{m+4:.1f},{y:.1f} H{x1:.1f}" fill="var(--sheet)" stroke="{INK}" stroke-width="{w}"/>')

def cl(s, x0, y0, x1, y1): s.line(x0, y0, x1, y1, w=0.28, c=MUTED, dash='10 2 2 2')

# ---------------------------------------------------------------- 1  threaded rod, typ.
def rod_detail14(s, x, y, u=25.0):
    cy = y + 80
    tx1 = x + 150; tx0 = tx1 - 5.0 * u; hh = 2.2 * u
    for yy in (cy - hh, cy + hh): brk_h(s, tx0, tx1, yy)
    s.add(f'<path d="M{tx0:.1f},{cy-hh:.1f} V{cy-6:.1f} L{tx0-5:.1f},{cy-2:.1f} L{tx0+5:.1f},{cy+2:.1f} L{tx0:.1f},{cy+6:.1f} V{cy+hh:.1f}" fill="none" stroke="{INK}" stroke-width="0.4"/>')
    s.line(tx1, cy - hh, tx1, cy + hh, w=1.0)
    for d_, dash in ((0.5, '4 2'), (0.375, '2.5 1.5')):
        for sg in (-1, 1): s.line(tx0 + 3, cy + sg * d_ * u, tx1, cy + sg * d_ * u, w=0.45, dash=dash)
    wt = 0.25 * u; hole = 0.406 * u
    hatch(s, tx1, cy - 1.5 * u, wt, 1.5 * u - hole); hatch(s, tx1, cy + hole, wt, 1.5 * u - hole)
    n0 = tx1 + wt; n1 = hex_nut_side(s, n0, cy, u)
    re_ = n1 + 0.3 * u; c = 0.04 * u
    s.add(f'<path d="M{n1:.1f},{cy-0.375*u:.1f} H{re_-c:.1f} L{re_:.1f},{cy-0.375*u+c:.1f} V{cy+0.375*u-c:.1f} L{re_-c:.1f},{cy+0.375*u:.1f} H{n1:.1f}" fill="var(--sheet)" stroke="{INK}" stroke-width="0.6"/>')
    for sg in (-1, 1): s.line(n1, cy + sg * 0.31 * u, re_ - c, cy + sg * 0.31 * u, w=0.3)
    cl(s, tx0 - 8, cy, re_ + 8, cy)
    dim_h(s, tx1, n0, cy - 1.5 * u - 7, '1/4"', ext_from=cy - 1.5 * u, side='left')
    dv(s, tx0 + 1.0 * u, cy - 0.5 * u, cy + 0.5 * u, '1"')
    # callouts, each beside its part
    TX = re_ + 16
    call(s, (re_ - 3, cy), TX, cy + 2, ['3/4" 18-8 stainless threaded rod,', '3 threads past the nut'])
    call(s, (n0 + 0.5 * u, cy - 0.6 * u), TX, cy - 0.6 * u - 11, '3/4" heavy hex nut')
    call(s, (tx1 + wt / 2, cy - 1.3 * u), TX, cy - 1.3 * u - 14, '3" x 3" x 1/4" plate washer')
    call(s, (tx1, cy + hh - 10), TX, cy + hh - 8, 'Bearing face of the timber')
    call(s, (tx0 + 0.6 * u, cy + 0.5 * u), tx0 + 1.4 * u, cy + 1.1 * u, ['1" slot', 'for the rod'], anchor='start')
    s.t(tx0, cy + hh + 22, 'Washer and nut at each end. Rod grade, engineer to confirm.', size=4.6, fill=MUTED, italic=True, fam='serif')
    # end view
    ex = x + 560; ey = cy
    s.rect(ex - 1.5 * u, ey - 1.5 * u, 3 * u, 3 * u, sw=0.6, fill=TONE)
    hex_end(s, ex, ey, u)
    cl(s, ex - 1.9 * u, ey, ex + 1.9 * u, ey); cl(s, ex, ey - 1.9 * u, ex, ey + 1.9 * u)
    dim_h(s, ex - 1.5 * u, ex + 1.5 * u, ey - 1.5 * u - 9, '3"', ext_from=ey - 1.5 * u)
    dv(s, ex + 1.5 * u + 12, ey - 0.625 * u, ey + 0.625 * u, '1 1/4" flats', ext_from=ex + 0.62 * u)
    s.label(ex, ey + 1.9 * u + 9, 'End view', anchor='middle', size=3.8)

# ---------------------------------------------------------------- 2  interior post base, section and plan
def post_base14(s, X0, Y0, u=25.0, up=12.5):
    """As modelled in Debach-111826.ifc: a 4" round stub tenon 3/4" long into the subfloor. (2) TBS 8 x 240 toed in at
    45 deg, one from each of two opposite faces, staggered 1 1/2" in plan so they pass (Kayle 11.19.26: 2 total)."""
    pw = 9.5; ph = 9.0; sf = 0.75; bk = 6.0; ext = 2.0
    cx = X0 + 180
    P = lambda xx, z: (cx + xx * u, Y0 - z * u)        # inches from the post centre; inches above the top of the subfloor
    a, b = P(-pw / 2, ph), P(pw / 2, 0); s.rect(a[0], a[1], b[0] - a[0], b[1] - a[1], sw=0.9, fill='var(--sheet)')
    brk_h(s, a[0] - 4, b[0] + 4, a[1])
    s.t(cx, P(0, ph - 1.6)[1], 'INTERIOR POST', size=CS, fam='serif', anchor='middle')
    s.t(cx, P(0, ph - 1.6)[1] + LH, 'eastern white pine', size=CS, fam='serif', anchor='middle')
    a, b = P(-pw / 2 - ext, 0), P(pw / 2 + ext, -sf); s.rect(a[0], a[1], b[0] - a[0], b[1] - a[1], sw=0.55)
    for xa_, xb_ in ((-pw / 2 - ext, -2.0), (2.0, pw / 2 + ext)):     # the subfloor cut, hatched either side of the stub
        a, b = P(xa_, 0), P(xb_, -sf); hatch(s, a[0], a[1], b[0] - a[0], b[1] - a[1], step=3.0, sw=0.25)
    a, b = P(-pw / 2 - 0.5, -sf), P(pw / 2 + 0.5, -sf - bk); s.rect(a[0], a[1], b[0] - a[0], b[1] - a[1], sw=0.6)
    brk_h(s, a[0] - 4, b[0] + 4, b[1])
    s.t(cx, P(0, -sf - bk + 1.25)[1], 'SOLID LVL BLOCKING TO THE', size=4.6, fam='serif', anchor='middle')
    s.t(cx, P(0, -sf - bk + 1.25)[1] + LH, 'BUILT-UP POST BELOW, PER S-1.3', size=4.6, fam='serif', anchor='middle')
    a, b = P(-2, 0), P(2, -sf); s.rect(a[0], a[1], b[0] - a[0], b[1] - a[1], sw=0.8, dash='4 1.8')
    cl(s, cx, P(0, ph + 0.8)[1], cx, P(0, -sf - bk - 0.6)[1])
    # Kayle's cloud 11.19.26 (TF12): "2 screws total, not 4 ... no need for height off floor ... make the screw look real"
    L_ = 240 / 25.4; d = L_ * 0.7071; r2 = 0.7071
    inset = (2.6 * r2 + TBS_HEAD / 2 * r2) / 25.4       # the wafer's top corner stays inside the post's face
    H = {}
    for sg in (-1, 1):
        hx = sg * (pw / 2 - inset); hz_ = 2.5 - inset   # the axis meets the face 2 1/2" up, as modelled for the toe
        H[sg] = (hx, hz_)
    for sg in (1, -1):                                  # the far one first, so the near one reads in front
        hx, hz_ = H[sg]
        tbs_real(s, P(hx, hz_), P(hx - sg * d, hz_ - d), 240.0, ppmm=u / 25.4)
    emb = L_ - (H[1][1] + sf) / r2                      # along the screw, below the top of the blocking
    dim_h(s, P(-2, 0)[0], P(2, 0)[0], P(0, 0.6)[1], '4" dia', ext_from=P(0, 0)[1] - 1)
    h = P(pw / 2, 2.5)
    s.add(f'<path d="M{h[0]-16:.1f},{h[1]:.1f} A16,16 0 0 0 {h[0]-11.3:.1f},{h[1]+11.3:.1f}" fill="none" stroke="{INK}" stroke-width="0.35"/>')
    s.line(h[0] - 20, h[1], h[0], h[1], w=0.3, c=MUTED)
    s.t(h[0] - 21, h[1] + 9, '45°', size=4.4, fam='serif', anchor='end')
    # callouts
    TX = P(pw / 2 + ext, 0)[0] + 12
    hr = P(H[1][0] - 0.6, H[1][1] - 0.6)
    call(s, hr, TX, P(0, ph - 3.2)[1], ['(2) TBS 8 x 240 wafer head at 45°,', 'one from each of two opposite faces,', 'staggered 1 1/2" so they pass, about', f'{_ftin(round(emb * 4) / 4)} into the blocking'])

    q = P(pw / 2 + ext - 0.4, -sf * 0.3); call(s, q, TX + 6, q[1] - 14, '3/4" Advantech subfloor, S-3.2')
    q = P(2, -sf * 0.8); call(s, q, TX, q[1] + 2, ['4" round stub tenon, 3/4" long,', 'as modelled'])
    s.label(P(-pw / 2 - ext, 0)[0], P(0, -sf - bk)[1] + 22, 'Section through the post base', size=3.8)
    # plan at the base, at half the scale: the post cut just above the screw heads, looking down
    Q0 = (X0 + 600, Y0 - 3.0 * u)
    Q = lambda xx, yy: (Q0[0] + xx * up, Q0[1] + yy * up)
    a, b = Q(-pw / 2, -pw / 2), Q(pw / 2, pw / 2); s.rect(a[0], a[1], b[0] - a[0], b[1] - a[1], sw=0.9)
    c0 = Q(0, 0); s.add(f'<circle cx="{c0[0]:.1f}" cy="{c0[1]:.1f}" r="{2*up:.1f}" fill="none" stroke="{INK}" stroke-width="0.7" stroke-dasharray="3 1.5"/>')
    cl(s, *Q(-pw / 2 - 1.2, 0), *Q(pw / 2 + 1.2, 0)); cl(s, *Q(0, -pw / 2 - 1.2), *Q(0, pw / 2 + 1.2))
    offs = {-1: (-0.75,), 1: (0.75,)}
    for sg, ys in offs.items():
        for yy in ys: tbs_real(s, Q(H[sg][0], yy), Q(H[sg][0] - sg * d, yy), 240.0, ppmm=up / 25.4, fore=0.7071)
    yv = [Q(0, v)[1] for v in sorted(offs[-1] + offs[1])]
    xd = Q(pw / 2, 0)[0] + 12
    s.line(xd, yv[0], xd, yv[-1], w=0.35)
    for yy in yv: s.line(xd - 2, yy + 2, xd + 2, yy - 2, w=0.6); s.line(Q(pw / 2, 0)[0] + 2, yy, xd + 2, yy, w=0.3)
    s.t(xd + 4, (yv[0] + yv[-1]) / 2 + 1.8, '1 1/2"', size=4.6, fam='serif')
    s.label(Q(-pw / 2, 0)[0], Q(0, pw / 2)[1] + 16, 'Plan at the post base, 3" = 1\'-0"', size=3.8)
    for i, t_ in enumerate(['One screw from each of two opposite faces,', '1 1/2" apart in plan, so they pass.']):
        s.t(Q(-pw / 2, 0)[0], Q(0, pw / 2)[1] + 30 + i * 9, t_, size=4.6, fill=MUTED, italic=True, fam='serif')
    # the screw itself, at the section's scale, so the shop sees what goes in
    sx0, sy0 = Q(-pw / 2, 0)[0] + 70, Q(0, pw / 2)[1] + 74; ppm = u / 25.4; Lp = 240 * ppm
    tbs_real(s, (sx0, sy0), (sx0 + Lp, sy0), 240.0, ppmm=ppm, sw=0.5)
    dim_h(s, sx0, sx0 + Lp, sy0 - 18, '240 mm (9 7/16")', ext_from=sy0 - 11)
    s.t(sx0 - 8, sy0 + 2, '20 mm wafer head', size=4.4, fam='serif', anchor='end')
    for xx, t_ in ((sx0 + 0.33 * Lp, 'smooth shank'), (sx0 + 0.8 * Lp, '100 mm thread, 8 mm')):
        s.line(xx, sy0 + 5, xx, sy0 + 13, w=0.3); s.t(xx, sy0 + 21, t_, size=4.4, fam='serif', anchor='middle')
    s.label(Q(-pw / 2, 0)[0], sy0 + 40, 'Rothoblaas TBS 8 x 240, as drawn above', size=3.8)

# ---------------------------------------------------------------- 4  porch plate scarf
# Kayle's cloud 11.19.26 (TF17): "even these up some and show half as many screws bc they are driven in pairs across from
# each other". Two pairs in each blade, 3" apart, the same either side of the key; each pair is one screw from each
# side of the plate's centre line, so the elevation shows one per pair
SCARF_X = ((-116.1, 200.0), (-113.1, 200.0), (-106.5, 220.0), (-103.5, 220.0))
SCARF_TBS = [(x_, L_, yy) for x_, L_ in SCARF_X for yy in (-1.75, 1.75)]

def scarf14(s, X0, Y0, u=12.5):
    P = lambda xm, z: (X0 + (xm + 138.0) * u, Y0 - (z - 115.0) * u)
    xL, xR = -138.0, -82.0; top, bot = 115.0, 105.75
    def brk(x, ya, yb):
        a, b = P(x, ya), P(x, yb); m = (a[1] + b[1]) / 2
        s.add(f'<path d="M{a[0]:.1f},{a[1]:.1f} V{m-3:.1f} L{a[0]-4:.1f},{m-1:.1f} L{a[0]+4:.1f},{m+1:.1f} L{a[0]:.1f},{m+3:.1f} V{b[1]:.1f}" fill="none" stroke="{INK}" stroke-width="0.4"/>')
    for z in (top, bot):
        a, b = P(xL, z), P(xR, z); s.line(a[0], a[1], b[0], b[1], w=0.9)
    brk(xL, top, bot); brk(xR, top, bot)
    splay = [(-127.79, 115.0), (-127.79, 113.16), (-91.79, 107.59), (-91.79, 105.75)]
    s.add('<polyline points="' + ' '.join('%.1f,%.1f' % P(*p) for p in splay) + f'" fill="none" stroke="{INK}" stroke-width="0.9"/>')
    key = [(-110.83, 111.51), (-108.38, 111.01), (-108.75, 109.24), (-111.19, 109.74)]
    s.add(f'<path d="{poly_path(key, P)}" fill="{TONE}" stroke="{INK}" stroke-width="0.8"/>')
    for f in (0.33, 0.66):
        pa = (key[0][0] + f * (key[1][0] - key[0][0]), key[0][1] + f * (key[1][1] - key[0][1]))
        pb = (key[3][0] + f * (key[2][0] - key[3][0]), key[3][1] + f * (key[2][1] - key[3][1]))
        A, B_ = P(*pa), P(*pb); s.line(A[0], A[1], B_[0], B_[1], w=0.3, c=MUTED)
    s.t(P(-134, 0)[0], P(0, 108.2)[1], 'LEFT PLATE', size=4.6, fam='serif', fill=MUTED)
    s.t(P(-86, 0)[0], P(0, 112.0)[1], 'RIGHT PLATE', size=4.6, fam='serif', fill=MUTED, anchor='end')
    yd = P(0, top)[1] - 12
    dim_h(s, P(-127.79, 0)[0], P(-91.79, 0)[0], yd, '3\'-0" scarf', ext_from=P(0, top)[1] - 2)
    dv(s, P(-127.79, 0)[0] - 10, P(0, 115)[1], P(0, 113.16)[1], '1 13/16"', side='left', ext_from=P(-127.79, 0)[0])
    dv(s, P(-91.79, 0)[0] + 8, P(0, 107.59)[1], P(0, 105.75)[1], '1 13/16"', ext_from=P(-91.79, 0)[0])
    # Kayle's clouds 11.19.26 (TF14, TF17): "8 screws total, 4 into each blade from the top side". The lower blade is
    # only thick enough for a 3" bite in the 5" beside the key, so those four sit closer, staggered across the plate
    for xm, L_mm in SCARF_X:                         # one per pair: the pair's two screws are one behind the other here
        tbs_real(s, P(xm, top), P(xm, top - L_mm / 25.4), L_mm, ppmm=u / 25.4, sw=0.4)
    kc = _np14.mean(key, axis=0); kp = P(*kc)
    call(s, (kp[0] + 6, kp[1] - 4), kp[0] + 22, P(0, top)[1] + 14, ['(2) opposing oak wedges fill the key,', '2 1/2" x 1 13/16", through the plate'])
    sq = P(-116.1, top - 0.6); call(s, sq, P(-104, 0)[0], P(0, top)[1] - 40, ['(8) TBS 8 from the top, 4 into each blade, in pairs', 'one each side of the centre line, 3" apart:', '8 x 200 left of the key, 8 x 220 right of it, to confirm'])
    sp = P(-100, 108.85); call(s, sp, sp[0] + 14, P(0, bot)[1] + 16, 'Stop splayed scarf, 3\'-0", as cut in the model')
    # section A-A through the key
    Yp = P(0, bot)[1] + 50; w_ = 7.25
    Q = lambda xm, yy: (X0 + (xm + 138.0) * u, Yp + yy * u)
    a, b = Q(-128, 0), Q(-100, w_); s.rect(a[0], a[1], b[0] - a[0], b[1] - a[1], sw=0.8)
    for xm, L_mm, yy in SCARF_TBS:                    # the wafer heads, seen from above
        c_ = Q(xm, w_ / 2 + yy); r_ = 10 * u / 25.4
        s.add(f'<circle cx="{c_[0]:.1f}" cy="{c_[1]:.1f}" r="{r_:.2f}" fill="var(--sheet)" stroke="{INK}" stroke-width="0.5"/>')
        s.line(c_[0] - r_ * 0.45, c_[1], c_[0] + r_ * 0.45, c_[1], w=0.35); s.line(c_[0], c_[1] - r_ * 0.45, c_[0], c_[1] + r_ * 0.45, w=0.35)
    k0, k1 = -111.0, -108.5
    a, b = Q(k0, 0), Q(k1, w_); s.rect(a[0], a[1], b[0] - a[0], b[1] - a[1], sw=0.8, fill='var(--sheet)')
    c0, c1 = Q(k0 + 0.9, 0), Q(k1 - 0.9, w_); s.line(c0[0], c0[1] - 4, c1[0], c1[1] + 4, w=0.8)
    for (wx, wy, dy) in (((k0 + k1) / 2 - 0.55, -1.2, 1), ((k0 + k1) / 2 + 0.55, w_ + 1.2, -1)):
        q = Q(wx, wy); s.add(f'<path d="M{q[0]:.1f},{q[1]-dy*9:.1f} V{q[1]:.1f} M{q[0]-2:.1f},{q[1]-dy*3:.1f} L{q[0]:.1f},{q[1]:.1f} L{q[0]+2:.1f},{q[1]-dy*3:.1f}" fill="none" stroke="{INK}" stroke-width="0.5"/>')
    dim_h(s, Q(k0, 0)[0], Q(k1, 0)[0], Q(0, w_)[1] + 12, '2 1/2"', above=False, ext_from=Q(0, w_)[1] + 2, side='right')
    pc = Q(k1 - 0.2, w_ * 0.5)
    call(s, pc, Q(-100, 0)[0] + 10, pc[1] - 6, ['Wedges driven from opposite faces,', 'one each side. Taper to confirm.'])
    s.label(Q(-128, 0)[0], Q(0, w_)[1] + 26, 'Section A-A through the key, from above', size=3.8)
    s.t(P(-109.8, 0)[0] + 5, P(0, bot)[1] + 30, 'A', size=5.5, w=600)
    s.line(P(-109.8, 0)[0], P(0, top)[1] - 4, P(-109.8, 0)[0], P(0, bot)[1] + 24, w=0.35, dash='6 2')

# ---------------------------------------------------------------- 3  entry porch bracket at the wall
WALL_SH, WALL_ST = 0.625, 7.25            # Slick S-3.2 and the wall schedule: 5/8" CDX on 2x8 framing
def bracket14(s, X0, Y0, u=6.25):
    P = lambda xm, z: (X0 + (xm + 285.12) * u, Y0 - (z - 107.0) * u)
    B = json.load(open(_P.work('bracket_sec.json')))
    def fix(p): return [(-285.12 if (-286.3 < a < -285.4 and b > 102.9) else a, b) for a, b in p]
    xs0 = -285.12; xs1 = xs0 + WALL_SH; xi = xs1 + WALL_ST          # sheathing face, stud face, inside face of the studs
    zt, zb = 118.0, 26.0
    for xa, xb_, f in ((xs0, xs1, TONE), (xs1, xi, 'none')):
        a, b = P(xa, zt), P(xb_, zb); s.rect(a[0], a[1], b[0] - a[0], b[1] - a[1], sw=0.5, fill=f)
    for zz in (zt, zb):
        a, b = P(-286.5, zz), P(xi + 1.5, zz); brk_h(s, a[0], b[0], a[1], w=0.35)
    # Kayle's clouds 11.19.26 (TF17, "joinery?"): the tenons inside the post and the arm, dashed, from the model's own
    # solids: where the brace's section runs into the arm and the post, and the arm's end in the post's mortise
    from shapely.geometry import Polygon as _Pg, box as _bx
    from shapely.ops import unary_union as _uu
    G_ = {pn: _uu([_Pg(fix(p) if pn == '5983' else p).buffer(0) for p in B[pn] if len(p) != 37]) for pn in ('5414', '3633', '5983')}
    arm_t = G_['3633'].intersection(_bx(-292.37, 0, -280, 200))                   # the arm's tenon, in the post
    post_full = G_['5983'].union(arm_t)                                          # the post drawn whole over it
    def _draw(g, sw=0.8, dash=None, fill='var(--sheet)'):
        for gg in getattr(g, 'geoms', [g]):
            if gg.geom_type != 'Polygon' or gg.area < 0.05: continue
            ds = f' stroke-dasharray="{dash}"' if dash else ''
            s.add(f'<path d="{poly_path(list(gg.exterior.coords)[:-1], P)}" fill="{fill}" stroke="{INK}" stroke-width="{sw}"{ds}/>')
    _draw(G_['5414']); _draw(G_['3633']); _draw(post_full)
    tenons = [G_['5414'].intersection(G_['3633']), G_['5414'].intersection(G_['5983']), arm_t]
    for g in tenons: _draw(g, sw=0.55, dash='3 1.5', fill='none')
    for pn in ('7215', '9302', '9460'):
        p = B[pn][0]; s.add(f'<path d="{poly_path(p, P)}" fill="var(--sheet)" stroke="{INK}" stroke-width="0.6"/>'); xmark(s, p, P)
    for cx_, cz in ((-290.12, 52.2), (-290.12, 55.2), (-318.2, 100.0)):
        q = P(cx_, cz); s.add(f'<circle cx="{q[0]:.1f}" cy="{q[1]:.1f}" r="{0.5*u:.1f}" fill="{INK}"/>')
    zc = 105.0; RD = 0.75
    w0a, w0b = -300.62, -300.37; n0 = w0a - 0.734; e0 = n0 - 0.3
    # Kayle's cloud 11.19.26 (TF17): "recess this into the stud pack": the washer and nut in a pocket from the inside face
    RC = 1.375; w1a, w1b = xi - RC, xi - RC + 0.25; n1 = w1b + 0.734; e1 = n1 + 0.3
    a, b = P(xi - RC, zc + 1.75), P(xi, zc - 1.75); s.rect(a[0], a[1], b[0] - a[0], b[1] - a[1], sw=0.5, fill='var(--sheet)')
    for sg in (-1, 1):
        a, b = P(w0b, zc + sg * RD / 2), P(w1a, zc + sg * RD / 2); s.line(a[0], a[1], b[0], b[1], w=0.45, dash='2.5 1.2')
    for xa, xb_ in ((w0a, w0b), (w1a, w1b)):
        a, b = P(xa, zc + 1.5), P(xb_, zc - 1.5); s.rect(a[0], a[1], b[0] - a[0], b[1] - a[1], sw=0.3, fill=INK)
    for xa, xb_ in ((n0, w0a), (w1b, n1)):
        a, b = P(xa, zc + 0.72), P(xb_, zc - 0.72); s.rect(a[0], a[1], b[0] - a[0], b[1] - a[1], sw=0.45, fill='var(--sheet)')
    for xa, xb_ in ((e0, n0), (n1, e1)):
        a, b = P(xa, zc + RD / 2), P(xb_, zc - RD / 2); s.rect(a[0], a[1], b[0] - a[0], b[1] - a[1], sw=0.4, fill='var(--sheet)')
    a, b = P(e0 - 2, zc), P(e1 + 2, zc); s.line(a[0], a[1], b[0], b[1], w=0.25, c=MUTED, dash='8 2 1.5 2')
    rod_len = e1 - e0
    GZ = (40.0, 68.0, 80.0, 92.0); TL = 340
    tip = xi - TL / 25.4; emb = xs0 - tip
    for zz in GZ:
        a, b = P(xi, zz), P(tip, zz); tbs(s, a[0], a[1], b[0])
    yd = P(0, 32.15)[1] + 16
    def fr16(v): n = round(v * 16); w_, r = divmod(n, 16); from fractions import Fraction as F_; return (f'{w_}' if w_ else '') + (f' {F_(r, 16)}' if r else '') + '"'
    dim_h(s, P(tip, 0)[0], P(xs0, 0)[0], yd, fr16(emb).strip(), above=False, ext_from=P(0, 40)[1] + 3)
    dim_h(s, P(xs0, 0)[0], P(xi, 0)[0], yd, fr16(xi - xs0).strip(), above=False)
    # callouts beside their parts: inside the building to the right, the bracket's own parts to the left
    TX = P(xi + 3.2, 0)[0]
    q = P(xs0 + 0.3, 110.5); call(s, q, TX, q[1] - 6, '5/8" CDX sheathing, S-3.2')
    q = P(xs1 + 3.5, 117); call(s, q, TX, q[1] - 6, '2x8 wall framing, stud pack at the bracket')
    q = P(e1 - 0.15, zc); call(s, q, TX, q[1] + 22, ['3/4" 18-8 stainless threaded rod,', f'about {round(rod_len)}" long, through the wall'], elbow=True)
    q = P(n1 - 0.3, zc - 0.72); call(s, (q[0], q[1] + 1), TX, q[1] + 46, ['3" plate washer and heavy hex nut, recessed', '1 3/8" in a 3 1/2" pocket in the stud pack, to confirm'])
    # the joints, named as the sections name them
    def jt(key, fb):
        try:
            for it in json.load(open(ENG + 'ext_bent_E.ann.json'))['items']:
                t_ = ' '.join(it['lines'])
                if 'TENON' in t_.upper() and key in t_.upper(): return t_
        except Exception: pass
        return fb
    def two(t_):
        i_ = t_.upper().find('HOUSING,')
        return [t_[:i_ + 8], t_[i_ + 9:].strip()] if i_ > 0 else [t_]
    t57 = jt('(1) 1" OAK PEG', '1 1/2" x 4" tenon, 3/4" housing, (1) 1" oak peg')
    t59 = jt('(2) 1" OAK PEGS', '1 1/2" x 4" tenon, 3/4" housing, (2) 1" oak pegs')
    t105 = jt('1/2" HOUSING', '2" x 1 3/8" tenon, 1/2" housing')
    c57 = tenons[0].representative_point(); q = P(c57.x, c57.y); call(s, q, P(-330, 0)[0], q[1] + 60, ['Brace into the arm:'] + two(t57), anchor='end')
    q = P(-290.5, 51.0); call(s, q, P(-302, 0)[0], q[1] + 60, ['Brace into the post:'] + two(t59), anchor='end')
    c105 = arm_t.representative_point(); q = P(c105.x, c105.y - 2.0); call(s, q, TX, q[1] + 52, ['Arm into the post:'] + two(t105))
    q = P(xi, GZ[2]); call(s, q, TX, q[1] + 2, [f'4 groups of (2) TBS 8 x {TL} from inside,', f'{fr16(emb).strip()} into the bracket post'])
    q = P(-292.37 + 0.2, 34); call(s, q, P(-299, 0)[0], q[1] + 2, ['Bracket post, Douglas fir,', 'set against the sheathing'], anchor='end')
    q = P(-306.5, 80); call(s, q, P(-313, 0)[0], q[1] + 8, 'Bracket brace', anchor='end')
    q = P(-325.0, 101.5); call(s, q, P(-342, 0)[0], q[1] + 40, ['Bracket arm, 3" plate washer and', 'heavy hex nut in a pocket at the rod'], anchor='end')
    return rod_len, TL, emb

# ---------------------------------------------------------------- 5  porch post on the PSL beam, Timberlinx
def timberlinx14(s, X0, Y0, u=12.5):
    """From the model: 'TL B175' tube 17 1/2" long, about 1 1/16" dia, z 2.25 to 19.75; 'TL Anchor' cross pins 7/8" x 4",
    centres z 3.25 and 18.75, set at right angles; '1.5" HDPE Base' z 9.5 to 11; posts bottom at z 11. PSL 7 x 11 7/8" (S-1.3)."""
    P = lambda xx, z: (X0 + xx * u, Y0 - (z - 9.5) * u)     # xx: inches from the post centre; z: model inches
    pw = 7.25; bw = 7.0; zt_psl = 9.5; zb_psl = zt_psl - 11.875; hb = 11.0; ptop = 25.0
    a, b = P(-pw / 2, ptop), P(pw / 2, hb); s.rect(a[0], a[1], b[0] - a[0], b[1] - a[1], sw=0.9, fill='var(--sheet)')
    brk_h(s, a[0] - 4, b[0] + 4, a[1])
    a, b = P(-pw / 2, hb), P(pw / 2, zt_psl); s.rect(a[0], a[1], b[0] - a[0], b[1] - a[1], sw=0.6, fill=TONE)
    a, b = P(-bw / 2, zt_psl), P(bw / 2, zb_psl); s.rect(a[0], a[1], b[0] - a[0], b[1] - a[1], sw=0.9, fill='var(--sheet)')
    s.line(a[0], a[1], b[0], b[1], w=0.3, c=MUTED); s.line(a[0], b[1], b[0], a[1], w=0.3, c=MUTED)
    cl(s, P(0, 0)[0], P(0, ptop + 1)[1], P(0, 0)[0], P(0, zb_psl - 1)[1])
    r = 1.063 / 2; z0, z1 = 2.25, 19.75
    a, b = P(-r, z1), P(r, z0); s.rect(a[0], a[1], b[0] - a[0], b[1] - a[1], sw=0.8, dash='4 1.6', fill='none')
    pr = 0.875 / 2
    a, b = P(-2, 18.75 + pr), P(2, 18.75 - pr); s.rect(a[0], a[1], b[0] - a[0], b[1] - a[1], sw=0.8, dash='3 1.4', fill='var(--sheet)')
    c0 = P(0, 3.25); s.add(f'<circle cx="{c0[0]:.1f}" cy="{c0[1]:.1f}" r="{pr*u:.1f}" fill="var(--sheet)" stroke="{INK}" stroke-width="0.8" stroke-dasharray="3 1.4"/>')
    # dimensions down the left
    xl = P(-pw / 2, 0)[0] - 14; xl2 = xl - 30
    dv(s, xl, P(0, z1)[1], P(0, hb)[1], '8 3/4"', side='left', ext_from=P(-r, 0)[0] - 2)
    dv(s, xl, P(0, hb)[1], P(0, zt_psl)[1], '1 1/2"', side='left')
    dv(s, xl, P(0, zt_psl)[1], P(0, z0)[1], '7 1/4"', side='left', ext_from=P(-r, 0)[0] - 2)
    dv(s, xl2, P(0, z1)[1], P(0, z0)[1], '17 1/2" tube', side='left')
    xr = P(bw / 2, 0)[0] + 12
    dv(s, xr, P(0, 18.75)[1], P(0, hb)[1], '7 3/4"', ext_from=P(2, 0)[0] + 2)
    dv(s, xr, P(0, zt_psl)[1], P(0, 3.25)[1], '6 1/4"', ext_from=P(pr, 0)[0] + 2)
    dv(s, xr + 34, P(0, zt_psl)[1], P(0, zb_psl)[1], '11 7/8"', ext_from=P(bw / 2, 0)[0] + 2)
    # callouts
    TX = xr + 70
    s.t(P(0, 0)[0], P(0, ptop - 2.2)[1], 'PORCH POST', size=CS, fam='serif', anchor='middle')
    s.t(P(0, 0)[0], P(0, ptop - 2.2)[1] + LH, 'Douglas fir', size=CS, fam='serif', anchor='middle')
    q = P(2, 18.75); call(s, (q[0] - 2, q[1]), TX, q[1] - 4, ['Timberlinx cross pin, 7/8" x 4",', 'upper, in the post'])
    q = P(r, 14.5); call(s, q, TX, q[1] + 10, ['Timberlinx tube, TL B175 as modelled,', 'about 1 1/16" dia x 17 1/2" long'])
    q = P(pw / 2 - 0.4, 10.25); call(s, q, TX, q[1] + 4, ['1 1/2" HDPE base, the post\'s footprint,', 'as modelled'])
    q = P(pr * 0.7, 3.25 - pr * 0.7); call(s, q, TX, P(0, 1.2)[1], ['Timberlinx cross pin, 7/8" x 4", lower,', 'in the PSL, at 90° to the upper pin'])
    q = P(-bw / 2 + 1.2, zb_psl + 2); call(s, q, TX, P(0, zb_psl + 0.4)[1] + 8, '7 x 11 7/8" 2.2E PSL beam, per S-1.3')
    s.t(P(-bw / 2, 0)[0] - 60, P(0, zb_psl)[1] + 26, 'As modelled at the porch posts. B-1/P and A/B-1 stand on a 1 1/2" standoff and are screwed to the wall framing from inside.',
        size=4.6, fill=MUTED, italic=True, fam='serif')
