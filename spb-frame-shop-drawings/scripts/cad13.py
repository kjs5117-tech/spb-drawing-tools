"""v13 drafting look (Kayle 11.19.26, "fix all of these"): every word on a drawing in single stroke CAD capitals
(osifont, ISO 3098), commas in place of middle dots, x for sizes, the view title in the drafting manner, and the
scale given as it reads on the 24x36 sheet."""
import re
import matplotlib.text as mtext
from matplotlib import font_manager
import os
import os as _os, sys as _sys
_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import spbpaths as _P
_FD = _P.FONTS
# the lettering waits on Kayle's pick (11.19.26: "what does cad lettering look like before you make everything
# look like that"): KLETTER=cad (osifont), hand (Architects Daughter) or current (Hanken / Newsreader, as is)
LETTER = os.environ.get('KLETTER', 'current')
CAD, FONT = {'cad': ('osifont', _FD + 'osifont.ttf'), 'hand': ('Architects Daughter', _FD + 'ArchitectsDaughter-Regular.ttf')}.get(LETTER, (None, None))

def words(s, caps=True):
    """the house rules for drawing text: capitals, commas, x"""
    s = s.replace('×', 'x').replace('·', '·')
    s = re.sub(r'[ \t]*·[ \t]*', ', ', s)          # never across a line break (v14: it joined two lines of a note)
    return s.upper() if CAD and caps else s

def install(ep_section, ep_sheet):
    if FONT: font_manager.fontManager.addfont(FONT)
    _draw = mtext.Text.draw
    def draw(self, renderer):
        t = self.get_text()
        if t: self.set_text(words(t))
        if CAD: self.set_fontfamily(CAD); self.set_fontweight('normal'); self.set_fontstyle('normal')
        return _draw(self, renderer)
    mtext.Text.draw = draw
    ep_section.finish_section = finish_section

FULL = {'1/4" = 1\'-0"': '1/2" = 1\'-0"', '3/16" = 1\'-0"': '3/8" = 1\'-0"', '1/8" = 1\'-0"': '1/4" = 1\'-0"',
        '3/32" = 1\'-0"': '3/16" = 1\'-0"', '1/2" = 1\'-0"': '1" = 1\'-0"', '3/4" = 1\'-0"': '1 1/2" = 1\'-0"',
        '1" = 1\'-0"': '2" = 1\'-0"', '1 1/2" = 1\'-0"': '3" = 1\'-0"', '3" = 1\'-0"': '6" = 1\'-0"'}
def full(sname): return FULL.get(sname, sname)

TITLES = {'Section at bent P': 'Section at the south porch frame', 'Section at wall A': 'Section at the west porch frame',
          'Section at wall C': 'Section at the ridge, grid C', 'Section at bent G': 'Section at the south gable', 'Section at wall EG': 'Entry porch, front elevation'}

def view_title(pp, cx, ty, head, sname, sim=''):
    """the view's title in the drafting manner: the name, a heavy and a light rule under it, the scale below"""
    from ep_sheet import INK, SERIF
    size = 22
    head = TITLES.get(head, head)        # the sheet's own name for the view, so the rules under it fit the words
    w = len(head) * size * 0.5 / 72 * 0.92
    pp.text(cx, ty, head, size=size, ha='center', va='baseline', **({} if CAD else dict(family=SERIF)))
    pp.ax.plot([cx - w / 2 - 0.1, cx + w / 2 + 0.1], [ty - 0.1, ty - 0.1], color=INK, lw=1.6, solid_capstyle='butt')
    pp.ax.plot([cx - w / 2 - 0.1, cx + w / 2 + 0.1], [ty - 0.15, ty - 0.15], color=INK, lw=0.5, solid_capstyle='butt')
    sub = f"Scale: {full(sname)}" + (f", {sim}" if sim else '')
    pp.text(cx, ty - 0.42, sub, size=11, ha='center', va='baseline')

def finish_section(pp, l, group, gy, look, sname, box):
    from ep_sheet import INK, SERIF
    bx0, by0, bx1, by1 = box
    names = [g['title'].split()[-1] for g in group[1:]]
    kind = 'bent' if l['kind'] == 'bent' else 'wall'
    head = 'Section along the ridge' if l['kind'] == 'ridge' else f"Section at {l['kind']} {l['name']}"
    sim = f"{kind}{'s' if len(names) > 1 else ''} {', '.join(names)} similar" if names else ''
    view_title(pp, (bx0 + bx1) / 2, gy - 0.78, head, sname, sim)
    title = head + (f" ({', '.join(g['kind'] + ' ' + g['name'] for g in group[1:])} similar)" if names else '')
    return pp, dict(title=title, note=f'Looking {look}', scale=full(sname))
