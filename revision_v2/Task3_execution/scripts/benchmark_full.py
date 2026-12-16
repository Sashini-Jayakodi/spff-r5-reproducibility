import json,time,sys,platform
from task3_core import *
for counts in [(114,5,31,65,33,13),(450,80,120,180,160,54)]:
 for name,fn in [('A_DKW',lambda:dkw_interval(tuple((s,l) for l,s in PATTERNS),counts,(1,3),784,(218,676))),('B_plugin',lambda:(plugin(counts,784,676,218),plugin_outer(counts,784,676,218))),('C_CP_oracle',lambda:oracle_interval(counts,784,676,218))]:
  start=time.perf_counter();fn();print(json.dumps(dict(m=sum(counts),method=name,seconds=time.perf_counter()-start)),flush=True)
