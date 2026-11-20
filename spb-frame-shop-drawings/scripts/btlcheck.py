import pickle,csv,numpy as np,collections,sys
P=pickle.load(open('btl/parts.pkl','rb')); match=pickle.load(open('btl/match.pkl','rb'))
byid={v[0]:P[n] for n,v in match.items()}
def gid(name):
    try: return int(name.split('#')[1])
    except: return None
def local(p,pt):
    X=p['X'];Y=p['Y'];Z=np.cross(X,Y); d=np.asarray(pt)-p['O']; return np.array([d@X,d@Y,d@Z])
RECV={'Mortise','Housing mortise','Dado/rabbet','Lap','Ridge lap','Housing','Birdsmouth','Slot','Dovetail dado'}
def near(p,xl,tol=4.0,names=RECV):
    out=[]
    for q in p['procs']:
        if q['name'] not in names: continue
        x=q['P'].get('P01',0)/2540.
        if abs(x-xl)<tol: out.append((q['side'],q['name'],round(x,2),q.get('comment','')))
    return out
rows=list(csv.DictReader(open('joints.csv')))
res=collections.Counter(); detail=[]
for r in rows:
    st=r['state']
    if not (st.startswith('already') or st.startswith('NOT CUT')): continue
    ten=r['intruding_member'] if st.startswith('already') else None
    a,b=r['member_a'],r['member_b']
    if st.startswith('NOT CUT'):
        continue
    rec=b if ten==a else a
    p=byid.get(gid(rec))
    if p is None: res['nobtl']+=1; continue
    xl=local(p,[float(r['x_in']),float(r['y_in']),float(r['z_in'])])[0]
    res['cut_found' if near(p,xl) else 'cut_notfound']+=1
print('control (cut in IFC):',res)
# missing
mm=list(csv.DictReader(open('missing-mortises.csv')))
res=collections.Counter(); out=[]
for r in mm:
    p=byid.get(gid(r['into'])); pt=[float(r['x_in']),float(r['y_in']),float(r['z_in'])]
    if p is None: res['into not in btl']+=1; out.append((r['tenon_timber'],r['into'],'into not in BTL')); continue
    L=local(p,pt); n=near(p,L[0])
    tp=byid.get(gid(r['tenon_timber']))
    tn=[]
    if tp is not None:
        Lt=local(tp,pt)[0]; tn=[(q['name'],round(q['P'].get('P01',0)/2540.,1)) for q in tp['procs'] if q['name'] in('Tenon','Dovetail') and abs(q['P'].get('P01',0)/2540.-Lt)<8]
    res[('mortise near' if n else 'none')+(' / tenon in btl' if tn else ' / no tenon')]+=1
    out.append((r['tenon_timber'],r['into'],r['shoulder'],round(L[0],1),n[:3],tn[:2]))
print('missing 92:',res)
for o in out: print(o)
print('---- control misses')
miss=collections.Counter(); ex=[]
for r in rows:
    st=r['state']
    if not st.startswith('already'): continue
    ten=r['intruding_member']; a,b=r['member_a'],r['member_b']; rec=b if ten==a else a
    p=byid.get(gid(rec)); 
    if p is None: continue
    xl=local(p,[float(r['x_in']),float(r['y_in']),float(r['z_in'])])[0]
    if near(p,xl): continue
    allp=[(q['name'],round(q['P'].get('P01',0)/2540.,1)) for q in p['procs'] if abs(q['P'].get('P01',0)/2540.-xl)<8]
    miss[(ten.split(' #')[0],rec.split(' #')[0])]+=1
    if len(ex)<25: ex.append((ten,rec,round(xl,1),round(p['LENGTH'],1),allp[:4]))
print(miss.most_common()); [print(e) for e in ex]
