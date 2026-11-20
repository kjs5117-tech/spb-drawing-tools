"""Gather the editor's saved edits (ArtifactData list with out_dir writes one JSON a document) into one edits.json
    python3 edits_collect.py <out_dir>/edits <edits.json>"""
import sys, os, json, glob
docs = []
for f in sorted(glob.glob(os.path.join(sys.argv[1], '*.json'))):
    d = json.load(open(f)); d = d.get('data', d) if isinstance(d, dict) and 'id' not in d else d
    if isinstance(d, dict) and d.get('id'): docs.append(d)
json.dump(docs, open(sys.argv[2], 'w'), indent=1)
print(len(docs), 'edits:', sum(1 for d in docs if d.get('deleted')), 'deleted,', sum(1 for d in docs if d.get('added')), 'added')
