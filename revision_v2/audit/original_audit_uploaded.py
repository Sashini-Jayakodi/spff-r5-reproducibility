import csv,json,zipfile,hashlib,math,statistics,sys
from pathlib import Path
from fractions import Fraction as Q
from collections import Counter
from io import TextIOWrapper
base=Path(sys.argv[1]); old=Path(sys.argv[2]); d=base/'main_results'
rows=[json.loads(x) for x in (d/'raw_methods.jsonl').read_text().splitlines()]; pilots=[json.loads(x) for x in (d/'raw_pilots.jsonl').read_text().splitlines()]; summary=json.loads((d/'summary.json').read_text()); meta=json.loads((d/'run_metadata.json').read_text());
assert meta['status']=='COMPLETE' and meta['seed']==20261215 and meta['replications']==200 and meta['pilots']==2000 and meta['method_rows']==6000 and meta['numpy']=='2.3.5' and meta['scipy']=='1.17.0'
assert len(list(base.glob('*.exit.txt')))==9 and all(x.read_text().strip()=='0' for x in base.glob('*.exit.txt'))
with (d/'summary.csv').open() as f: cs=list(csv.DictReader(f))
assert len(cs)==len(summary)==30
for a,b in zip(summary,cs):
 for k,v in b.items():
  if k not in a: assert v==''
  elif isinstance(a[k],str): assert a[k]==v
  else: assert float(v)==a[k]
with zipfile.ZipFile(old) as z:
 t=json.loads(z.read('retry_evidence/five_truths.json')); assert t['status']=='PASS'
 truth={x['t']:tuple(map(Q,x['task3_enclosure'])) for x in t['rows']}; assert len(truth)==5
 for r in rows:
  L,U=truth[r['t']]; assert (Q(r['truth_L_exact']),Q(r['truth_U_exact']))==(L,U); assert r['truth_L']==float(L) and r['truth_U']==float(U)
 pp=[json.loads(x) for x in z.read('retry_evidence/main_results/raw_pilots.jsonl').splitlines()]; assert pp==pilots[:len(pp)]
 rr=[json.loads(x) for x in z.read('retry_evidence/main_results/raw_methods.jsonl').splitlines()];
 # Cross-platform FFT may differ in last bits; exact fields must match, float fields compared at absolute 1e-12.
 for a,b in zip(rr,rows):
  assert a.keys()==b.keys()
  for k,v in a.items():
   if k=='seconds':continue
   if isinstance(v,float):assert math.isclose(v,b[k],rel_tol=1e-12,abs_tol=1e-12),(k,v,b[k])
   else:assert v==b[k],(k,v,b[k])
 result={'status':'PASS','scope':'additional archive, metadata, CSV values, truth linkage, partial deterministic prefix comparison; no full probability rerun','pilot_prefix_matches':len(pp),'method_prefix_matches':len(rr),'truths_percent':{k:float((v[0]+v[1])/2)*100 for k,v in truth.items()},'method_counts':{}}
for method in ('A_DKW','B_plugin','C_CP_oracle'):
 g=[x for x in rows if x['method']==method];s=[x for x in summary if x['method']==method]; out={'records':len(g),'mean_abs_error_pp':100*statistics.mean(x['abs_error'] for x in g)}
 for k in ('coverage','decision','point_accuracy','direction_accuracy','fallback','fft_inside_point_enclosure'):
  if k in g[0]:out[k]={str(a):b for a,b in Counter(x[k] for x in g).items()}
 if 'mean_width_pp' in s[0]:out['setting_mean_width_range_pp']=[min(x['mean_width_pp'] for x in s),max(x['mean_width_pp'] for x in s)]
 result['method_counts'][method]=out
print(json.dumps(result,indent=2))
