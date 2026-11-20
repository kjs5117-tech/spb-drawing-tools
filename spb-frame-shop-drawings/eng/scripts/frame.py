"""What the frame is: posts and the floors they stand on, the grid, which way the ridge runs, the bents
and walls, and which install step each piece belongs to. Shared by survey.py (which drafts job.json)
and build_sheets.py (which draws it). Model inches, Z up; +Y is taken as north unless job.json says not."""
import json, math, pickle
import numpy as np

POST_WORDS = ('post', 'column')
NOT_POSTS = ('king', 'queen', 'crown', 'post base', 'strut')     # posts by name only, never a king post
ROOF_FIRST = ('rafter', 'king', 'queen', 'strut', 'collar', 'principal', 'valley', 'hip', 'top chord', 'web')
ROOF_LAST = ('ridge', 'purlin')
FOOTPRINT_WORDS = ('plate', 'chord', 'tie', 'beam', 'girder', 'sill', 'summer', 'header', 'girt')

def has(name, words):
    n = (name or '').lower()
    return any(w in n for w in words)

def load(path='els.pkl', exclude_names=()):
    import os
    if not os.path.exists(path):
        raise SystemExit(f'No {path} in this folder: run extract_ifc.py on the model first (from the job folder).')
    E = [e for e in pickle.load(open(path, 'rb')) if e['name'] not in exclude_names]
    for e in E:
        e['bb'] = (e['v'].min(0), e['v'].max(0)); e['c'] = (e['bb'][0] + e['bb'][1]) / 2
        e['d'] = e['bb'][1] - e['bb'][0]
    return E

def cluster(vals, tol):
    out = []
    for v in sorted(vals):
        if out and abs(v - out[-1][-1]) < tol: out[-1].append(v)
        else: out.append([v])
    return [float(np.mean(c)) for c in out]

def letters(i):
    s = ''
    i += 1
    while i: i, r = divmod(i - 1, 26); s = chr(65 + r) + s
    return s

def plural(name):
    n = (name or 'piece').lower()
    return n if n.endswith('s') else n + 's'

def and_list(words):
    words = list(dict.fromkeys(words))
    return words[0] if len(words) == 1 else ', '.join(words[:-1]) + ' and ' + words[-1]

def compass(azim):
    """where the camera stands, for a view's caption ('From the southwest.')"""
    names = ['east', 'northeast', 'north', 'northwest', 'west', 'southwest', 'south', 'southeast']
    return names[int(round((azim % 360) / 45)) % 8]

def looking(azim):
    return {'north': 'south', 'south': 'north', 'east': 'west', 'west': 'east'}.get(compass(azim), compass(azim + 180))


class Frame:
    def __init__(self, E, job):
        self.E, self.job = E, job
        self.part = {}                    # piece -> part name, for frames drawn on their own (a canopy)
        for p in job.get('parts', []):
            pns = {str(x) for x in p.get('pn', [])}
            lo, hi = p.get('pn_from'), p.get('pn_to')
            for k, e in enumerate(E):
                n = str(e['pn'])
                if n in pns or (lo is not None and n.isdigit() and lo <= int(n) <= hi): self.part[k] = p['name']
        names = job.get('post_names')
        upright = lambda e: e['d'][2] >= 1.5 * max(e['d'][0], e['d'][1])    # a "post" lying down isn't one
        self.posts = [k for k, e in enumerate(E) if upright(e) and (e['name'] in names if names else
                      has(e['name'], POST_WORDS) and not has(e['name'], NOT_POSTS))]
        if not self.posts: raise SystemExit('No posts found: set post_names in job.json to the post names in this model.')
        # floors the posts stand on: the lowest is the foundation; only those posts go on the post plan
        self.levels = cluster([E[k]['bb'][0][2] for k in self.posts], 18)
        self.post_level = {k: min(range(len(self.levels)), key=lambda i: abs(E[k]['bb'][0][2] - self.levels[i]))
                           for k in self.posts}
        self.level_top = [max(E[k]['bb'][1][2] for k in self.posts if self.post_level[k] == i)
                          for i in range(len(self.levels))]
        self.base = [k for k in self.posts if self.post_level[k] == 0]
        self.XL, self.YL = self.major(job.get('grid_tolerance', 3))
        self.ridge = job.get('ridge_axis') or self.ridge_axis()
        # bent lines (across the ridge) are numbered, wall lines (along it) lettered, both from the plan's top left
        if self.ridge == 'y':
            self.YN = {y: str(i + 1) for i, y in enumerate(sorted(self.YL, reverse=True))}
            self.XN = {x: letters(i) for i, x in enumerate(self.XL)}
        else:
            self.XN = {x: str(i + 1) for i, x in enumerate(self.XL)}
            self.YN = {y: letters(i) for i, y in enumerate(sorted(self.YL, reverse=True))}

    def major(self, tol):
        """grid lines (x lines, y lines): post centres within tol of each other share a line; a line needs two
        posts, or three or four when two would leave more than a dozen lines either way or put two lines within
        about a post width of each other (Kacin: small wall posts made lines 11.7" apart and staggered bubbles),
        so a house frame's one-off posts don't each get a bubble. grid_min_posts in job.json sets the number
        outright. Posts off these lines are located from the post centres table."""
        E = self.E
        def groups(vals):
            out = []
            for v in sorted(vals):
                if out and abs(v - out[-1][-1]) < tol: out[-1].append(v)
                else: out.append([v])
            return out
        gx, gy = groups([E[k]['c'][0] for k in self.base]), groups([E[k]['c'][1] for k in self.base])
        width = float(np.percentile([min(E[k]['d'][0], E[k]['d'][1]) for k in self.base], 90))   # the frame's posts, not the studs
        def kept(gs, n): return [float(np.mean(g)) for g in gs if len(g) >= n]
        def busy(ls): return len(ls) > 12 or any(b - a < 1.5 * width for a, b in zip(ls, ls[1:]))
        need = int(self.job.get('grid_min_posts', 2))
        if 'grid_min_posts' not in self.job:
            while (busy(kept(gx, need)) or busy(kept(gy, need))) and need < 4 and \
                    min(len(kept(gx, need + 1)), len(kept(gy, need + 1))) >= 2: need += 1
        self.grid_need = need
        return kept(gx, need), kept(gy, need)

    def on_grid(self, e, tol=3):
        near_x = bool(self.XL) and min(abs(x - e['c'][0]) for x in self.XL) < tol
        near_y = bool(self.YL) and min(abs(y - e['c'][1]) for y in self.YL) < tol
        return near_x and near_y

    # ---- orientation
    def ridge_axis(self):
        """the ridge runs across the rafters; with no rafters, along the longest run of plates / the long side"""
        sx = sy = 0.0
        for e in self.E:
            if has(e['name'], ('rafter',)) and not has(e['name'], ('valley', 'hip')):
                sx += e['d'][0]; sy += e['d'][1]
        if sx + sy > 0: return 'y' if sx > sy else 'x'
        for e in self.E:
            if has(e['name'], ('ridge', 'purlin', 'plate')):
                sx += e['d'][0]; sy += e['d'][1]
        if sx + sy > 0: return 'x' if sx > sy else 'y'
        V = np.concatenate([e['v'] for e in self.E])
        return 'y' if np.ptp(V[:, 1]) >= np.ptp(V[:, 0]) else 'x'

    def grid_of(self, e):
        return (self.XN[min(self.XL, key=lambda x: abs(x - e['c'][0]))] + '-' +
                self.YN[min(self.YL, key=lambda y: abs(y - e['c'][1]))])

    # ---- bents and walls
    def plane(self, axis, at, tol=8, thick=14):
        return [k for k, e in enumerate(self.E) if e['d'][axis] < thick and abs(e['c'][axis] - at) < tol]

    def joined(self, ks, gap=1.0):
        """pieces in one plane that touch each other; a post standing on its own is dropped
        (Kinter: the exterior wall posts on grid A sit in the bent lines but aren't part of the bents)"""
        parent = {k: k for k in ks}
        def find(k):
            while parent[k] != k: parent[k] = parent[parent[k]]; k = parent[k]
            return k
        for i, a in enumerate(ks):
            A = self.E[a]['bb']
            for b in ks[i + 1:]:
                B = self.E[b]['bb']
                if np.all(A[0] - gap <= B[1]) and np.all(B[0] - gap <= A[1]): parent[find(a)] = find(b)
        groups = {}
        for k in ks: groups.setdefault(find(k), []).append(k)
        keep = [k for g in groups.values() if len(g) > 1 for k in g]
        return sorted(keep), sorted(k for g in groups.values() if len(g) == 1 for k in g)

    def lines(self):
        """every bent and wall line: dict(kind, name, axis, at, pieces, dropped)"""
        out = []
        bent_axis = 1 if self.ridge == 'y' else 0
        for axis, L, N in ((1, self.YL, self.YN), (0, self.XL, self.XN)):
            kind = 'bent' if axis == bent_axis else 'wall'
            for at in L:
                keep, drop = self.joined(self.plane(axis, at))
                out.append(dict(kind=kind, name=N[at], axis=axis, at=at, pieces=keep, dropped=drop))
        # two lines a few inches apart can catch the same pieces: keep the fuller one
        out.sort(key=lambda d: -len(d['pieces']))
        kept = []
        for d in out:
            if any(d['kind'] == o['kind'] and d['pieces'] and set(d['pieces']) <= set(o['pieces']) for o in kept): continue
            kept.append(d)
        order = lambda d: (d['kind'] != 'bent', len(d['name']), d['name'])
        return sorted(kept, key=order)

    def view_azim(self, line, last):
        """bents are all seen from the same side, so left and right agree sheet to sheet; walls from the
        low side, except the last wall, seen from outside (Kinter: walls A, B looking east, wall C looking west)"""
        if line['axis'] == 1:                    # a constant-y plane: seen from the south, or the north
            return 90 if (line['kind'] == 'wall' and last) else -90
        return 0 if (line['kind'] == 'wall' and last) else 180

    # ---- install steps
    def steps(self):
        """[(title, [piece indexes])] from job.json; a piece goes to the first step whose rule it meets,
        anything no rule takes goes to the last step (and is reported)"""
        rules = self.job['steps']
        out = [[] for _ in rules]
        stray = []
        for k, e in enumerate(self.E):
            for i, r in enumerate(rules):
                if r.get('part') != self.part.get(k): continue        # a rule only takes its own part's pieces
                if self.meets(e, r): out[i].append(k); break
            else:
                out[-1].append(k); stray.append(k)
        return [(r['title'], ks) for r, ks in zip(rules, out)], stray

    @staticmethod
    def meets(e, r):
        if 'pn' in r: return str(e['pn']) in {str(p) for p in r['pn']}
        if r.get('skip_pn') and str(e['pn']) in {str(p) for p in r['skip_pn']}: return False   # left for a later step
        if r.get('names') and e['name'] not in r['names']: return False
        if r.get('skip_names') and e['name'] in r['skip_names']: return False
        if 'lying' in r and (e['d'][2] < max(e['d'][0], e['d'][1])) != bool(r['lying']): return False
        z = e['bb'][0][2]
        if 'z_max' in r and z > r['z_max']: return False
        if 'z_min' in r and z < r['z_min']: return False
        for ax, key in ((0, 'x_range'), (1, 'y_range')):
            if key in r and not (r[key][0] <= e['c'][ax] <= r[key][1]): return False
        return True

    def draft_steps(self):
        """sills first when cadwork calls them posts (flat "Post" pieces at the foundation, Kacin); then one step
        per floor of posts (posts, girts, plates, beams, braces... up to that floor's post tops), then the roof:
        rafters, king posts and struts first; ridge, purlins and anything left above last. A step too big for one
        sheet goes up a few bents at a time. Titles come from what actually lands in each step."""
        E = self.E
        roof1 = sorted({e['name'] for e in E if has(e['name'], ROOF_FIRST) and not has(e['name'], ('bottom chord',))
                        and not has(e['name'], ROOF_LAST)})
        roof2 = sorted({e['name'] for e in E if has(e['name'], ROOF_LAST)})
        steps = []
        flat = sorted({e['name'] for e in E if has(e['name'], POST_WORDS) and not has(e['name'], NOT_POSTS)
                       and e['d'][2] < max(e['d'][0], e['d'][1]) and e['bb'][0][2] < self.levels[0] + 12})
        if flat: steps.append(dict(names=flat, lying=True, z_max=round(self.levels[0] + 12, 1)))
        for top in self.level_top:
            r = dict(z_max=round(top + 1, 1))
            if roof1 + roof2: r['skip_names'] = roof1 + roof2
            steps.append(r)
        if roof1: steps.append(dict(names=roof1))
        steps.append(dict())                                   # the rest
        self.job['steps'] = [dict(r, title='') for r in steps]
        members, _ = self.steps()
        keep = []
        for r, (_, ks) in zip(steps, members):
            if not ks or ('z_max' in r and not r.get('lying') and len(ks) < 6 and len(steps) > 2): continue
            for part, (lo, hi) in self.split(ks, int(self.job.get('step_max', 110))):
                rr = dict(r)
                if lo is not None: rr['y_range' if self.ridge == 'y' else 'x_range'] = [round(lo, 1), round(hi, 1)]
                keep.append((rr, part))
        floors = len(self.level_top) > 1
        out = []
        level, top = 0, None
        for i, (r, ks) in enumerate(keep):
            if 'z_max' in r and not r.get('lying') and r['z_max'] != top: level, top = level + 1, r['z_max']
            lead = f'Level {level} · ' if floors and 'z_max' in r and not r.get('lying') else ''
            what = 'Sills' if r.get('lying') else and_list([plural(n) for n in self.names_in_order(ks)]).capitalize()
            rng = r.get('y_range') or r.get('x_range')
            if rng:                                  # name the part by the bents it raises
                b = self.bents_in(rng, 'y_range' in r, bay='z_max' in r)
                if b: what = b if 'z_max' in r else f'{what} · {b[0].lower()}{b[1:]}'
            out.append(dict(r, title=f'Step {i + 1} · {lead}{what}'))
        return out

    def bents_in(self, rng, along_y, bay=True):
        """'Bent 1', 'Bents 1 and 2', 'Bent 3 and the bay back to bent 2', 'Bents 3 to 5, back to bent 2'"""
        L, N = (self.YL, self.YN) if along_y else (self.XL, self.XN)
        inside = sorted((N[v] for v in L if rng[0] <= v <= rng[1]), key=lambda n: (len(n), n))
        if not inside: return ''
        names = inside[0] if len(inside) == 1 else \
                f'{inside[0]} and {inside[1]}' if len(inside) == 2 else f'{inside[0]} to {inside[-1]}'
        words = f"{'Bent' if len(inside) == 1 else 'Bents'} {names}"
        prev = str(int(inside[0]) - 1) if inside[0].isdigit() else ''
        if bay and prev in N.values():
            words += f' and the bay back to bent {prev}' if len(inside) == 1 else f', back to bent {prev}'
        return words

    def split(self, ks, most):
        """a step with more new pieces than one sheet can number goes up a few bents at a time, bent 1 first.
        Each part ends just past a bent line, so the girts, plates and braces that tie a bent back to the one
        before go up with it, never ahead of the posts they land on (Kacin: cutting at the widest gaps put 33
        pieces up before their posts). Returns [(pieces, (lo, hi) or (None, None))], ranges along the ridge."""
        if len(ks) <= most: return [(ks, (None, None))]
        ax = 1 if self.ridge == 'y' else 0
        L, N = (self.YL, self.YN) if ax == 1 else (self.XL, self.XN)
        bents = sorted(L, key=lambda v: int(N[v]))             # in the order they go up
        if len(bents) < 2: return [(ks, (None, None))]
        sgn = 1 if bents[-1] > bents[0] else -1                # which way the raising runs along the ridge
        cuts = [b + sgn * 12 for b in bents[:-1]]              # just past each bent line but the last
        slices = [[] for _ in bents]
        for k in ks: slices[sum(1 for c in cuts if (self.E[k]['c'][ax] - c) * sgn > 0)].append(k)
        groups, cur, first = [], [], 0                         # neighbouring bents share a step while they fit
        for i, sl in enumerate(slices):
            if cur and len(cur) + len(sl) > most: groups.append((first, i - 1, cur)); cur, first = [], i
            cur = cur + sl
        if cur: groups.append((first, len(slices) - 1, cur))
        out = []
        for a, b, part in groups:
            if not part: continue
            start = cuts[a - 1] if a > 0 else -sgn * 1e9
            end = cuts[b] if b < len(cuts) else sgn * 1e9
            out.append((part, tuple(sorted((start, end)))))
        return out

    def names_in_order(self, ks):
        """names in the order a crew puts them up: posts, sills, girts, plates, beams, braces, then the rest"""
        order = (('post', 'column'), ('sill',), ('girt',), ('plate',), ('beam', 'tie', 'chord', 'girder', 'summer'),
                 ('king', 'queen', 'strut'), ('rafter', 'principal', 'valley', 'hip'), ('ridge',), ('purlin',), ('brace',))
        def rank(n):
            for i, words in enumerate(order):
                if has(n, words): return i
            return 5.5
        return sorted({self.E[k]['name'] for k in ks}, key=lambda n: (rank(n), n))


def default_job(E, meta, ifc_name):
    """a first job.json for this model; survey.py writes it, Claude and Kayle adjust it"""
    stem = ifc_name.rsplit('.', 1)[0]
    import re                     # 'KacinFinal060223' -> 'Kacin', 'Driebelbies-Production092326' -> 'Driebelbies'
    word = (re.findall(r'[A-Z]?[a-z]+|[A-Z]+(?![a-z])', stem) or [stem])[0]
    job = dict(project=word.capitalize() + ' frame', set='Frame assembly drawings',
               model=f"{meta.get('file', ifc_name)}, " + (meta.get('system', '').split(' Build')[0].replace(' version', '').strip() or 'cadwork'),
               out=f'{word.capitalize()}_Frame_Assembly_Drawings.pdf',     # short: deep job folders hit Windows' path limit
               exclude_names=sorted({e['name'] for e in E if has(e['name'], ('cutting block',))}),
               species_roles={}, north='+Y', style='colour')
    E = [e for e in E if e['name'] not in job['exclude_names']]
    F = Frame(E, job)
    job['steps'] = F.draft_steps()
    # bent 1 goes up first (north when the ridge runs north-south, west when it runs east-west); the camera
    # stands at the end raised last, so each new bent is in front of the grey ones, not behind them (Kacin)
    by_bents = any('x_range' in r or 'y_range' in r for r in job['steps'])
    job['step_view'] = dict(azim=-55 if by_bents and F.ridge == 'x' else -125, elev=28)
    many = len(E) > 150                                  # past this, a whole-frame view can't hold every number
    job['views'] = [dict(title='Complete frame from the southwest', azim=-125, elev=28, labels=not many),
                    dict(title='Complete frame from the northeast', azim=55, elev=28, labels=not many)]
    roof = ROOF_FIRST + ROOF_LAST                        # a line holding only rafters is no bent or wall to draw
    lines = [l for l in F.lines() if len(l['pieces']) >= 3 and not all(has(E[k]['name'], roof) for k in l['pieces'])]
    bents = [l['name'] for l in lines if l['kind'] == 'bent']
    walls = [l['name'] for l in lines if l['kind'] == 'wall']
    job['elevations'] = [dict(kind='bent', lines=bents[i:i + 2]) for i in range(0, len(bents), 2)] + \
                        [dict(kind='wall', lines=walls[i:i + 2]) for i in range(0, len(walls), 2)]
    job['diagonals'] = 'auto'
    return job, F
