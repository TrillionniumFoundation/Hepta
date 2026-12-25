"""Read-only recovery of whatever original persistent attempt bytes actually survive.
Never starts an owner, changes the original output, or declares a cold verdict.
Use only after the actual owner is terminal or absent following machine transition.
"""
from pathlib import Path
from datetime import datetime,timezone
import argparse,hashlib,json,os,stat,tarfile
p=argparse.ArgumentParser();p.add_argument('--attempt',type=Path,required=True);p.add_argument('--archive',type=Path,required=True);p.add_argument('--receipt',type=Path,required=True);a=p.parse_args()
r=a.attempt.resolve();archive=a.archive.resolve();out=a.receipt.resolve()
assert r.is_dir()and not r.is_relative_to(Path('/tmp'))and not archive.is_relative_to(r) and not out.is_relative_to(r)
assert not archive.exists() and not out.exists() and (r/'launch-intent.json').is_file()
sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
intent=json.loads((r/'launch-intent.json').read_bytes());boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip()
def rows():
    ans={}
    for folder,dirs,files in os.walk(r,followlinks=False):
        for name in (*dirs,*files):
            path=Path(folder)/name;rel=path.relative_to(r).as_posix();st=path.lstat();mode=stat.S_IMODE(st.st_mode)
            if stat.S_ISREG(st.st_mode):v={'kind':'file','mode':mode,'bytes':st.st_size,'sha256':sha(path)}
            elif stat.S_ISDIR(st.st_mode):v={'kind':'directory','mode':mode}
            elif stat.S_ISLNK(st.st_mode):v={'kind':'symlink','mode':mode,'target':os.readlink(path)}
            else:raise ValueError('unexpected actual original partial raw entry: '+rel)
            ans[rel]=v
    return ans
first=rows()
with tarfile.open(archive,'x:gz',compresslevel=1,dereference=False)as t:
    for n in sorted(first):t.add(r/n,arcname=n,recursive=False)
seen=set()
with tarfile.open(archive,'r:gz')as t:
    for m in t:
        assert m.name in first and m.name not in seen;seen.add(m.name);v=first[m.name];assert m.mode==v['mode']
        if v['kind']=='file':assert m.isfile()and m.size==v['bytes'] and hashlib.file_digest(t.extractfile(m),'sha256').hexdigest()==v['sha256']
        elif v['kind']=='directory':assert m.isdir()
        else:assert m.issym()and m.linkname==v['target']
assert seen==set(first)and first==rows(),'actual surviving bytes changed during recovery'
q={'status':'EXACT_SURVIVING_PERSISTENT_ATTEMPT_BYTES_ARCHIVED_NO_VERDICT','prior_boot_id':intent['prior_boot_id'],'recovery_boot_id':boot,'recovery_utc':datetime.now(timezone.utc).isoformat(),'same_boot':boot==intent['prior_boot_id'],'actual_outer_report_exists':'classic.json'in first,'actual_outer_exit_file_exists':'classic-terminal.exit'in first,'actual_original_owner_receipt_exists':'classic.cold/process-owner.json'in first,'actual_original_phase_index_exists':'classic.cold/qualification.evidence/phase-index.json'in first,'actual_after_sidecar_exists':'host-after.json'in first,'actual_archive_bytes':archive.stat().st_size,'actual_archive_sha256':sha(archive),'actual_members':len(first),'actual_original_raw_unchanged':True,'all_actual_member_path_mode_bytes_exact':True,'terminal_cold_verdict_not_inferred':True,'attempt_restarted':False,'members':first}
with out.open('x')as f:json.dump(q,f,sort_keys=True,indent=2);f.write('\n')
print(json.dumps({k:v for k,v in q.items()if k!='members'},sort_keys=True))
