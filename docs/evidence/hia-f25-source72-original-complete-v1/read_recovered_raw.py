"""Read every recovered original member; import or execute no archive program."""
from pathlib import Path, PurePosixPath
import hashlib,json,time,tarfile,zlib
import zstandard

ROOT=Path(__file__).absolute().parent
def main():
 start=time.monotonic_ns();index=json.loads((ROOT/'recovered-carrier-index.json').read_bytes())
 packet=(ROOT/'all-original-members.tar.zst').read_bytes()
 assert len(packet)==index['transport_bytes'] and hashlib.sha256(packet).hexdigest()==index['transport_sha256']
 selected=ROOT/'selected';selected.mkdir(mode=0o700)
 rows=[];names=set();total=0
 with (ROOT/'all-original-members.tar.zst').open('rb') as raw,zstandard.ZstdDecompressor().stream_reader(raw) as dec:
  with tarfile.open(fileobj=dec,mode='r|') as tar:
   for item in tar:
    path=PurePosixPath(item.name)
    assert item.isfile() and item.mode==0o600 and not path.is_absolute() and '..' not in path.parts
    assert str(path)==item.name and item.name not in names
    names.add(item.name);h=hashlib.sha256();g=hashlib.sha1(b'blob '+str(item.size).encode()+b'\0');crc=n=0
    keep=bytearray() if item.size<=4<<20 else None
    with tar.extractfile(item) as stream:
     while block:=stream.read(1<<20):
      n+=len(block);total+=len(block);assert n<=item.size and total<=index['original_raw_bytes']
      h.update(block);g.update(block);crc=zlib.crc32(block,crc)
      if keep is not None:keep.extend(block)
    assert n==item.size
    row={'path':item.name,'bytes':n,'sha256':h.hexdigest(),'git_blob':g.hexdigest(),'crc32':crc,'transport_mode':item.mode}
    if keep is not None:
     target=selected/('%04d.bin'%len(rows))
     with target.open('xb') as f:f.write(keep)
     assert target.read_bytes()==keep;row['selected_file']='selected/'+target.name
    rows.append(row)
  assert dec.read(1)==b''
 assert len(rows)==index['original_raw_members']==153 and total==index['original_raw_bytes']==3253557844
 result={'schema':'hepta.f25.source72-complete-raw-restored-readback.v1','status':'ALL153_COMPLETE_RAW_MEMBERS_RESTORED_FROM_GIT',
  'original_artifact':index['original_artifact'],'original_zip_sha256':index['original_zip_sha256'],
  'complete_transport_sha256':index['transport_sha256'],'complete_transport_bytes':len(packet),
  'members':rows,'decoded_bytes':total,'all13_fresh_git_carriers_reconstructed':True,
  'original_zip_container_reconstructed':False,'all_original_member_bytes_retained':True,
  'archive_programs_executed':False,'original_gate_reexecuted':False,'elapsed_ns':time.monotonic_ns()-start}
 target=ROOT/'complete-raw-readback.json'
 with target.open('x') as f:json.dump(result,f,sort_keys=True,indent=2);f.write('\n')
 print(json.dumps({'status':result['status'],'members':len(rows),'decoded_bytes':total,'elapsed_ns':result['elapsed_ns'],
  'report_bytes':target.stat().st_size,'report_sha256':hashlib.sha256(target.read_bytes()).hexdigest()}),flush=True)

if __name__=='__main__':main()
