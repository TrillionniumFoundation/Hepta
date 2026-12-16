"""Read the independent 8724 selector diff only; execute no project code."""
from pathlib import Path
import ast,hashlib,json,re
OLD=Path('/tmp/hia-generic-budgeted-core-001/ordinary-semantic-v1/source')
NEW=Path('/tmp/hia-generic-budgeted-core-001/inline-ordinary-v1')
OUT=Path(__file__).resolve().parent
def pin(b):return dict(bytes=len(b),git_blob=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest(),sha256=hashlib.sha256(b).hexdigest())
def apply(raw,diff,reverse=False):
 lines=raw.decode().splitlines(True);out=[];pos=0;d=diff.decode().splitlines(True);i=2
 while i<len(d):
  m=re.match(r'@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@',d[i]);assert m,d[i]
  start=int(m.group(3 if reverse else 1))-1;assert start>=pos
  out.extend(lines[pos:start]);pos=start;i+=1
  while i<len(d) and not d[i].startswith('@@ '):
   kind,body=d[i][0],d[i][1:]
   if reverse and kind in '+-':kind='-' if kind=='+' else '+'
   if kind in (' ','-'):assert lines[pos]==body;(pos:=pos+1)
   if kind in (' ','+'):out.append(body)
   assert kind in (' ','-','+');i+=1
 out.extend(lines[pos:]);return ''.join(out).encode()
def nodes(raw):
 lines=raw.splitlines(True)
 return {n.name:b''.join(lines[min([n.lineno]+[d.lineno for d in n.decorator_list])-1:n.end_lineno])
         for n in ast.parse(raw).body if isinstance(n,(ast.FunctionDef,ast.ClassDef))}
records={};pairs=[]
for old_name,new_name,diff_name,expected in [
 ('hepta/hia_generic_budgeted_capacity_experiment.py','hepta/hia_generic_inline_compiler_experiment.py','SELECTOR.diff','4524181ce795dfecf2b50e7004ae73cf092781c4'),
 ('tools/prepare_hia_generic_budgeted_capacity_experiment.py','tools/prepare_hia_generic_inline_compiler_experiment.py','CLI.diff','9eea0ed56471de9257770809a09303a1583f5e30')]:
 paths=[OLD/old_name,NEW/'source'/new_name,NEW/diff_name];raw=[]
 for p in paths:
  s=p.stat();b=p.read_bytes();assert p.stat()==s
  raw.append(b);records[str(p)]={**pin(b),'physical':[s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns]}
 before,after,diff=raw;assert pin(after)['git_blob']==expected
 assert apply(before,diff)==after and apply(after,diff,True)==before
 a,b=nodes(before),nodes(after);same={n:pin(b[n]) for n in a if a[n]==b[n]}
 pairs.append(dict(path=new_name,before=pin(before),after=pin(after),full_forward_inverse=True,unchanged_definitions=same,changed_definitions=[n for n in a if a[n]!=b[n]]))
assert all(n in pairs[0]['unchanged_definitions'] for n in ('CurrentCoreCompilation','CurrentCoreCompilerSelection','NativeCurrentCoreCompiler'))
assert pairs[0]['changed_definitions']==['_full_signature','_validate_original_build','_admit']
assert pairs[1]['changed_definitions']==[]
for p,v in records.items():
 s=Path(p).stat();assert [s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns]==v['physical']
report=dict(schema='hepta.audit.platform-inline8724-selector-peer.v1',status='SOURCE_REVIEW_GO',source_commit='b1efa2f2371e72e2c5a8c6ee8d525d70f1e3a573',
 pairs=pairs,inputs=records,project_imports=0,native_calls=0,whole_repo_metadata_independently_reread=False,
 scope='Independent fixed two-file selector/CLI source review; actual ordinary observer and 237 frozen inputs were reviewed separately by Root.',
 reviewed_connections=['Complete actual HIA plus explicit partition are reprojected and all source signatures/requests checked against original bytes.',
 'Exact 128 functions, two modules, sole f0 public root, 64/64 definitions, 52/0 imports and 4917/3807 operations are required.',
 'Original seven phases/five calls, completed original owners, preparation source/profile/partition, real two objects and link/inspector pins remain required.',
 'Independent audit schema and normal/cold false predicates distinguish this selection from production and the earlier capacity witness.',
 'Three complete selection/capture/native call classes remain byte-identical, including RW-to-RX, original budgeted wrapper, 48-byte slots and full 16-byte result.',
 'The compiled input parser retains its separate 8192-operation limit; two positive 8183/8187 inputs do not qualify 8724 self-input or a new fixed point.'],
 normal_cold_installed_qualification=False,capacity_increased=False,observer_or_target_started=False)
(OUT/'INLINE_SELECTOR_REVIEW.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
print(json.dumps({'status':report['status'],'report':pin((OUT/'INLINE_SELECTOR_REVIEW.json').read_bytes()),'checker':pin(Path(__file__).read_bytes())}))
