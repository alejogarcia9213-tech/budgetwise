"""Mallas y puente con el trazador."""
import numpy as np, ctypes as C, json, os
D=os.path.dirname(os.path.abspath(__file__)); L=C.CDLL(D+'/libpt.so')
f32=np.float32; fp=C.POINTER(C.c_float); ip=C.POINTER(C.c_uint32)
P=lambda a:a.ctypes.data_as(fp)
L.pt_grade.argtypes=[fp]+[C.c_int]*4+[C.c_float]*4+[C.c_int,C.c_float,C.POINTER(C.c_uint8)]
L.pt_render.argtypes=[C.c_int,fp,fp,C.c_int,fp,fp,fp,C.c_int,C.c_int,C.c_int,C.c_float,fp]
def mesh(p,n,ix,uv=None):
    p=np.ascontiguousarray(p,f32);n=np.ascontiguousarray(n,f32);ix=np.ascontiguousarray(ix,np.uint32)
    if uv is not None: uv=np.ascontiguousarray(uv,f32)
    return L.pt_mesh(len(p),P(p),P(n),P(uv) if uv is not None else None,len(ix),ix.ctypes.data_as(ip))
def tex(a):
    a=np.ascontiguousarray(a,f32);return L.pt_tex(a.shape[1],a.shape[0],P(a))
def merge(*ms):
    ps,ns,ixs,o=[],[],[],0
    for p,n,ix in ms: ps.append(p);ns.append(n);ixs.append(np.asarray(ix)+o);o+=len(p)
    return np.concatenate(ps),np.concatenate(ns),np.concatenate(ixs)
def grid_ix(a,b,off=0):
    i,j=np.meshgrid(np.arange(a-1),np.arange(b-1),indexing='ij');q=(i*b+j).ravel()+off
    return np.concatenate([np.c_[q,q+1,q+b],np.c_[q+1,q+b+1,q+b]])
def lathe(prof,seg,reed=0,rn=0):
    """prof: lista de tramos [(r,y),...]; cada tramo con normales suaves propias."""
    out=[]
    for tr,isedge in prof:
        tr=np.array(tr,float);d=np.gradient(tr,axis=0);n2=np.c_[d[:,1],-d[:,0]];n2/=np.linalg.norm(n2,axis=1)[:,None]+1e-9
        th=np.linspace(0,2*np.pi,seg+1);r=tr[:,0][:,None]*np.ones_like(th)[None]
        nr=n2[:,0][:,None]*np.ones_like(th);ta=np.zeros_like(r)
        if isedge and reed:
            w=np.sin(rn*th);r=r*(1+reed*w)[None];ta=(reed*rn*np.cos(rn*th))[None]*np.ones_like(r)
        x=r*np.cos(th);z=r*np.sin(th);y=tr[:,1][:,None]*np.ones_like(th)
        nx=nr*np.cos(th)+ta*np.sin(th);nz=nr*np.sin(th)-ta*np.cos(th);ny=n2[:,1][:,None]*np.ones_like(th)
        N=np.stack([nx,ny,nz],-1).reshape(-1,3);N/=np.linalg.norm(N,axis=1)[:,None]+1e-9
        out.append((np.stack([x,y,z],-1).reshape(-1,3),N,grid_ix(len(tr),seg+1)))
    return merge(*out)
def arc(cx,cy,r,a0,a1,k=7):
    a=np.linspace(a0,a1,k);return [(cx+r*np.cos(t),cy+r*np.sin(t)) for t in a]
def rbox(sx,sy,sz,r,k=6,top=True,bottom=True):
    """caja redondeada centrada; lados completos sx,sy,sz"""
    h=np.array([sx,sy,sz])/2;out=[]
    for ax in range(3):
        for s in(-1,1):
            if ax==1 and ((s==1 and not top) or (s==-1 and not bottom)): continue
            u,v=(ax+1)%3,(ax+2)%3
            def coords(H):
                a=np.linspace(0,np.pi/4,k);c=np.tan(a);inner=H-r
                return np.r_[-(inner+r*c[::-1]),(inner+r*c)]
            U,VV=np.meshgrid(coords(h[u]),coords(h[v]),indexing='ij')
            p=np.zeros(U.shape+(3,));p[...,ax]=s*h[ax];p[...,u]=U;p[...,v]=VV
            c=np.clip(p,-(h-r),h-r);d=p-c;n=d/(np.linalg.norm(d,axis=-1,keepdims=True)+1e-9);p=c+n*r
            out.append((p.reshape(-1,3),n.reshape(-1,3),grid_ix(*U.shape)))
    return merge(*out)
def pill(w,d,t,r=.02,seg=24):
    """barra con extremos redondos, tumbada (y arriba), con bisel"""
    R=d/2;prof=[(R,0)]+arc(R-r,t-r,r,0,np.pi/2,6)
    pts=[];nor=[];n=len(prof);pr=np.array(prof);dd=np.gradient(pr,axis=0);nn=np.c_[dd[:,1],-dd[:,0]];nn/=np.linalg.norm(nn,axis=1)[:,None]
    th=np.r_[np.linspace(-np.pi/2,np.pi/2,seg),np.linspace(np.pi/2,3*np.pi/2,seg)];cx=np.r_[np.full(seg,w/2-R),np.full(seg,-(w/2-R))]
    th=np.r_[th,th[:1]];cx=np.r_[cx,cx[:1]]
    x=cx[None]+pr[:,0][:,None]*np.cos(th)[None];z=pr[:,0][:,None]*np.sin(th)[None];y=pr[:,1][:,None]*np.ones_like(th)[None]
    N=np.stack([nn[:,0][:,None]*np.cos(th),nn[:,1][:,None]*np.ones_like(th),nn[:,0][:,None]*np.sin(th)],-1)
    a=(np.stack([x,y,z],-1).reshape(-1,3),N.reshape(-1,3),grid_ix(n,len(th)))
    m=len(th);cap=np.r_[[[0,t,0]],np.stack([x[-1],y[-1],z[-1]],-1)];ix=np.c_[np.zeros(m-1,int),np.arange(1,m),np.arange(2,m+1)]
    return merge(a,(cap,np.tile([0,1.,0],(m+1,1)),ix))
def flip(m,):
    p,n,ix=m;q=np.array([1,-1,-1.]);return p*q,n*q,ix
def shift(m,dy): p,n,ix=m;return p+np.array([0,dy,0]),n,ix
TH=.2  # espesor de moneda (radio 1)
def coin(parts=False):
    h=TH/2;b=.028;rim=.9;rec=.045
    top=[(arc(1-b,h-b,b,0,np.pi/2,6)+[(rim+.02,h)]+arc(rim+.02,h-.02,.02,np.pi/2,np.pi,5)+[(rim-.012,h-rec)],False),([(rim-.012,h-rec),(.5,h-rec),(0.001,h-rec)],False),([(1,-h+b),(1,h-b)],True)]
    body=lathe(top,540,reed=.006,rn=108)
    # tapa plana: normal exacta
    bars=[(1.02,.36),(1.02,0),(1.02,-.36)];up=[]
    for w,z in bars:
        p,n,ix=pill(w,.21,rec*.98,r=.018);up.append((p+np.array([0,h-rec,z]),n,ix))
    up=merge(*up);bd=merge(body,flip(body));br=merge(up,flip(up));return (bd,br) if parts else merge(bd,br)
def text3d(path):
    d=json.load(open(path));o={}
    for k,v in d.items():
        p=np.array(v['p']).reshape(-1,3);n=np.array(v['n']).reshape(-1,3);p=p-np.array([v['w']/2,0,0]);o[k]=(p,n,np.arange(len(p)).reshape(-1,3),v['w'])
    return o
# ---- transformaciones 3x4
def T_(x=0,y=0,z=0): m=np.eye(4);m[:3,3]=[x,y,z];return m
def S_(x,y=None,z=None): return np.diag([x,x if y is None else y,x if z is None else z,1.])
def R_(ax,a):
    c,s=np.cos(a),np.sin(a);m=np.eye(4);i,j={'x':(1,2),'y':(2,0),'z':(0,1)}[ax];m[i,i]=c;m[j,j]=c;m[i,j]=-s;m[j,i]=s;return m
