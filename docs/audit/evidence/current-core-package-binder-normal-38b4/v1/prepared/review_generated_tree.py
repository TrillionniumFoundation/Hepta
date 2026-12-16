"""Compute Git metadata only from the fixed input and retained actual outputs."""
from pathlib import Path
import hashlib, json
BASE=Path('/tmp/hia-current-core-package-binder-normal-001')
SOURCE='d241027c698f06225dbbc3f788a2546f2bdd2073'
def pin(raw):return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}
def merkle(rows):
    root={}
    for row in rows:
        node=root; parts=row['path'].split('/')
        for part in parts[:-1]:node=node.setdefault(part,{})
        assert parts[-1] not in node;node[parts[-1]]=row
    def visit(node):
        items=[]
        for name,value in node.items():
            directory='path' not in value
            items.append((name+('/' if directory else ''),name,'40000' if directory else value['mode'],visit(value) if directory else value['sha']))
        raw=b''.join(mode.encode()+b' '+name.encode()+b'\0'+bytes.fromhex(sha) for _,name,mode,sha in sorted(items,key=lambda row:row[0].encode()))
        return hashlib.sha1(b'tree '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
    return visit(root)
index_raw=(BASE/'input-recovery-001/INPUT_TREE.json').read_bytes();old=json.loads(index_raw)
assert merkle(old['entries'])==old['tree']=='c2f78bac9cb02d62d2d21af184a29df1968a8c4e'
assert len(old['entries'])==11431 and sum(row['size'] for row in old['entries'])==713067399
result_raw=(BASE/'normal-author-001/RESULT.json').read_bytes();result=json.loads(result_raw)
assert result['source_input']==SOURCE and result['status']=='PASS'
rows={row['path']:dict(row) for row in old['entries']};delta=[]
for path,expected in result['generated_outputs'].items():
    raw=(BASE/'normal-author-001/outputs'/path).read_bytes();assert pin(raw)==expected
    row={'path':path,'mode':'100644','type':'blob','sha':expected['git_blob'],'size':expected['bytes']}
    delta.append({'path':path,'before':rows.get(path),'after':row});rows[path]=row
assert len(delta)==3 and sum(row['before'] is None for row in delta)==2
ordered=sorted(rows.values(),key=lambda row:row['path']);tree=merkle(ordered)
assert len(ordered)==11433 and sum(row['size'] for row in ordered)==726710458
assert sum(row['mode']=='100755' for row in ordered)==sum(row['mode']=='100755' for row in old['entries'])==10
value={'schema':'hepta.normal-package-generated-tree-metadata-review.v1','status':'PASS',
       'source_input':SOURCE,'input_tree':old['tree'],'generated_tree':tree,'input_files':11431,'input_bytes':713067399,
       'generated_files':len(ordered),'generated_bytes':sum(row['size'] for row in ordered),
       'input_index':pin(index_raw),'original_result':pin(result_raw),'delta':delta,
       'every_other_original_path_mode_hash_size_unchanged':True,'source_metadata_only':True,
       'new_physical_capture_claimed':False,'normal_or_native_execution_performed':False}
for name,obj in [('GENERATED_TREE_REVIEW.json',value),('GENERATED_TREE.json',{'tree':tree,'entries':ordered})]:
    p=BASE/name;raw=(json.dumps(obj,indent=2,sort_keys=True)+'\n').encode()
    with p.open('xb') as f:f.write(raw)
print(json.dumps(value,indent=2))
