"""Exact integer checks of candidate two-stage theorem; no repository changes.
Run: python task1_exact_checks.py. Standard library only.
"""
from fractions import Fraction
from math import comb
import json


def compositions(total, parts):
    if parts == 1:
        yield (total,)
    else:
        for k in range(total + 1):
            for rest in compositions(total-k, parts-1):
                yield (k,) + rest


def law(p, r):
    return {(s,l): w for l in range(len(p)) for s,w in [(0,p[l]-r[l]),(1,r[l])] if w}


def extremes(p, s_mass):
    c=len(p)-1
    assert c >= 1 and p[-1] <= s_mass <= sum(p)-p[0]
    def fill(order):
        r=[0]*len(p); r[-1]=p[-1]; left=s_mass-p[-1]
        for l in order:
            r[l]=min(left,p[l]); left-=r[l]
        assert left == 0
        return law(p,r)
    return fill(range(1,c)),fill(range(c-1,0,-1))


def convolve(d,q):
    out={}
    for (s,l),v in d.items():
        for (i,j),w in q.items():
            key=(s+i,l+j)
            out[key]=out.get(key,0)+v*w
    return out


def cdf(d,n,c):
    rows=[[0]*(n*c+1) for _ in range(n+1)]
    for (s,l),v in d.items(): rows[s][l]=v
    for s in range(n+1):
        for l in range(n*c+1):
            rows[s][l]+=(rows[s-1][l] if s else 0)+(rows[s][l-1] if l else 0)-(rows[s-1][l-1] if s and l else 0)
    return [v for row in rows for v in row]


def exact_grid():
    # Exhaust every integer joint law with denominator 5, all feasible
    # marginal families for c=1,...,5, and every nonnegative cutoff at n=1,2,3.
    cases=checks=0
    for c in range(1,6):
        cells=[(s,l) for s in (0,1) for l in range(s,s+c)]
        cache={}
        for weights in compositions(5,len(cells)):
            q={cell:w for cell,w in zip(cells,weights) if w}
            p=tuple(sum(q.get((s,l),0) for s in (0,1)) for l in range(c+1))
            sm=sum(q.get((1,l),0) for l in range(c+1))
            if (p,sm) not in cache:
                lo,hi=extremes(p,sm); dl=dh={(0,0):1}; arr=[]
                for n in (1,2,3):
                    dl=convolve(dl,lo); dh=convolve(dh,hi)
                    arr.append((cdf(dl,n,c),cdf(dh,n,c)))
                cache[p,sm]=arr
            d={(0,0):1}
            for n,(lows,highs) in enumerate(cache[p,sm],1):
                d=convolve(d,q); vals=cdf(d,n,c)
                assert all(a<=v<=b for a,v,b in zip(lows,vals,highs))
                checks+=len(vals)
            cases+=1
    return {'integer_joint_laws':cases,'cdf_rectangle_checks':checks,'denominator':5,'cluster_sizes':[1,2,3],'loose_counts':[1,2,3,4,5]}


def cutoff(N,alpha=Fraction(3,10),delta=Fraction(1,10)):
    a,b=alpha.numerator,alpha.denominator; den=b**N; tot=0;k=-1
    for j in range(N+1):
        tot+=comb(N,j)*a**j*(b-a)**(N-j)
        if tot*delta.denominator>den*delta.numerator: break
        k=j
    return k


def prefix(q,n,a,b):
    if min(a,b)<0:return Fraction(0)
    d={(0,0):1}
    for _ in range(n):
        d={k:v for k,v in convolve(d,q).items() if k[0]<=b and k[1]<=a}
    return Fraction(sum(d.values()),sum(q.values())**n)


def example():
    p=[31,23,22,13,6,5]; s_mass=29; lo,hi=extremes(p,s_mass)
    out=[]
    for n in (7,20,40):
        a,b=cutoff(5*n),cutoff(n); L,U=prefix(lo,n,a,b),prefix(hi,n,a,b)
        out.append({'n':n,'loose_cutoff':a,'strict_cutoff':b,'lower_fraction':str(L),'upper_fraction':str(U),'lower_percent':float(100*L),'upper_percent':float(100*U)})
    # Recover manuscript's original six-cell endpoints exactly at n=7.
    l0,h0=extremes([44,26,25,5],29)
    assert l0=={(0,0):44,(0,1):2,(1,1):24,(0,2):25,(1,3):5}
    assert h0=={(0,0):44,(0,1):26,(0,2):1,(1,2):24,(1,3):5}
    return {'loose_marginal_weights':p,'strict_error_weight':s_mass,'dimension':3,'strict_risk':.29,'loose_risk':.31,'results':out}


def counterexample():
    # All permutation vertices of the 3x3 doubly stochastic support.
    from itertools import permutations
    feasible=[p for p in permutations((1,2,3)) if all(s<=l<=s+2 for s,l in enumerate(p))]
    cdfs=[(int(p[0]<=1),sum(l<=2 for l in p[:2])) for p in feasible]
    minima=tuple(min(v[i] for v in cdfs) for i in range(2))
    assert minima not in cdfs
    # A convex combination can attain both minima only if each positive-weight
    # vertex does so. There is none; analytical proof in the memo.
    return {'feasible_permutations':feasible,'rectangle_masses_in_thirds':cdfs,'coordinatewise_minima_in_thirds':minima}

if __name__=='__main__':
    print(json.dumps({'grid':exact_grid(),'example':example(),'counterexample':counterexample()},indent=2))
