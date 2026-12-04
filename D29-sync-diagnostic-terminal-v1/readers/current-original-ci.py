from pathlib import Path,PurePosixPath
import base64,gzip,hashlib,io,json,os,re,stat,struct,tarfile,time,urllib.request,zipfile
SPEC=[{"id":15883043152,"repo":"TrillionniumFoundation/hepta-runtime","run":47412594985,"job":145319799523,"size":3149665,"sha256":"69c6e654d50a9ddce5d467dfe03525b447c41931b694b7f6cf26c322d35716b7","label":"r9-native-preparation"},{"id":15884650183,"repo":"TrillionniumFoundation/hepta-runtime","run":47412595114,"job":145319798447,"size":321069302,"sha256":"749d8e9c434e092096f63b1f675b2865defeb240b6d930ae15db2449053cbd59","label":"r9-common"},{"id":15880697374,"repo":"TrillionniumFoundation/Hepta","run":47406040838,"job":145296728201,"size":230355727,"sha256":"b60a319f670c892e1cce8ed370ec235847543d5e20109a6688efd2ecc70c3c96","label":"d29-verified"},{"id":15881487428,"repo":"TrillionniumFoundation/Hepta","run":47406040806,"job":145296729038,"size":353247723,"sha256":"c6d8551ceb9e8af25d715c52ec8f5decd5a1cc7bd5acaea13593174e87d747ab","label":"d29-core-native"}]
BASE=Path('/home/qian-qi/HeptaRuntimeTasks/hia-d29-cold-sync-diagnostic-a0c846c577cc-v1')
OUT=BASE/'current-original-ci-v1'
def pin(b):return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),git_blob=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest())
def save(path,obj):
 raw=(json.dumps(obj,sort_keys=True,indent=2)+'\n').encode()
 with path.open('xb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
 return pin(raw)
def selected(name,size):
 p=PurePosixPath(name);b=p.name
 return (size<=2097152 and (b.endswith('.receipt') or b in ('report.json','build.json','summary.json','result.json','outcomes.json','source.manifest.hiasxm','toolchain.manifest.hiasxm') or (len(p.parts)<=2 and b.endswith('.json')))) or (size<=33554432 and b in ('native-owner.exec.trace','native-owner.stdout','native-owner.stderr','stdout.bin','stderr.bin','stdout.log','stderr.log'))
assert not any(p.is_symlink() for p in (BASE,*BASE.parents))
OUT.mkdir(mode=0o700,exist_ok=False)
assert os.statvfs(OUT).f_bavail*os.statvfs(OUT).f_frsize>2*sum(x['size'] for x in SPEC)
urls=json.loads(os.environ['HIA_ORIGINAL_ARTIFACT_URLS'])
all_results=[]
for s in SPEC:
 start=time.monotonic_ns();dest=OUT/s['label'];dest.mkdir(mode=0o700)
 archive=dest/'original.zip';sha=hashlib.sha256();length=0
 try:
  request=urllib.request.Request(urls[str(s['id'])],headers={'User-Agent':'Hepta-explicit-original-data-reader/1'})
  with urllib.request.urlopen(request,timeout=60) as response,archive.open('xb') as output:
   while True:
    block=response.read(1048576)
    if not block:break
    length+=len(block);assert length<=s['size']
    sha.update(block);output.write(block)
   output.flush();os.fsync(output.fileno())
  assert length==s['size'] and sha.hexdigest()==s['sha256']
  inventory=[];raws={};seen=set()
  with zipfile.ZipFile(archive) as z:
   for member in z.infolist():
    assert member.filename not in seen
    seen.add(member.filename)
    p=PurePosixPath(member.filename);assert not p.is_absolute() and '..' not in p.parts
    if member.is_dir():assert member.file_size==0;continue
    assert member.file_size<=2147483648 and not member.flag_bits&1
    sh=hashlib.sha256();gh=hashlib.sha1(b'blob '+str(member.file_size).encode()+b'\0');n=0;keep=selected(member.filename,member.file_size);pieces=[] if keep else None
    with z.open(member) as source:
     while True:
      block=source.read(1048576)
      if not block:break
      n+=len(block);sh.update(block);gh.update(block)
      if keep:pieces.append(block)
    assert n==member.file_size
    row=dict(path=member.filename,bytes=n,sha256=sh.hexdigest(),git_blob=gh.hexdigest(),original_zip_crc32=member.CRC,compress_type=member.compress_type,compressed_bytes=member.compress_size,external_attr=member.external_attr,flag_bits=member.flag_bits)
    inventory.append(row)
    if keep:raws[member.filename]=b''.join(pieces)
  report=dict(schema='hepta.current-original-ci.complete-zip-read.v1',data_only=True,artifact=s,zip_sha256=sha.hexdigest(),zip_bytes=length,member_count=len(inventory),decoded_bytes=sum(x['bytes'] for x in inventory),members=inventory,all_members_crc_sha256_git_verified=True,selected_count=len(raws),selected_bytes=sum(map(len,raws.values())),no_artifact_execution=True,no_native_launch=True,elapsed_ns=time.monotonic_ns()-start)
  report_pin=save(dest/'full-readback.json',report)
  selected_index=[]
  with (dest/'selected-raw.tar.gz').open('xb') as output:
   with gzip.GzipFile(fileobj=output,mode='wb',mtime=0,compresslevel=6) as gz:
    with tarfile.open(fileobj=gz,mode='w|') as tar:
     for name,raw in sorted(raws.items()):
      item=tarfile.TarInfo(name);item.size=len(raw);item.uid=item.gid=item.mtime=0;item.mode=0o600;tar.addfile(item,io.BytesIO(raw));selected_index.append(dict(path=name,**pin(raw)))
   output.flush();os.fsync(output.fileno())
  packet=(dest/'selected-raw.tar.gz').read_bytes()
  with tarfile.open(fileobj=io.BytesIO(packet),mode='r:gz') as tar:
   actual=[dict(path=i.name,**pin(tar.extractfile(i).read())) for i in tar]
  assert actual==selected_index
  with gzip.GzipFile(fileobj=io.BytesIO(packet)) as gz:
   while gz.read(1048576):pass
  owners=[]
  for name,raw in raws.items():
   if PurePosixPath(name).name=='process-owner.receipt':
    item=dict(path=name,**pin(raw),data_base64=base64.b64encode(raw).decode())
    if raw[:8]==b'HIACOR01' and len(raw)>=256:
     w=struct.unpack_from('<32Q',raw);assert len(raw)==256+w[18]*48+w[16]*40
     item.update(header_u64_decimal=[str(x) for x in w],children_u64_decimal=[[str(x) for x in struct.unpack_from('<6Q',raw,256+i*48)] for i in range(w[18])],events_u64_decimal=[[str(x) for x in struct.unpack_from('<5Q',raw,256+w[18]*48+i*40)] for i in range(w[16])])
    owners.append(item)
  index=dict(schema='hepta.current-original-ci.selected-raw-index.v1',artifact=s,full_readback=report_pin,all_original_raw_members_read=True,selected_members=selected_index,packet=pin(packet),first_selected_packet_complete_decode_verified=True,owners=owners)
  indexpin=save(dest/'INDEX.json',index)
  small=dict(label=s['label'],artifact=s['id'],full_readback=report_pin,INDEX=indexpin,packet=pin(packet),member_count=len(inventory),decoded_bytes=report['decoded_bytes'],selected_count=len(raws),elapsed_ns=time.monotonic_ns()-start,owners=owners)
  all_results.append(small)
  print(json.dumps(small,sort_keys=True),flush=True)
 except Exception as error:
  save(dest/'reader-error.json',dict(data_only=True,artifact=s,error_type=type(error).__name__,downloaded_bytes=length,downloaded_sha256=sha.hexdigest(),no_native_launch=True,private_url_not_retained=True))
  raise RuntimeError('Fixed original artifact data read failed: '+s['label']+'; '+type(error).__name__) from None
save(OUT/'RESULTS.json',dict(data_only=True,artifacts=all_results,no_native_launch=True))
