"""Exact integer checks for the two-point strict-count extension.
Standard library only. Run python task1_step2_checks.py > results.json.
All probabilities checked with integer or rational arithmetic.
"""
from fractions import Fraction as F
from math import comb
from itertools import combinations
import json

def compositions(total,k):
    if k==1:
        yield (total,);return
    for x in range(total+1):
        for rest in compositions(total-x,k-1):yield (x,)+rest

def extremizers(p, s0,s1,d,mass1):
    """p integer weights for loose counts 0,...,c; mass1 strict upper weight."""
    A=set(range(s0,s0+d+1));B=set(range(s1,s1+d+1)); I=sorted(A&B)
    if any(w and l not in A|B for l,w in enumerate(p)):raise ValueError('outside support')
    forced=sum(p[l] for l in B-A); R=mass1-forced; capacity=sum(p[l] for l in I)
    if not 0<=R<=capacity:raise ValueError('infeasible residual')
    def construct(order):
        r=[p[l] if l in B-A else 0 for l in range(len(p))]; remaining=R
        for l in order:
            r[l]=min(remaining,p[l]);remaining-=r[l]
        assert remaining==0
        return {(s,l):w for l in range(len(p)) for s,w in [(s0,p[l]-r[l]),(s1,r[l])] if w}
    return construct(I),construct(reversed(I))

def conv(a,b):
    out={}
    for (s,l),v in a.items():
        for (i,j),w in b.items():out[s+i,l+j]=out.get((s+i,l+j),0)+v*w
    return out

def cdf(a,smax,lmax):
    z=[[0]*(lmax+1) for _ in range(smax+1)]
    for (s,l),w in a.items():z[s][l]=w
    for s in range(smax+1):
        for l in range(lmax+1):z[s][l]+=(z[s-1][l] if s else 0)+(z[s][l-1] if l else 0)-(z[s-1][l-1] if s and l else 0)
    return tuple(v for row in z for v in row)

def grid():
    laws=checks=families=0
    for cs in range(1,4):
        for d in range(4):
            cl=cs+d
            for s0,s1 in combinations(range(cs+1),2):
                cells=[(s,l) for s in (s0,s1) for l in range(s,s+d+1)];cache={}
                for weights in compositions(4,len(cells)):
                    q=dict((k,w) for k,w in zip(cells,weights) if w)
                    p=tuple(sum(q.get((s,l),0) for s in (s0,s1)) for l in range(cl+1));m=sum(q.get((s1,l),0) for l in range(cl+1))
                    if (p,m) not in cache:
                        lo,hi=extremizers(p,s0,s1,d,m); a=b={(0,0):1}; out=[]
                        for n in (1,2,3):
                            a=conv(a,lo);b=conv(b,hi);out.append((cdf(a,n*cs,n*cl),cdf(b,n*cs,n*cl)))
                        cache[p,m]=out; families+=1
                    a={(0,0):1}
                    for n,(lo,hi) in enumerate(cache[p,m],1):
                        a=conv(a,q);v=cdf(a,n*cs,n*cl)
                        assert all(x<=y<=z for x,y,z in zip(lo,v,hi))
                        checks+=len(v)
                    laws+=1
    # explicitly reject unsupported and infeasible marginals
    for args in [([0,1,0,0],0,3,0,0),([1,0,1],0,1,1,0)]:
        try:extremizers(*args)
        except ValueError:pass
        else:raise AssertionError('infeasible input accepted')
    return {'law_configurations':laws,'marginal_family_configurations':families,'rectangle_checks':checks,'denominator':4,'strict_acceptance_counts':[1,2,3],'increment_budgets':[0,1,2,3],'n':[1,2,3],'note':'Counts include configurations shared across different supports; not distinct distributions across configurations.'}

def cutoff(N,alpha,delta):
    k=-1;c=F(0)
    for j in range(N+1):
        c+=comb(N,j)*alpha**j*(1-alpha)**(N-j)
        if c>delta:break
        k=j
    return k

def prefix(q,n,b,a):
    z={(0,0):1}
    for _ in range(n):z={k:v for k,v in conv(z,q).items() if k[0]<=b and k[1]<=a}
    return F(sum(z.values()),sum(q.values())**n)

def example():
    p=[24,24,21,13,10,5,3];lo,hi=extremizers(p,0,2,4,29);out=[]
    for n in (7,20,40):
        b=cutoff(2*n,F(3,10),F(1,10));a=cutoff(6*n,F(3,10),F(1,10));L=prefix(lo,n,b,a);U=prefix(hi,n,b,a)
        out.append({'n':n,'strict_cutoff':b,'loose_cutoff':a,'lower_fraction':str(L),'upper_fraction':str(U),'lower_percent':float(100*L),'upper_percent':float(100*U)})
    return {'strict_counts':[0,2],'strict_acceptance':2,'loose_acceptance':6,'loose_marginal_weights':p,'strict_upper_weight':29,'strict_risk':str(F(29,100)),'loose_risk':str(F(sum(l*w for l,w in enumerate(p)),600)),'dimension':2,'results':out}

def audit_counterexample():
    # rows S=0,1,2; columns L=1,2,3; row and column masses .4,.3,.3
    A={(0,1):1,(0,2):3,(1,1):3,(2,3):3}
    B={(0,1):4,(1,3):3,(2,2):3}
    alpha=F(46,100); settings=[]
    for delta in (F(2,5),F(4,5)):
        b=cutoff(2,alpha,delta);a=cutoff(4,alpha,delta)
        settings.append({'delta':str(delta),'strict_cutoff':b,'loose_cutoff':a,'A':str(prefix(A,1,b,a)),'B':str(prefix(B,1,b,a))})
    assert settings[0]['A']=='1/10' and settings[1]['B']=='2/5'
    # Enumerate every feasible integer-weight law on denominator 10 for these margins.
    cells=[(s,l) for s in range(3) for l in range(1,4) if 0<=l-s<=2]; vals=[]
    for w in compositions(10,len(cells)):
        q=dict(zip(cells,w))
        if [sum(q.get((s,l),0) for l in range(1,4)) for s in range(3)]!=[4,3,3]:continue
        if [sum(q.get((s,l),0) for s in range(3)) for l in range(1,4)]!=[4,3,3]:continue
        vals.append((prefix(q,1,0,1),prefix(q,1,1,2)))
    mins=tuple(min(v[i] for v in vals) for i in range(2));assert mins==(F(1,10),F(2,5)) and mins not in vals
    return {'strict_risk':'9/20','loose_risk':'19/40','alpha':str(alpha),'n':1,'settings':settings,'minima':[str(x) for x in mins],'feasible_grid_laws':len(vals),'simultaneous_minimum_exists':False,'note':'Analytical proof for all real masses in memo; different nominal levels, illustrative only.'}

if __name__=='__main__':print(json.dumps({'grid':grid(),'example':example(),'audit_counterexample':audit_counterexample()},indent=2))
