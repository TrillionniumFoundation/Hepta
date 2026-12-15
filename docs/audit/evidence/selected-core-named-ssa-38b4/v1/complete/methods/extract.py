from pathlib import Path,PurePosixPath
import hashlib,json,os,tarfile,zstandard,time
root=Path('/dev/shm/hia-selected-ssa-proof-38b4')
archive=root/'lean-4.19.0-linux.tar.zst'
lock=json.loads((root/'toolchain-lock.json').read_bytes())
expected=json.loads((root/'SUPPORT_EXPECTED.json').read_bytes())
expected['bin/lean']=lock['lean_binary_sha256']
h=hashlib.sha256()
with archive.open('rb') as stream:
 for b in iter(lambda:stream.read(1048576),b''):h.update(b)
assert archive.stat().st_size==343842845 and h.hexdigest()==lock['archive_sha256']
destination=root/'toolchain'
destination.mkdir(mode=0o700,exist_ok=False)
seen={};selected_links=[];started=time.monotonic()
with archive.open('rb') as raw, zstandard.ZstdDecompressor().stream_reader(raw) as decoded, tarfile.open(fileobj=decoded,mode='r|') as tf:
 for member in tf:
  prefix='lean-4.19.0-linux/'
  if not member.name.startswith(prefix):continue
  relative=member.name[len(prefix):]
  if relative not in expected:continue
  if not member.isfile():raise RuntimeError('selected nonregular member '+relative)
  path=PurePosixPath(relative)
  assert not path.is_absolute() and '..' not in path.parts and relative not in seen
  free=os.statvfs(destination).f_bavail*os.statvfs(destination).f_frsize
  assert member.size+268435456<free
  out=destination.joinpath(*path.parts);out.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
  stream=tf.extractfile(member);digest=hashlib.sha256();size=0
  with out.open('xb') as f:
   while True:
    b=stream.read(1048576)
    if not b:break
    size+=len(b);digest.update(b);f.write(b)
   f.flush();os.fsync(f.fileno())
  assert size==member.size and digest.hexdigest()==expected[relative],relative
  os.chmod(out,0o500 if relative=='bin/lean' else 0o400)
  seen[relative]={'bytes':size,'sha256':digest.hexdigest(),'archive_mode':member.mode,'mode':oct(out.stat().st_mode & 0o777)}
assert set(seen)==set(expected),(set(expected)-set(seen))
result={'archive':{'bytes':archive.stat().st_size,'sha256':h.hexdigest()},'destination':str(destination),'files':seen,'file_count':len(seen),'expanded_bytes':sum(v['bytes'] for v in seen.values()),'elapsed_seconds':time.monotonic()-started}
(root/'TOOLCHAIN.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
print(json.dumps({k:v for k,v in result.items() if k!='files'}))
