"""Restore complete fixed public Git bytes; no project module is imported."""
from pathlib import Path
import hashlib,json,subprocess,time
root=Path('/workspace/scratch/38b49c2e4241/platform-38b4/current-core-package-normal-001')
repo=Path('/tmp/hia-current-core-package-domain-001/checkout')
def stamp(s):
    return tuple(getattr(s,k) for k in ('st_dev','st_ino','st_mode','st_nlink','st_uid','st_gid','st_size','st_mtime_ns','st_ctime_ns'))
expected={x['blob']:x for x in json.loads((root/'RETAINED_RECOVERY_INPUTS.json').read_text())['missing']}
done=[]
for p in sorted((root/'public-old-objects').glob('group-*.json')):
    before=p.stat();items=json.loads(p.read_text());assert stamp(p.stat())==stamp(before)
    for item in items:
        sha=item['blob'];assert expected[sha]['path']==item['path']
        raw=item['raw'].encode('utf8')
        actual=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest();assert actual==sha
        q=subprocess.run(['git','-C',str(repo),'hash-object','-w','--stdin'],input=raw,capture_output=True,timeout=15,check=True)
        assert q.stdout.decode().strip()==sha
        q=subprocess.run(['git','-C',str(repo),'cat-file','blob',sha],capture_output=True,timeout=15,check=True)
        assert q.stdout==raw
        done.append({'path':item['path'],'bytes':len(raw),'git_blob':sha,'sha256':hashlib.sha256(raw).hexdigest()})
assert len(done)==len(expected)==38
(root/'PUBLIC_OLD_OBJECT_RECOVERY.json').write_text(json.dumps({'schema':'hepta.fixed-retained-git-blob-recovery.v1','status':'PASS','objects':done,'full_bytes_rehash_and_cat_file':True,'working_source_files_changed':False,'product_execution':False},indent=2,sort_keys=True)+'\n')
old=(root/'PREPARATION_ATTEMPT001.py').read_text()
new=old.replace("OUT = Path('/workspace/scratch/38b49c2e4241/platform-38b4/current-core-package-normal-001')", "OUT = Path('/workspace/scratch/38b49c2e4241/platform-38b4/current-core-package-normal-001/input-recovery-002')")
assert old!=new and new.replace("/current-core-package-normal-001/input-recovery-002'", "/current-core-package-normal-001'")==old
path=root/'PREPARATION_ATTEMPT002.py';path.write_text(new)
start=time.monotonic_ns();result=subprocess.run(['python3',str(path)],cwd='/',capture_output=True,timeout=60)
(root/'PREPARATION_ATTEMPT002.stdout').write_bytes(result.stdout)
(root/'PREPARATION_ATTEMPT002.stderr').write_bytes(result.stderr)
v={'returncode':result.returncode,'wall_ns':time.monotonic_ns()-start,'source_script_bytes':len(new.encode()),'source_script_sha256':hashlib.sha256(new.encode()).hexdigest(),'product_execution':False}
(root/'PREPARATION_ATTEMPT002_RESULT.json').write_text(json.dumps(v,indent=2,sort_keys=True)+'\n')
print(json.dumps(v));print(result.stdout.decode());print(result.stderr.decode());raise SystemExit(result.returncode)
