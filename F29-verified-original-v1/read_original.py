"""Read a fixed official Actions ZIP completely; execute no artifact."""
from pathlib import Path,PurePosixPath
import hashlib,json,os,stat,time,urllib.request,urllib.error,zipfile,zlib
BASE=Path('/tmp/hia-F29-verified-original-a0c846c577cc-v1')
FIELDS=('st_dev','st_ino','st_mode','st_nlink','st_uid','st_gid','st_size','st_mtime_ns','st_ctime_ns')
def pin(raw):return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}
def main():
 row=json.loads((BASE/'download.private.json').read_bytes());os.chmod(BASE/'download.private.json',0o600)
 assert row['artifact_id']==15877421905 and row['bytes']==230760961 and row['sha256']=='947a15d1e7f2697ff897b75ee9e8ea08a69f0978bc36c5d6696437dc5b122600'
 path=BASE/'original.zip';started=time.monotonic_ns();sha=hashlib.sha256();size=0
 try:
  with urllib.request.urlopen(urllib.request.Request(row['url'],headers={'Accept-Encoding':'identity'}),timeout=40) as response,path.open('xb') as out:
   assert response.status==200
   if response.headers.get('Content-Length') is not None:assert int(response.headers['Content-Length'])==row['bytes']
   while block:=response.read(1048576):
    out.write(block);sha.update(block);size+=len(block);assert size<=row['bytes']
   out.flush();os.fsync(out.fileno())
 except BaseException as e:
  error={'error_type':type(e).__name__,'downloaded_bytes':size,'sha256_of_partial':sha.hexdigest()}
  if isinstance(e,urllib.error.HTTPError):error['http_status']=e.code
  (BASE/'download-error.json').write_text(json.dumps(error,sort_keys=True,indent=2)+'\n')
  raise RuntimeError('official original artifact transport did not complete; signed URL withheld') from None
 assert size==row['bytes'] and sha.hexdigest()==row['sha256']
 before=path.stat();stamp=lambda s:tuple(getattr(s,k) for k in FIELDS)
 select={'verified-source-identity.json',
  'verified-native-cold.native-cold.observer/build.json',
  'verified-native-cold.native-cold.observer/native-owner.stdout',
  'verified-native-cold.native-cold.observer/native-owner.stderr',
  'verified-native-cold.native-cold/toolchain/build.receipt',
  'verified-native-cold.native-cold/toolchain/process-owner.receipt',
  'verified-native-cold.native-cold/toolchain/source.manifest.hiasxm',
  'verified-native-cold.native-cold/toolchain/toolchain.manifest.hiasxm',
  'verified-native-cold.native-cold/cold/process-owner.receipt',
  'verified-native-cold.native-cold/cold/master.receipt',
  'verified-native-cold.native-cold/00-bootstrap.receipt',
  'verified-native-cold.native-cold/00-bootstrap.stderr',
  'verified-native-cold.native-cold/00-bootstrap.stdout',
  'verified-native-cold.native-cold/01-cold.receipt',
  'verified-native-cold.native-cold/01-cold.stderr',
  'verified-native-cold.native-cold/01-cold.stdout'}
 inventory=[];seen=set();retained=[]
 with zipfile.ZipFile(path) as archive:
  for item in archive.infolist():
   name=item.filename;parts=PurePosixPath(name);assert not parts.is_absolute() and '..' not in parts.parts and '\\' not in name and name not in seen and not item.flag_bits&1
   seen.add(name);size=0;h=hashlib.sha256();g=hashlib.sha1(b'blob '+str(item.file_size).encode()+b'\0');crc=0
   target=None
   if name in select:
    dest=BASE/'selected'/name;dest.parent.mkdir(parents=True,exist_ok=True);target=dest.open('xb');retained.append(name)
   try:
    with archive.open(item) as stream:
     while block:=stream.read(1048576):
      size+=len(block);h.update(block);g.update(block);crc=zlib.crc32(block,crc)
      if target is not None:target.write(block)
   finally:
    if target is not None:target.close()
   assert size==item.file_size and crc&0xffffffff==item.CRC
   inventory.append({'path':name,'bytes':size,'sha256':h.hexdigest(),'git_blob':g.hexdigest(),'crc32':item.CRC,'zip_mode':item.external_attr>>16,'selected_complete_original_bytes':name in select})
 assert stamp(path.stat())==stamp(before)
 report={'schema':'hepta.F29.verified.original-complete-ZIP-read.v1','native_executed':False,'qualification_granted':False,
  'run':47401314544,'job':145280170660,'head':'ab64d469e4ea90e8196cc8e2c95c499dd3e90dd9','artifact_id':row['artifact_id'],
  'original_zip':{'bytes':row['bytes'],'sha256':row['sha256']},'all_original_members':inventory,
  'all_crc_sha_git_complete':True,'full_member_count':len(inventory),'full_decoded_bytes':sum(r['bytes'] for r in inventory),
  'selected_complete_original_files':retained,'selected_requested_but_absent':sorted(select-seen),
  'original_zip_nine_stamps_unchanged':True,'elapsed_ns':time.monotonic_ns()-started}
 raw=(json.dumps(report,sort_keys=True,indent=2)+'\n').encode()
 with (BASE/'full-readback.json').open('xb') as f:f.write(raw)
 print(json.dumps({'full_readback':pin(raw),'members':len(inventory),'raw_bytes':report['full_decoded_bytes'],'selected':retained,'absent':report['selected_requested_but_absent'],'elapsed_ns':report['elapsed_ns']},sort_keys=True))
if __name__=='__main__':main()
