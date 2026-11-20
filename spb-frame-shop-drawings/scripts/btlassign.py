import pickle,csv,numpy as np,collections
__file__=__import__('os').path.abspath(__file__); exec(open(__import__('os').path.dirname(__file__)+'/btlcmp.py').read().split("c=collections.Counter()")[0])
J=[]
for r in rows:
    if r['state'].startswith('already'):
        ten=r['intruding_member']; rec=r['member_b'] if ten==r['member_a'] else r['member_a']; J.append(('cut',ten,rec,[float(r[k]) for k in('x_in','y_in','z_in')],''))
for r in mm: J.append(('miss',r['tenon_timber'],r['into'],[float(r[k]) for k in('x_in','y_in','z_in')],r['shoulder']))
byrec=collections.defaultdict(list); seen=set(); misspairs={(j[1],j[2]) for j in J if j[0]=='miss'}
for j in J:
    if (j[0],j[1],j[2]) in seen: continue
    if j[0]=='cut' and (j[1],j[2]) in misspairs: continue
    seen.add((j[0],j[1],j[2])); byrec[j[2]].append(j)
out=collections.Counter(); lst=collections.defaultdict(list)
for rec,js in byrec.items():
    rp=byid.get(gid(rec))
    cands=[]
    for j in js:
        tp=byid.get(gid(j[1]))
        if rp is None or tp is None: out[(j[0],'not in btl')]+=1; lst[(j[0],'not in btl')].append(j[1]+' > '+rec); continue
        T=tenons_of(tp,j[3])
        if not T: out[(j[0],'no tenon')]+=1; lst[(j[0],'no tenon')].append(j[1]+' > '+rec); continue
        tc={q.get('comment') for q in T}; xl=local(rp,j[3])[0]
        for mi,q in enumerate(rp['procs']):
            if q['name'] in('Mortise','Housing mortise','Dovetail dado') and q.get('comment') in tc:
                d=abs(q['P'].get('P01',0)/2540.-xl)
                if d<8: cands.append((d,id(j),mi,j))
        cands.append((99,id(j),None,j))
    used_j=set(); used_m=set()
    for d,jid,mi,j in sorted(cands,key=lambda c:c[0]):
        if jid in used_j: continue
        if mi is not None and mi in used_m: continue
        used_j.add(jid)
        if mi is None: out[(j[0],'tenon, no mortise')]+=1; lst[(j[0],'tenon, no mortise')].append(j[1]+' > '+rec)
        else: used_m.add(mi); out[(j[0],'mortise found')]+=1; lst[(j[0],'mortise found')].append(j[1]+' > '+rec)
for k,v in sorted(out.items()): print(k,v)
for k in lst:
    if k[0]=='miss' and k[1]!='mortise found': print(k, lst[k])
# write the classification beside each missing row
cls={}
for k,v in lst.items():
    if k[0]!='miss': continue
    for s in v: cls[s]=k[1]
import csv as _csv
mm=list(_csv.DictReader(open('missing-mortises.csv')))
with open('btl/missing_classified.csv','w',newline='') as fh:
    w=_csv.writer(fh); w.writerow(list(mm[0].keys())+['in_btl'])
    for r in mm: w.writerow(list(r.values())+[cls.get(r['tenon_timber']+' > '+r['into'],'?')])
print('wrote', collections.Counter(cls.get(r['tenon_timber']+' > '+r['into'],'?') for r in mm))
