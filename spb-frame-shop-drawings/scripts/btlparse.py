import re, sys, pickle, numpy as np
def bi(s): return int(s.lstrip('0') or '0')
def parse(path):
    parts=[]; cur=None; proc=None
    for line in open(path, encoding='latin-1'):
        line=line.rstrip('\r\n')
        if line.startswith('[PART]') or line.startswith('[ROOF') or line.startswith('[RAWPART'):
            cur={'kind':line.strip('[]'),'procs':[]}; parts.append(cur); proc=None; continue
        if cur is None or ':' not in line: continue
        k,v=line.split(':',1); v=v.strip()
        if k=='PROCESSKEY':
            m=re.match(r'(\d)-(\d+)-(\d+)\s*(.*)',v)
            proc={'side':int(m.group(1)),'grp':m.group(2),'var':m.group(3),'name':m.group(4),'P':{}}; cur['procs'].append(proc)
        elif k=='PROCESSPARAMETERS' and proc is not None:
            for a,b in re.findall(r'(P\d\d|Q\d\d):([-\d]+)',v): proc['P'][a]=bi(b)
        elif k in('PROCESSIDENT',) and proc is not None: proc['ident']=v
        elif k=='COMMENT' and proc is not None: proc['comment']=v.strip('"')
        elif k=='TRANSFORMATION':
            d={a:bi(b) for a,b in re.findall(r'(\w\w):([-\d]+)',v)}
            cur['O']=np.array([int(d['OX']),int(d['OY']),int(d['OZ'])])/2540.
            cur['X']=np.array([int(d['XX']),int(d['XY']),int(d['XZ'])])/1e6
            cur['Y']=np.array([int(d['YX']),int(d['YY']),int(d['YZ'])])/1e6
        elif k in ('LENGTH','HEIGHT','WIDTH'): cur[k]=bi(v)/2540.
        elif k in ('DESIGNATION','STOREY','GROUP','UID','SINGLEMEMBERNUMBER','ANNOTATION','REFERENCESIDE'): cur[k]=v.strip('"')
    return [p for p in parts if 'O' in p]
if __name__=='__main__':
    P=parse(sys.argv[1]); pickle.dump(P,open(sys.argv[2],'wb'))
    print(len(P)); import collections; print(collections.Counter(p['kind'] for p in P))
    p=P[0]; print({k:p[k] for k in p if k!='procs'}); print(p['procs'][:3])
