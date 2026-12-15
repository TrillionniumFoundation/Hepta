from pathlib import Path,PurePosixPath
import json,hashlib,io,gzip,os,ssl,urllib.request,zipfile,stat,time
base=Path('/tmp/runtime-aa912-journal-v3-original-readback-38b4-v1');base.mkdir(exist_ok=False);root=base/'retained';root.mkdir();t=time.monotonic_ns()
ctx=ssl.create_default_context(cafile='/opt/codex/browser-runtime/acs-proxy-ca-bundle.pem')
with urllib.request.urlopen("https://sdmntpreastus3.oaiusercontent.com/files/00000000-fbc8-8212-8450-d5c64a16ce02/raw?se=2026-12-15T10%3A09%3A11Z&sp=r&sv=2026-06-06&sr=b&scid=a475adf6-56bc-4c18-8ced-f1e409425398&skoid=434ec24f-a0f0-4e64-b0de-2e2053f69735&sktid=a48cca56-e6da-484e-a814-9c849652bcb3&skt=2026-12-15T04%3A29%3A23Z&ske=2026-12-16T04%3A29%3A23Z&sks=b&skv=2026-06-06&sig=6mWZnf4vdFx45jnO1zFaf1VXUizb7QrXAeAEXqdRyrk%3D",timeout=60,context=ctx) as r:blob=r.read(4073507)
assert len(blob)==4073506 and hashlib.sha256(blob).hexdigest()=='566ba143b7fd3bb59350118981333a9c78e3097fa760e2b9ca434e5e462f8eb4'
(base/'actions-original.zip').write_bytes(blob)
def pin(b):return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),git_blob=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest())
rows=[];raw_objects=[];raw_total=0;seen=set()
with zipfile.ZipFile(io.BytesIO(blob)) as z:
 for info in z.infolist():
  q=PurePosixPath(info.filename);assert not q.is_absolute() and '..' not in q.parts and str(q) not in seen;seen.add(str(q))
  if info.is_dir():continue
  mode=info.external_attr>>16;assert stat.S_IFMT(mode) in (0,stat.S_IFREG)
  raw=z.read(info);assert len(raw)==info.file_size
  p=root/q;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw);rows.append(dict(path=str(q),mode=mode,**pin(raw)))
  if str(q).startswith('originals/objects/') and q.suffix=='.gz':
   with gzip.GzipFile(fileobj=io.BytesIO(raw)) as f:b=f.read(134217729)
   assert len(b)<=134217728 and pin(b)['git_blob']==q.stem
   raw_total+=len(b);assert raw_total<=268435456;raw_objects.append(dict(path=str(q),**pin(b)))
report=dict(schema='native-journal-component-v3-original-artifact-readback.v1',run_id=49509401850,job_id=152419888449,runner='0d770e7e9561ee1c501c6a95bc3feecd803f29ea',artifact_id=16866421374,archive=pin(blob),members=len(rows),expanded_bytes=sum(r['bytes'] for r in rows),full_outer_crc_sha256_git_readback=True,raw_capture_objects=len(raw_objects),raw_capture_bytes=raw_total,all_raw_gzip_objects_git_name_matched=True,native_reexecuted=False,elapsed_ns=time.monotonic_ns()-t,files=rows,objects=raw_objects)
(base/'READBACK.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n')
keep=Path('/workspace/scratch/38b49c2e4241/runtime-38b4/native-aa912-journal-component-v3-actions');(keep/'ARTIFACT-READBACK.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n')
for name in ['INPUTS.json','INVOCATION-EXIT.json','originals/RESULT.json','originals/COMPONENT-RESULT.json','originals/CUSTODY.json','originals/owner.json','originals/owner.json.request.json']:
 raw=(root/name).read_bytes();dest=keep/'originals-readback'/name;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(raw)
r=json.loads((root/'originals/RESULT.json').read_text());c=json.loads((root/'originals/COMPONENT-RESULT.json').read_text());inputs=json.loads((root/'INPUTS.json').read_text())
print(json.dumps(dict(archive=report['archive'],members=len(rows),expanded=report['expanded_bytes'],objects=len(raw_objects),raw_object_bytes=raw_total,result=r,component_keys=list(c),pairs=c.get('pairs'),input_platform=dict(python=inputs.get('python'),affinity=inputs.get('affinity'),clock_ticks=inputs.get('clock_ticks')))))
