"""Step 2: read the frame and say what's in it, before drawing anything.

    python survey.py            (in the job folder, after extract_ifc.py)

Prints the pieces by name and species with their heights, the floors posts stand on, the grid, which
way the ridge runs, each bent and wall line (and any lone post left out of it), and what each install
step would hold. Writes job.json if there isn't one yet (a draft to review with Kayle); if there is,
reports against it, so you can edit job.json and run this again until the plan is right."""
import json, os, sys
from collections import Counter, defaultdict
sys.dont_write_bytecode = True                     # keep the skill folder clean
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.stdout.reconfigure(encoding='utf-8')
from frame import load, Frame, default_job

meta = json.load(open('model.json', encoding='utf-8'))
fresh = not os.path.exists('job.json')
if fresh:
    job, F = default_job(load('els.pkl'), meta, meta['file'])
    E = F.E
    json.dump(job, open('job.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
else:
    job = json.load(open('job.json', encoding='utf-8'))
    E = load('els.pkl', job.get('exclude_names', ())); F = Frame(E, job)

def ft(x): return f"{int(x // 12)}'-{x % 12:.1f}\""
if meta.get('unnumbered_timber'):
    print('! timbers with no production number, left out:\n    ' + '\n    '.join(
        meta.get('unnumbered_timber_detail') or [f'{n} x{c}' for n, c in meta['unnumbered_timber'].items()]))
print(f"{meta['file']}: {len(E)} numbered pieces ({meta['without_number']} unnumbered left out)"
      + (f"; excluded by name: {', '.join(job['exclude_names'])}" if job.get('exclude_names') else ''))

print('\nPIECES  name / species: count, bottom z range (model datum), production numbers')
by = defaultdict(list)
for e in E: by[(e['name'], e['mat'])].append(e)
for (n, m), L in sorted(by.items(), key=lambda kv: -len(kv[1])):
    z = [e['bb'][0][2] for e in L]; pns = sorted({str(e['pn']) for e in L}, key=lambda p: (len(p), p))
    show = ', '.join(pns) if len(pns) <= 14 else ', '.join(pns[:7]) + ' ... ' + ', '.join(pns[-3:])
    print(f"  {n:18} {m:12} {len(L):4}   z {ft(min(z))} to {ft(max(z))}   [{show}]")

print('\nSPECIES', dict(Counter(e['mat'] for e in E)), ' roles in the key:', job.get('species_roles') or 'none set')
print(f"\nPOSTS  {len(F.posts)} posts on {len(F.levels)} floor(s): " +
      '; '.join(f"floor {i + 1} at z {ft(z)} ({sum(1 for k in F.posts if F.post_level[k] == i)} posts, tops to {ft(F.level_top[i])})"
                for i, z in enumerate(F.levels)))
print(f"  the post plan shows the {len(F.base)} posts on the foundation")
print(f"\nGRID  ridge runs along {F.ridge.upper()}, so bents are numbered and walls lettered")
print('  X lines:', ', '.join(f"{F.XN[x]} {x:.1f}" for x in F.XL))
print('  Y lines:', ', '.join(f"{F.YN[y]} {y:.1f}" for y in sorted(F.YL, reverse=True)))
if F.grid_need > 2 and 'grid_min_posts' not in job:
    print(f"  a grid line takes {F.grid_need} posts here: two made lines crowd each other (grid_min_posts in job.json sets it)")

print('\nBENTS AND WALLS  (pieces in the plane that touch; a lone post is left out)')
for l in F.lines():
    pns = ' '.join(str(E[k]['pn']) for k in l['pieces'])
    drop = ('   left out: ' + ' '.join(f"{E[k]['pn']} ({E[k]['name']})" for k in l['dropped'])) if l['dropped'] else ''
    print(f"  {l['kind']:4} {l['name']:3} {len(l['pieces']):3} pieces: {pns[:150]}{' ...' if len(pns) > 150 else ''}{drop}")

steps, stray = F.steps()
print('\nSTEPS  (a piece goes to the first step whose rule it meets)')
for title, ks in steps:
    names = Counter(E[k]['name'] for k in ks)
    most = int(job.get('step_max', 110))
    flag = f'   <- over {most} new pieces: split it (x_range / y_range / z) or the numbers will not all fit' if len(ks) > most else ''
    print(f"  {title}: {len(ks)} pieces {dict(names)}{flag}")
if stray: print(f"  {len(stray)} pieces met no rule and went to the last step:", sorted({E[k]['name'] for k in stray}))
def reach(line, ax):
    """how much of the frame's width the posts on an outside grid line span, the other way"""
    on = [E[k]['c'][1 - ax] for k in F.base if abs(E[k]['c'][ax] - line) < 3]
    whole = [E[k]['c'][1 - ax] for k in F.base]
    return (max(on) - min(on)) / max(max(whole) - min(whole), 1) if on else 0
outside = [(x, 0) for x in (min(F.XL), max(F.XL))] + [(y, 1) for y in (min(F.YL), max(F.YL))] if F.XL and F.YL else []
if any(reach(at, ax) < 0.7 for at, ax in outside):       # an outside line that stops short: the footprint steps in
    print("\n! The posts make an L: one corner of the footprint is empty (a wing, or a porch around the house).\n"
          "  Drafted steps cut across the whole frame. Raise the main block bent by bent, then the wing by its own\n"
          "  bents (x_range / y_range rules), and give each run its own diagonal. See 'An L-shaped frame' in\n"
          "  references/job-json.md.")

el = job.get('elevations', [])
print(f"\nSHEETS  plan, {len(steps)} steps, {len(job.get('views', []))} complete views, {len(el)} elevation sheets: "
      + '; '.join(f"{e['kind']}s {', '.join(e['lines'])}" for e in el))
print('\n' + ('Wrote job.json (a draft). Review it with Kayle, edit, and run survey.py again.' if fresh
              else 'Reported against the existing job.json.'))
