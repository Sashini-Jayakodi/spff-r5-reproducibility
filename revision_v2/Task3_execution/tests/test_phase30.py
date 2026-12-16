import unittest,sys,itertools,math
from fractions import Fraction as Q
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from task3_core import *
from pinned_repairs import full_path,recurrence,enclosure,band_interval

def exact(E,w,a,n):
    p={(0,)*len(a):Q(1)}
    for _ in range(n):
        r={}
        for x,v in p.items():
            for e,q in zip(E,w):
                z=tuple(i+j for i,j in zip(x,e))
                if all(i<=j for i,j in zip(z,a)):r[z]=r.get(z,Q(0))+v*q
        p=r
    return sum(p.values(),Q(0)) if min(a)>=0 else Q(0)
class Phase30(unittest.TestCase):
    def test_family(self):
        for t in (0,Q(1,4),Q(1,2),Q(3,4),1):
            w=weights(t);self.assertEqual(sum(w),1)
            self.assertTrue(all(0<=s<=1 and s<=l<=s+2 for l,s in PATTERNS))
            self.assertEqual(tuple(sum(v for (l,s),v in zip(PATTERNS,w) if l==i) for i in range(4)),tuple(map(Q,('.44','.26','.25','.05'))))
            self.assertEqual(unsafe_labels(w),(False,True))
        self.assertEqual((cutoff(2352),cutoff(784)),(676,218))
    def test_reported_defects(self):
        r=full_path(.5,1,.9,.9,True);self.assertEqual((r['loose_cutoff'],r['strict_cutoff']),(2,0));self.assertEqual(r['analytic_derivative'],0)
        self.assertEqual(recurrence(1,.5,-1,0),(0.,0.))
        self.assertAlmostEqual(recurrence(1,.5,1,0)[1],.24)
        self.assertEqual(enclosure(1,0),(-1,-1,[0.,0.]))
        for f in (lambda:full_path(0,0),lambda:recurrence(0,0,0,0),lambda:enclosure(0,0)):
            with self.assertRaises(ValueError):f()
    def test_fft_recurrence_exact(self):
        for n in (1,2,4,7):
            for t in (0,Q(1,2),1):
                for alpha in (Q(1,10),Q(3,10),Q(9,10)):
                    for delta in (Q(1,10),Q(9,10)):
                        r=full_path(t,n,alpha,delta,True);a,b=r['loose_cutoff'],r['strict_cutoff'];w=weights(t);v=exact(PATTERNS,w,(a,b),n)
                        f,d=recurrence(n,t,a,b);self.assertAlmostEqual(f,float(v),places=12);self.assertAlmostEqual(r['select_loose'],f,places=12);self.assertAlmostEqual(r['analytic_derivative'],d,places=12)
    def test_integer_bounds(self):
        for n in (1,2,5):
            for t in (Q(0),Q(13,47),Q(1)):
                for a,b in itertools.product(range(-1,5),range(-1,3)):
                    w=weights(t);L,U=prefix_outer(PATTERNS,w,(a,b),n);v=exact(PATTERNS,w,(a,b),n);self.assertTrue(L<=v<=U,(L,v,U))
    def test_labels(self):
        for counts,expected in [((7,0,3,0,0,0),(False,False)),((0,0,10,0,0,0),(True,True)),((0,0,0,10,0,0),(False,True)),((6,0,4,0,0,0),(True,False))]:
            self.assertEqual(plugin(counts,2,2,1)[1],expected)
    def test_dkw(self):
        E=tuple((s,l) for l,s in PATTERNS);C=(1,3);F=empirical_cdfs(E,[44,2,24,25,0,5],C)
        self.assertEqual(F,((Q(71,100),Q(1)),(Q(44,100),Q(70,100),Q(95,100),Q(1))))
        lo,hi,eps=bands(F,C,100);self.assertTrue(float(eps)>=math.sqrt(math.log(80)/200));self.assertEqual(cdf_at(lo[0],-1),0);self.assertEqual(cdf_at(hi[0],1),1)
        self.assertEqual(lo[1][-1],hi[1][-1]);self.assertEqual(lo[1][-1],1)
        # Nonphysical but valid envelope: S=1 always, L=0 always.
        r=band_outer(((Q(0),Q(1)),(Q(1),)*4),((Q(0),Q(1)),(Q(1),)*4),C,2,(1,2));self.assertTrue(0<=r['L']<=r['U']<=1)
        # More meaningful nonphysical bracket around a physical truth.
        w=weights(Q(1,2));true=exact(E,w,(1,3),2)
        r=band_outer(((Q(0),Q(1)),(Q(0),Q(0),Q(0),Q(1))),((Q(1),Q(1)),(Q(1),)*4),C,2,(1,3));self.assertTrue(r['L']<=true<=r['U'])
        r=band_outer(F,F,C,2,(-1,3));self.assertEqual((r['L'],r['U']),(0,0))
        r=band_outer(((Q(7,10),Q(1)),(Q(1),)*4),((Q(7,10),Q(1)),(Q(1),)*4),C,2,(1,3));self.assertEqual((r['L'],r['U']),(0,0));self.assertIsNone(r['first_possible'])
    def test_cp(self):
        self.assertEqual(cp_outer(0,0),(0,1))
        for N in (1,4,15):
            for K in range(N+1):
                l,u=cp_outer(N,K);self.assertTrue(0<=l<=u<=1)
                if K:self.assertGreaterEqual(bin_tail(N,K-1,l),1-ETA/2)
                else:self.assertEqual(l,0)
                if K<N:self.assertLessEqual(bin_tail(N,K,u),ETA/2)
                else:self.assertEqual(u,1)
    def test_plugin_enclosures(self):
        for counts in ((7,0,3,0,0,0),(0,0,10,0,0,0),(0,0,0,10,0,0),(6,0,4,0,0,0),(8,1,3,4,2,1)):
            w=tuple(Q(k,sum(counts)) for k in counts);us,ul=unsafe_labels(w)
            for n,a,b in ((1,2,0),(3,3,1),(3,-1,1),(3,4,-1)):
                H1=exact(tuple((s,) for l,s in PATTERNS),w,(b,),n);H2=exact(PATTERNS,w,(a,b),n);truth=us*(H1-H2)+ul*H2
                L,U=plugin_outer(counts,n,a,b);self.assertTrue(L<=truth<=U)
    def test_dkw_band_grid(self):
        E=tuple((s,l) for l,s in PATTERNS);C=(1,3)
        # Deterministic enumeration of 56 laws with three units; exact truth,
        # checked conditional on the simultaneous band event, not pilot coverage.
        cases=0
        for counts in itertools.product(range(4),repeat=6):
            if sum(counts)!=3:continue
            F=empirical_cdfs(E,counts,C);w=tuple(Q(k,3) for k in counts);us,ul=unsafe_labels(w)
            # Widen fixed deterministic bands to include all true CDFs.
            lo,hi,_=bands(F,C,3)
            for a,b in ((1,0),(3,1),(-1,0),(1,-1)):
                for n in (1,2):
                    H1=exact(tuple((s,) for l,s in PATTERNS),w,(b,),n);H2=exact(PATTERNS,w,(a,b),n);v=us*(H1-H2)+ul*H2
                    r=band_outer(lo,hi,C,n,(b,a));self.assertTrue(r['L']<=v<=r['U']);cases+=1
        self.assertEqual(cases,448)
    def test_fallback_and_gate(self):
        from unittest.mock import patch
        from run_task3 import require_authorization
        from tempfile import TemporaryDirectory
        F=((Q(1,2),Q(1)),(Q(1,2),Q(1)))
        with patch('task3_core.prefix_outer',side_effect=ArithmeticError('forced resource failure')):
            r=band_outer(F,F,(1,1),2,(0,0));self.assertTrue(r['fallback']);self.assertEqual((r['L'],r['U']),(0,1))
        with TemporaryDirectory() as d:
            p=Path(d)/'authorization.json';p.write_text('{}')
            with self.assertRaises(SystemExit):require_authorization(p)
            p.write_text('{"authorization":"USER_AUTHORIZED_INTERNAL_EXECUTION","independent_human_review":"NOT_ESTABLISHED"}')
            self.assertEqual(require_authorization(p)["independent_human_review"],"NOT_ESTABLISHED")
            p.write_text('{"authorization":"USER_AUTHORIZED_INTERNAL_EXECUTION","independent_human_review":"PASS"}')
            with self.assertRaises(SystemExit):require_authorization(p)
    def test_seed_direction(self):
        a=np.random.Generator(np.random.PCG64(20261215));b=np.random.Generator(np.random.PCG64(20261215));self.assertTrue(np.array_equal(a.multinomial(5,[.5,.5]),b.multinomial(5,[.5,.5])))
        self.assertEqual(direction(Q(0),TAU),'supported');self.assertEqual(direction(TAU,Q(1)),'inconclusive');self.assertEqual(direction(TAU+Q(1,10000),Q(1)),'exceeded')
if __name__=='__main__':unittest.main(verbosity=2)
