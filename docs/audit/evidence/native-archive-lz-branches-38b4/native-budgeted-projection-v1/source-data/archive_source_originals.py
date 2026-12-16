"""Preserve completed source/data observations and the unexecuted build shell."""
from pathlib import Path
import base64,hashlib,json,os,stat,time,zipfile
HERE=Path(__file__).resolve().parent;OUT=HERE/'source-custody-v1'
def pin(raw):return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}
def stamp(st):return {k:getattr(st,k) for k in ('st_dev','st_ino','st_nlink','st_mode','st_size','st_mtime_ns','st_ctime_ns')}
def capture(p):
 a=p.lstat()
 if not stat.S_ISREG(a.st_mode) or a.st_nlink!=1 or any(x.is_symlink() for x in [p,*p.parents]):raise ValueError('input not ordinary '+str(p))
 b=p.read_bytes();z=p.lstat()
 if stamp(a)!=stamp(z):raise ValueError('input moved '+str(p))
 return b,{'pin':pin(b),'physical':stamp(z)}
def main():
 os.umask(0o077);start=time.monotonic_ns();OUT.mkdir(mode=0o700)
 names=['source','source-attempt001','source-attempt002','source-attempt003','policy-model-attempt001','portable-wire-attempt001','normal-build-v1']
 paths=[]
 for name in names:
  base=HERE/name
  paths.extend(p for p in base.rglob('*') if p.is_file() and '__pycache__' not in p.parts and not p.name.endswith('.pyc'))
 paths.extend(p for p in HERE.iterdir() if p.is_file())
 paths=sorted(set(paths));rows=[];observed={}
 for p in paths:
  raw,rec=capture(p);name=p.relative_to(HERE).as_posix();observed[name]=rec
  rows.append({'path':name,'mode':stat.S_IMODE(p.lstat().st_mode),**pin(raw)})
 manifest={'schema':'hepta.native-budgeted-projector.source-data-capsule.v1','source_commit':'3d59c4e3be5f732bd2eb6700586b636998c426bf',
  'files':rows,'member_count':len(rows),'expanded_bytes':sum(r['bytes'] for r in rows),'source_physical_snapshot':'new custody capture; original observations retain their own before/after records','native_calls_in_this_archive_operation':0}
 manifest_raw=(json.dumps(manifest,indent=2,sort_keys=True)+'\n').encode();(OUT/'MANIFEST.json').write_bytes(manifest_raw)
 archive=OUT/'ORIGINALS.zip'
 with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
  for row in rows:
   raw,rec=capture(HERE/row['path'])
   if rec!=observed[row['path']]:raise ValueError('input changed before archive')
   info=zipfile.ZipInfo(row['path'],date_time=(2026,1,1,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;info.create_system=3;info.external_attr=(stat.S_IFREG|row['mode'])<<16
   z.writestr(info,raw,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
 with zipfile.ZipFile(archive) as z:
  if z.testzip() is not None or len(z.infolist())!=len(rows) or set(z.namelist())!={r['path'] for r in rows}:raise ValueError('archive members differ')
  for row in rows:
   info=z.getinfo(row['path']);b=z.read(info);actual,rec=capture(HERE/row['path'])
   if pin(b)!={k:row[k] for k in ('bytes','sha256','git_blob')} or b!=actual or rec!=observed[row['path']] or stat.S_IMODE(info.external_attr>>16)!=row['mode']:raise ValueError('complete archived bytes/mode differ')
 raw=archive.read_bytes();parts=[]
 for i,at in enumerate(range(0,len(raw),393216)):
  b=raw[at:at+393216];encoded=base64.b64encode(b);name='ORIGINALS.part'+str(i).zfill(2)+'.b64';(OUT/name).write_bytes(encoded)
  parts.append({'path':name,'offset':at,'raw':pin(b),'encoded':pin(encoded)})
 reconstructed=b''.join(base64.b64decode((OUT/r['path']).read_bytes(),validate=True) for r in parts)
 if reconstructed!=raw:raise ValueError('whole encoded archive differs')
 result={'schema':'hepta.native-budgeted-projector.source-data-custody-readback.v1','passed':True,'archive':pin(raw),'manifest':pin(manifest_raw),
  'members':len(rows),'expanded_bytes':manifest['expanded_bytes'],'complete_zip_crc_bytes_mode_match':True,'all_custody_inputs_physical_and_bytes_unchanged':True,
  'raw_base64_parts_complete_equal':True,'parts':parts,'source_observation':'source-attempt003 normal generate/check PASS; source-attempt001/002 FAIL retained',
  'policy_model':'two complete packets plus ten source-model controls PASS; host arena/primitive oracle, not native execution','native_execution_inherited':False,
  'normal_build_shell':'prepared only, no native build attempt at capsule capture','elapsed_ns':time.monotonic_ns()-start}
 (OUT/'READBACK.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
 print(json.dumps(result,sort_keys=True))
if __name__=='__main__':main()
