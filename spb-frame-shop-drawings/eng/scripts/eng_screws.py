"""Rothoblaas TBS screws under the oak plugs, placed the way the shop drives them (Kayle, 2026-10-27):

- one screw under every plug, its head at the bottom of the plug's counterbore
- straight in (square to the face it starts in) where that works; where it would come out the side of its own
  timber, or miss the next one, tilted as little as it takes
- at least 3" into the timber it fastens (the one it enters when it leaves its own), and the tip kept inside it
- the shortest stocked length that does it: 140, 240, 300, 340 or 440 mm; a joint can mix lengths

Every line is traced through the model's solids (ray against triangles), the screw's centre and four lines round
it at its radius plus a little, so a screw that would graze out of a face is not taken."""
import math
import numpy as np

STOCK_MM = (140, 240, 340, 440)    # Debach, Kayle 11.18.26: 8 mm x 140, 240, 340, 440
MM = 1 / 25.4
EMBED = 3.0                      # inches into the timber it fastens
DIA_MM, HEAD_MM = 8, 19         # SP&B uses TBS 8 mm (Kayle, 2026-10-27); its wafer head is 19 mm across
RING = 0.26                      # the four lines round the centre, this far out: radius 0.16 in + clearance
GAP = 0.35                       # a joint's tolerance gap the screw may cross between the two timbers
TIP_COVER = 0.25                 # the tip stays this far inside the far face
BORE = 1.75                      # how deep under the plug the counterbore's bottom may lie
CLASH = DIA_MM * MM + 0.15       # two screws' centre lines closer than this would hit

def ray_hits(tris, o, d):
    """distances t > 0 where o + t d crosses a mesh's triangles"""
    v0 = tris[:, 0]; e1 = tris[:, 1] - v0; e2 = tris[:, 2] - v0
    p = np.cross(d, e2)
    det = np.einsum('ij,ij->i', e1, p)
    ok = np.abs(det) > 1e-12
    inv = np.zeros_like(det); inv[ok] = 1.0 / det[ok]
    s = o - v0
    u = np.einsum('ij,ij->i', s, p) * inv
    q = np.cross(s, e1)
    v = (q @ d) * inv
    t = np.einsum('ij,ij->i', e2, q) * inv
    hit = ok & (u >= -1e-9) & (v >= -1e-9) & (u + v <= 1 + 1e-9) & (t > 1e-6)
    out = []
    for x in np.sort(t[hit]):
        if not out or x - out[-1] > 1e-4: out.append(float(x))
    return out

def inside_runs(ts):
    """the stretches of a ray inside a closed solid, from where it crosses it (an odd count: it starts inside)"""
    pts = ([0.0] if len(ts) % 2 else []) + list(ts)
    return [(a, b) for a, b in zip(pts[0::2], pts[1::2])]

def perp_basis(a):
    h = np.array([1.0, 0, 0]) if abs(a[0]) < 0.9 else np.array([0, 1.0, 0])
    u = np.cross(a, h); u /= np.linalg.norm(u)
    return u, np.cross(a, u)

class Placer:
    def __init__(self, E):
        self.E = E
        self.tris = [e['v'][e['f']] for e in E]
        self.bb = [(np.asarray(e['bb'][0]), np.asarray(e['bb'][1])) for e in E]

    def near(self, o, d, L):
        lo, hi = np.minimum(o, o + d * L) - 1.0, np.maximum(o, o + d * L) + 1.0
        return [k for k, (b0, b1) in enumerate(self.bb) if np.all(hi > b0) and np.all(lo < b1)]

    def runs(self, k, o, d):
        return inside_runs(ray_hits(self.tris[k], o, d))

    def trace(self, host, o, d):
        """along one line: (t where the host's material starts, t where it ends, the next timber, its runs start/end)"""
        L = max(STOCK_MM) * MM + 1.0
        ks = self.near(o, d, L)
        if host not in ks: return None
        hr = [r for r in self.runs(host, o, d) if r[0] <= BORE]
        if not hr: return None
        h0, h1 = hr[0]
        best = None
        for k in ks:
            if k == host: continue
            for a, b in self.runs(k, o, d):
                if h1 - 0.1 <= a <= h1 + GAP and (best is None or a < best[1]):
                    best = (k, a, b)
        if best is None: return None
        return h0, h1, best

    def fits(self, host, o, d):
        """the shortest stocked screw along d from o, or None: (length mm, start t, into timber, t in, t out)"""
        tr = self.trace(host, o, d)
        if tr is None: return None
        h0, h1, (k2, t_in, t_out) = tr
        need = t_in + EMBED - h0
        for mm in STOCK_MM:
            L = mm * MM
            if L < need - 1e-6: continue
            if h0 + L > t_out - TIP_COVER: return None
            # the four lines round the centre stay in the two timbers too (a little gap at the joint allowed)
            u, w = perp_basis(d)
            for off in (u, -u, w, -w):
                o2 = o + off * RING
                cover = sorted(self.runs(host, o2, d) + self.runs(k2, o2, d))
                t, missed = h0 + 0.2, 0.0
                for a, b in cover:
                    if b <= t: continue
                    if a > t: missed += min(a, h0 + L) - t
                    t = max(t, b)
                    if t >= h0 + L: break
                if t < h0 + L: missed += h0 + L - t
                if missed > GAP + 0.1: return None
            return mm, h0, k2, t_in, t_out
        return None

    def clear_of(self, head, tip, placed):
        mid, half = (head + tip) / 2, np.linalg.norm(tip - head) / 2
        for s in placed:
            h2, t2 = s['head'], s['tip']
            if np.linalg.norm((h2 + t2) / 2 - mid) > half + np.linalg.norm(t2 - h2) / 2 + 1.0: continue
            if seg_gap(head, tip, h2, t2) < CLASH: return False
        return True

    def at(self, pl, d):
        """the shortest stocked screw from under a plug along d, or None"""
        a = np.asarray(pl['dir'], float); a /= np.linalg.norm(a)
        o = np.asarray(pl['c'], float) + a * (pl['len'] / 2)
        r = self.fits(pl['host'], o, d)
        if not r: return None
        mm, h0, k2, t_in, t_out = r
        head = o + d * h0
        return dict(ok=True, head=head, tip=head + d * mm * MM, dir=d, mm=mm, into=k2, host=pl['host'],
                    tilt=None, embed=mm * MM - (t_in - h0))

    def place_pair(self, p1, p2, placed=()):
        """two screws driven at each other from opposite sides: tilted opposite ways in the upright plane through
        them, one up and one down, by the least equal angle that lets them pass"""
        z = np.array([0, 0, 1.0])
        a1, a2 = (np.asarray(p['dir'], float) / np.linalg.norm(p['dir']) for p in (p1, p2))
        for tilt in range(5, 35, 5):
            t = math.radians(tilt)
            for sg in (1, -1):
                d1 = a1 * math.cos(t) + z * math.sin(t) * sg
                d2 = a2 * math.cos(t) - z * math.sin(t) * sg
                s1, s2 = self.at(p1, d1), self.at(p2, d2)
                if not s1 or not s2: continue
                if seg_gap(s1['head'], s1['tip'], s2['head'], s2['tip']) < CLASH: continue
                if placed and not (self.clear_of(s1['head'], s1['tip'], placed) and
                                   self.clear_of(s2['head'], s2['tip'], placed)): continue
                s1['tilt'] = s2['tilt'] = tilt
                return s1, s2
        return None

    def place(self, pl, placed=()):
        """a screw for one plug: dict(head, tip, dir, mm, into, tilt, embed) or dict(ok=False); it keeps clear of
        the screws already placed, except one Kayle wants straight in, which is placed and flagged if it can't"""
        s = self._place(pl, placed)
        if not s['ok'] and pl.get('straight') and placed:
            s = self._place(pl, ())
            if s['ok']: s['clash'] = True
        return s

    def _place(self, pl, placed):
        host = pl.get('host')
        if host is None: return dict(ok=False, why='no timber round the plug')
        a = np.asarray(pl['dir'], float); a /= np.linalg.norm(a)
        o = np.asarray(pl['c'], float) + a * (pl['len'] / 2)
        u, w = perp_basis(a)
        for tilt in ((0,) if pl.get('straight') else range(0, 65, 5)):
            found = []
            for k in range(1 if tilt == 0 else 24):
                phi = math.radians(15 * k)
                d = a * math.cos(math.radians(tilt)) + (u * math.cos(phi) + w * math.sin(phi)) * math.sin(math.radians(tilt))
                r = self.fits(host, o, d)
                if r:
                    mm, h0, k2, t_in, t_out = r
                    if placed and not self.clear_of(o + d * h0, o + d * (h0 + mm * MM), placed): continue
                    found.append((mm * MM - (t_in + EMBED - h0), mm, d, h0, k2, t_in))
            if found:
                waste, mm, d, h0, k2, t_in = min(found, key=lambda f: f[0])
                head = o + d * h0
                return dict(ok=True, head=head, tip=head + d * mm * MM, dir=d, mm=mm, into=k2, host=host,
                            tilt=tilt, embed=mm * MM - (t_in - h0))
        return dict(ok=False, why='no stocked length reaches 3" without coming out', host=host)

def facing_pairs(plugs):
    """strut-foot plugs that face each other across a king post, on one line: [(i, j)]"""
    feet = [n for n, pl in enumerate(plugs) if pl.get('foot') and not pl.get('twin')]
    pairs, taken = [], set()
    for i in feet:
        for j in feet:
            if j <= i or i in taken or j in taken: continue
            a, b = np.asarray(plugs[i]['dir']), np.asarray(plugs[j]['dir'])
            if a @ b > -0.99: continue
            off = np.asarray(plugs[j]['c']) - np.asarray(plugs[i]['c'])
            if np.linalg.norm(off - (off @ a) * a) > 0.5 or off @ a <= 0: continue
            pairs.append((i, j)); taken |= {i, j}
    return pairs

def foot_plugs(E, JS, P):
    """the plugs at the struts' feet: oak pieces through no joint, sunk in a counterbore in a strut, over a screw
    straight into the king post (Kayle, 2026-10-27: "the struts plug is also covered a rothoblaas screw straight
    into the kingpost"). They come off the pegs and join the plugs."""
    used = {id(p['peg']) for j in JS.joints for p in j['pegs']}
    out, gone = [], set()
    for p in list(JS.pegs):
        if id(p) in used: continue
        c = np.asarray(p['c'], float); a = np.asarray(p['axis'], float); a = a / np.linalg.norm(a)
        for d in (a, -a):
            seq = sorted((max(r0, 0.0), r1, k) for k in P.near(c, d, 24) for r0, r1 in P.runs(k, c, d) if r1 > 0)
            if len(seq) < 2 or E[seq[0][2]]['name'].lower() != 'strut': continue
            if abs(seq[0][0] - p['len'] / 2) > 0.3 or seq[1][0] - seq[0][1] > GAP: continue
            out.append(dict(c=c, axis=d, len=p['len'], dia=p['dia'], name=p.get('name'), mat=p.get('mat'), dir=d,
                            host=seq[0][2], straight=True, foot=True))
            gone.add(id(p))
            break
    JS.pegs[:] = [q for q in JS.pegs if id(q) not in gone]
    return out

def place_all(E, JS):
    """a screw under every plug (pl['tbs']), each tied to its joint (j['tbs']); returns the list. Placed one at a
    time, the ones Kayle wants straight in first, each keeping clear of those already in."""
    P = Placer(E)
    JS.plugs.extend(foot_plugs(E, JS, P))
    for n, pl in enumerate(JS.plugs):                  # a plug modelled twice, one on the other, is one plug
        pl['twin'] = any(np.linalg.norm(np.asarray(pl['c']) - np.asarray(q['c'])) < 0.05 for q in JS.plugs[:n])
    out = [None] * len(JS.plugs)
    placed = []
    for j in JS.joints: j['tbs'] = []
    done = {}
    for i, j in facing_pairs(JS.plugs):                # the struts' screws meeting in a king post: angled past
        r = P.place_pair(JS.plugs[i], JS.plugs[j], placed)
        if r:
            done[i], done[j] = r
            placed += list(r)
    order = sorted(range(len(JS.plugs)), key=lambda n: (not JS.plugs[n].get('straight'), n))
    for n in order:
        pl = JS.plugs[n]
        if pl.get('twin'):
            s = dict(ok=False, why='modelled twice', twin=True, host=pl.get('host'), plug=n)
            pl['tbs'] = s; out[n] = s
            continue
        s = done.get(n) or P.place(pl, placed)
        if s['ok'] and n not in done: placed.append(s)
        s['plug'] = n
        pl['tbs'] = s
        out[n] = s
        if not s['ok']: continue
        pair = {s['host'], s['into']}
        js = [j for j in JS.joints if {j['A'], j['B']} == pair]
        if js:
            j = min(js, key=lambda j: np.linalg.norm(np.asarray(j['at']) - s['head']))
        else:                                     # a screw where the reader found no joint: a screwed one
            j = dict(A=s['into'], B=s['host'], kind='screwed', face=None, depth=0.0, housing=0.0, thick=0.0, width=0.0,
                     thru=False, box=None, tenon=None, screws=[], others=[], pegs=[], spacing=[], normal=-s['dir'],
                     at=s['head'], face_pt=s['head'], tbs=[])
            JS.joints.append(j)
        j['tbs'].append(s)
        if pl.get('joint') is None:               # the plug the reader couldn't tie to a joint now counts there
            j['screws'].append(pl); pl['joint'] = JS.joints.index(j)
    return out

def seg_gap(p1, q1, p2, q2):
    """the closest two segments come"""
    d1, d2, r = q1 - p1, q2 - p2, p1 - p2
    a, e, f = d1 @ d1, d2 @ d2, d2 @ r
    c, b = d1 @ r, d1 @ d2
    den = a * e - b * b
    s = np.clip((b * f - c * e) / den, 0, 1) if den > 1e-12 else 0.0
    t = (b * s + f) / e
    if t < 0: t, s = 0.0, np.clip(-c / a, 0, 1)
    elif t > 1: t, s = 1.0, np.clip((b - c) / a, 0, 1)
    return float(np.linalg.norm(p1 + d1 * s - (p2 + d2 * t)))

def clashes(screws, tol=None):
    """pairs of placed screws that would hit each other"""
    tol = tol or CLASH
    ok = [s for s in screws if s['ok']]
    out = []
    for i in range(len(ok)):
        for j in range(i + 1, len(ok)):
            a, b = ok[i], ok[j]
            if seg_gap(np.asarray(a['head']), np.asarray(a['tip']), np.asarray(b['head']), np.asarray(b['tip'])) < tol:
                out.append((a, b))
    return out

def tbs_text(j, long=True):
    """'(4) TBS 240' or '(2) TBS 240, (2) TBS 300' (long) / '4 × 240' (short)"""
    from collections import Counter
    c = Counter(s['mm'] for s in j.get('tbs', []))
    if not c: return ''
    if long: return ', '.join(f"({n}) TBS {mm}" for mm, n in sorted(c.items()))
    return ', '.join(f"{n} × {mm}" for mm, n in sorted(c.items()))
