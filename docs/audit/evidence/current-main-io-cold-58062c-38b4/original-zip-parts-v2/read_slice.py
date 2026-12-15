from pathlib import Path
import sys,json,os,hashlib,base64,stat
root=Path('/workspace/scratch/38b49c2e4241/runtime-38b4/58062c-original-zip-transport-v2')
r=json.loads((root/'RECOVERY-v3.json').read_text())
m=json.loads((root/'INPUTS.json').read_text())
i=int(sys.argv[1]);sub=int(sys.argv[2]);entry=m['parts'][i]
assert 0<=i<61 and sub>=0
with Path(r['path']).open('rb') as f:
 s=os.fstat(f.fileno());expected=r['physical'];assert stat.S_ISREG(s.st_mode) and (s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns)==tuple(expected[k] for k in ('dev','ino','size','mtime_ns'))
 f.seek(entry['offset']);raw=f.read(entry['bytes']);assert len(raw)==entry['bytes']
 assert hashlib.sha256(raw).hexdigest()==entry['sha256'] and hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==entry['git_blob']
 t=os.fstat(f.fileno());assert (s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns)==(t.st_dev,t.st_ino,t.st_size,t.st_mtime_ns,t.st_ctime_ns)
 start=sub*384000;assert start<len(raw);part=raw[start:start+384000]
 print(json.dumps(dict(index=i,sub=sub,bytes=len(part),part_bytes=len(raw),part_git_blob=entry['git_blob'],content=base64.b64encode(part).decode())))
