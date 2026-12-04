import base64,hashlib,json,sys
from pathlib import Path
raw=sys.stdin.buffer.read(1048577)
assert len(raw)==893731 and hashlib.sha256(raw).hexdigest()=='d78dc457307dcc0efeaad157006897fbbe0bc2c6c872fb6765b558138423484d'
obj=json.loads(raw);assert obj['schema']=='hepta.source8.retained-original.driver-carrier.v1' and set(obj['files'])=={'run_projection.py','inputs.json.gz'}
base=Path('/home/alex/HeptaRuntimeTasks/hia-source8-retained-original-projection-a0c846c577cc-v1');base.mkdir(mode=0o700,exist_ok=False)
for name,row in obj['files'].items():
 data=base64.b64decode(row['base64'],validate=True)
 assert len(data)==row['bytes'] and hashlib.sha256(data).hexdigest()==row['sha256'] and hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()==row['git_blob']
 target=base/name
 with target.open('xb') as f: assert f.write(data)==len(data)
 assert target.read_bytes()==data
 target.chmod(0o600)
path=base/'run_projection.py';sys.argv=[str(path)]
exec(compile(path.read_bytes(),str(path),'exec'),{'__name__':'__main__','__file__':str(path)})
