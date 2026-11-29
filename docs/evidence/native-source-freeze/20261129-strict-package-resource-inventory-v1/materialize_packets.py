from pathlib import Path
import argparse,hashlib,json,os,stat
CATALOG_SHA='8c3eb38fcf1b024acfb31cce619934dc6b06873ffa8395b14fbd351f72b40159'
def ident(s):return (s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
def main():
 p=argparse.ArgumentParser();p.add_argument('--packet',type=Path,default=Path(__file__).resolve().parent);p.add_argument('--output',type=Path);p.add_argument('--check-only',action='store_true');a=p.parse_args()
 root=a.packet.resolve(strict=True);catalog=(root/'PACKETS.json').read_bytes();assert hashlib.sha256(catalog).hexdigest()==CATALOG_SHA
 records=json.loads(catalog)['files'];assert records
 assert a.check_only!=(a.output is not None)
 output=None
 if a.output is not None:output=a.output;output.mkdir(mode=0o700)
 seen=set()
 for group in ('strict343c','strictcdc4'):
  for q in (root/group).rglob('*'):
   assert not q.is_symlink()
   if q.is_file():seen.add(q.relative_to(root).as_posix())
 assert seen==set(records)
 total=0
 for name,r in sorted(records.items()):
  assert not name.startswith('/') and all(x not in ('','.','..')for x in name.split('/'))
  source=root/name;before=source.lstat();assert stat.S_ISREG(before.st_mode) and before.st_nlink==1
  target=None;out=None
  if output is not None:
   target=output/name;target.parent.mkdir(mode=0o700,parents=True,exist_ok=True);out=target.open('xb')
  h=hashlib.sha256();size=0
  try:
   with source.open('rb')as f:
    assert ident(os.fstat(f.fileno()))==ident(before)
    while raw:=f.read(1<<20):
     h.update(raw);size+=len(raw)
     if out is not None:out.write(raw)
    assert ident(os.fstat(f.fileno()))==ident(before)
  finally:
   if out is not None:out.close()
  assert size==r['bytes']and h.hexdigest()==r['sha256']and ident(source.lstat())==ident(before),name
  if target is not None:target.chmod(r['original_packet_mode'])
  total+=size
 assert (root/'PACKETS.json').read_bytes()==catalog
 print(json.dumps({'status':'COMPLETE_PACKET_BYTES_VERIFIED'if output is None else 'COMPLETE_PACKET_ORIGINAL_MODES_MATERIALIZED','files':len(records),'bytes':total,'product_execution':False,'whole_wheel_qualified':False},sort_keys=True))
if __name__=='__main__':main()
