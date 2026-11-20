import pickle, numpy as np, sys
from scipy.optimize import linear_sum_assignment
A=pickle.load(open(sys.argv[1],'rb')); B=pickle.load(open(sys.argv[2],'rb'))
def info(e):
    v=np.asarray(e['v']); lo,hi=v.min(0),v.max(0); return lo,hi
def vol(e):
    v=np.asarray(e['v']); f=np.asarray(e['f']); a,b,c=v[f[:,0]],v[f[:,1]],v[f[:,2]]
    return abs(np.einsum('ij,ij->i',a,np.cross(b,c)).sum()/6)
IA=[info(e) for e in A]; IB=[info(e) for e in B]
C=np.zeros((len(A),len(B)))
for i,(l1,h1) in enumerate(IA):
    for j,(l2,h2) in enumerate(IB):
        C[i,j]=np.abs(l1-l2).sum()+np.abs(h1-h2).sum()
r,c=linear_sum_assignment(C)
mA=set(); mB=set(); changed=[]
for i,j in zip(r,c):
    if C[i,j]<3:
        mA.add(i); mB.add(j)
        va,vb=vol(A[i]),vol(B[j])
        if C[i,j]>0.05 or abs(va-vb)>0.5: changed.append((A[i]['name'],B[j]['name'],B[j]['pn'],round(C[i,j],2),round(va-vb,1),IB[j]))
        elif A[i]['name']!=B[j]['name']: changed.append((A[i]['name'],B[j]['name'],B[j]['pn'],0,0,IB[j]))
print('old',len(A),'new',len(B),'matched',len(mA))
print('\nREMOVED (in old only):')
for i in range(len(A)):
    if i not in mA: l,h=IA[i]; print(' ',A[i]['name'],np.round(l,1),np.round(h,1))
print('\nADDED (in new only):')
for j in range(len(B)):
    if j not in mB: l,h=IB[j]; print(' ',B[j]['name'],B[j]['pn'],np.round(l,1),np.round(h,1))
print('\nCHANGED (renamed / reshaped / material removed):')
for x in changed: print(' ',x[0],'->',x[1],'pn',x[2],'bboxdiff',x[3],'vol old-new',x[4],'z',np.round(x[5][0][2],1),np.round(x[5][1][2],1))
