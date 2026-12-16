"""Apply patches to a NEW COPY of the pinned release only. Verify exact git blob
hashes first; never writes original. Candidate integration, not clean-clone proof."""
import argparse,hashlib,shutil
from pathlib import Path
BLOBS={
'spff_r5_conditional_pilot_prototype.py':('aaf373949538eecaa1c0b82c8a75f6daf465811f',{'boundaries','full_path'}),
'spff_r5_nonfft_recurrence_check.py':('b49b1ccd8617d9c023075280a7d9d624f7e339b9',{'recurrence'}),
'certified_endpoint_check.py':('bc635aa1793fee0d812e96f5ba8973a63d1f9956',{'enclosure'}),
'full_support_prefix.py':('a2c8b7f80b60aee0562db17cbb315b0fda563a37',{'band_interval'})}
def blob(data):return hashlib.sha1(f'blob {len(data)}\0'.encode()+data).hexdigest()
def apply(src,dst):
    if dst.exists():raise FileExistsError(dst)
    for name,(sha,_) in BLOBS.items():
        data=(src/'scripts'/name).read_bytes()
        # Git on Windows can use CRLF; normalize only CRLF if hash then matches.
        if blob(data)!=sha and blob(data.replace(b'\r\n',b'\n'))!=sha:raise ValueError('wrong pinned blob '+name)
    shutil.copytree(src,dst,ignore=shutil.ignore_patterns('.git','.venv','__pycache__'))
    for name,(_,funcs) in BLOBS.items():
        p=dst/'scripts'/name;old=p.read_text(encoding='utf-8')
        # Alias replacement at module level before __main__; existing function
        # definitions remain readable for provenance; imported names override them.
        marker="if __name__"
        pos=old.index(marker)
        old=old[:pos]+'from pinned_repairs import '+', '.join(sorted(funcs))+'\n\n'+old[pos:]
        p.write_text(old,encoding='utf-8')
    for name in ('task3_core.py','pinned_repairs.py'):
        shutil.copy2(Path(__file__).with_name(name),dst/'scripts'/name)
    print('PATCHED WORKING COPY:',dst)
    print('Baseline manifest no longer applies to modified copy; Task 4 must regenerate it.')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('destination',type=Path);a=p.parse_args();apply(a.source,a.destination)
