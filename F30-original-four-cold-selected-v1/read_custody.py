"""Decode all fresh Git carriers and verify every retained original selected byte."""
import base64,gzip,hashlib,io,json,pathlib,tarfile,time
BASE=pathlib.Path(__file__).resolve().parent
def pin(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),git_blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+bytes(1)+raw).hexdigest())
start=time.monotonic_ns();index=json.loads((BASE/'INDEX.json').read_text());parts=[]
for row in index['carriers']:
 raw=(BASE/'fresh'/row['path']).read_bytes()
 assert pin(raw)==row['carrier'],row['path']
 data=base64.b64decode(raw,validate=False)
 assert pin(data)==row['decoded'],row['path']
 assert base64.b64encode(data)+b'\n'==raw,row['path']
 parts.append(data)
packet=b''.join(parts);assert pin(packet)==index['packet']
rows=[]
with tarfile.open(fileobj=io.BytesIO(packet),mode='r:gz') as tar:
 for info,row in zip(tar,index['files'],strict=True):
  assert info.isfile() and info.name==row['path']
  data=tar.extractfile(info).read();actual=pin(data)
  assert actual=={k:row[k] for k in actual},info.name
  rows.append({'path':info.name,**actual})
report={'schema':'f30-selected-originals-fresh-git-packet-readback-v1','native_executed':False,
 'all_packet_members_full_read':True,'whole_original_zip_read':False,
 'fresh_carriers':len(parts),'members':len(rows),'raw_bytes':sum(r['bytes'] for r in rows),
 'packet':pin(packet),'members_read':rows,'elapsed_ns':time.monotonic_ns()-start}
raw=(json.dumps(report,sort_keys=True,indent=2)+'\n').encode();(BASE/'fresh-readback.json').write_bytes(raw)
print(json.dumps({'members':len(rows),'raw_bytes':report['raw_bytes'],'elapsed_ns':report['elapsed_ns'],'report':pin(raw)}))
