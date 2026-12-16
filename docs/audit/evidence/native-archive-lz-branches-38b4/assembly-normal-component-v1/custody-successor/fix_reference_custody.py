"""Preserve pre-owner refusal; bind an exact owned reference-source copy."""
import ast,difflib,hashlib,json,os,stat
from pathlib import Path
HERE=Path(__file__).resolve().parent
def pin(b):return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),git_blob=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest())
def write(p,b,mode=0o600):
    assert not p.exists();p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b);p.chmod(mode);assert p.read_bytes()==b
oldconfig=(HERE/'INPUTS.json').read_bytes();oldsource=(HERE/'observe.py').read_bytes()
assert pin(oldconfig)['git_blob']=='32d66cc98f3b876d5dd0e8e8287c7347f8014d53'
assert pin(oldsource)['git_blob']=='19f98d8478408107b378dd4c3aa4c6548b7ddc1e'
assert (HERE/'attempt001').is_dir() and not list((HERE/'attempt001').iterdir())
write(HERE/'INPUTS.attempt001.json',oldconfig)
write(HERE/'observe.attempt001.py',oldsource)
cfg=json.loads(oldconfig);original=cfg['source_proofs']['normal_author']
p=Path(original['path']);before=p.stat();raw=p.read_bytes()
assert stat.S_IMODE(before.st_mode)==0o664 and before.st_uid==os.getuid()==1000 and before.st_nlink==1
assert pin(raw)=={k:original[k] for k in ('bytes','sha256','git_blob')}
ref=HERE/'reference-sources/generate_hia_cold_toolchain_build.py';write(ref,raw,0o600)
assert p.stat().st_mode==before.st_mode and p.read_bytes()==raw
failure={'schema':'hepta.normal-assembly-pre-owner-refusal.v1','status':'PRE_OWNER_INPUT_CUSTODY_FAIL',
    'launch_command':'python -I -S -B '+str(HERE/'observe.py'),'launcher_exit_code':1,
    'launcher_tool_wall_time_seconds':0.161777217,'native_product_calls':0,'owner_started':False,
    'original_attempt_directory_observed_empty':True,'original_observer':pin(oldsource),'original_configuration':pin(oldconfig),
    'original_error':'ValueError: not an owned bounded single-link ordinary file',
    'actual_rejected_source':{**original,'mode':stat.S_IMODE(before.st_mode),'uid':before.st_uid,'nlink':before.st_nlink},
    'original_check_retained':True,'original_source_mode_and_bytes_unchanged':True,
    'evidence_origin':'Observed launch tool result and subsequent complete original input stat inspection; no product receipt was generated.'}
write(HERE/'attempt001/PRE_OWNER_FAILURE.json',(json.dumps(failure,indent=2,sort_keys=True)+'\n').encode())
cfg['source_proofs']['normal_author']['path']=str(ref)
newconfig=(json.dumps(cfg,indent=2,sort_keys=True)+'\n').encode()
restored=json.loads(newconfig);restored['source_proofs']['normal_author']['path']=original['path']
# original refers to cfg's nested dict, so recover the old path from the immutable original JSON.
oldpath=json.loads(oldconfig)['source_proofs']['normal_author']['path']
restored['source_proofs']['normal_author']['path']=oldpath
assert (json.dumps(restored,indent=2,sort_keys=True)+'\n').encode()==oldconfig
oldtext=oldsource.decode();tree=ast.parse(oldtext)
node=next(n for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='CONFIG_PIN' for t in n.targets))
segment=ast.get_source_segment(oldtext,node)
replacement='CONFIG_PIN='+repr(pin(newconfig))
assert oldtext.count(segment)==1 and oldtext.count('attempt001')==3
newtext=oldtext.replace(segment,replacement,1).replace('attempt001','attempt002')
inverse=newtext.replace('attempt002','attempt001').replace(replacement,segment,1)
assert inverse==oldtext
for name,content in (('INPUTS.json',newconfig),('observe.py',newtext.encode())):
    (HERE/name).write_bytes(content);(HERE/name).chmod(0o600);assert (HERE/name).read_bytes()==content
ast.parse(newtext)
diff=''.join(difflib.unified_diff(oldtext.splitlines(True),newtext.splitlines(True),fromfile='observe.attempt001.py',tofile='observe.py'))
write(HERE/'CUSTODY_FIX.diff',diff.encode())
review={'schema':'hepta.normal-assembly-reference-custody-fix.v1','status':'EXACT_DATA_COPY_BINDING_ONLY',
    'old_observer':pin(oldsource),'new_observer':pin(newtext.encode()),'old_configuration':pin(oldconfig),'new_configuration':pin(newconfig),
    'changed_configuration_fields':['source_proofs.normal_author.path'],'copy':{'path':str(ref),**pin(raw),'mode':0o600},
    'entire_observer_inverse_exact':True,'all_original_native_functions_and_owner_budgets_unchanged':True,
    'original_source_mode_and_bytes_unchanged':True,'attempt001_failure':pin((HERE/'attempt001/PRE_OWNER_FAILURE.json').read_bytes()),
    'product_calls':0,'attempt002_exists':(HERE/'attempt002').exists()}
write(HERE/'CUSTODY_FIX_REVIEW.json',(json.dumps(review,indent=2,sort_keys=True)+'\n').encode())
print(json.dumps(review))
