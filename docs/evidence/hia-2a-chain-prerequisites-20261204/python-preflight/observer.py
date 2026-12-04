from pathlib import Path
from hashlib import sha1,sha256
import ctypes,json,os,platform,stat,subprocess,sys,time,types
T=Path('/home/qq/HeptaRuntimeTasks/hia-worker-sha-final-2a-20261204-b1359-v1')
S=T/'hepta';O=T/'observer-python-preflight-v1';O.mkdir(mode=0o700)
h=Path('/home/qq/HeptaRuntimeTasks/hia-worker-sha-final-2a-20261204-b1359-v1-prepare-driver.py')
b=h.read_bytes();assert len(b)==17199 and sha256(b).hexdigest()=='0bd1707e0248496e375ce4651f2840e6b9346cf37ad5129d07a65d0c3c682302'
u=types.ModuleType('read_helpers');u.__file__=str(h);exec(compile(b,str(h),'exec'),u.__dict__)
def ident(st):return [st.st_dev,st.st_ino,st.st_mode,st.st_uid,st.st_gid,st.st_nlink,st.st_size,st.st_mtime_ns,st.st_ctime_ns]
fd=os.open('/proc/self/exe',os.O_RDONLY|os.O_CLOEXEC)
try:
 st=os.fstat(fd);chunks=[]
 assert stat.S_ISREG(st.st_mode) and st.st_uid==0
 while x:=os.read(fd,1048576):chunks.append(x)
 image=b''.join(chunks);assert len(image)==st.st_size and ident(os.fstat(fd))==ident(st)
finally:os.close(fd)
assert image[:4]==b'\x7fELF'
target=Path(sys.executable).resolve(strict=True)
assert target.read_bytes()==image and ident(target.stat())==ident(st)
old,oldpin=u.read(T/'full-chain-observer-v1/SUMMARY.json')
assert len(old)==3670 and sha256(old).hexdigest()=='35669dc1a8c3885e5173640f5a26998b41995d0989347c1cf903e4118b38a406'
old_doc=json.loads(old)
assert old_doc['passed'] is False and old_doc['calls']==[]
assert old_doc['terminal_cleanup']=={'complete':True,'reaped':[],'terminal':'ECHILD'}
assert old_doc['source_unchanged'] and old_doc['full_physical_source_unchanged_after_failure']
absent={n:not (T/n).exists() for n in ('build-v1','export-v1','chain-v1')}
assert all(absent.values())
names=['tools/hia_native_cold_construct.py','tools/hia_native_cold_export.py','tools/hia_native_cold_chain.py']
tree=subprocess.check_output(['/usr/bin/git','--no-replace-objects','-C',str(S),'ls-tree','-rz','HEAD','--',*names])
rows={}
for item in tree.split(b'\0'):
 if item:
  meta,name=item.split(b'\t',1);mode,kind,blob=meta.split()
  assert mode==b'100644' and kind==b'blob';rows[name.decode()]=blob.decode()
assert set(rows)==set(names)
admissions=[]
for n in names:
 raw,initial=u.read(S/n,0o644)
 assert sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==rows[n]
 m=types.ModuleType('_bounded_original_cli_dependency_preflight');m.__file__=str(S/n)
 exec(compile(raw,str(S/n),'exec'),m.__dict__)
 assert callable(m.main)
 assert u.read(S/n)[1]==initial
 admissions.append({'path':n,'git_blob':rows[n],**initial,'original_main_called':False})
assert u.read(T/'full-chain-observer-v1/SUMMARY.json')[1]==oldpin
assert target.read_bytes()==image and ident(target.stat())==ident(st)
report={'schema':'hepta.hia.2a-observer-python-preflight.v1','passed':True,'source_head':u.BASE,'source_tree':u.TREE,'python_executable':sys.executable,'real_executable':str(target),'python_version':sys.version,'platform':platform.platform(),'image':{'bytes':len(image),'sha256':sha256(image).hexdigest(),'physical':ident(st)},'modules':admissions,'prior_failed_job':'1a2406461b0-e37d-8b94','prior_failed_summary':oldpin,'original_producer_output_roots_absent':absent,'native_producer_invocations':0,'original_failed_result_preserved':True}
raw=(json.dumps(report,sort_keys=True,indent=2)+'\n').encode()
u.put(O/'REPORT.json',raw)
print(json.dumps({'passed':True,'bytes':len(raw),'sha256':sha256(raw).hexdigest(),'python':sys.version,'report':str(O/'REPORT.json')}))
