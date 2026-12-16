"""Read frozen package source and observer; do not import product code."""
from pathlib import Path
import ast,gzip,hashlib,json,stat,time
B=Path('/tmp/hia-private-header-pipeline-package-normal-001'); O=B/'observer-v2'; R=Path('/tmp/hia-root-active-38b4/package1919-peer-v1')
def pin(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
def stamp(s):return [getattr(s,k) for k in ('st_dev','st_ino','st_mode','st_nlink','st_uid','st_gid','st_size','st_mtime_ns','st_ctime_ns')]
def funcs(b):
 lines=b.splitlines(True);return {n.name:b''.join(lines[n.lineno-1:n.end_lineno]) for n in ast.parse(b).body if isinstance(n,ast.FunctionDef)}
def main():
 started=time.monotonic_ns();R.mkdir(mode=0o700);assert not (B/'normal-author-001').exists()
 before=Path('/tmp/hia-current-core-pipeline-package-normal-001/observer/observe_normal.py').read_bytes();after=(O/'observe_normal.py').read_bytes()
 binding=json.loads((O/'BINDING.json').read_bytes()); edits=json.loads((O/'EDITS.json').read_bytes())
 assert pin(before)==binding['retained_observer'] and pin(after)==binding['observer']
 cursor=before.decode()
 for row in edits:
  assert cursor.count(row['before'])==row['count'];cursor=cursor.replace(row['before'],row['after'])
 assert cursor.encode()==after
 for row in reversed(edits):
  assert cursor.count(row['after'])==row['count'];cursor=cursor.replace(row['after'],row['before'])
 assert cursor.encode()==before
 bf,af=funcs(before),funcs(after)
 for name in binding['functions_exact']:assert bf[name]==af[name],name
 assert pin(af['run'])==binding['owner_full']
 tree=ast.parse(after); mainf=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='main')
 code=next(ast.literal_eval(n.value) for n in ast.walk(mainf) if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='test_code' for t in n.targets))
 child=ast.parse(code);calls=[n for n in ast.walk(child) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr=='write_text']
 assert len(calls)==1 and isinstance(calls[0].args[0],ast.BinOp) and ast.literal_eval(calls[0].args[0].right)=='\n'
 index_raw=(B/'input-recovery-001/INPUT_TREE.json').read_bytes();assert pin(index_raw)==binding['index'];index=json.loads(index_raw)['entries']
 raw=gzip.decompress((B/'input-recovery-001/PHYSICAL_SOURCE_PREFLIGHT.json.gz').read_bytes()); physical=json.loads(raw)
 preflight=json.loads((B/'input-recovery-001/SOURCE_PREFLIGHT.json').read_bytes());assert pin(raw)==preflight['physical_raw']
 original=json.loads(Path('/tmp/runtime-private-header-normal1919-result-49834292719/SOURCE_AFTER_ROWS.json').read_bytes()); original={r['path']:r for r in original}
 assert len(index)==len(physical)==len(original)==11463
 assert {r['path'] for r in index}==set(physical)==set(original)
 total=0
 for row in index:
  name=row['path'];p=B/'source'/name;obs=physical[name];old=p.lstat();assert stat.S_ISREG(old.st_mode) and stamp(old)==obs['physical']
  b=p.read_bytes();assert stamp(old)==stamp(p.lstat()) and pin(b)=={k:obs[k] for k in ('bytes','sha256','git_blob')}
  assert pin(b)=={k:original[name][k] for k in ('bytes','sha256','git_blob')}
  assert (row['sha'],row['size'],int(row['mode'][-3:],8))==(obs['git_blob'],obs['bytes'],obs['mode']);total+=len(b)
 assert total==714015979
 for name,row in physical.items():assert stamp((B/'source'/name).lstat())==row['physical'],name
 assert not (B/'normal-author-001').exists() and (O/'observe_normal.py').read_bytes()==after
 review={'schema':'hepta.audit.root-package1919-source-peer.v1','status':'SOURCE_AND_COMPLETE_FIXED_INPUT_PEER_PASS','source_commit':'33ef0d377ebc55139013836de906d718ae2c94f9','tree':'2f6bc4dfebfdb50f9b3bc49fe64f85a000786f9a','source_files':11463,'source_bytes':total,'all_original_after_tree_pins_equal':True,'all_fresh_physical_before_after_equal':True,'observer':pin(after),'retained_observer':pin(before),'source_index':pin(index_raw),'physical_map':pin(raw),'complete_forward_inverse_equal':True,'unchanged_functions':binding['functions_exact'],'original_owner':pin(af['run']),'normal_stages':['generate','check','controls'],'stage_seconds':[180,180,180],'cleanup_seconds':[3,3],'required_methods':8,'required_skips':0,'tests_json_real_lf':True,'new_product_calls_by_peer':0,'native_vm_install_worker_calls':0,'project_imports':0,'normal_package_may_proceed_once':True,'full_selfhost_or_cold_qualified':False,'elapsed_ns':time.monotonic_ns()-started}
 (R/'REVIEW.json').write_text(json.dumps(review,indent=2,sort_keys=True)+'\n');print(json.dumps(review,sort_keys=True))
if __name__=='__main__':main()
