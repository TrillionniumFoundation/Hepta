import hashlib,json,os,pathlib,stat,time,zipfile
base=pathlib.Path('/home/qq/hia-mobile-retained-v3-followup-7be5-20261205')
output=base/'preserved-original-v1';output.mkdir(mode=0o700,exist_ok=False)
start=time.monotonic_ns();end=start+55_000_000_000
fields=('st_dev','st_ino','st_mode','st_nlink','st_uid','st_gid','st_size','st_mtime_ns','st_ctime_ns')
def stamp(st):return {k:getattr(st,k) for k in fields}
def read(path):
 assert time.monotonic_ns()<end
 fd=os.open(path,os.O_RDONLY|os.O_NONBLOCK|os.O_NOFOLLOW|os.O_CLOEXEC)
 try:
  st=os.fstat(fd);assert stat.S_ISREG(st.st_mode) and st.st_nlink==1 and 0<=st.st_size<=8<<20
  data=[];size=0
  while True:
   chunk=os.read(fd,min(65536,(8<<20)+1-size))
   if not chunk:break
   size+=len(chunk);assert size<=8<<20;data.append(chunk)
  raw=b''.join(data);assert len(raw)==st.st_size and stamp(st)==stamp(os.fstat(fd))==stamp(path.lstat())
  return raw,{'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'physical':stamp(st)}
 finally:os.close(fd)
inventories=[base/'readonly-v1/PRIVATE-INVENTORY.json',base/'readonly-v1/retained-original-readback/PRIVATE-INVENTORY.json',base/'readonly-v1/retained-v2-publication/FAILED-INVENTORY.json',base/'readonly-v1/retained-v2-publication/EFFECT-INVENTORY.json',base/'readonly-v1/retained-v3-failure/PRIVATE-INVENTORY.json']
expected={};inventory_pins={}
for path in inventories:
 raw,pin=read(path);doc=json.loads(raw);inventory_pins[str(path)]={k:pin[k] for k in ('bytes','sha256')}
 for row in doc['files'].values():
  name=row['original_path'];want={k:row[k] for k in ('bytes','sha256','physical')}
  if name in expected:assert expected[name]==want
  expected[name]=want
request=json.loads(pathlib.Path('/home/qq/.local/state/hepta-runtime-mac-worker/jobs/1a2472d5a06-e37d-10c5e/request.json').read_bytes())
args=request['args'];source=pathlib.Path(args[args.index('--source-manifest')+1]).parents[3]
report=json.loads(pathlib.Path('/home/qq/hia-mobile-retained-v3-7be5-20261205/qualification-v1/RESULT.json').read_bytes())
for name,row in report['source']['files'].items():expected[str(source/name)]={k:row[k] for k in ('bytes','sha256','physical')}
expected[args[args.index('--source-manifest')+1]]={k:report['source']['manifest'][k] for k in ('bytes','sha256','physical')}
for name in ('UNLAUNCHED-GATE-INTENT.json','UNLAUNCHED-GATE-INTENT-v2.json'):
 path=pathlib.Path('/home/qq/hia-mobile-retained-v3-7be5-20261205')/name;raw,pin=read(path);expected[str(path)]=pin
for path in inventories:
 raw,pin=read(path);expected[str(path)]=pin
assert len(expected)<=2048 and sum(r['bytes'] for r in expected.values())<=128<<20
members={};archive=output/'PRIVATE-COMPLETE-ANDROID-ORIGINALS.zip'
with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
 for index,(name,want) in enumerate(sorted(expected.items())):
  raw,row=read(pathlib.Path(name));assert row==want
  member='originals/'+str(index).zfill(4);z.writestr(member,raw);members[member]={'original_path':name,**row}
 manifest={'schema':'hepta.hia.android-complete-private-original-preservation.v1','files':members,'original_inventory_pins':inventory_pins,'original_owner_exit_code':1,'old_sequence_24':'UNKNOWN','old_outcomes_reclassified':False,'device_operations':0}
 raw=(json.dumps(manifest,sort_keys=True,separators=(',',':'))+'\n').encode();z.writestr('PRIVATE-INVENTORY.json',raw)
(output/'PRIVATE-INVENTORY.json').write_bytes(raw)
with zipfile.ZipFile(archive) as z:
 assert set(z.namelist())==set(members)|{'PRIVATE-INVENTORY.json'} and z.testzip() is None
 for member,row in members.items():
  raw=z.read(member);assert len(raw)==row['bytes'] and hashlib.sha256(raw).hexdigest()==row['sha256']
for name,want in expected.items():
 raw,row=read(pathlib.Path(name));assert row==want
archive.chmod(0o600);raw=archive.read_bytes()
result={'schema':'hepta.hia.android-private-preservation-observation.v1','status':'PASS_PRIVATE_COMPLETE_ORIGINALS_PRESERVED','archive':{'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()},'complete_unique_original_files':len(members),'complete_uncompressed_bytes':sum(r['bytes'] for r in members.values()),'started_ns':start,'ended_ns':time.monotonic_ns(),'deadline_ns':end,'original_owner_exit_code':1,'old_sequence_24':'UNKNOWN','originals_unchanged':True,'all_members_crc_and_sha256_reread':True,'device_operations':0,'private_archive_must_not_be_published':True}
assert result['ended_ns']<end
(output/'PUBLIC-PRESERVATION-REPORT.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
print(json.dumps(result,sort_keys=True))
