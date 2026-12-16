"""Candidate replacement functions for the pinned baseline. No remote writes.
full_path retains legacy names only for alpha=.30; general labels separately.
"""
import numpy as np
from scipy.fft import rfft2,irfft2,next_fast_len
from task3_core import cutoff as exact_cutoff, rational, weights as rational_weights, unsafe_labels, PATTERNS

def boundaries(n=784,alpha=.30,delta=.10):
    if n<1:raise ValueError('n>=1')
    return exact_cutoff(3*n,rational(alpha),rational(delta)),exact_cutoff(n,rational(alpha),rational(delta))

def full_path(t,n=784,alpha=.30,delta=.10,return_derivative=False):
    q=rational_weights(t);a,b=boundaries(n,alpha,delta)
    shape=(next_fast_len(3*n+1),next_fast_len(n+1));x=np.zeros(shape)
    for (u,v),w in zip(PATTERNS,q):x[u,v]+=float(w)
    freq=rfft2(x);raw=irfft2(freq**n,s=shape)[:3*n+1,:n+1]
    negmass=-float(raw[raw<0].sum());arr=np.maximum(raw,0);arr/=arr.sum()
    H1=float(arr[:,:b+1].sum()) if b>=0 else 0.
    H2=float(arr[:a+1,:b+1].sum()) if min(a,b)>=0 else 0.
    us,ul=unsafe_labels(q,alpha);a0=rational(alpha)
    V=float(max(rational('.29')-a0,0)/3)*(H1-H2)+float(max(rational('.91')-3*a0,0)/3)*H2
    out=dict(t=float(t),n=n,select_loose=H2,select_strict=H1-H2,no_certificate=1-H1,F=us*(H1-H2)+ul*H2,severity=V,negative_mass=negmass,loose_cutoff=a,strict_cutoff=b,unsafe_labels=[us,ul])
    if a0==rational('.30'):out.update(loose_unsafe=H2,strict_safe=H1-H2)
    if return_derivative:
        d=0.
        if 0<=a-1<=3*(n-1) and 0<=b<=n-1:
            if n==1:d=.24 if (a-1,b)==(0,0) else 0.
            else:
                z=irfft2(freq**(n-1),s=shape)[:3*(n-1)+1,:n];d=.24*n*max(0,float(z[a-1,b]))
        out.update(analytic_derivative=d,prefix_derivative=d,F_derivative=(int(ul)-int(us))*d)
    return out

def recurrence(n,t,a,b):
    if n<1:raise ValueError('n>=1')
    q=tuple(map(float,rational_weights(t)))
    if min(a,b)<0:return 0.,0.
    p=np.zeros((min(a,3*n)+1,min(b,n)+1));p[0,0]=1
    aa,bb=p.shape[0]-1,p.shape[1]-1
    for k in range(n):
        if k==n-1:boundary=float(p[a-1,b]) if 0<=a-1<=min(aa,3*k) and 0<=b<=min(bb,k) else 0.
        r=np.zeros_like(p)
        for (l,s),w in zip(PATTERNS,q):
            if w and l<=aa and s<=bb:r[l:,s:]+=w*p[:aa+1-l,:bb+1-s]
        p=r
    return float(p.sum()),.24*n*boundary

def enclosure(n,t_percent):
    """Original outward-rounded binary64 recurrence with empty-region guard.
    Assumes correctly rounded IEEE binary64 basic operations, gradual underflow.
    """
    if n<1:raise ValueError('n>=1')
    a,b=boundaries(n)
    if t_percent not in (0,25,50,75,100):raise ValueError('unsupported t')
    if min(a,b)<0:return a,b,[0.,0.]
    d=24*t_percent//100;weights=(44,2+d,24-d,25-d,d,5)
    down=lambda x:np.maximum(0.,np.nextafter(x,-np.inf))
    up=lambda x:np.nextafter(x,np.inf)
    lo=np.zeros((a+1,b+1));hi=lo.copy();lo[0,0]=hi[0,0]=1.
    for i in range(n):
        nl=np.zeros_like(lo);nh=np.zeros_like(hi)
        for (l,s),w in zip(PATTERNS,weights):
            if not w or l>a or s>b:continue
            v=w/100.;vl=down(v);vh=up(v)
            x=min(a-l,3*i)+1;y=min(b-s,i)+1
            dest=(slice(l,l+x),slice(s,s+y));src=(slice(0,x),slice(0,y))
            nl[dest]=down(nl[dest]+down(lo[src]*vl));nh[dest]=up(nh[dest]+up(hi[src]*vh))
        lo,hi=nl,nh
    lo=lo.ravel();hi=hi.ravel()
    while len(lo)>1:
        k=len(lo)//2
        x=down(lo[:2*k:2]+lo[1:2*k:2]);y=up(hi[:2*k:2]+hi[1:2*k:2])
        if len(lo)%2:x=np.append(x,lo[-1]);y=np.append(y,hi[-1])
        lo,hi=x,y
    return a,b,[float(lo[0]),float(hi[0])]

def band_interval(F,C,n,m,eta=.05):
    """Legacy bridge expects internal empirical CDFs (floats), recover integer
    empirical counts only when consistent with m; reject ambiguous non-pilot input.
    New code should use dkw_interval with exact observed integer counts instead.
    """
    from task3_core import Q,bands,band_outer
    if m<1:raise ValueError('m>=1')
    C=tuple(map(int,C));full=[]
    if len(F)!=len(C):raise ValueError('CDF count mismatch')
    for f,c in zip(F,C):
        if len(f)!=c:raise ValueError('internal CDF length mismatch')
        vals=[]
        for v in f:
            k=round(float(v)*m)
            if not 0<=k<=m or abs(float(v)-k/m)>1e-12:raise ValueError('not an empirical CDF')
            vals.append(Q(k,m))
        full.append(tuple(vals)+(Q(1),))
    lo,hi,eps=bands(full,C,m,rational(eta));r=band_outer(lo,hi,C,n,tuple(exact_cutoff(c*n) for c in C))
    L,U=float(r['L']),float(r['U'])
    if Q.from_float(L)>r['L']:L=float(np.nextafter(L,-np.inf))
    if Q.from_float(U)<r['U']:U=float(np.nextafter(U,np.inf))
    k,h=r['first_possible'],r['first_definite_suffix']
    return L,U,float(eps),None if k is None else k+1,None if h is None else h+1
