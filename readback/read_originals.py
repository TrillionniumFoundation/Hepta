"""Read complete immutable component artifacts; execute no project code."""
import base64,hashlib,io,json,os,pathlib,subprocess,sys,time,zipfile
BEGAN=time.monotonic()
INPUT=pathlib.Path(sys.argv[1])
raw_input=INPUT.read_bytes()
cfg=json.loads(raw_input)
assert set(cfg)=={'schema','ready','repository','sources','output_name'}
assert cfg['schema']=='hepta.audit.cfg-index-original-readback-input.v1' and cfg['ready'] is True
assert cfg['repository']=='TrillionniumFoundation/Hepta' and len(cfg['sources']) in (1,2)
assert cfg['output_name']=='cfg-index-original-readback'
os.umask(0o077)
ROOT=pathlib.Path(os.environ['RUNNER_TEMP'])/cfg['output_name']
ROOT.mkdir(mode=0o700)
def save(path,raw):
 fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'wb') as out:out.write(raw);out.flush();os.fsync(out.fileno())
 assert path.read_bytes()==raw
 return {'path':str(path),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
save(ROOT/'INPUT.json',raw_input)
report={'schema':'hepta.audit.cfg-index-original-readback.v1','archives':[],'files':[],
        'project_executions':0,'native_executions':0,'generator_executions':0,
        'source_execution_qualification_transferred':False}
seen_archives=set();selected_bytes=0
try:
 for source in cfg['sources']:
  assert set(source)=={'artifact','run','job','bytes','sha256','members'}
  assert all(type(source[k]) is int and source[k]>0 for k in ('artifact','run','job','bytes','members'))
  assert source['bytes']<=64<<20 and source['members']<=10000
  assert len(source['sha256'])==64 and all(c in '0123456789abcdef' for c in source['sha256'])
  assert source['artifact'] not in seen_archives
  seen_archives.add(source['artifact'])
  folder=ROOT/str(source['artifact']);folder.mkdir(mode=0o700)
  target=folder/'ORIGINAL_ARTIFACT.zip'
  with target.open('xb') as output:
   process=subprocess.run(['gh','api',f"/repos/{cfg['repository']}/actions/artifacts/{source['artifact']}/zip"],
     stdin=subprocess.DEVNULL,stdout=output,stderr=subprocess.PIPE,timeout=min(120,240-(time.monotonic()-BEGAN)))
  save(folder/'transport.stderr',process.stderr)
  assert process.returncode==0
  raw=target.read_bytes()
  assert len(raw)==source['bytes'] and hashlib.sha256(raw).hexdigest()==source['sha256']
  members=[]
  with zipfile.ZipFile(io.BytesIO(raw)) as archive:
   infos=archive.infolist()
   assert len(infos)==source['members'] and len({i.filename for i in infos})==len(infos)
   assert sum(i.file_size for i in infos)<=512<<20 and archive.testzip() is None
   for info in infos:
    name=info.filename
    assert not name.startswith('/') and all(p not in ('','.','..') for p in name.rstrip('/').split('/'))
    if info.is_dir():continue
    assert info.file_size<=64<<20
    data=archive.read(info)
    record={'path':str(source['artifact'])+'/'+name,'original_path':name,'artifact':source['artifact'],
      'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'crc32':info.CRC}
    members.append(record);report['files'].append(record)
    leaf=pathlib.PurePosixPath(name).name
    selected=leaf in ('REPORT.json','RESULT.json','EXIT.json','DISCOVERY.json','TESTS.json',
      'COMPACTION_CALLS.json','CANDIDATE_RELATION.json','START.json','COMPLETE.json','EXCEPTION.json',
      'owner.json','owner.json.request.json','owner.json.stdout.log','owner.json.stderr.log',
      'RETURNED.json','stdout.bin','stderr.bin','HOST_STDOUT.bin','HOST_STDERR.bin','ABI.json','ROLES.json',
      'RUST_METADATA.stdout','RUST_METADATA.stderr')
    selected=selected or ("/observation/transport/" in name and leaf in (
      "SOURCE_BEFORE.json","SOURCE_AFTER.json","COPIED.json","PRIVATE_BEFORE.json","PRIVATE_AFTER.json",
      "cargo-version.json","cargo-version.stdout","cargo-version.stderr",
      "rustc-version.json","rustc-version.stdout","rustc-version.stderr",
      "sysroot.json","sysroot.stdout","sysroot.stderr",
      "target-libdir.json","target-libdir.stdout","target-libdir.stderr"))
    selected=selected or leaf=="TRANSPORT_FILES.json"
    if selected:
     assert len(data)<=4<<20
     selected_bytes+=len(data);assert selected_bytes<=16<<20
     print('HIA_ORIGINAL_MEMBER_BEGIN '+json.dumps(record,sort_keys=True))
     encoded=base64.b64encode(data).decode()
     for offset in range(0,len(encoded),4096):
      print('HIA_ORIGINAL_MEMBER_CHUNK '+str(offset)+' '+encoded[offset:offset+4096])
     print('HIA_ORIGINAL_MEMBER_END')
  assert len(members)==source['members']
  report['archives'].append({**source,'all_member_hashes_crc_verified':True})
finally:
 os.environ.pop('GH_TOKEN',None)
report['selected_bytes']=selected_bytes
report['elapsed_seconds']=time.monotonic()-BEGAN
assert report['elapsed_seconds']<=240 and len(report['archives'])==len(cfg['sources'])
save(ROOT/'READBACK.json',(json.dumps(report,sort_keys=True,indent=2)+'\n').encode())
print('HIA_ORIGINAL_READBACK '+json.dumps(report,sort_keys=True))
assert time.monotonic()-BEGAN<=240
