import base64,hashlib,io,json,lzma,os,stat,sys,time,zipfile
from pathlib import Path
start=time.monotonic();deadline=start+180
def need(v,s):
 if not v:raise RuntimeError(s)
def left():need(time.monotonic()<deadline,'metadata restore180 exceeded')
def pin(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
def equal(b,p):return all(pin(b)[k]==p[k] for k in ('bytes','sha256','git_blob') if k in p)
def original(path):
 left();s=path.lstat();need(stat.S_ISREG(s.st_mode) and s.st_nlink==1,'regular single-link transport file required')
 raw=path.read_bytes();t=path.lstat();fields=('st_dev','st_ino','st_mode','st_nlink','st_uid','st_gid','st_size','st_mtime_ns','st_ctime_ns')
 need(all(getattr(s,k)==getattr(t,k) for k in fields),'transport file changed');return raw
need(len(sys.argv)==4,'usage: restore.py TRANSPORT.json PART_DIRECTORY NEW_OUTPUT.zip')
manifest=json.loads(original(Path(sys.argv[1])));parts=Path(sys.argv[2]);out=Path(sys.argv[3])
need(manifest['schema']=='hepta.runtime.r3.complete-writer-archive-transport.v1' and not out.exists(),'transport schema or fresh output')
groups=manifest['groups'];need(len(groups)==11,'exact eleven Git transport groups')
position=0;packed=[]
for i,g in enumerate(groups):
 need(g['group']==i and g['compressed_offset']==position,'transport order/offset')
 name=g['filename'];need(name==f'R3_WRITER_COMPLETE_ORIGINALS.zip.xz.part{i:03d}.b64','fixed transport member')
 text=original(parts/name);need(equal(text,g['transport']) and text.endswith(b'\n') and not text.endswith(b'\n\n'),'transport full pin/LF')
 body=base64.b64decode(text[:-1],validate=True);need(equal(body,g['compressed']),'decoded full part pin')
 packed.append(body);position+=len(body)
packed=b''.join(packed);need(equal(packed,manifest['compressed_archive']),'complete XZ pin')
raw=lzma.decompress(packed,format=lzma.FORMAT_XZ,memlimit=256<<20);left()
need(equal(raw,manifest['original_archive']),'complete original ZIP pin')
with zipfile.ZipFile(io.BytesIO(raw)) as z:
 mb=z.read('MANIFEST.json');need(equal(mb,manifest['complete_members_manifest']),'complete original members manifest pin')
 original_manifest=json.loads(mb);members=original_manifest['files']
 need(len(members)==122 and len(z.namelist())==123 and len(set(z.namelist()))==123,'exact original member counts')
 need(set(z.namelist())==set(members)|{'MANIFEST.json'} and z.testzip() is None,'complete member set/CRC')
 for name,row in members.items():
  left();need(name.startswith('originals/') and all(x not in ('','.','..') for x in name.split('/')),'relative archive member')
  body=z.read(name);need(equal(body,row) and z.getinfo(name).external_attr>>16==row['zip_mode'],'complete original body SHA/mode')
 need(sum(v['bytes'] for v in members.values())==63997084,'complete original byte count')
left();os.umask(0o077)
with out.open('xb') as f:need(f.write(raw)==len(raw),'short restored ZIP write')
need(original(out)==raw,'complete restored ZIP readback');left()
print(json.dumps({'status':'PASS_METADATA_RESTORATION_ONLY','archive':str(out),**pin(raw),'originals':122,'original_bytes':63997084,'project_executions':0,'archive_code_executed':False},sort_keys=True),flush=True)
raise SystemExit(0 if time.monotonic()<deadline else 1)
