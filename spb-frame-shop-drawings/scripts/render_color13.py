import sys, numpy as np, pickle, json
from PIL import Image
from scipy.ndimage import binary_dilation
import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import spbpaths as _P
d=pickle.load(open(_P.work('mesh.pkl'),'rb')); V=d['V']; F=d['F']; ID=d['ID']; GRP=d['GRP']
EXT=np.array([g[1]=='Exterior' for g in GRP]+[False]*(int(ID.max())+2-len(GRP)))
def view(az, el, W, out, final_w):
    azr=np.radians(az); elr=np.radians(el)
    fwd=-np.array([np.cos(elr)*np.cos(azr), np.cos(elr)*np.sin(azr), np.sin(elr)])
    right=np.cross(fwd,[0,0,1]); right/=np.linalg.norm(right); up=np.cross(right,fwd)
    P=np.stack([V@right, V@up, V@fwd],1)
    mn=P[:,:2].min(0); mx=P[:,:2].max(0); pad=0.03*(mx-mn).max()
    sc=W/((mx[0]-mn[0])+2*pad); H=int(((mx[1]-mn[1])+2*pad)*sc)
    X=(P[:,0]-mn[0]+pad)*sc; Y=H-(P[:,1]-mn[1]+pad)*sc; Z=P[:,2]
    zb=np.full((H,W),np.inf,np.float32); ib=np.full((H,W),-1,np.int32)
    nb=np.zeros((H,W,3),np.float32); pb=np.zeros((H,W,3),np.float32)
    tri=np.stack([V[F[:,1]]-V[F[:,0]], V[F[:,2]]-V[F[:,0]]],1)
    N=np.cross(tri[:,0],tri[:,1]); N/=np.linalg.norm(N,axis=1,keepdims=True)+1e-12
    for t,(a,b,c) in enumerate(F):
        xs=X[[a,b,c]]; ys=Y[[a,b,c]]; zs=Z[[a,b,c]]
        x0=max(int(np.floor(xs.min())),0); x1=min(int(np.ceil(xs.max())),W-1)
        y0=max(int(np.floor(ys.min())),0); y1=min(int(np.ceil(ys.max())),H-1)
        if x1<x0 or y1<y0: continue
        den=(ys[1]-ys[2])*(xs[0]-xs[2])+(xs[2]-xs[1])*(ys[0]-ys[2])
        if abs(den)<1e-9: continue
        gx,gy=np.meshgrid(np.arange(x0,x1+1)+0.5,np.arange(y0,y1+1)+0.5)
        w0=((ys[1]-ys[2])*(gx-xs[2])+(xs[2]-xs[1])*(gy-ys[2]))/den
        w1=((ys[2]-ys[0])*(gx-xs[2])+(xs[0]-xs[2])*(gy-ys[2]))/den
        w2=1-w0-w1
        m=(w0>=-1e-6)&(w1>=-1e-6)&(w2>=-1e-6)
        if not m.any(): continue
        z=w0*zs[0]+w1*zs[1]+w2*zs[2]
        sub=zb[y0:y1+1,x0:x1+1]; upd=m&(z<sub)
        if not upd.any(): continue
        sub[upd]=z[upd]; ib[y0:y1+1,x0:x1+1][upd]=ID[t]; nb[y0:y1+1,x0:x1+1][upd]=N[t]
        pos=(w0[...,None]*V[a]+w1[...,None]*V[b]+w2[...,None]*V[c])
        pb[y0:y1+1,x0:x1+1][upd]=pos[upd]
    bg=ib<0
    # per-member grain frame
    rng=np.random.default_rng(7)
    ids=np.unique(ID); maxid=ids.max()+1
    C=np.zeros((maxid,3)); A=np.zeros((maxid,3)); PITH=np.zeros((maxid,3)); TINT=np.ones(maxid); FREQ=np.ones(maxid)*70
    for i in ids:
        vs=V[np.unique(F[ID==i])]; c=vs.mean(0); u,s,vt=np.linalg.svd(vs-c,full_matrices=False); ax=vt[0]
        e1=vt[1]; e2=vt[2]
        C[i]=c; A[i]=ax; PITH[i]=c+e1*rng.uniform(-0.12,0.12)+e2*rng.uniform(-0.12,0.12)
        TINT[i]=rng.uniform(0.93,1.06); FREQ[i]=rng.uniform(55,85)
    idc=np.where(bg,0,ib)
    p=pb; ax=A[idc]; pith=PITH[idc]
    dlt=p-pith; tt=(dlt*ax).sum(2); perp=dlt-tt[...,None]*ax
    r=np.linalg.norm(perp,axis=2)
    warp=0.010*np.sin(tt*3.1+idc*1.7)+0.006*np.sin(tt*7.3+idc*0.9)+0.003*np.sin(tt*17+r*40)
    ring=((r+warp)*FREQ[idc])%1.0
    late=np.clip((ring-0.72)/0.12,0,1)*np.clip((1.0-ring)/0.08,0,1)
    late=np.maximum(late, np.clip(1-np.abs(ring-0.86)/0.1,0,1))
    fine=0.5+0.5*np.sin((r*900+np.sin(tt*2+idc)*3))
    light=np.array([242,210,156.]); dark=np.array([206,152,94.])
    ext=EXT[idc][...,None]                                    # Douglas fir outside: darker and redder than the white pine
    light=np.where(ext,np.array([200,138,86.]),light); dark=np.where(ext,np.array([138,80,44.]),dark)
    base=light*(1-0.6*late[...,None])+dark*(0.6*late[...,None])
    base=base*(0.97+0.03*fine[...,None])
    base=base*TINT[idc][...,None]
    L=np.array([-0.5,-0.25,0.83]); L/=np.linalg.norm(L)
    lam=np.clip((nb*L).sum(2),0,1)
    up_face=np.clip(nb[...,2],0,1)
    shade=0.56+0.46*lam
    img=np.clip(base*shade[...,None],0,255)
    E=np.zeros((H,W),bool)
    for dy,dx in ((0,1),(1,0),(1,1)):
        a_id=ib[:H-dy,:W-dx]; b_id=ib[dy:,dx:]; a_n=nb[:H-dy,:W-dx]; b_n=nb[dy:,dx:]
        e=(a_id!=b_id)|((np.abs((a_n*b_n).sum(2))<0.85)&(a_id>=0))
        E[:H-dy,:W-dx]|=e
    E=binary_dilation(E,iterations=1)
    edge=np.array([104,70,42.])
    img[E]=img[E]*0.45+edge*0.55
    img[bg&~E]=255
    alpha=np.where(bg&~E,0,255).astype(np.uint8)
    im=Image.fromarray(np.dstack([img.astype(np.uint8),alpha]),'RGBA')
    fh=int(H*final_w/W); im=im.resize((final_w,fh),Image.LANCZOS)
    im.save(out,optimize=True); print(out,im.size)
view(float(sys.argv[1]), float(sys.argv[2]), int(sys.argv[3]), sys.argv[4], int(sys.argv[5]))
