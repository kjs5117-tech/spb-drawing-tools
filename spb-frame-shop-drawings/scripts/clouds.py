"""list the clouds Kayle left in the editor: python3 clouds.py edits.json [sheet]"""
import json, sys
E = json.load(open(sys.argv[1])); E = E if isinstance(E, list) else list(E.values())
sh = sys.argv[2] if len(sys.argv) > 2 else None
for e in sorted(E, key=lambda e: (e.get('sheet', ''), (e.get('item') or {}).get('n', 0))):
    it = e.get('item') or {}
    if it.get('kind') != 'cloud' or e.get('deleted') or (sh and e.get('sheet') != sh): continue
    print(f"{e['sheet']}  #{it.get('n')}  {it.get('status')}  box={[round(v) for v in it['box']]}  {it.get('note', '')!r}  id={e['id']}")
