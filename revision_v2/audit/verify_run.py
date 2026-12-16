"""Independent structural and summary audit; not an independent probability engine."""
import argparse,csv,json,math,statistics
from pathlib import Path
from fractions import Fraction as Q
from collections import Counter,defaultdict
import numpy as np
P=argparse.ArgumentParser();P.add_argument('directory',type=Path);P.add_argument('--partial',action='store_true');args=P.parse_args();d=args.directory
meta=json.loads((d/'run_metadata.json').read_text());pilots=[json.loads(s) for s in (d/'raw_pilots.jsonl').read_text().splitlines()];rows=[json.loads(s) for s in (d/'raw_methods.jsonl').read_text().splitlines()];ts=['0','1/4','1/2','3/4','1'];ms=[261,1044];methods=['A_DKW','B_plugin','C_CP_oracle'];keys=lambda r:(r['t'],r['m'],r['rep']);expected=[(t,m,i) for t in ts for m in ms for i in range(200)]
assert [keys(r) for r in pilots]==expected[:len(pilots)];pd={keys(r):r['counts'] for r in pilots};assert len(pd)==len(pilots)
assert [(keys(r),r['method']) for r in rows]==[(k,a) for k in expected for a in methods][:len(rows)]
streams=np.random.SeedSequence(20261215).spawn(10); regenerated={}
for (t,m),stream in zip(((t,m) for t in ts for m in ms),streams):
 x=Q(t);w=[Q(44,100),Q(2,100)+Q(24,100)*x,Q(24,100)*(1-x),Q(25,100)-Q(24,100)*x,Q(24,100)*x,Q(5,100)];rng=np.random.Generator(np.random.PCG64(stream))
 for i in range(200):
  k=(t,m,i)
  if k in pd: assert list(rng.multinomial(m,list(map(float,w))))==pd[k]
  else: break
G=defaultdict(list);truths={}
for r in rows:
 k=keys(r);counts=pd[k];assert sum(counts)==k[1] and min(counts)>=0;lo,hi=Q(r['truth_L_exact']),Q(r['truth_U_exact']);assert 0<=lo<=hi<=1;assert truths.setdefault(k[0],(lo,hi))==(lo,hi);tau=Q(1,20);td='supported' if hi<=tau else 'exceeded' if lo>tau else 'unresolved';assert r['truth_direction']==td;assert abs(r['abs_error']-abs(r['estimate']-float((lo+hi)/2)))<1e-14;assert r['seconds']>=0
 if r['method']=='B_plugin':
  L,U=map(Q,r['point_enclosure']);assert 0<=L<=U<=1;assert r['labels']==[10*(counts[2]+counts[4]+counts[5])>3*k[1],10*(counts[1]+counts[2]+2*counts[3]+2*counts[4]+3*counts[5])>9*k[1]];dec='supported' if U<=tau else 'exceeded' if L>tau else 'unresolved';assert r['decision']==dec;assert r['point_accuracy']==('unresolved' if 'unresolved' in (dec,td) else 'correct' if dec==td else 'wrong');assert r['fft_inside_point_enclosure']==(L<=Q.from_float(r['estimate'])<=U)
 else:
  L,U=Q(r['L_exact']),Q(r['U_exact']);assert 0<=L<=U<=1;assert r['L']==float(L) and r['U']==float(U);dec='supported' if U<=tau else 'exceeded' if L>tau else 'inconclusive';assert r['decision']==dec;assert r['coverage']==('covered' if L<=lo<=hi<=U else 'missed' if U<lo or hi<L else 'unresolved');assert r['direction_accuracy']==('not_wrong' if dec=='inconclusive' else 'unresolved' if td=='unresolved' else 'wrong' if td!=dec else 'not_wrong');assert r['estimate']==float((L+U)/2)
  if r['method']=='C_CP_oracle':assert r['N_conditional']==counts[2]+counts[4] and r['K_conditional']==counts[4]
 G[(k[0],k[1],r['method'])].append(r)
if not args.partial:
 assert meta['status']=='COMPLETE' and len(pilots)==2000 and len(rows)==6000 and len(G)==30
 summary=json.loads((d/'summary.json').read_text());assert len(summary)==30;assert len(list(csv.DictReader((d/'summary.csv').open())))==30
 def close(x,y):assert math.isclose(x,y,rel_tol=1e-10,abs_tol=1e-12),(x,y)
 for r in summary:
  g=G[(r['t'],r['m'],r['method'])];assert len(g)==r['reps']==200;es=sorted(x['abs_error'] for x in g)
  for key,vals in [('mean_estimate',[x['estimate'] for x in g]),('mean_abs_error',es),('mean_seconds',[x['seconds'] for x in g])]:close(r[key],statistics.mean(vals))
  close(r['median_abs_error'],statistics.median(es));close(r['sum_seconds'],sum(x['seconds'] for x in g))
  for f in (0.1,0.9,0.95):
   z=(len(es)-1)*f;i=int(z);close(r[f'p{int(f*100)}_abs_error'],es[i]+(z-i)*(es[i+1]-es[i]))
  classes={'decision': ['supported','exceeded','unresolved'] if r['method']=='B_plugin' else ['supported','exceeded','inconclusive']}
  if r['method']=='B_plugin':classes['point_accuracy']=['correct','wrong','unresolved']
  else:
   classes.update(coverage=['covered','missed','unresolved'],direction_accuracy=['wrong','not_wrong','unresolved']);close(r['mean_width_pp'],100*statistics.mean(x['U']-x['L'] for x in g));close(r['fallback_rate'],statistics.mean(x['fallback'] for x in g))
  for key,vs in classes.items():
   for v in vs:
    p=sum(x[key]==v for x in g)/len(g);close(r[key+'_'+v],p);z=1.959963984540054;den=1+z*z/len(g);mid=(p+z*z/(2*len(g)))/den;half=z*math.sqrt(p*(1-p)/len(g)+z*z/(4*len(g)**2))/den;close(r[key+'_'+v+'_wilson_low'],max(0,mid-half));close(r[key+'_'+v+'_wilson_high'],min(1,mid+half))
print(json.dumps({'status':'PARTIAL_STRUCTURE_PASS' if args.partial else 'COMPLETE_STRUCTURE_AND_SUMMARY_PASS','pilots':len(pilots),'method_rows':len(rows),'groups':len(G),'full_pilots':sum(all((k,a) in {(keys(r),r['method']) for r in rows} for a in methods) for k in pd) if args.partial else 2000,'scope':'seed replay, row order, numerical comparisons and summaries; not independent probability calculation'},indent=2))
