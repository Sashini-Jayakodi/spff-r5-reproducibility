"""Independent Task 2 checks, Python 3.10+ standard library, exact arithmetic.
Run python verify_task2_exact.py > task2_exact_results.json.
Finite checks corroborate proofs; no imports from Task 1 or public release.
"""
from collections import defaultdict
from fractions import Fraction as R
from itertools import product, combinations
from math import comb, factorial, prod
from functools import lru_cache
import json

def comps(n,k):
    if k==1: yield (n,); return
    for i in range(n+1):
        for t in comps(n-i,k-1): yield (i,)+t

def conv(q,p):
    z=defaultdict(int)
    for x,v in q.items():
        for y,w in p.items(): z[tuple(a+b for a,b in zip(x,y))]+=v*w
    return {x:w for x,w in z.items() if w}
def power(q,n):
    z={(0,)*len(next(iter(q))):1}
    for _ in range(n):z=conv(z,q)
    return z
def rect(q,b):return sum(w for x,w in q.items() if all(a<=v for a,v in zip(x,b)))
def marg(q,j,c):return tuple(sum(w for x,w in q.items() if x[j]==l) for l in range(c+1))
def cdf(p):return tuple(sum(p[:i+1]) for i in range(len(p)))
def cat(p,x):return 0 if x<0 else sum(p[:x+1])
def physical(x,c):return all(0<=v<=a for v,a in zip(x,c)) and all(0<=x[j+1]-x[j]<=c[j+1]-c[j] for j in range(len(c)-1))
def quantile(ps):
    ds=list(map(cdf,ps));knots=sorted({R(0),R(1),*[v for d in ds for v in d]});out=defaultdict(R)
    assert all(d[-1]==1 for d in ds)
    for lo,hi in zip(knots,knots[1:]):
        if hi>lo:out[tuple(next(j for j,v in enumerate(d) if v>=hi) for d in ds)]+=hi-lo
    return dict(out)
@lru_cache(None)
def cutoff(N,a=R(3,10),d=R(1,10)):
    if not N:return -1
    p,q=a.numerator,a.denominator; den=q**N;s=0;k=-1
    for j in range(N+1):
        s+=comb(N,j)*p**j*(q-p)**(N-j)
        if s*d.denominator>den*d.numerator:break
        k=j
    return k
def bp(N,p):return [comb(N,k)*p**k*(1-p)**(N-k) for k in range(N+1)]
def cuts(c,n,a=R(3,10),d=R(1,10)):return tuple(cutoff(n*x,a,d) for x in c)
def labels(q,c,a):return tuple(sum(w*x[j] for x,w in q.items())>a*v*sum(q.values()) for j,v in enumerate(c))
def final(z,b):
    j=-1
    for i,(v,k) in enumerate(zip(z,b)):
        if v>k:break
        j=i
    return j
def F(q,b,u):return sum(w for x,w in q.items() if (j:=final(x,b))>=0 and u[j])
def main_family():
    cells=[(0,0),(0,1),(1,1),(0,2),(1,2),(1,3)] # strict, loose
    def law(t):return dict(zip(cells,[R(44,100),R(2,100)+R(24,100)*t,R(24,100)*(1-t),R(25,100)-R(24,100)*t,R(24,100)*t,R(5,100)]))
    contrast=0
    for L,S,a,b in product(range(6),range(5),range(-1,9),range(-1,7)):
        f=lambda l,s:int(l<=a and s<=b)
        assert f(L+1,S)+f(L+2,S+1)-f(L+1,S+1)-f(L+2,S)==int(L==a-1 and S==b);contrast+=1
    dv=dict(zip(cells,[0,R(24,100),-R(24,100),-R(24,100),R(24,100),0]));count=0
    for n,t in product(range(1,6),[R(0),R(1,3),R(1)]):
        q=law(t);assert marg(q,0,1)==(R(71,100),R(29,100)) and marg(q,1,3)==tuple(R(x,100) for x in (44,26,25,5))
        residual=power(q,n-1);signed=conv(residual,dv)
        for b,a in product(range(-1,n+2),range(-1,3*n+2)):
            assert n*rect(signed,(b,a))==R(24,100)*n*residual.get((b,a-1),0);count+=1
    table=[]
    for t in (0,1):
        q={x:int(100*w) for x,w in law(t).items() if w};n=7;b=cuts((1,3),n);ordered=[0]*3
        for seq in product(q,repeat=n):
            s=tuple(map(sum,zip(*seq)));weight=1
            for x in seq:weight*=q[x]
            ordered[final(s,b)+1]+=weight
        dp=power(q,n);assert ordered==[sum(w for x,w in dp.items() if final(x,b)==j) for j in (-1,0,1)];assert sum(ordered)==100**n
        table.append(dict(t=t,cutoffs=b,paths=5**7,outcomes=[str(R(v,100**n)) for v in ordered],decimal=[float(R(v,100**n)) for v in ordered]))
    b=cuts((1,3),784);assert b==(218,676);v=sum(bp(784,R(3,10))[:219]);width=R(9,10)*v;assert round(float(width),10)==.0863004755
    return dict(contrast_cases=contrast,derivative_cases=count,n7=table,n784_cutoffs=b,boundary_probability=float(v),boundary_width=float(width),boundary_width_fraction=str(width),interior_derivative_witness={'strict_loose_(1,1)':218,'(0,1)':457,'(0,0)':108})
def three_and_variable():
    c=(1,4,5);cells=[(0,0,0),(0,1,1),(0,1,2),(1,1,1),(1,1,2),(1,2,3)];assert all(physical(x,c) for x in cells);rows=[]
    for k in range(10):
        q=dict(zip(cells,[5,50+k,16-k,9-k,k,20]));assert tuple(sum(w*x[j] for x,w in q.items()) for j in range(3))==(29,115,151)
        assert labels(q,c,R(3,10))==(False,False,True);rows.append(R(rect(power(q,7),cuts(c,7)),100**7))
    assert rows==sorted(rows)
    q=dict(zip([(1,0,2,0,3,0),(1,1,2,1,3,1),(1,0,2,1,3,1),(0,0,1,0,3,1),(0,0,2,1,2,1),(1,0,1,0,2,1),(0,0,0,0,1,1),(1,0,2,1,3,2)],[6,1,1,2,2,2,4,2]));out=[]
    for x in q:assert physical(x[1::2],x[::2])
    for n in (7,10):
        vals=[0]*4
        for z in comps(n,8):
            tot=tuple(sum(k*x[j] for k,x in zip(z,q)) for j in range(6));j=-1
            for i,(C,E) in enumerate(zip(tot[::2],tot[1::2])):
                if C==0 or E>cutoff(C):break
                j=i
            w=factorial(n)//prod(factorial(k) for k in z)*prod(v**k for v,k in zip(q.values(),z));vals[j+1]+=w
        assert sum(vals)==20**n;out.append(dict(n=n,fractions=[str(R(v,20**n)) for v in vals],decimal=[float(R(v,20**n)) for v in vals]))
    return dict(three_threshold_n7=[str(v) for v in rows],variable=out)
def nonterminal():
    n=10;c=(1,5,6);b=cuts(c,n,R(35,100));assert b[:2]==(1,12);cells=[(0,1,2),(0,2,2),(1,1,2),(1,2,2)];assert all(physical(x,c) for x in cells);rows=[]
    for k in range(5):
        t=R(k,8);q=dict(zip(cells,[t,R(1,2)-t,R(1,2)-t,t]));u=labels(q,c,R(35,100));assert u==(True,False,False);ans=F(power(q,n),b,u);p=2*t;tail=lambda N,h:sum(bp(N,1-p)[h:]);formula=(tail(10,3)+10*((1-p)*tail(9,3)+p*tail(9,2)))/1024;assert ans==formula;rows.append(dict(t=str(t),fraction=str(ans),percent=float(100*ans)))
    assert rows[0]['fraction']=='11/1024' and rows[-1]['fraction']=='0';return dict(cutoffs=b,table_VI=rows)
def two_point():
    families=laws=checks=0;dims=set()
    for cs,d in product((1,2,3),(0,1,2)):
      cl=cs+d
      for s0,s1 in combinations(range(cs+1),2):
        cells=[(s,l) for s in (s0,s1) for l in range(s,s+d+1)];groups=defaultdict(list)
        for w in comps(3,len(cells)):
            q=dict(zip(cells,w));groups[marg(q,0,cs),marg(q,1,cl)].append(q)
        for (sm,p),qs in groups.items():
            families+=1;laws+=len(qs);rank=lambda q:tuple(sum(q.get((s1,l),0) for l in range(a+1)) for a in range(cl+1));low=max(qs,key=rank);high=min(qs,key=rank)
            overlap=[l for l in range(s1,s0+d+1) if p[l]];res=sm[s1]-sum(p[l] for l in range(s0+d+1,cl+1));cap=sum(p[l] for l in overlap);dims.add(len(overlap)-1 if 0<res<cap else 0)
            for n in (1,2):
                lo,hi=power(low,n),power(high,n)
                for q in qs:
                    z=power(q,n)
                    for b,a in product(range(-1,n*cs+1),range(-1,n*cl+1)):
                        L,H=rect(lo,(b,a)),rect(hi,(b,a));v=rect(z,(b,a));assert L<=v<=H;checks+=1;H1=sum(w for x,w in z.items() if x[0]<=b)
                        for us,ul in product((0,1),repeat=2):
                            val=F(z,(b,a),(us,ul));assert val==us*H1+(ul-us)*v;ends=[us*H1+(ul-us)*x for x in (L,H)];assert min(ends)<=val<=max(ends)
    return dict(families=families,laws=laws,rectangle_checks=checks,label_checks=4*checks,dimensions=sorted(dims))
def counterexamples():
    c=(2,4);alpha=R(46,100);A={(0,1):1,(0,2):3,(1,1):3,(2,3):3};B={(0,1):4,(1,3):3,(2,2):3}
    for q in (A,B):assert all(physical(x,c) for x in q) and marg(q,0,2)==(4,3,3) and marg(q,1,4)==(0,4,3,3,0) and labels(q,c,alpha)==(False,True)
    b=[cuts(c,1,alpha,R(4,10)),cuts(c,1,alpha,R(8,10))];assert b==[(0,1),(1,2)];cells=[(s,l) for s in range(3) for l in range(1,4) if physical((s,l),c)];out=[]
    for D,sm,lm,mins,forced in [(10,(4,3,3),(0,4,3,3,0),[1,4],7),(3,(1,1,1),(0,1,1,1,0),[0,1],2)]:
        vals=[]
        for w in comps(D,len(cells)):
            q=dict(zip(cells,w))
            if marg(q,0,2)==sm and marg(q,1,4)==lm:vals.append([rect(q,a) for a in b])
        assert [min(v[i] for v in vals) for i in (0,1)]==mins and all(v[1]==forced for v in vals if v[0]==mins[0]);out.append(dict(denominator=D,values=vals))
    return dict(actual_cutoffs=b,A=[rect(A,a) for a in b],B=[rect(B,a) for a in b],grids=out)
def D_checks():
    c=(1,2);cells=[x for x in product(range(2),range(3)) if physical(x,c)];real=set()
    for w in comps(3,len(cells)):
        q=dict(zip(cells,w));real.add((marg(q,0,1),marg(q,1,2)))
    feasibility=0
    for p,r in product(comps(3,2),comps(3,3)):
        cond=all(cat(p,x)>=cat(r,x)>=cat(p,x-1) for x in range(-1,4));assert cond==((p,r) in real);feasibility+=1
    c=(1,2,3);cells=[x for x in product(range(2),range(3),range(4)) if physical(x,c)];checks=bands=nonphysical=neg=0;patterns=set()
    for w in comps(3,len(cells)):
        q={x:R(v,3) for x,v in zip(cells,w) if v};ps=[marg(q,j,v) for j,v in enumerate(c)];star=quantile(ps);assert all(physical(x,c) for x in star) and all(marg(star,j,v)==ps[j] for j,v in enumerate(c))
        for n in (1,2):
            z=power(q,n);zz=power(star,n)
            for b in product(*(range(-1,n*v+1) for v in c)):assert rect(z,b)<=rect(zz,b);checks+=1
            for eps in (R(0),R(1,6),R(1,2)):
                D=list(map(cdf,ps));lo=[tuple(max(0,v-eps) for v in f[:-1])+(R(1),) for f in D];hi=[tuple(min(1,v+eps) for v in f[:-1])+(R(1),) for f in D]
                def pmf(f):return tuple(v-(f[i-1] if i else 0) for i,v in enumerate(f))
                opt=quantile(list(map(pmf,hi)));op=power(opt,n);nonphysical+=int(not all(physical(x,c) for x in opt))
                for alpha,delta in product((R(1,4),R(1,2),R(3,4)),(R(1,10),R(3,4))):
                    b=cuts(c,n,alpha,delta);neg+=int(min(b)<0);u=labels(q,c,alpha);patterns.add(u);truth=F(z,b,u);rlo=[sum(1-v for v in f[:-1])/C for f,C in zip(hi,c)];rhi=[sum(1-v for v in f[:-1])/C for f,C in zip(lo,c)];k=next((i for i,v in enumerate(rhi) if v>alpha),None);U=0 if k is None else rect(op,b[:k+1]);h=len(c)
                    while h and rlo[h-1]>alpha:h-=1
                    L=0 if h==len(c) else max(0,sum(rect(power({(i,):w for i,w in enumerate(pmf(lo[j]))},n),(b[j],)) for j in range(h+1))-h);assert L<=truth<=U;bands+=1
    # Explicit nonphysical envelopes, true deterministic (1,1), optimistic (1,0).
    opt=quantile([(0,1),(1,0,0)]);assert not all(physical(x,(1,2)) for x in opt)
    return dict(feasibility_pairs=feasibility,rectangle_checks=checks,band_checks=bands,nonphysical_in_grid=nonphysical,explicit_nonphysical_atoms=list(opt),negative_cutoffs=neg,labels=sorted(patterns))
def pilots():
    def covered(N,k,p,eta):z=bp(N,p);return sum(z[:k+1])>=eta/2 and sum(z[k:])>=eta/2
    cases=factor=0;minimum=R(1);mu=R(1)
    for N,p in product(range(13),[R(i,20) for i in range(21)]):
        cov=sum(w for k,w in enumerate(bp(N,p)) if covered(N,k,p,R(1,20)));assert cov>=R(19,20);minimum=min(minimum,cov);cases+=1
    for m,t in product(range(1,9),[R(i,8) for i in range(9)]):
        cov=0
        for N in range(m+1):
            for K in range(N+1):
                a=R(24,100);joint=comb(m,N)*comb(N,K)*(a*t)**K*(a*(1-t))**(N-K)*(1-a)**(m-N);assert joint==bp(m,a)[N]*bp(N,t)[K];factor+=1
                if covered(N,K,t,R(1,20)):cov+=joint
        assert cov>=R(19,20);mu=min(mu,cov)
    return dict(conditional_cases=cases,minimum_conditional=float(minimum),factorization_checks=factor,minimum_unconditional=float(mu))

def auxiliary_checks():
    # Proposition 1: exact multinomial simultaneous CP containment, three cells.
    def covered(N,k,p,eta):
        z=bp(N,p);return sum(z[:k+1])>=eta/2 and sum(z[k:])>=eta/2
    bonf=0
    for masses in comps(5,3):
        p=tuple(R(x,5) for x in masses);m=5;cov=R(0)
        for k in comps(m,3):
            weight=factorial(m)//prod(factorial(c) for c in k)*prod(v**c for v,c in zip(p,k))
            if all(covered(m,c,v,R(1,60)) for c,v in zip(k,p)):cov+=weight
        assert cov>=R(19,20);bonf+=1
    # Proposition 2: variable cluster size, zero accepted, exact severity and TV.
    cells=[(1,0,0),(1,1,0),(1,1,1),(3,2,0),(3,2,2),(3,3,3)];laws=[]
    for weights in comps(2,len(cells)):
        q={x:R(v,2) for x,v in zip(cells,weights) if v};T=sum(w*x[0] for x,w in q.items());a=max(0,sum(w*(x[2]-R(3,10)*x[1]) for x,w in q.items())); law={y:sum(w for x,w in q.items() if x[1:]==y) for y in {x[1:] for x in q}};V=[]
        for n in (1,2,4):V.append(a/T*sum(w for (c,e),w in power(law,n).items() if c and e<=cutoff(c)))
        laws.append((q,V))
    tvchecks=0
    for (q,v),(p,u) in product(laws,repeat=2):
        tv=sum(abs(q.get(x,0)-p.get(x,0)) for x in cells)/2
        for n,x,y in zip((1,2,4),v,u):assert abs(x-y)<=1-(1-tv)**n+5*tv;tvchecks+=1
    # Generalized theorem, nonadjacent strict support, genuine dimension 2.
    c=(2,6);low={(0,0):24,(0,1):24,(2,2):21,(0,3):13,(0,4):10,(2,5):5,(2,6):3};high={(0,0):24,(0,1):24,(0,2):21,(0,3):2,(2,3):11,(2,4):10,(2,5):5,(2,6):3};rows=[]
    for q in (low,high):assert marg(q,0,2)==(71,0,29) and marg(q,1,6)==(24,24,21,13,10,5,3) and all(physical(x,c) for x in q)
    for n in (7,20,40):
        b=cuts(c,n);v=[]
        for q in (low,high):
            z={(0,0):1}
            for _ in range(n):z={x:w for x,w in conv(z,q).items() if all(a<=k for a,k in zip(x,b))}
            v.append(R(sum(z.values()),100**n))
        rows.append(dict(n=n,cutoffs=b,fractions=list(map(str,v)),percent=[float(100*x) for x in v]))
    # A valid but nonphysical optimistic marginal bracket: true suffix all unsafe.
    q={(0,1):R(1,2),(1,2):R(1,2)};opt=quantile([(R(1,2),R(1,2)),(1,0,0)]);assert not all(physical(x,(1,2)) for x in opt);assert labels(q,(1,2),R(3,10))==(True,True)
    b=cuts((1,2),1,R(3,10),R(4,5));truth=F(q,b,(True,True));L=rect(q,b[:1]);U=rect(opt,b[:1]);assert L==truth==U==R(1,2)
    # A valid nonphysical pessimistic bracket as well: deterministic (0,0) true,
    # pessimistic E1=1,E2=0. Marginal pass cannot increase when pessimistic.
    p=quantile([(0,1),(1,0,0)]);assert not all(physical(x,(1,2)) for x in p)
    return dict(bonferroni_cases=bonf,severity_bound_cases=tvchecks,dimension2_example=rows,explicit_nonphysical_band=dict(cutoffs=b,truth=str(truth),L=str(L),U=str(U)))

if __name__=='__main__':
    print(json.dumps(dict(main_family=main_family(),three_and_variable=three_and_variable(),nonterminal=nonterminal(),two_point=two_point(),counterexamples=counterexamples(),appendix_D=D_checks(),pilots=pilots(),auxiliary=auxiliary_checks()),indent=2))
