"""Kayle 11.18.26: screws into the rafter tails go straight down into the plates, not angled toward the housing."""
import numpy as np, eng_screws
from frame import has
MM = eng_screws.MM; EMBED = eng_screws.EMBED
_orig = eng_screws.Placer._place
def _place(self, pl, placed):
    host = pl.get('host')
    if host is not None and has(self.E[host]['name'], ('rafter',)):
        a = np.asarray(pl['dir'], float); a /= np.linalg.norm(a)
        o = np.asarray(pl['c'], float) + a * (pl['len'] / 2)
        d = np.array([0.0, 0.0, -1.0])
        r = self.fits(host, o, d)
        if r and (has(self.E[r[2]]['name'], ('plate',)) or has(self.E[host]['name'], ('deco rafter tail',))):
            mm, h0, k2, t_in, t_out = r
            head = o + d * h0
            if not placed or self.clear_of(head, head + d * mm * MM, placed):
                return dict(ok=True, head=head, tip=head + d * mm * MM, dir=d, mm=mm, into=k2, host=host,
                            tilt=int(round(np.degrees(np.arccos(max(-1, min(1, a @ d)))))), embed=mm * MM - (t_in - h0), plumb=True)
    return _orig(self, pl, placed)
eng_screws.Placer._place = _place

# Kayle 11.18.26: "The toed screws should also be on a shallower angle not so close to running out the bottom."
# Screws toed down from the top of a joist into the timber it frames into go in as flat as they will fit (tilted
# 60 deg off plumb at most, 45 at least), toward the joist's nearer end, so they cross into the girt well up from the
# joist's bottom face instead of running down its end.
import math
_p2 = eng_screws.Placer._place
def _place_toe(self, pl, placed):
    host = pl.get('host')
    if host is None or 'dir' not in pl: return _p2(self, pl, placed)   # a plug with no timber round it (Dec 2 export)
    a = np.asarray(pl['dir'], float); a /= np.linalg.norm(a)
    if has(self.E[host]['name'], ('joist',)) and abs(a[2]) > 0.9:
        import pickle
        o = np.asarray(pl['c'], float) + a * (pl['len'] / 2)
        v = np.asarray(self.E[host]['v'], float); c = v.mean(0)
        L = v[np.argmax(np.linalg.norm(v[:, :2] - c[:2], axis=1))][:2] - c[:2]
        ax = np.r_[L / np.linalg.norm(L), 0.0]
        if abs(ax[0]) > abs(ax[1]): ax = np.array([np.sign(ax[0]), 0.0, 0.0])
        else: ax = np.array([0.0, np.sign(ax[1]), 0.0])
        h = ax if (o - c) @ ax > 0 else -ax                  # toward the nearer end of the joist
        for tilt in range(60, 40, -5):
            t = math.radians(tilt)
            d = a * math.cos(t) + h * math.sin(t)
            r = self.fits(host, o, d)
            if not r: continue
            mm, h0, k2, t_in, t_out = r
            if placed and not self.clear_of(o + d * h0, o + d * (h0 + mm * MM), placed): continue
            head = o + d * h0
            return dict(ok=True, head=head, tip=head + d * mm * MM, dir=d, mm=mm, into=k2, host=host,
                        tilt=tilt, embed=mm * MM - (t_in - h0), toe=True)
    return _p2(self, pl, placed)
eng_screws.Placer._place = _place_toe
