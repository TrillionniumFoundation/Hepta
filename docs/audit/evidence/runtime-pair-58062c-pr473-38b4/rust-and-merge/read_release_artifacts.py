import sys,json,ssl,urllib.request,zipfile,io,hashlib,stat
from pathlib import Path
rows=json.loads(sys.argv[1]);base=Path('/tmp/runtime-pr473-rust-originals-38b4-v1');base.mkdir(exist_ok=True)
ctx=ssl.create_default_context(cafile='/opt/codex/browser-runtime/acs-proxy-ca-bundle.pem')
def pin(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),git_blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest())
out=[]
for row in rows:
 p=base/(str(row['id'])+'.zip');assert not p.exists()
 with urllib.request.urlopen(row['download_url'],context=ctx,timeout=60) as response:raw=response.read(row['size_in_bytes']+1)
 actual=pin(raw);assert actual['bytes']==row['size_in_bytes'] and actual['sha256']==row['digest'].split(':',1)[1];p.write_bytes(raw)
 files=[];objects=[]
 with zipfile.ZipFile(io.BytesIO(raw)) as z:
  for f in z.infolist():
   if f.is_dir():continue
   assert f.filename and not f.filename.startswith('/') and '..' not in Path(f.filename).parts
   mode=f.external_attr>>16;assert stat.S_IFMT(mode) in (0,stat.S_IFREG)
   b=z.read(f);assert len(b)==f.file_size
   files.append(dict(path=f.filename,mode=mode,**pin(b)))
   if f.filename.endswith('.json'):objects.append(dict(path=f.filename,value=json.loads(b)))
 record={'artifact_id':row['id'],'name':row['name'],'archive':actual,'files':files,'all_members_crc_sha256_git_read':True,'native_reexecuted':False,'json_originals':objects}
 (base/(str(row['id'])+'-READBACK.json')).write_text(json.dumps(record,sort_keys=True,indent=2)+'\n');out.append(record)
print(json.dumps(out))
