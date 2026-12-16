"""Fixed artificial deterministic probes, no scientific random pilots."""
import json,time,platform,sys
from pathlib import Path
import numpy as np,scipy
from task3_core import *
from pinned_repairs import full_path,recurrence,enclosure

def main():
    out=[];E=tuple((s,l) for l,s in PATTERNS);counts=(5,1,3,2,1,1);n=7;a,b=cutoff(3*n),cutoff(n)
    for name,fn in [('DKW',lambda:dkw_interval(E,counts,(1,3),n,(b,a))),('plugin',lambda:plugin(counts,n,a,b)),('CP',lambda:oracle_interval(counts,n,a,b)),('certified_n7',lambda:enclosure(7,0))]:
        start=time.perf_counter();val=fn();out.append(dict(probe=name,elapsed_seconds=time.perf_counter()-start,result=val))
    # One full-grid deterministic numerical capacity probe, not a pilot and not a
    # new scientific truth scenario. Arbitrary one-atom exact law tests grid allocation.
    # Nontrivial n=784 reference endpoint already published, recompute only for regression.
    start=time.perf_counter();iv=family_outer(Q(0),784,676,218);dt=time.perf_counter()-start
    old=(Q('0.03534070995625416'),Q('0.03534071013001538'))
    assert iv[0]<=old[1] and old[0]<=iv[1]
    out.append(dict(probe='existing published t=0 endpoint regression; no new pilots',elapsed_seconds=dt,result=iv))
    try:
        import resource
        rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss; rss_unit='KiB on Linux; bytes on macOS'
    except ImportError:rss=None;rss_unit='not available'
    result=dict(purpose='prerequisite deterministic preflight only',python=sys.version,numpy=np.__version__,scipy=scipy.__version__,platform=platform.platform(),peak_rss=rss,peak_rss_unit=rss_unit,probes=out)
    print(json.dumps(result,indent=2,default=str))
if __name__=='__main__':main()
