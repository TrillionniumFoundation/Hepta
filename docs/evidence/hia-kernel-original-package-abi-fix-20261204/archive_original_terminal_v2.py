import base64,hashlib,io,json,os,pathlib,re,stat,sys,time,zipfile
started=time.monotonic_ns();deadline=started+55_000_000_000
plan_raw=sys.stdin.buffer.read(1048577);assert len(plan_raw)<=1048576
plan=json.loads(plan_raw)
assert plan['schema']=='hepta.hia.kernel-original-terminal-readback-request.v2'
assert hashlib.sha256(pathlib.Path('/proc/sys/kernel/random/boot_id').read_bytes()).hexdigest()==plan['original_boot_sha256']
root=pathlib.Path(plan['root']);output=pathlib.Path(plan['output'])
assert root.resolve(strict=True)==root and output.parent.resolve(strict=True)==output.parent
output.mkdir(mode=0o700)
def sig(s):return [s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns]
def check_time():assert time.monotonic_ns()<deadline,'bounded readonly deadline'
def create(p,raw):
 fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o400)
 try:
  at=0
  while at<len(raw):at+=os.write(fd,raw[at:])
  os.fsync(fd)
 finally:os.close(fd)
 assert p.read_bytes()==raw
create(output/'REQUEST.json',plan_raw)
rootfd=os.open(root,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
opened={str(root):rootfd};directory_rows={};files={};total=0
def read(parent,name):
 check_time();fd=os.open(name,os.O_RDONLY|os.O_NOFOLLOW,dir_fd=parent)
 try:
  a=os.fstat(fd);assert stat.S_ISREG(a.st_mode) and a.st_uid==os.getuid() and not a.st_mode&0o022 and a.st_size<=8388608
  raw=os.pread(fd,a.st_size,0);assert len(raw)==a.st_size and os.pread(fd,1,a.st_size)==b''
  assert sig(a)==sig(os.fstat(fd))==sig(os.stat(name,dir_fd=parent,follow_symlinks=False))
  return raw,sig(a)
 finally:os.close(fd)
rraw,rphysical=read(rootfd,'RESULT.json')
assert len(rraw)==plan['original_result']['bytes'] and hashlib.sha256(rraw).hexdigest()==plan['original_result']['sha256']
original=json.loads(rraw)
assert original['request_sha256']==plan['expected_nonreceipt']['REQUEST.json']['sha256']
assert original['package_binding']['package']['sha256']==plan['original_package_sha256']
assert original['request']['output_dir']==str(root)
expected=dict(plan['expected_nonreceipt'])
expected['RESULT.json']={**plan['original_result'],'physical':rphysical}
for row in original['commands']:
 archive=row['archived_receipts']
 assert archive['root']==str(root) and archive['name']=='command-%05d'%row['index']
 assert archive['name'] in plan['expected_command_directories']
 for name,p in archive['files'].items():
  assert name in ('INTENT.json','OWNER.json','OWNER.json.request.json','OWNER.json.stderr.log','OWNER.json.stdout.log','stderr','stdout')
  assert all(type(x) is int for x in p['physical']) and len(p['physical'])==9
  expected[archive['name']+'/'+name]=p
def directory(path,fd):
 before=sig(os.fstat(fd));names=sorted(os.listdir(fd))
 directory_rows[str(path)]={'physical':before,'names':names}
 return names
top=directory(root,rootfd);found_dirs=[]
for name in top:
 st=os.stat(name,dir_fd=rootfd,follow_symlinks=False)
 if stat.S_ISDIR(st.st_mode):
  assert name in plan['expected_command_directories'],name
  found_dirs.append(name)
  fd=os.open(name,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=rootfd);opened[str(root/name)]=fd
  names=directory(root/name,fd)
  assert names==sorted(['INTENT.json','OWNER.json','OWNER.json.request.json','OWNER.json.stderr.log','OWNER.json.stdout.log','stderr','stdout']),name
  row=original['commands'][int(name.split('-')[1])]['archived_receipts']
  assert row['name']==name and sig(os.fstat(fd))==row['directory_physical']
  for child in names:files[name+'/'+child]=(fd,child)
 else:
  assert name in plan['allowed_top_names'] or re.fullmatch(r'projection-[0-9]{5}\.json',name),name
  files[name]=(rootfd,name)
assert sorted(found_dirs)==sorted(plan['expected_command_directories'])
assert set(expected)<=set(files)
records={};data={}
for relative,(parent,name) in sorted(files.items()):
 raw,physical=read(parent,name);digest=hashlib.sha256(raw).hexdigest();p=expected.get(relative)
 if p:
  assert len(raw)==p['bytes'] and digest==p['sha256'],relative
  if 'physical' in p:assert physical==p['physical'],relative
 total+=len(raw);assert total<=67108864
 records[relative]={'bytes':len(raw),'sha256':digest,'physical':physical,'original_pin_checked':p is not None}
 data[relative]=raw
buf=io.BytesIO()
with zipfile.ZipFile(buf,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
 for relative,raw in sorted(data.items()):
  check_time()
  entry=zipfile.ZipInfo(relative,date_time=(1980,1,1,0,0,0));entry.compress_type=zipfile.ZIP_DEFLATED;entry.external_attr=(stat.S_IFREG|0o400)<<16
  z.writestr(entry,raw,compress_type=zipfile.ZIP_DEFLATED,compresslevel=6)
archive=buf.getvalue()
with zipfile.ZipFile(io.BytesIO(archive)) as z:
 assert set(z.namelist())==set(data)
 for relative,raw in data.items():assert z.read(relative)==raw
for relative,(parent,name) in sorted(files.items()):
 raw,physical=read(parent,name)
 assert physical==records[relative]['physical'] and raw==data[relative]
for path,row in directory_rows.items():
 fd=opened[path]
 assert sig(os.fstat(fd))==row['physical']==sig(os.stat(path,follow_symlinks=False)) and sorted(os.listdir(fd))==row['names']
for fd in reversed(list(opened.values())):os.close(fd)
check_time()
result={'schema':'hepta.hia.kernel-original-terminal-byte-archive.v2','original_job_id':plan['job_id'],'original_request_sha256':expected['REQUEST.json']['sha256'],'source_commit':plan['original_source_commit'],'package_sha256':plan['original_package_sha256'],'original_root':str(root),'original_result':plan['original_result'],'expected_pin_count':len(expected),'file_count':len(records),'total_original_bytes':total,'files':records,'directories':directory_rows,'archive':{'encoding':'base64-zip-deflate','bytes':len(archive),'sha256':hashlib.sha256(archive).hexdigest(),'data_base64':base64.b64encode(archive).decode()},'interval':{'start_ns':started,'end_ns':time.monotonic_ns(),'clock_boot_sha256':plan['original_boot_sha256']},'original_receipts_complete_read_twice':True,'exact_integers_from_pinned_original_bytes':True,'new_native_or_provider_work':False,'new_package_read':False,'grants_execution_or_study_capability':False,'complete_economic_cost':None,'collector_final_serialization_and_terminal_not_included':True}
raw=(json.dumps(result,sort_keys=True,separators=(',',':'))+'\n').encode()
create(output/'ARCHIVE.json',raw)
print(json.dumps({'schema':result['schema'],'path':str(output/'ARCHIVE.json'),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'file_count':len(records),'total_original_bytes':total,'interval':result['interval'],'new_native_or_provider_work':False},sort_keys=True))
