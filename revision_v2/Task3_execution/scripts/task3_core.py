"""Phase 3.0 candidate: exact rational inputs, integer-directed outer probabilities.
Fixed positive accepted counts; strict-to-loose order for DKW.
No physical nesting required for artificial CDF envelopes. No FFT certification.
"""
from fractions import Fraction as Q
from functools import lru_cache
from itertools import accumulate
from math import comb, isqrt
import numpy as np
from scipy.fft import rfft2, irfft2, next_fast_len

ALPHA=Q(3,10); DELTA=Q(1,10); ETA=Q(1,20); TAU=Q(1,20)
PATTERNS=((0,0),(1,0),(1,1),(2,0),(2,1),(3,1)) # loose,strict

def rational(x):
    return x if isinstance(x,Q) else Q(str(x))

def weights(t):
    t=rational(t)
    if not 0<=t<=1: raise ValueError('invalid t')
    k=24*t
    return tuple(x/100 for x in (Q(44),2+k,24-k,25-k,k,Q(5)))

@lru_cache(None)
def cutoff(N,alpha=ALPHA,delta=DELTA):
    alpha,delta=rational(alpha),rational(delta)
    if N<0 or not 0<alpha<1 or not 0<delta<1: raise ValueError('invalid test')
    if N==0:return -1
    p,d=alpha.numerator,alpha.denominator; r=d-p
    term=r**N; total=0; k=-1; den=d**N
    for j in range(N+1):
        total+=term
        if total*delta.denominator>den*delta.numerator:break
        k=j
        if j<N:term=term*(N-j)*p//((j+1)*r)
    return k

def validate_law(E,w):
    E=tuple(tuple(int(x) for x in e) for e in E);w=tuple(map(rational,w))
    if not E or len(E)!=len(w) or not E[0] or any(len(e)!=len(E[0]) or min(e)<0 for e in E) or min(w)<0 or sum(w)!=1:raise ValueError('invalid law')
    return E,w

def prefix_outer(E,w,a,n):
    """Certified outer enclosure by directed integer propagation.
    Round each rational mass down/up at W; use lower/upper coefficient weights.
    Grid values scaled by S. Guard overflow *before* every stage using Python ints.
    Upper sum may exceed 1, clipped only at final output. All arithmetic exact.
    """
    E,w=validate_law(E,w);a=tuple(map(int,a))
    if n<0 or len(a)!=len(E[0]):raise ValueError('invalid prefix')
    if min(a)<0:return Q(0),Q(0)
    if n==0:return Q(1),Q(1)
    mx=tuple(max(e[j] for e in E) for j in range(len(a)))
    a=tuple(min(x,n*y) for x,y in zip(a,mx))
    if all(x==n*y for x,y in zip(a,mx)):return Q(1),Q(1)
    # Larger W gives less mass-rounding error; S trades against overflow.
    # For small n, exact rational denominator may be used if it fits.
    from math import lcm,prod
    den=lcm(*(v.denominator for v in w));W=den if den<=10**7 else 10**7
    S=min(10**17,(2**64-1)//(2*W));M=prod(x+1 for x in a)
    if M>2_000_000:raise ArithmeticError('grid resource limit')
    wl=[int(v*W) for v in w]; wh=[-(-v.numerator*W//v.denominator) for v in w]
    lo=np.zeros(tuple(x+1 for x in a),dtype=np.uint64);hi=lo.copy();lo[(0,)*len(a)]=hi[(0,)*len(a)]=S
    cap=S; umax=2**64-1; sumwh=sum(wh)
    for i in range(n):
        if cap*sumwh+W-1>umax:raise ArithmeticError('integer overflow risk')
        L=np.zeros_like(lo);U=np.zeros_like(hi)
        for e,l,h in zip(E,wl,wh):
            if not h or any(x>y for x,y in zip(e,a)):continue
            z=tuple(min(y-x,i*v)+1 for x,y,v in zip(e,a,mx))
            src=tuple(slice(0,k) for k in z);dst=tuple(slice(x,x+k) for x,k in zip(e,z))
            if l:L[dst]+=lo[src]*np.uint64(l)
            U[dst]+=hi[src]*np.uint64(h)
        lo=L//np.uint64(W);hi=(U+np.uint64(W-1))//np.uint64(W)
        cap=(cap*sumwh+W-1)//W
    # Python integer reduction avoids any hidden uint64 sum overflow.
    return max(Q(0),Q(sum(map(int,lo.flat)),S)),min(Q(1),Q(sum(map(int,hi.flat)),S))

def empirical_cdfs(E,counts,C):
    counts=tuple(map(int,counts));C=tuple(map(int,C));m=sum(counts)
    if m<1 or min(counts)<0 or len(E)!=len(counts) or min(C)<1 or any(len(e)!=len(C) or any(not 0<=v<=c for v,c in zip(e,C)) for e in E):raise ValueError('invalid pilot or support')
    return tuple(tuple(Q(sum(k for e,k in zip(E,counts) if e[j]<=x),m) for x in range(c+1)) for j,c in enumerate(C))

def check_cdfs(F,C):
    F=tuple(tuple(map(rational,f)) for f in F)
    if len(F)!=len(C) or not C or any(c<1 or len(f)!=c+1 or f[-1]!=1 or f[0]<0 or any(x>y for x,y in zip(f,f[1:])) for f,c in zip(F,C)):raise ValueError('invalid CDF endpoints/support')
    return F

def cdf_at(f,x):
    return Q(0) if x<0 else Q(1) if x>=len(f)-1 else f[x]

def log_upper(x):
    # log x=2 atanh((x-1)/(x+1)); scale to [1,2]. Rational positive series
    # and bound the omitted terms by a geometric tail. No libm rounding.
    x=rational(x)
    if x<1:raise ValueError('expected x>=1')
    k=0
    while x>2:x/=2;k+=1
    def series(y):
        z=(y-1)/(y+1); j=24
        return 2*(sum((z**(2*i+1)/ (2*i+1) for i in range(j)),Q(0))+z**(2*j+1)/((2*j+1)*(1-z*z)))
    return series(x)+k*series(Q(2))

def epsilon_upper(G,m,eta=ETA):
    eta=rational(eta)
    if G<1 or m<1 or not 0<eta<1:raise ValueError('invalid DKW parameters')
    v=log_upper(2*G/eta)/(2*m);D=10**9
    # ceil sqrt(v)*D via exact integer comparison.
    k=isqrt(v.numerator*D*D//v.denominator)
    if k*k*v.denominator<v.numerator*D*D:k+=1
    return Q(k,D)

def bands(F,C,m,eta=ETA):
    F=check_cdfs(F,C);eps=epsilon_upper(len(C),m,eta)
    lo=tuple(tuple(max(Q(0),v-eps) for v in f[:-1])+(Q(1),) for f in F)
    hi=tuple(tuple(min(Q(1),v+eps) for v in f[:-1])+(Q(1),) for f in F)
    return lo,hi,eps

def quantile_coupling(F):
    knots=sorted({Q(0),Q(1),*(v for f in F for v in f)})
    E=[];w=[]
    for l,u in zip(knots,knots[1:]):
        E.append(tuple(next(i for i,v in enumerate(f) if v>=u) for f in F));w.append(u-l)
    return tuple(E),tuple(w)

def band_outer(lo,hi,C,n,a,alpha=ALPHA):
    """Appendix D-B; 0-based indices internally; no possible/definite suffix=None."""
    C=tuple(C);a=tuple(a);alpha=rational(alpha)
    lo,hi=check_cdfs(lo,C),check_cdfs(hi,C)
    if n<1 or len(a)!=len(C) or any(x>y for f,g in zip(lo,hi) for x,y in zip(f,g)):raise ValueError('invalid envelopes')
    rl=tuple(sum(1-v for v in f[:-1])/c for f,c in zip(hi,C))
    ru=tuple(sum(1-v for v in f[:-1])/c for f,c in zip(lo,C))
    k=next((j for j,v in enumerate(ru) if v>alpha),None)
    h=len(C)
    while h and rl[h-1]>alpha:h-=1
    h=None if h==len(C) else h
    try:
        U=Q(0) if k is None else prefix_outer(*quantile_coupling(hi[:k+1]),a[:k+1],n)[1]
        L=Q(0) if h is None else max(Q(0),sum(prefix_outer(*quantile_coupling([lo[j]]),[a[j]],n)[0] for j in range(h+1))-h)
        if not 0<=L<=U<=1:raise ArithmeticError('inconsistent enclosure')
        fallback=False
    except (ArithmeticError,MemoryError):L,U,fallback=Q(0),Q(1),True
    return dict(L=L,U=U,first_possible=k,first_definite_suffix=h,risk_lower=rl,risk_upper=ru,fallback=fallback)

def dkw_interval(E,counts,C,n,a,alpha=ALPHA,eta=ETA):
    F=empirical_cdfs(E,counts,C);lo,hi,eps=bands(F,C,sum(counts),eta)
    return dict(band_outer(lo,hi,C,n,a,alpha),epsilon=eps)

def unsafe_labels(w,alpha=ALPHA):
    alpha=rational(alpha); w=tuple(map(rational,w))
    return sum(s*p for (l,s),p in zip(PATTERNS,w))>alpha,sum(l*p for (l,s),p in zip(PATTERNS,w))>3*alpha

def fft_selection(w,n,a,b):
    """Approximate FFT, returns H1,H2, not interval bounds."""
    if n<1:raise ValueError('n>=1')
    _,w=validate_law(PATTERNS,w)
    shape=(next_fast_len(3*n+1),next_fast_len(n+1)); x=np.zeros(shape)
    for (l,s),v in zip(PATTERNS,w):x[l,s]=float(v)
    raw=irfft2(rfft2(x)**n,s=shape)[:3*n+1,:n+1];arr=np.maximum(raw,0);arr/=arr.sum()
    return (float(arr[:,:b+1].sum()) if b>=0 else 0.,float(arr[:a+1,:b+1].sum()) if min(a,b)>=0 else 0.)

def plugin(counts,n,a,b,alpha=ALPHA):
    m=sum(counts);w=tuple(Q(int(k),m) for k in counts);us,ul=unsafe_labels(w,alpha)
    H1,H2=fft_selection(w,n,a,b)
    return us*(H1-H2)+ul*H2,(us,ul)

def bin_tail(N,k,p):
    """Exact binomial lower tail at rational p."""
    if k<0:return Q(0)
    if k>=N:return Q(1)
    if p==0:return Q(1)
    if p==1:return Q(0)
    u,d=p.numerator,p.denominator;v=d-u
    term=v**N;total=term
    for j in range(k):term=term*(N-j)*u//((j+1)*v);total+=term
    return Q(total,d**N)

def cp_outer(N,K,eta=ETA,bits=24):
    """Exact tail inequalities + dyadic bisection; return exterior CP bounds."""
    eta=rational(eta)
    if not 0<=K<=N or not 0<eta<1 or bits<1:raise ValueError('invalid CP')
    if N==0:return Q(0),Q(1)
    D=2**bits
    def bracket(k,target):
        l,r=0,D
        while r-l>1:
            mid=(l+r)//2
            if bin_tail(N,k,Q(mid,D))>target:l=mid
            else:r=mid
        return Q(l,D),Q(r,D)
    return (Q(0) if K==0 else bracket(K-1,1-eta/2)[0],Q(1) if K==N else bracket(K,eta/2)[1])

@lru_cache(maxsize=4096)
def family_outer(t,n,a,b):return prefix_outer(PATTERNS,weights(t),(a,b),n)

def oracle_interval(counts,n,a,b,eta=ETA):
    N=int(counts[2]+counts[4]);K=int(counts[4]);tl,tu=cp_outer(N,K,eta)
    # Predeclared outward grid; monotonicity permits cache reuse and adds conservatism.
    D=1024;gl=Q(int(tl*D),D);gu=Q(-(-tu.numerator*D//tu.denominator),D)
    try:return family_outer(gl,n,a,b)[0],family_outer(gu,n,a,b)[1],False
    except (ArithmeticError,MemoryError):return Q(0),Q(1),True

def direction(L,U,tau=TAU):
    return 'supported' if U<=tau else 'exceeded' if L>tau else 'inconclusive'

def plugin_outer(counts,n,a,b,alpha=ALPHA):
    """Enclosure of empirical-law functional, for point-decision verification.
    The plug-in forecast itself is not a confidence interval for the true law.
    """
    m=sum(counts);w=tuple(Q(int(k),m) for k in counts);us,ul=unsafe_labels(w,alpha)
    if not us and not ul:return Q(0),Q(0)
    if ul and not us:return prefix_outer(PATTERNS,w,(a,b),n)
    l1,u1=prefix_outer(tuple((s,) for l,s in PATTERNS),w,(b,),n)
    if ul:return l1,u1
    l2,u2=prefix_outer(PATTERNS,w,(a,b),n)
    return max(Q(0),l1-u2),min(Q(1),u1-l2)
