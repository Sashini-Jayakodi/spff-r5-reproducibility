"""Compare separately implemented Task 2 directed recurrence and Task 3 truth enclosures for all frozen t values."""
from pathlib import Path
import sys,json
from fractions import Fraction as Q
from concurrent.futures import ProcessPoolExecutor
root=Path(sys.argv[1]);sys.path.insert(0,str(root/'prior_evidence/Task2'));sys.path.insert(0,str(root/'Task3_execution/scripts'))
from verify_task2_integer_enclosure import evaluate
from task3_core import family_outer

def check(t):
    r=evaluate(784,t);independent=tuple(map(Q,r['F_enclosure']));main=family_outer(Q(t,100),784,676,218)
    assert max(independent[0],main[0])<=min(independent[1],main[1]);assert round(independent[0],8)==round(independent[1],8)==round(main[0],8)==round(main[1],8)
    return dict(t=str(Q(t,100)),task2=r,task3_enclosure=list(map(str,main)),rounded_8dp=str(round(main[0],8)),status='PASS')
if __name__=='__main__':
    with ProcessPoolExecutor(max_workers=3) as pool: rows=list(pool.map(check,[0,25,50,75,100]))
    print(json.dumps(dict(status='PASS',scope='separate directed integer recurrences, all five frozen population truths, 8-decimal agreement and overlapping enclosures',rows=rows),indent=2))
