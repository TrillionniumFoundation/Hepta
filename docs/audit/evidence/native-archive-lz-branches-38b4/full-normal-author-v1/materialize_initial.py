from pathlib import Path
import ast, hashlib, json, os, shutil, stat

ROOT=Path('/workspace/scratch/38b49c2e4241/native-1913-38b4/archive-lz-normal-author-v1')
BASE=ROOT.parent/'archive-lz-branches-v1'
PACKAGE=Path('/tmp/hia-main-native-composition-38b4/source-original')
def pin(raw):
    return dict(bytes=len(raw),git_blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest(),sha256=hashlib.sha256(raw).hexdigest())
def checked(path, expected):
    a=path.lstat()
    assert stat.S_ISREG(a.st_mode) and a.st_nlink==1, str(path)
    raw=path.read_bytes()
    b=path.lstat()
    assert (a.st_dev,a.st_ino,a.st_mode,a.st_size,a.st_mtime_ns,a.st_ctime_ns)==(b.st_dev,b.st_ino,b.st_mode,b.st_size,b.st_mtime_ns,b.st_ctime_ns),str(path)
    p=pin(raw)
    for k,v in expected.items():
        if k in p: assert p[k]==v,(str(path),k,p[k],v)
    return raw,p
def materialize():
    dest=ROOT/'source-original'
    assert not dest.exists()
    plan={}
    rows=json.loads(Path('/tmp/hia-main-native-composition-38b4/PACKAGE_INPUTS.json').read_bytes())
    assert len(rows)==434
    for row in rows:
        name=row['path']
        assert name.startswith('hepta/') and name.endswith('.py')
        raw,p=checked(PACKAGE/name,{'bytes':row['size'],'git_blob':row['sha']})
        plan[name]=(raw,p,str(PACKAGE/name))
    snapshots=json.loads((BASE/'normal-pair-v2/SOURCE_BEFORE.json').read_bytes())
    for p in sorted((BASE/'baseline/tools').glob('*.py')):
        name='tools/'+p.name
        expected=snapshots['baseline/'+name]
        raw,pinrow=checked(p,expected)
        plan[name]=(raw,pinrow,str(p))
    fetched=json.loads((ROOT/'FETCHED.initial.json').read_bytes())
    for name,row in fetched.items():
        raw,p=checked(ROOT/'fetched'/name,row)
        plan[name]=(raw,p,str(ROOT/'fetched'/name))
    checkedin=BASE/'normal-pair-v2/original.hepta'
    raw,p=checked(checkedin,dict(bytes=218095,git_blob='9e25e4121e0c444e3d552cf2112bff8a9b2678b5',sha256='1f19a143d9df440e63ec56b28d7db7f5866aa6708538b53ce9a3ef5057189207'))
    plan['examples/hia_bootstrap/cold_master_archive.hepta']=(raw,p,str(checkedin))
    for name,(raw,p,source) in plan.items():
        target=dest/name;target.parent.mkdir(parents=True,exist_ok=True)
        with target.open('xb') as f:f.write(raw)
        target.chmod(0o644)
        assert pin(target.read_bytes())==p
    result={'source_commit':'307db4c5cc79d931f86914a502f2dde0895095b8','partial_source_closure_not_full_checkout':True,'files':{name:{**p,'source_locator':source} for name,(_,p,source) in sorted(plan.items())},'count':len(plan),'bytes':sum(len(v[0]) for v in plan.values()),'executed_products':0}
    (ROOT/'MATERIALIZATION.initial.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k!='files'}))
if __name__=='__main__':materialize()
