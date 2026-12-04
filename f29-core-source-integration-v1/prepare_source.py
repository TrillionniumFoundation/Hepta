"""Prepare an exact F29 private source candidate; data only, no product execution."""
import ast
import copy
import difflib
import gzip
import hashlib
import json
import os
from pathlib import Path
import stat
import sys
import time

BASE = Path('/home/alex/HeptaRuntimeTasks/hia-f29-core-source-integration-fix-a0c846c577cc-v1')
REFERENCE = Path('/home/alex/HeptaRuntimeTasks/hia-f29-source-history-controls-a0c846c577cc-v1/f29-candidate')
INPUT = Path('/home/alex/HeptaRuntimeTasks/hia-source8-retained-original-projection-a0c846c577cc-v1/inputs.json.gz')
SOURCE = BASE / 'source'
FIELDS = ('st_dev','st_ino','st_mode','st_uid','st_gid','st_nlink','st_size','st_mtime_ns','st_ctime_ns')
INTEGER = 'hepta/hia_vm_integer_divrem_runtime.py'
GENERATION = 'tools/hia_current_source_generation.py'
RESOURCE = 'tests/test_hia_agent_installed_resources.py'

def require(ok, message):
    if not ok:
        raise ValueError(message)

def pin(raw):
    return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),
            'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}

def stamp(st):
    return {k:str(getattr(st,k)) for k in FIELDS}

def read(path):
    require(path.resolve(strict=True)==path, 'source path includes a symlink: '+str(path))
    first = path.lstat()
    require(stat.S_ISREG(first.st_mode) and first.st_nlink==1, 'source is not an unaliased regular file')
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW)
    try:
        entered=os.fstat(fd)
        require(stamp(first)==stamp(entered),'source identity changed before open')
        parts=[]
        while True:
            raw=os.read(fd,1024*1024)
            if not raw: break
            parts.append(raw)
        final=os.fstat(fd)
    finally:
        os.close(fd)
    require(stamp(first)==stamp(final)==stamp(path.lstat()),'source changed during read')
    return b''.join(parts),stamp(final),stat.S_IMODE(final.st_mode)

def save(name,raw):
    path=BASE/name
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('xb') as stream:
        require(stream.write(raw)==len(raw),'short owned write')
    require(path.read_bytes()==raw,'owned write readback differs')
    return {'path':name,**pin(raw)}

def save_json(name,value,compressed=False):
    raw=(json.dumps(value,indent=2,sort_keys=True)+'\n').encode()
    if compressed:
        return {'decoded':pin(raw),'stored':save(name,gzip.compress(raw,mtime=0))}
    return save(name,raw)

def content_tree(rows):
    root={}
    for row in rows:
        name=row['path']
        require(type(name)is str and not name.startswith('/') and all(x not in ('','.','..','.git') for x in name.split('/')),'noncanonical inventory path')
        node=root
        parts=name.split('/')
        for part in parts[:-1]:
            node=node.setdefault(part,{})
            require(type(node)is dict,'file/directory inventory collision')
        require(parts[-1] not in node,'duplicate inventory path')
        node[parts[-1]]=(row['mode'],row['git_blob'])
    def visit(node):
        entries=[]
        for name,value in node.items():
            directory=type(value)is dict
            mode,sha=('40000',visit(value)) if directory else value
            entries.append((name.encode()+(b'/' if directory else b''),mode.encode()+b' '+name.encode()+b'\0'+bytes.fromhex(sha)))
        raw=b''.join(x[1] for x in sorted(entries))
        return hashlib.sha1(b'tree '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
    return visit(root)

def capture(root,inventory,copy_to=None):
    rows=[]
    for expected in inventory:
        name=expected['path']
        raw,attrs,mode=read(root/name)
        actual=pin(raw)
        require(actual['bytes']==expected['bytes'] and actual['git_blob']==expected['git_blob'],'whole source bytes differ: '+name)
        require(mode==(int(expected['mode'],8)&0o777),'source mode differs: '+name)
        rows.append({'path':name,'pin':actual,'stamp':attrs})
        if copy_to is not None:
            path=copy_to/name
            path.parent.mkdir(parents=True,exist_ok=True)
            with path.open('xb') as stream:
                require(stream.write(raw)==len(raw),'short source copy')
            path.chmod(mode)
    return rows

def relation_inverse(raw,row):
    require(pin(raw)['bytes']==row['new_bytes'] and pin(raw)['sha256']==row['new_sha256'],'new relation identity differs')
    result=bytearray()
    cursor=0
    for h in row['hunks']:
        off=h['new_offset']; new=bytes.fromhex(h['new_hex']); old=bytes.fromhex(h['old_hex'])
        require(off>=cursor and raw[off:off+len(new)]==new,'new relation hunk differs')
        result.extend(raw[cursor:off]);require(len(result)==h['old_offset'],'old relation offset differs')
        result.extend(old);cursor=off+len(new)
    result.extend(raw[cursor:])
    out=bytes(result)
    require(pin(out)['bytes']==row['old_bytes'] and pin(out)['sha256']==row['old_sha256'],'old relation identity differs')
    return out

def relation_forward(raw,row):
    require(pin(raw)['bytes']==row['old_bytes'] and pin(raw)['sha256']==row['old_sha256'],'old forward identity differs')
    result=bytearray();cursor=0
    for h in row['hunks']:
        off=h['old_offset'];old=bytes.fromhex(h['old_hex']);new=bytes.fromhex(h['new_hex'])
        require(off>=cursor and raw[off:off+len(old)]==old,'old forward hunk differs')
        result.extend(raw[cursor:off]);require(len(result)==h['new_offset'],'new forward offset differs')
        result.extend(new);cursor=off+len(old)
    result.extend(raw[cursor:])
    out=bytes(result)
    require(pin(out)['bytes']==row['new_bytes'] and pin(out)['sha256']==row['new_sha256'],'new forward identity differs')
    return out

def main():
    payload=json.load(sys.stdin)
    BASE.mkdir(parents=False,exist_ok=False)
    save_json('payload.json',payload)
    save('prepare_source.py',payload['driver_source'].encode())
    started=time.monotonic_ns()
    report={'schema':'hepta.f29.core-source-integration.preparation.v1','status':'NOT_COMPLETE','native_executed':False,'qualification_tests_executed':False,'reference':str(REFERENCE),'source':str(SOURCE)}
    try:
        raw,attrs,_=read(INPUT)
        require(pin(raw)=={'bytes':652695,'sha256':'418c1ce758025737187e9048c9d1a97d6e0bea8c0380389e956b32f2ad67eda4','git_blob':'46738a5f799b03196799f5228dbec2b8b936665c'},'rooted inventory input differs')
        inputs=json.loads(gzip.decompress(raw))
        require(inputs['candidate_commit']=='ab64d469e4ea90e8196cc8e2c95c499dd3e90dd9' and inputs['candidate_tree']=='2333c1f60b154adc8512c117bd6ca19e76b72ccf','rooted candidate identity differs')
        inventory=inputs['candidate']
        require(len(inventory)==8603 and content_tree(inventory)==inputs['candidate_tree'],'full F29 content Merkle differs')
        report['original_inventory']={'path':str(INPUT),'pin':pin(raw),'stamp':attrs}
        report['baseline_commit']=inputs['candidate_commit']
        report['baseline_tree']=inputs['candidate_tree']
        report['inventory']=save_json('evidence/baseline-inventory.json',inventory,False)
        SOURCE.mkdir()
        before=capture(REFERENCE,inventory,SOURCE)
        report['reference_before']=save_json('evidence/reference-before.json.gz',before,True)
        copied=capture(SOURCE,inventory)
        report['candidate_before']=save_json('evidence/candidate-before.json.gz',copied,True)
        old_integer=(SOURCE/INTEGER).read_bytes()
        old_generation=(SOURCE/GENERATION).read_bytes()
        current_resource=(SOURCE/RESOURCE).read_bytes()
        require(pin(old_integer)['git_blob']=='b6748088ac15b7313aeba98d08918b749a9bc2df','original integer source differs')
        require(pin(old_generation)['git_blob']=='ba6b640bd2059694acf05c4be400b773706de9ac','original generation source differs')
        require(pin(current_resource)['git_blob']=='1a3e26a2ca4dd3ab6b129d816d899a3af3911c1e','current resource source differs')
        integer=payload['integer_after'].encode()
        require(pin(integer)['git_blob']=='e2da3d9df0562d5ac630b6803afe5b68096387a5','integer successor differs')
        check=old_integer
        for before_text,after_text in payload['integer_edits']:
            a,b=before_text.encode(),after_text.encode()
            require(check.count(a)==1,'integer forward edit is nonunique')
            check=check.replace(a,b)
        require(check==integer,'integer complete forward replay differs')
        for before_text,after_text in reversed(payload['integer_edits']):
            a,b=before_text.encode(),after_text.encode()
            require(check.count(b)==1,'integer inverse edit is nonunique')
            check=check.replace(b,a)
        require(check==old_integer,'integer whole inverse differs')
        ast.parse(integer)
        tree=ast.parse(old_generation)
        assigns=[n for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='RESOURCE_PACKAGING_SOURCE_RELATIONS' for t in n.targets)]
        require(len(assigns)==1,'packaging relation declaration differs')
        declaration=assigns[0]
        relations=ast.literal_eval(declaration.value)
        old_row=relations['complete_qa_closure']
        added=b"    'tools/hia_cold_fixed_write_groups.py',\n"
        require(current_resource.count(added)==1,'new support declaration is nonunique')
        old_resource=current_resource.replace(added,b'')
        require(pin(old_resource)['bytes']==old_row['new_bytes'] and pin(old_resource)['sha256']==old_row['new_sha256'],'44-byte removal did not restore complete old resource')
        original=relation_inverse(old_resource,old_row)
        require(relation_forward(original,old_row)==old_resource,'old packaging relation no longer roundtrips')
        new_row=copy.deepcopy(old_row)
        new_row['new_bytes']=len(current_resource)
        new_row['new_sha256']=pin(current_resource)['sha256']
        inserted_at=current_resource.index(added)
        old_offset=inserted_at-sum(len(bytes.fromhex(h['new_hex']))-len(bytes.fromhex(h['old_hex'])) for h in new_row['hunks'])
        new_row['hunks'].append({'old_offset':old_offset,'new_offset':inserted_at,'old_hex':'','new_hex':added.hex()})
        require(relation_inverse(current_resource,new_row)==original and relation_forward(original,new_row)==current_resource,'new complete packaging relation differs')
        lines=old_generation.decode().splitlines(keepends=True)
        end=declaration.end_lineno-1
        require(lines[end]=='}\n' and lines[end-1]=='    }\n','literal relation suffix differs')
        snippet='    "cold_fixed_write_groups": '+json.dumps(new_row,indent=4).replace('\n','\n    ')+'\n'
        lines[end-1]='    },\n'
        lines.insert(end,snippet)
        changed=''.join(lines)
        a='"""Undo only two admitted data-only SDIST_SUPPORT_FILES extensions."""'
        b='"""Undo only admitted data-only SDIST_SUPPORT_FILES extensions."""'
        require(changed.count(a)==1,'packaging helper docstring differs')
        changed=changed.replace(a,b)
        generation=changed.encode()
        after_tree=ast.parse(generation)
        after_assign=next(n for n in after_tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='RESOURCE_PACKAGING_SOURCE_RELATIONS' for t in n.targets))
        actual_relations=ast.literal_eval(after_assign.value)
        require(actual_relations=={**relations,'cold_fixed_write_groups':new_row},'old history rows changed')
        inverse=changed.replace(b,a)
        require(inverse.count(snippet)==1,'relation inverse snippet is nonunique')
        inverse=inverse.replace(snippet,'')
        suffix='    },\n}\n\n\ndef _resource_packaging_source_predecessor'
        prior_suffix='    }\n}\n\n\ndef _resource_packaging_source_predecessor'
        require(inverse.count(suffix)==1,'relation inverse suffix differs')
        inverse=inverse.replace(suffix,prior_suffix)
        require(inverse.encode()==old_generation,'generation complete source inverse differs')
        report['packaging']={'current':pin(current_resource),'retained_qa_closure':pin(old_resource),'original_current_endpoint':pin(original),'addition':added.decode(),'added_bytes':len(added),'new_relation':new_row,'all_old_relations_unchanged':True,'full_forward_inverse_equal':True}
        changes=[]
        new_inventory=copy.deepcopy(inventory)
        for name,old,new in ((INTEGER,old_integer,integer),(GENERATION,old_generation,generation)):
            save('before/'+name,old);save('after/'+name,new)
            save('diff/'+name.replace('/','__')+'.patch',''.join(difflib.unified_diff(old.decode().splitlines(keepends=True),new.decode().splitlines(keepends=True),fromfile='a/'+name,tofile='b/'+name)).encode())
            save('inverse/'+name.replace('/','__')+'.patch',''.join(difflib.unified_diff(new.decode().splitlines(keepends=True),old.decode().splitlines(keepends=True),fromfile='a/'+name,tofile='b/'+name)).encode())
            target=SOURCE/name
            with target.open('wb') as stream:require(stream.write(new)==len(new),'short candidate source update')
            require(target.read_bytes()==new,'candidate source differs after write')
            row=next(r for r in new_inventory if r['path']==name)
            row['bytes']=len(new);row['git_blob']=pin(new)['git_blob']
            if 'sha256' in row:row['sha256']=pin(new)['sha256']
            changes.append({'path':name,'before':pin(old),'after':pin(new)})
        report['changes']=changes
        report['candidate_tree']=content_tree(new_inventory)
        report['candidate_inventory']=save_json('evidence/candidate-inventory.json',new_inventory,False)
        after=capture(SOURCE,new_inventory)
        report['candidate_after']=save_json('evidence/candidate-after.json.gz',after,True)
        reference_after=capture(REFERENCE,inventory)
        require(reference_after==before,'reference source changed during private preparation')
        report['reference_after']=save_json('evidence/reference-after.json.gz',reference_after,True)
        last,attrs_after,_=read(INPUT)
        require(pin(last)==report['original_inventory']['pin'] and attrs_after==attrs,'rooted original inventory changed')
        old_map={r['path']:r for r in copied}
        new_map={r['path']:r for r in after}
        require({n for n in old_map if old_map[n]['pin']!=new_map[n]['pin']}=={INTEGER,GENERATION},'unexpected candidate content change')
        require(all(old_map[n]==new_map[n] for n in old_map if n not in {INTEGER,GENERATION}),'unrelated candidate attributes changed')
        report['whole_source_count']=len(inventory)
        report['reference_nine_attributes_equal']=True
        report['unmodified_candidate_nine_attributes_equal']=True
        report['status']='PASS_DATA_ONLY_SOURCE_PREPARATION'
    except BaseException as exc:
        report['error']={'type':type(exc).__name__,'text':str(exc)}
        raise
    finally:
        report['elapsed_ns']=str(time.monotonic_ns()-started)
        record=save_json('evidence/preparation.json',report)
        print(json.dumps({'status':report['status'],'report':record},sort_keys=True),flush=True)

if __name__=='__main__':
    main()
