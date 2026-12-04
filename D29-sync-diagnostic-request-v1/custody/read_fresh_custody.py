"""Read each complete fresh Git carrier and every decoded original member."""
from pathlib import Path
import base64,gzip,hashlib,io,json,tarfile,time
BASE=Path(__file__).resolve().parent

def pin(raw):return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}

def main():
 start=time.monotonic_ns();index=json.loads((BASE/'INDEX.json').read_bytes());parts=[];at=0
 for row in index['carriers']:
  raw=(BASE/'fresh-git-carriers'/Path(row['path']).name).read_bytes();assert pin(raw)==row['carrier']
  data=base64.b64decode(raw.strip(),validate=True);assert pin(data)==row['decoded'] and at==row['offset']
  parts.append(data);at+=len(data)
 packet=b''.join(parts);assert pin(packet)==index['packet'];rows=[]
 with tarfile.open(fileobj=io.BytesIO(gzip.decompress(packet)),mode='r:') as archive:
  for member in archive:
   assert member.isfile();raw=archive.extractfile(member).read();rows.append({'path':member.name,**pin(raw)})
 assert rows==index['complete_files'] and len(rows)==109 and sum(r['bytes'] for r in rows)==23474825
 report={'schema':'hepta.D29.complete-request-fresh-Git-reconstruction.v1','passed':True,'native_executed':False,
  'fresh_Git_carriers':18,'all_carrier_decoded_sha256_Git_verified':True,'packet':pin(packet),
  'complete_members':rows,'member_count':len(rows),'full_decoded_bytes':sum(v['bytes'] for v in rows),
  'reader':pin(Path(__file__).read_bytes()),'elapsed_ns':time.monotonic_ns()-start}
 with (BASE/'fresh-git-reader-execution.json').open('x') as stream:json.dump(report,stream,sort_keys=True,indent=2);stream.write('\n')
 print(json.dumps({k:report[k] for k in report if k!='complete_members'},sort_keys=True))

if __name__=='__main__':main()
