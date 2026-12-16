from pathlib import Path
import ast, hashlib, json, stat, struct
BASE=Path('/tmp/hia-native-budgeted-projection-001/ordinary-v1')
ROOT=Path('/tmp/hia-root-core-workspace-001')
def pin(b):
 return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
def stamp(s):return [s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns]
reads={}
def read(p):
 p=Path(p);a=p.lstat();assert stat.S_ISREG(a.st_mode) and not p.is_symlink() and a.st_nlink==1 and a.st_size<=64<<20
 b=p.read_bytes();z=p.lstat();assert stamp(a)==stamp(z);row={**pin(b),'mode':stat.S_IMODE(z.st_mode),'physical':stamp(z)}
 if str(p) in reads:assert reads[str(p)]==row
 reads[str(p)]=row;return b
def load(p):return json.loads(read(p))
def segment(source,name):
 node=next(n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef) and n.name==name)
 return ''.join(source.splitlines(True)[node.lineno-1:node.end_lineno]).encode()
def main():
 config=load(BASE/'INPUTS.json');shell=load(BASE/'STATIC.json');root=Path(config['source_root'])
 assert config['source_commit']=='00497314c77a1858587cfc55431694d509295824'
 assert config['producer_source_commit']=='3d59c4e3be5f732bd2eb6700586b636998c426bf'
 assert config['native_calls']==2 and config['qualification_seconds']==180 and config['cleanup_seconds']==3
 assert config['per_call_seconds']==30 and config['term_seconds']==config['kill_seconds']==3
 assert config['output_bytes']==16<<20 and config['workspace_bytes']==75874440
 for name,row in shell['files'].items():assert pin(read(BASE/name))==row,name
 for name,row in config['inputs'].items():
  raw=read(row['path']);assert all(reads[row['path']][k]==row[k] for k in ('bytes','sha256','git_blob','mode')),name
 public=load(ROOT/'PROJECTOR_ADAPTER_PUBLIC_SUBSET.json');pub={r['path']:r for r in public['files']}
 actual={p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file()}
 assert actual==set(config['source_files'])==set(pub) and len(actual)==188
 for name,row in config['source_files'].items():
  raw=read(root/name);got=reads[str(root/name)];assert all(got[k]==row[k] for k in ('bytes','sha256','git_blob','mode'))
  assert row['git_blob']==pub[name]['sha'] and row['bytes']==pub[name]['size'] and oct(row['mode'])[-3:]==pub[name]['mode'][-3:]
 old=read('/tmp/hia-generic-budgeted-core-001/inline-ordinary-v1/candidate/observe_compiler.py')
 assert pin(old)==shell['retained_phase_source']
 new=read(BASE/'phase.py')
 for name,pinned in shell['retained_functions'].items():
  a,b=segment(old.decode(),name),segment(new.decode(),name);assert a==b and pin(a)==pinned,name
 normal=BASE.parent/'normal-build-v1'
 for name in ('process_owner.py','observation_io.py','phase_entry.py'):assert read(BASE/name)==read(normal/name)
 def owned(raw):
  tree=ast.parse(raw);n=next(n for n in ast.walk(tree) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr=='run_owned');return ast.get_source_segment(raw,n)
 assert owned(read(BASE/'observe.py').decode())==owned(read(normal/'observe.py').decode())
 cases={}
 for name in config['case_order']:
  case=config['cases'][name];core=load(case['core']['path']);env=load(case['input']['path']);part=load(case['partition']['path'])
  assert env=={'schema':'hepta.hia.native-budgeted-core-projection.v1','core':core,'partition':part,'public_entry':'f0'}
  requests=load(case['original_requests']['path'])['module_requests'];packet=read(case['expected_packet']['path'])
  magic,version,count,public_index=struct.unpack_from('<8sQQQ',packet);assert (magic,version,count,public_index)==(b'HIANBP01',1,len(requests),case['public_module_index'])
  offset=32
  for i,row in enumerate(requests):
   size,=struct.unpack_from('<Q',packet,offset);offset+=8
   body=json.dumps(row['json_input'],sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
   assert packet[offset:offset+size]==body==read(case['modules'][i]['path']);offset+=size
  assert offset==len(packet)<=8<<20
  cases[name]={'functions':len(core['functions']),'operations':sum(len(b['ops']) for f in core['functions'] for b in f['blocks']),'input':pin(read(case['input']['path'])),'packet':pin(packet),'modules':count}
 assert cases['inline8724']['operations']==8724 and cases['capacity8262']['operations']==8262
 before=dict(reads)
 for path in before:read(path)
 assert reads==before and not (BASE/'attempt001').exists()
 result={'schema':'hepta.root.projector-ordinary-source-peer.v1','status':'GO_TWO_POSITIVE_ORDINARY_INPUTS','full_sources':188,'full_inputs_and_shells_read':len(reads),'retained_helpers':list(shell['retained_functions']),'original_owner_180_cleanup3':True,'ordinary_child_30_term3_kill3':True,'hosted_complete_core_admission':True,'source_and_physical_unchanged':True,'cases':cases,'native_calls':0,'project_imports':0,'installed_entry_requested':False,'all_blockers_closed':False}
 (ROOT/'PROJECTOR_ORDINARY_FILES.json').write_text(json.dumps(reads,indent=2,sort_keys=True)+'\n')
 (ROOT/'PROJECTOR_ORDINARY_PEER.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n');print(json.dumps(result))
if __name__=='__main__':main()
