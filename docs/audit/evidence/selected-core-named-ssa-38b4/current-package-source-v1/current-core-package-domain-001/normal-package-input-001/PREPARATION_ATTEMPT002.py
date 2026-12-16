"""Prepare immutable package input data and recover only exact existing Git objects."""
from pathlib import Path
import base64, gzip, hashlib, json, os, re, stat, subprocess

TASK = Path('/tmp/hia-current-core-package-domain-001')
SOURCE = TASK / 'checkout'
OUT = Path('/workspace/scratch/38b49c2e4241/platform-38b4/current-core-package-normal-001/input-recovery-002')
BASE = '35a4c65b8c289c7aa2c401bc9ea324f8aabc035e'
BASE_TREE = 'adba3b0e172a6b12c9c5f42dbaa80ca6821a4c40'
OLD_HEAD = 'd869ec9e0b24d858e50cf1d133604bcb1210e50b'
OLD_TREE = '5cfd3f02d3c156686bb3c5ccee9283a1eaa1cefc'
SELF = 'tools/hia_build_profile_current_package.py'
PROFILE = 'tests/fixtures/hia_build_profile_current_package_v1.json'
HISTORY = 'tests/fixtures/hia_build_profile_current_package_history_v1.json.gz'
RETAINED = 'tests/fixtures/hia_native_final_component_package_history_v1.json.gz'

def identity(raw, kind='blob'):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_' + kind: hashlib.sha1(kind.encode()+b' '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}

def stamp(st):
    return {name: getattr(st, name) for name in ('st_dev','st_ino','st_mode','st_nlink','st_uid','st_gid','st_size','st_mtime_ns','st_ctime_ns')}

def take(path):
    a=path.lstat(); assert stat.S_ISREG(a.st_mode) and a.st_nlink==1
    raw=path.read_bytes(); b=path.lstat()
    assert stamp(a)==stamp(b) and len(raw)==a.st_size
    return raw,stamp(a)

def save(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value,indent=2,sort_keys=True)+'\n')

def git(*args, input=None):
    p=subprocess.run(['git','-C',str(SOURCE),*args],input=input,capture_output=True,timeout=60)
    assert p.returncode==0,(args,p.stderr.decode('utf8','replace'))
    return p.stdout

def pairs(items):
    out={}
    for key,value in items:
        assert key not in out
        out[key]=value
    return out

def trees(entries):
    root={}; objects={}
    for path,row in entries.items():
        current=root; parts=path.split('/')
        for part in parts[:-1]: current=current.setdefault(part,{})
        assert parts[-1] not in current
        current[parts[-1]]=(row['mode'],row['blob'])
    def visit(node):
        rows=[]
        for name,value in node.items():
            if isinstance(value,dict): mode,sha,key='40000',visit(value),(name+'/').encode()
            else: mode,sha=value; key=name.encode()
            rows.append((key,mode.encode()+b' '+name.encode()+b'\0'+bytes.fromhex(sha)))
        raw=b''.join(v for _,v in sorted(rows)); sha=identity(raw,'tree')['git_tree']; objects[sha]=raw
        return sha
    return visit(root),objects

def main():
    OUT.mkdir(parents=True,exist_ok=False)
    assert git('rev-parse','HEAD','HEAD^{tree}').decode().splitlines()==[BASE,BASE_TREE]
    assert git('status','--porcelain=v1')==b''
    entries={}
    for item in git('ls-tree','-rz','--full-tree','HEAD').split(b'\0'):
        if not item: continue
        fields,name=item.split(b'\t',1);mode,kind,sha=fields.decode().split()
        assert kind=='blob' and name.decode() not in entries
        entries[name.decode()]={'mode':mode,'kind':kind,'blob':sha}
    assert len(entries)==11433 and trees(entries)[0]==BASE_TREE
    before={}; originals={}
    for name in (SELF,PROFILE,HISTORY,RETAINED):
        raw,physical=take(SOURCE/name); observed=identity(raw)
        assert observed['git_blob']==entries[name]['blob']
        originals[name]=raw;before[name]={'content':observed,'physical':physical}
        if name!=RETAINED:
            target=OUT/'prior-output'/name;target.parent.mkdir(parents=True,exist_ok=True)
            target.write_bytes(raw);target.chmod(0o644)
            assert target.read_bytes()==raw
    raw=originals[SELF]
    template,count=re.subn(rb'(?m)^PROFILE_PIN = [^\n]+$',b'PROFILE_PIN = None',raw)
    assert count==1 and template!=raw
    assert len(raw)-len(template)==91
    target=OUT/'input-template'/SELF;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(template)
    current=dict(entries);current[SELF]={**entries[SELF],'blob':identity(template)['git_blob']}
    del current[PROFILE];del current[HISTORY]
    input_tree,input_trees=trees(current)
    packed=originals[RETAINED]
    assert len(packed)==3207486 and identity(packed)['sha256']=='e2f7ec41f8f72e5c33e3da5e52ff8d3572ca9b2b73fd34deff35d682a013a57c'
    raw=gzip.decompress(packed)
    assert len(raw)==21503703 and identity(raw)['sha256']=='89e934e69ba052ebda268ee9bf1e5d6cd0754765d00d224b112d59c735766b56'
    retained=json.loads(raw,object_pairs_hook=pairs)['source_base_git']
    assert retained['head']==OLD_HEAD and retained['tree']==OLD_TREE
    commit=base64.b64decode(retained['commit_base64'],validate=True)
    assert identity(commit,'commit')['git_commit']==OLD_HEAD and commit.startswith(('tree '+OLD_TREE+'\n').encode())
    oldtree,oldtrees=trees(retained['entries']);assert oldtree==OLD_TREE
    changed=sorted(name for name in retained['entries'].keys()&current.keys() if retained['entries'][name]!=current[name])
    removed=sorted(retained['entries'].keys()-current.keys())
    needed={name:retained['entries'][name] for name in changed+removed}
    prior=json.loads(gzip.decompress(originals[HISTORY]),object_pairs_hook=pairs)['prior_buffers']
    prior_container=identity(originals[HISTORY])['git_blob']
    objects={}; origins={}; missing=[]
    for name,row in needed.items():
        sha=row['blob']
        if name in prior:
            item=prior[name];raw=base64.b64decode(item['base64'],validate=True)
            assert identity(raw)=={k:item[k] for k in ('bytes','sha256','git_blob')} and item['git_blob']==sha
            origin={'kind':'fixed-existing-history','path':HISTORY,'container_git':prior_container}
        else:
            p=subprocess.run(['git','-C',str(SOURCE),'cat-file','blob',sha],capture_output=True,timeout=60)
            if p.returncode:
                missing.append({'path':name,**row});continue
            raw=p.stdout;assert identity(raw)['git_blob']==sha
            origin={'kind':'existing-git-object','git_blob':sha}
        objects[sha]=raw;origins[name]={'pin':identity(raw),'origin':origin}
    save(OUT/'RETAINED_RECOVERY_INPUTS.json',{'source':BASE,'source_tree':BASE_TREE,'old_commit':identity(commit,'commit'),
         'old_tree':oldtree,'before':before,'changed':changed,'removed':removed,'available':origins,'missing':missing})
    if missing: raise ValueError('exact retained blobs unavailable; no source or Git object write performed')
    objectrows=[]
    allobjects=[('commit',OLD_HEAD,commit),*[('tree',sha,raw) for sha,raw in oldtrees.items()],
                *[('blob',sha,raw) for sha,raw in objects.items()],
                ('blob',identity(template)['git_blob'],template),*[('tree',sha,raw) for sha,raw in input_trees.items()]]
    seen=set()
    for kind,sha,raw in allobjects:
        if (kind,sha) in seen:continue
        seen.add((kind,sha))
        actual=git('hash-object','-w','-t',kind,'--stdin',input=raw).decode().strip();assert actual==sha
        assert git('cat-file',kind,sha)==raw
        objectrows.append({'kind':kind,'sha':sha,'bytes':len(raw)})
    for name,item in before.items():
        raw,physical=take(SOURCE/name);assert identity(raw)==item['content'] and physical==item['physical']
    assert git('status','--porcelain=v1')==b''
    report={'schema':'hepta.current-core-package-normal-input-preparation.v1','status':'PASS',
         'source':BASE,'source_tree':BASE_TREE,'input_tree':input_tree,'input_files':len(current),
         'source_files':len(entries),'template':identity(template),'removed':[PROFILE,HISTORY],
         'old_source_commit':OLD_HEAD,'old_source_tree':OLD_TREE,'old_endpoint_count':len(needed),
         'old_endpoint_bytes':sum(row['pin']['bytes'] for row in origins.values()),
         'old_output_before':before,'objects_restored_and_fully_read':objectrows,
         'product_or_native_executed':False,'source_files_modified':False}
    save(OUT/'INPUT_PREPARATION.json',report)
    names=sorted(current); requests=''.join(current[name]['blob']+'\n' for name in names).encode('ascii')
    sizes=git('cat-file','--batch-check=%(objectname) %(objecttype) %(objectsize)',input=requests).decode().splitlines()
    assert len(sizes)==len(names)
    rows=[]
    for name,line in zip(names,sizes):
        sha,kind,size=line.split();row=current[name]
        assert sha==row['blob'] and kind=='blob'
        rows.append({'path':name,'mode':row['mode'],'type':'blob','sha':sha,'size':int(size)})
    save(OUT/'INPUT_TREE.json',{'tree':input_tree,'entries':rows})
    print(json.dumps({key:report[key] for key in ('status','input_tree','input_files','template','old_endpoint_count','old_endpoint_bytes','source_files_modified')}))

if __name__=='__main__':main()
