"""Kayle's fixes to a joint type (11.19.26 on: J3 a tenon, J11 and J49 birdsmouths, J39, J48...) were made on the
Nov 18 model's numbering. A model change renumbers the types (Dec 2: +4, from the new spline and corner joints), so
each fix is kept by what the type is, the key eng_joints2.families groups by: the timber, the cut, its pegs, how the
timber it goes into lies, screws, through. bind(fams) after families(); cur('J39') is that type's number now."""
NOV18 = {
    'J3': ('plate', 'seat', 1, 'upright', False, False),          # plate into post: the post's tenon up into it
    'J11': ('rafter', 'seat', 0, 'sloped', False, True),          # rafter into rafter: opposing birdsmouths
    'J16': ('brace', 'tenon', 2, 'upright', False, False),        # brace into post or bracket post: bypass tenons
    'J17': ('brace', 'seat', 0, 'upright', False, False),         # brace into post: 1/2" housing
    'J18': ('brace', 'seat', 0, 'upright', True, False),          # brace into post: no stocked TBS fits
    'J39': ('king post', 'seat', 0, 'sloped', False, True),       # king post into rafter: 1" deep milled housing
    'J48': ('ridge', 'seat', 0, 'upright', False, False),         # ridge into king post: diminished housing, locator
    'J49': ('fly rafter', 'seat', 0, 'sloped', False, True),      # fly rafter into fly rafter: opposing birdsmouths
}
_cur = {}
def bind(fams):
    by_key = {tuple(f['key']): f['id'] for f in fams if f.get('id')}
    _cur.clear(); _cur.update({old: by_key.get(k) for old, k in NOV18.items()})
    return dict(_cur)
def cur(old):
    """this model's number for the Nov 18 type `old` (None if the model no longer has it)"""
    return _cur.get(old, old) if _cur else old
