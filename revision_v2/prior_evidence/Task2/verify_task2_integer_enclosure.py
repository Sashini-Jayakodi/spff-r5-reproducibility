"""Independent integer fixed-point certified enclosures (requires NumPy).
No FFT or float in the arithmetic of probabilities. Output decimal strings are exact.
Run python verify_task2_integer_enclosure.py > task2_integer_enclosure_results.json
"""
from fractions import Fraction as R
from decimal import Decimal, localcontext
import json
import numpy as np
from verify_task2_exact import cutoff, bp
S=10**17

def dec(x):
    with localcontext() as ctx:
        ctx.prec=60
        return str(Decimal(x.numerator)/Decimal(x.denominator))

def evaluate(n,t100):
    a,b=cutoff(3*n),cutoff(n); assert a>=0 and b>=0
    k=24*t100//100; assert 24*t100%100==0
    cells=list(zip([(0,0),(1,0),(1,1),(2,0),(2,1),(3,1)],[44,2+k,24-k,25-k,k,5]));assert sum(w for _,w in cells)==100
    # By induction the upper grid maximum is <= S+i after i steps: each new
    # numerator is a weighted average numerator with weights summing to 100,
    # and ceil adds < 1. The upper grid sum <= S+i*M, by truncation and
    # mass conservation before rounding; therefore all uint64 operations fit.
    M=(a+1)*(b+1);limit=2**64-1
    assert 100*(S+n)+99<=limit and S+n*M<=limit
    lo=np.zeros((a+1,b+1),dtype=np.uint64);hi=lo.copy();lo[0,0]=hi[0,0]=S
    d=None
    for i in range(n):
        if i==n-1:
            d=(R(24*n*int(lo[a-1,b]),100*S),R(24*n*int(hi[a-1,b]),100*S)) if a>=1 else (R(0),R(0))
        L=np.zeros_like(lo);U=np.zeros_like(hi)
        for (l,s),w in cells:
            if not w or l>a or s>b:continue
            L[l:,s:]+=lo[:a+1-l,:b+1-s]*np.uint64(w)
            U[l:,s:]+=hi[:a+1-l,:b+1-s]*np.uint64(w)
        lo=L//np.uint64(100);hi=(U+np.uint64(99))//np.uint64(100)
        assert int(hi.max())<=S+i+1 and int(hi.sum(dtype=np.uint64))<=S+(i+1)*M
        assert np.all(lo<=hi)
    iv=(R(int(lo.sum(dtype=np.uint64)),S),R(int(hi.sum(dtype=np.uint64)),S))
    assert iv[0]<=iv[1] and d[0]<=d[1]
    H1=sum(bp(n,R(29,100))[:b+1]); no=1-H1; safe=(H1-iv[1],H1-iv[0])
    # No certificate is exact rational; safe interval inherits the enclosure.
    assert safe[0]>=0 and iv[1]<=H1
    return dict(no_certificate_approx=float(no),strict_pass_approx=float(H1),strict_safe_enclosure_approx=[float(x) for x in safe],n=n,t=str(R(t100,100)),cutoffs_loose_strict=[a,b],F_enclosure=list(map(dec,iv)),F_width=dec(iv[1]-iv[0]),derivative_enclosure=list(map(dec,d)),rounded_8dp_agree=round(iv[0],8)==round(iv[1],8),rounded_8dp=str(round(iv[0],8)))
if __name__=='__main__':
    rows=[evaluate(n,t) for n,t in [(7,0),(7,100),(784,0),(784,100)]]
    assert all(r['rounded_8dp_agree'] for r in rows)
    assert round(R(rows[2]['F_enclosure'][0]),8)==R('0.03534071') and round(R(rows[3]['F_enclosure'][0]),8)==R('0.07456657')
    print(json.dumps(dict(method='uint64 fixed point, exact directed integer division',scale=S,numpy=np.__version__,rows=rows),indent=2))
