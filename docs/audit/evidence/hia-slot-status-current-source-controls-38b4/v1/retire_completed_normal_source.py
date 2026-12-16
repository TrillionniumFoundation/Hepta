"""Retire only this completed, public, private tracked payload; preserve Git and evidence."""
from pathlib import Path
import gzip,hashlib,json,os,stat,subprocess,time
HERE=Path(__file__).resolve().parent
SOURCE=HERE/'mcp-role-consumers-v3/checkout/source'
OUT=HERE/'current-source-control-evidence-v1/retirement-v1'
HEAD='6f0542607d9d25a48ed0ff0f25271eaa8a4e7d76'
TREE='6ed240fc52c7e71fdbabb6008cbb9308480b92e5'
def pin(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),git_blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest())
def phys(s):return [s.st_dev,s.st_ino,s.st_size,s.st_mode,s.st_nlink,s.st_mtime_ns,s.st_ctime_ns]
def git(*args):return subprocess.run(['git',*args],cwd=SOURCE,env=dict(os.environ,GIT_OPTIONAL_LOCKS='0'),capture_output=True,check=True,timeout=30).stdout

def meta():
    out=[]
    for p in sorted((SOURCE/'.git').rglob('*')):
        if not p.is_file():continue
        a=p.lstat();assert stat.S_ISREG(a.st_mode)
        raw=p.read_bytes();assert phys(a)==phys(p.lstat())
        out.append(dict(path=str(p.relative_to(SOURCE)),physical=phys(a),**pin(raw)))
    return out

def main():
    OUT.mkdir(exist_ok=False);start=time.monotonic_ns()
    free_before=os.statvfs(SOURCE).f_bavail*os.statvfs(SOURCE).f_frsize
    assert git('rev-parse','HEAD').decode().strip()==HEAD
    assert git('rev-parse','HEAD^{tree}').decode().strip()==TREE
    assert git('status','--porcelain')==b''
    original=HERE/'normal-catalog-derivatives-v3/AFTER.json.gz';archive=HERE/'current-source-control-evidence-v1/full-originals/ORIGINALS.tar.gz'
    raw_map=gzip.decompress(original.read_bytes());rows=json.loads(raw_map)
    assert len(rows)==11344 and sum(r['bytes'] for r in rows)==722029631
    assert pin(archive.read_bytes())['sha256']=='1ca827695f1ce547d6812c826bb69719a5406fb55171e80623f740bfe8485905'
    handoff=HERE/'current-source-control-evidence-v1/SOURCE_DELTA'
    hm=json.loads((handoff/'MANIFEST.json').read_bytes());assert hm['files']==31 and hm['source_head']==HEAD
    for row in hm['paths']:
        raw=(handoff/row['path']).read_bytes();assert pin(raw)=={k:row[k] for k in ('bytes','sha256','git_blob')}
    tracked=[]
    for raw in git('ls-files','--stage','-z').split(b'\0'):
        if not raw:continue
        fields,name=raw.split(b'\t',1);mode,blob,stage=fields.decode().split();assert stage=='0';tracked.append((name.decode(),mode,blob))
    assert sorted(tracked)==sorted((r['path'],r['mode'],r['git_blob']) for r in rows)
    git_before=meta();dirs=[(str(p.relative_to(SOURCE)),p.stat().st_dev,p.stat().st_ino,stat.S_IMODE(p.stat().st_mode)) for p in [SOURCE,*SOURCE.rglob('*')] if p.is_dir()]
    for r in rows:
        p=SOURCE/r['path'];a=p.lstat();assert stat.S_ISREG(a.st_mode) and a.st_nlink==1 and phys(a)==r['physical']
        raw=p.read_bytes();assert pin(raw)=={k:r[k] for k in ('bytes','sha256','git_blob')};assert phys(p.lstat())==r['physical']
    (OUT/'VERIFIED_SOURCE_MAP.json.gz').write_bytes(gzip.compress(raw_map,mtime=0))
    (OUT/'GIT_BEFORE.json').write_text(json.dumps(git_before,sort_keys=True,indent=2)+'\n')
    removed=0;removed_bytes=0
    for r in rows:
        p=SOURCE/r['path'];assert phys(p.lstat())==r['physical'];p.unlink();removed+=1;removed_bytes+=r['bytes']
    assert all(not (SOURCE/r['path']).exists() for r in rows)
    git_after=meta();assert git_after==git_before
    assert git('rev-parse','HEAD').decode().strip()==HEAD and git('rev-parse','HEAD^{tree}').decode().strip()==TREE
    for name,dev,ino,mode in dirs:
        s=(SOURCE/name).stat();assert (s.st_dev,s.st_ino,stat.S_IMODE(s.st_mode))==(dev,ino,mode)
    assert pin(archive.read_bytes())['sha256']=='1ca827695f1ce547d6812c826bb69719a5406fb55171e80623f740bfe8485905'
    result=dict(status='ONLY_COMPLETED_PUBLIC_TRACKED_PAYLOAD_RETIRED',root=str(SOURCE),head=HEAD,tree=TREE,removed_files=removed,removed_bytes=removed_bytes,
        all_source_bytes_modes_and_physical_identity_verified_before_unlink=True,git_files=len(git_before),git_all_bytes_and_physical_before_after_equal=True,
        retained_directory_inodes=len(dirs),archive_unchanged=True,handoff_files=31,free_before=free_before,
        free_after=os.statvfs(SOURCE).f_bavail*os.statvfs(SOURCE).f_frsize,duration_ns=time.monotonic_ns()-start,
        other_workspaces_touched=False,evidence_removed=False,git_removed=False,product_execution=False)
    (OUT/'RESULT.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n');print(json.dumps(result,sort_keys=True))
if __name__=='__main__':main()
