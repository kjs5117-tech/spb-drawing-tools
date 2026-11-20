import pickle,csv,numpy as np,collections,sys
exec(open(__import__('os').path.dirname(__import__('os').path.abspath(__file__))+'/btlcheck.py').read().split("rows=list")[0])
rows=list(csv.DictReader(open('joints.csv')))
mm=list(csv.DictReader(open('missing-mortises.csv')))
def tenons_of(tp,pt):
    Lt=local(tp,pt)[0]
    return [q for q in tp['procs'] if q['name'] in('Tenon','Dovetail') and abs(q['P'].get('P01',0)/2540.-Lt)<10]
def morts(p,pt,tol=10):
    xl=local(p,pt)[0]
    return [q for q in p['procs'] if q['name'] in('Mortise','Housing mortise','Dovetail dado') and abs(q['P'].get('P01',0)/2540.-xl)<tol]
def judge(ten,rec,pt):
    tp=byid.get(gid(ten)); rp=byid.get(gid(rec))
    if tp is None or rp is None: return 'not in btl'
    T=tenons_of(tp,pt)
    if not T: return 'no tenon in btl'
    M=morts(rp,pt)
    tc={q.get('comment') for q in T}; mc={q.get('comment') for q in M}
    if tc & mc: return 'mortise same end type'
    if M: return 'other mortise nearby'
    return 'tenon but no mortise'
c=collections.Counter()
for r in rows:
    if not r['state'].startswith('already'): continue
    ten=r['intruding_member']; rec=r['member_b'] if ten==r['member_a'] else r['member_a']
    c[judge(ten,rec,[float(r[k]) for k in('x_in','y_in','z_in')])]+=1
print('cut in IFC:',c)
c=collections.Counter(); grp=collections.defaultdict(list)
for r in mm:
    j=judge(r['tenon_timber'],r['into'],[float(r[k]) for k in('x_in','y_in','z_in')])
    c[(r['shoulder'].split()[0],j)]+=1; grp[j].append(r['tenon_timber']+' > '+r['into'])
print('missing in IFC:'); [print(' ',k,v) for k,v in sorted(c.items())]
for k,v in grp.items(): print(k, v[:40])
