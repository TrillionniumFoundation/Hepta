"""Read pinned existing archive bytes in bounded data chunks; no execution."""
import base64, hashlib, json, pathlib, sys
ROOT=pathlib.Path(__file__).resolve().parent/'transport-3m'
raw=(ROOT/'MANIFEST.json').read_bytes()
assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()=='4701ed974498bdaa3e7bb1c2a83c0f33ba00736a'
rows=json.loads(raw)['parts'];index=int(sys.argv[1]);offset=int(sys.argv[2])
assert 0<=index<len(rows) and offset>=0 and offset%196608==0
row=rows[index];path=ROOT/row['name'];b=path.read_bytes()
assert len(b)==row['bytes'] and hashlib.sha256(b).hexdigest()==row['sha256']
assert hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==row['git_blob']
assert offset<len(b)
chunk=b[offset:offset+196608]
print(json.dumps({'index':index,'offset':offset,'bytes':len(chunk),'base64':base64.b64encode(chunk).decode()}))
