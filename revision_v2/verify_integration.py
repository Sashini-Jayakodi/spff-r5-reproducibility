"""Verify the revision payload, data linkage, and optionally exact Git blobs.
Does not recompute every probability or establish human review.
"""
import argparse,csv,hashlib,json,math,subprocess,sys
from pathlib import Path
from fractions import Fraction as Q
ROOT=Path(__file__).resolve().parent
BASE='9fbbed4b4f3add12a2fb5b308a2a65af31226e67'
def check(ok,msg):
    if not ok: raise RuntimeError(msg)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def manifest():
    entries={}
    for line in (ROOT/'SHA256SUMS.txt').read_text(encoding='utf-8').splitlines():
        h,n=line.split('  ',1);check(n not in entries,'duplicate manifest path');entries[n]=h
    actual={p.relative_to(ROOT).as_posix() for p in ROOT.rglob('*') if p.is_file() and p.name!='SHA256SUMS.txt' and '__pycache__' not in p.parts and p.suffix!='.pyc'}
    check(actual==set(entries),f'inventory mismatch: {actual ^ set(entries)}')
    for n,h in entries.items():check(sha(ROOT/n)==h,'SHA256 mismatch '+n)
    prov=json.loads((ROOT/'SOURCE_PROVENANCE.json').read_text());
    for n,d in prov.items():check(entries[n]==d['sha256'],'source provenance mismatch '+n)
    return set(entries)|{'SHA256SUMS.txt'}
def scientific():
    d=ROOT/'evidence/completed';r=d/'main_results'
    meta=json.loads((r/'run_metadata.json').read_text());check(meta['status']=='COMPLETE' and meta['seed']==20261215 and meta['pilots']==2000 and meta['method_rows']==6000 and meta['numpy']=='2.3.5' and meta['scipy']=='1.17.0','metadata')
    exits=list(d.glob('*.exit.txt'));check(len(exits)==9 and all(p.read_text(encoding='utf-8-sig').strip()=='0' for p in exits),'exit codes')
    rows=[json.loads(s) for s in (r/'raw_methods.jsonl').read_text().splitlines()];pilots=[json.loads(s) for s in (r/'raw_pilots.jsonl').read_text().splitlines()]
    check(len(rows)==6000 and len(pilots)==2000,'record counts')
    ss=json.loads((r/'summary.json').read_text());cs=list(csv.DictReader((r/'summary.csv').open(newline='')));check(len(ss)==len(cs)==30,'summary count')
    for a,b in zip(ss,cs):
        for k,v in b.items():check((v=='' if k not in a else a[k]==v if isinstance(a[k],str) else float(v)==a[k]),'CSV/JSON mismatch '+k)
    truths=json.loads((ROOT/'retry_evidence/five_truths.json').read_text());check(truths['status']=='PASS','truth status');t={a['t']:tuple(map(Q,a['task3_enclosure'])) for a in truths['rows']};check(len(t)==5,'truth count')
    for x in rows:check((Q(x['truth_L_exact']),Q(x['truth_U_exact']))==t[x['t']],'truth linkage')
    pp=[json.loads(s) for s in (ROOT/'evidence/interrupted_prefix/raw_pilots.jsonl').read_text().splitlines()];rr=[json.loads(s) for s in (ROOT/'evidence/interrupted_prefix/raw_methods.jsonl').read_text().splitlines()];check(len(pp)==112 and len(rr)==334 and pp==pilots[:112],'prefix pilot match')
    for a,b in zip(rr,rows):
        check(a.keys()==b.keys(),'prefix keys')
        for k,v in a.items():
            if k!='seconds':check(math.isclose(v,b[k],rel_tol=1e-12,abs_tol=1e-12) if isinstance(v,float) else v==b[k],'prefix mismatch '+k)
    q=json.loads((ROOT/'evidence/baseline/local_outputs/fresh_quick/quick_summary.json').read_text());f=json.loads((ROOT/'evidence/baseline/local_outputs/fresh_full/verification_summary.json').read_text());check(q['new_report_numeric_match'] and q['full_suite_rerun'] is False and len(f['scripts_executed'])==14 and f['expected_json_reports_matched']==9,'baseline scope');b=(ROOT/'evidence/baseline/verified_commit.txt').read_bytes();check(b.decode('utf-16' if b.startswith((b'\xff\xfe',b'\xfe\xff')) else 'utf-8-sig').strip()==BASE,'baseline commit')
    return {'pilots':len(pilots),'methods':len(rows),'summary_rows':len(ss),'truth_linkage':len(rows),'prefix_pilots':len(pp),'prefix_methods':len(rr),'baseline_reports':9}
def git(*args):return subprocess.check_output(['git','-C',str(ROOT.parent),*args])
def verify_git(files,ref):
    expected={'revision_v2/'+n:hashlib.sha1(f'blob {(ROOT/n).stat().st_size}\0'.encode()+(ROOT/n).read_bytes()).hexdigest() for n in files}
    found={}
    if ref=='INDEX':
        for entry in git('ls-files','-s','-z','--','revision_v2').split(b'\0'):
            if entry:
                meta,path=entry.split(b'\t',1);mode,h,stage=meta.decode().split();check(mode=='100644' and stage=='0','unexpected index mode/stage');found[path.decode()]=h
        changed=git('diff','--cached','--name-only','-z',BASE).decode().split('\0')
    else:
        for entry in git('ls-tree','-r','-z',ref,'--','revision_v2').split(b'\0'):
            if entry:
                meta,path=entry.split(b'\t',1);mode,kind,h=meta.decode().split();check(mode=='100644' and kind=='blob','unexpected tree mode/type');found[path.decode()]=h
        changed=git('diff','--name-only','-z',BASE,ref).decode().split('\0')
    check(found==expected,'Git blob inventory/content mismatch');check(set(filter(None,changed))==set(expected),'baseline change or missing revision files');return len(found)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--git-ref');a=p.parse_args();files=manifest();result=scientific();result.update(status='PASS',manifest_files=len(files)-1)
    if a.git_ref:result['git_blobs']=verify_git(files,a.git_ref);result['git_ref']=a.git_ref
    print(json.dumps(result,indent=2))
