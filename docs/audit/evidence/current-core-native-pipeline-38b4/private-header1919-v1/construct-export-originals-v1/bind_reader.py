"""Bind observed original identities; never import product code."""
from pathlib import Path
import ast,difflib,hashlib,json,shutil
ROOT=Path(__file__).resolve().parent
PREP=Path('/tmp/runtime-private-header-construct1919-001/read-original-draft')
base=(PREP/'read_original_unbound.py').read_text()
meta=json.loads((ROOT/'ACTUAL_METADATA.json').read_text())
download=json.loads((ROOT/'DOWNLOAD_READBACK.json').read_text())
assert download['status']=='PASS' and download['artifact_id']==17027807379
assert download['run_id']==49852873575 and download['job_id']==153616697758
bindings={'ARCHIVE_BYTES':download['actual_bytes'],'ARCHIVE_SHA':download['actual_sha256'],
    'ARCHIVE_MEMBERS':meta['members'],'ARCHIVE_EXPANDED_BYTES':meta['expanded_bytes'],
    'ARTIFACT_ID':download['artifact_id'],'CAPTURE_COUNT':meta['captured_inputs'],
    'TRACE_EXECVEAT_COUNT':meta['execveat']}
value=base;edits=[]
for name,item in bindings.items():
    old=name+' = None';new=name+' = '+repr(item)
    assert value.count(old)==1
    value=value.replace(old,new);edits.append(dict(before=old,after=new))
restored=value
for e in reversed(edits):
    assert restored.count(e['after'])==1
    restored=restored.replace(e['after'],e['before'])
assert restored==base
def fs(s):
    lines=s.splitlines(keepends=True)
    return {n.name:''.join(lines[n.lineno-1:n.end_lineno]) for n in ast.parse(s).body if isinstance(n,ast.FunctionDef)}
assert fs(value)==fs(base)
def pin(raw):
    return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),
        git_blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest())
(ROOT/'read_original.py').write_text(value)
d=ROOT/'original-sources';d.mkdir()
sources=[]
for name in ('build-plan.json','owner-author.py'):
    body=(PREP/'original-sources'/name).read_bytes()
    (d/name).write_bytes(body);sources.append(dict(path='original-sources/'+name,**pin(body)))
report=dict(status='BOUND_SOURCE_CHECKED',before=pin(base.encode()),after=pin(value.encode()),
    actual_bindings=bindings,edits=edits,retained_functions=sorted(fs(value)),
    full_inverse_exact=True,product_imported=False,product_executed=False,
    reader_executed=False,source_files=sources)
(ROOT/'READER_BINDING.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n')
(ROOT/'READER_BINDING.diff').write_text(''.join(difflib.unified_diff(base.splitlines(True),value.splitlines(True),fromfile='unbound',tofile='actual-original')))
print(json.dumps(report,sort_keys=True,indent=2))
