"""FROZEN candidate main protocol. Not executed in Phase 3.0.
Task 4 process-only revision: explicit user authorization; independent review not established.
Run from new output directory, preserving all raw rows. No selection of pilots.
"""
import argparse,csv,json,hashlib,platform,sys,time,math
from pathlib import Path
from fractions import Fraction as Q
import numpy as np, scipy
from task3_core import *
SCENARIOS=(Q(0),Q(1,4),Q(1,2),Q(3,4),Q(1));BUDGETS=(261,1044);REPS=200
SEED=20261215;N=784;A=676;B=218

def require_authorization(path):
    data=json.loads(path.read_text(encoding='utf-8-sig'))
    if data.get('authorization')!='USER_AUTHORIZED_INTERNAL_EXECUTION' or data.get('independent_human_review')!='NOT_ESTABLISHED':
        raise SystemExit('BLOCKED: explicit internal execution authorization required; independent review must not be asserted')
    return data

def truth_dir(iv):return 'supported' if iv[1]<=TAU else 'exceeded' if iv[0]>TAU else 'unresolved'
def coverage(L,U,truth):
    return 'covered' if L<=truth[0] and truth[1]<=U else 'missed' if U<truth[0] or truth[1]<L else 'unresolved'
def wilson(k,n):
    z=1.959963984540054;p=k/n;den=1+z*z/n;mid=(p+z*z/(2*n))/den;half=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/den
    return max(0,mid-half),min(1,mid+half)
def rate(rows,key,value):
    n=len(rows);k=sum(r[key]==value for r in rows);l,u=wilson(k,n);return {key+'_'+value:k/n,key+'_'+value+'_wilson_low':l,key+'_'+value+'_wilson_high':u}
def rss():
    try:
        import resource
        return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    except ImportError:return None

def summarize(rows):
    summary=[]
    for t in SCENARIOS:
        for m in BUDGETS:
            for method in ('A_DKW','B_plugin','C_CP_oracle'):
                sub=[r for r in rows if r['t']==str(t) and r['m']==m and r['method']==method];assert len(sub)==REPS
                errors=[r['abs_error'] for r in sub];row=dict(t=str(t),m=m,method=method,reps=len(sub),truth_L=sub[0]['truth_L'],truth_U=sub[0]['truth_U'],mean_estimate=float(np.mean([r['estimate'] for r in sub])),mean_abs_error=float(np.mean(errors)),median_abs_error=float(np.median(errors)),p10_abs_error=float(np.quantile(errors,.1)),p90_abs_error=float(np.quantile(errors,.9)),p95_abs_error=float(np.quantile(errors,.95)),max_truth_numerical_error=max(r['truth_U']-r['truth_L'] for r in sub)/2,mean_seconds=float(np.mean([r['seconds'] for r in sub])),sum_seconds=sum(r['seconds'] for r in sub))
                if method=='B_plugin':
                    for v in ('supported','exceeded','unresolved'):row.update(rate(sub,'decision',v))
                    for v in ('correct','wrong','unresolved'):row.update(rate(sub,'point_accuracy',v))
                else:
                    row.update(mean_width_pp=100*float(np.mean([r['U']-r['L'] for r in sub])),fallback_rate=float(np.mean([r['fallback'] for r in sub])))
                    for v in ('covered','missed','unresolved'):row.update(rate(sub,'coverage',v))
                    for v in ('supported','exceeded','inconclusive'):row.update(rate(sub,'decision',v))
                    for v in ('wrong','not_wrong','unresolved'):row.update(rate(sub,'direction_accuracy',v))
                summary.append(row)
    return summary

def main(authorization,out):
    auth=require_authorization(authorization)
    if out.exists():raise SystemExit('Choose a new output directory; no overwrite.')
    out.mkdir(parents=True);start=time.perf_counter()
    assert (cutoff(3*N),cutoff(N))==(A,B)
    meta=dict(protocol='Task3 frozen v1',seed=SEED,bit_generator='PCG64',replications=REPS,scenarios=list(map(str,SCENARIOS)),budgets=BUDGETS,python=sys.version,numpy=np.__version__,scipy=scipy.__version__,platform=platform.platform(),authorization=auth,status='RUNNING')
    (out/'run_metadata.json').write_text(json.dumps(meta,indent=2))
    E=tuple((s,l) for l,s in PATTERNS);rows=[];pilots=[]
    # Independent deterministic streams in frozen scenario/budget order.
    streams=np.random.SeedSequence(SEED).spawn(len(SCENARIOS)*len(BUDGETS));j=0
    with (out/'raw_methods.jsonl').open('x') as raw,(out/'raw_pilots.jsonl').open('x') as obs:
        for t in SCENARIOS:
            truth=family_outer(t,N,A,B);truthmid=float(sum(truth)/2);td=truth_dir(truth)
            for m in BUDGETS:
                rng=np.random.Generator(np.random.PCG64(streams[j]));j+=1
                for rep in range(REPS):
                    counts=tuple(map(int,rng.multinomial(m,list(map(float,weights(t))))));key=dict(t=str(t),m=m,rep=rep)
                    pr=dict(key,counts=counts);obs.write(json.dumps(pr)+'\n');obs.flush();pilots.append(pr)
                    for method in ('A_DKW','B_plugin','C_CP_oracle'):
                        timer=time.perf_counter();base=dict(key,method=method,truth_L=float(truth[0]),truth_U=float(truth[1]),truth_L_exact=str(truth[0]),truth_U_exact=str(truth[1]),truth_direction=td)
                        if method=='A_DKW':
                            z=dkw_interval(E,counts,(1,3),N,(B,A));L,U=z['L'],z['U'];fallback=z['fallback'];base.update(first_possible=z['first_possible'],first_definite_suffix=z['first_definite_suffix'],epsilon=str(z['epsilon']),risk_lower=list(map(str,z['risk_lower'])),risk_upper=list(map(str,z['risk_upper'])))
                        elif method=='C_CP_oracle':
                            L,U,fallback=oracle_interval(counts,N,A,B);base.update(N_conditional=counts[2]+counts[4],K_conditional=counts[4])
                        else:
                            estimate,labels=plugin(counts,N,A,B)
                            try:iv=plugin_outer(counts,N,A,B);pd=truth_dir(iv)
                            except (ArithmeticError,MemoryError):iv=(Q(0),Q(1));pd='unresolved'
                            base.update(estimate=estimate,labels=labels,point_enclosure=list(map(str,iv)),decision=pd,point_accuracy='unresolved' if 'unresolved' in (pd,td) else 'correct' if pd==td else 'wrong',fft_inside_point_enclosure=iv[0]<=Q.from_float(estimate)<=iv[1])
                        if method!='B_plugin':
                            dec=direction(L,U);base.update(L=float(L),U=float(U),L_exact=str(L),U_exact=str(U),fallback=fallback,estimate=float((L+U)/2),decision=dec,coverage=coverage(L,U,truth),direction_accuracy='not_wrong' if dec=='inconclusive' else 'unresolved' if td=='unresolved' else 'wrong' if td!=dec else 'not_wrong')
                        base.update(abs_error=abs(base['estimate']-truthmid),seconds=time.perf_counter()-timer);rows.append(base);raw.write(json.dumps(base)+'\n');raw.flush()
                print('Completed frozen setting',t,m,flush=True)
    summary=summarize(rows);(out/'summary.json').write_text(json.dumps(summary,indent=2))
    keys=list(dict.fromkeys(k for r in summary for k in r))
    with (out/'summary.csv').open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=keys);w.writeheader();w.writerows(summary)
    table=['| t | m | Method | Mean abs. error (pp) | Mean width (pp) | Coverage confirmed | Inconclusive |','|---|---:|---|---:|---:|---:|---:|']
    for r in summary:
        def fmt(k,mul=1):return f'{r[k]*mul:.4f}' if k in r else '—'
        table.append(f"| {r['t']} | {r['m']} | {r['method']} | {fmt('mean_abs_error',100)} | {fmt('mean_width_pp')} | {fmt('coverage_covered',100)}% | {fmt('decision_inconclusive',100)}% |")
    (out/'manuscript_table.md').write_text('\n'.join(table)+'\n')
    meta.update(status='COMPLETE',pilots=len(pilots),method_rows=len(rows),seconds=time.perf_counter()-start,peak_rss=rss(),rss_unit='KiB Linux; bytes macOS; null Windows');(out/'run_metadata.json').write_text(json.dumps(meta,indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--authorization',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();main(a.authorization,a.out)
