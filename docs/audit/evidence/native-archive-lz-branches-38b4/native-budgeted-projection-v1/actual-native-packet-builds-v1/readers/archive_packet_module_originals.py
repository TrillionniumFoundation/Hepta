"""Lossless data-only custody of the two completed native packet module builds."""
from pathlib import Path
import base64,hashlib,json,os,stat,time,zipfile
HERE=Path(__file__).resolve().parent;BUILD=HERE/'native-packet-module-v2';OUT=HERE/'packet-module-custody-v1'
def pin(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
def capture(p):
 p=Path(p);a=p.lstat();ks=('st_dev','st_ino','st_nlink','st_mode','st_uid','st_gid','st_size','st_mtime_ns','st_ctime_ns')
 assert stat.S_ISREG(a.st_mode) and a.st_nlink==1 and not any(x.is_symlink() for x in [p,*p.parents])
 b=p.read_bytes();z=p.lstat();assert all(getattr(a,k)==getattr(z,k) for k in ks)
 return b,{'pin':pin(b),'physical':{k:getattr(z,k) for k in ks}}
def main():
 os.umask(0o077);start=time.monotonic_ns();OUT.mkdir(mode=0o700)
 cfg=json.loads((BUILD/'inline8724/INPUTS.json').read_bytes());selected={}
 for row in json.loads((HERE/'ORDINARY_SOURCE_FILES.json').read_bytes())['files']:
  selected['inputs/source/'+row['path']]=HERE/'source'/row['path']
 for case in ('inline8724','capacity8262'):
  for p in sorted((BUILD/case/'attempt001').rglob('*')):
   assert not p.is_symlink()
   if p.is_file():selected['actual/'+case+'/'+p.relative_to(BUILD/case/'attempt001').as_posix()]=p
  for name in ('observe_module_build.py','component_phase.py','native_packet_lineage.py','observation_io.py','HOST_INTERPRETER.json','INPUTS.json','OBSERVER_FILES.json','OUTER.diff','PHASE.diff','STATIC.json','prepare_observer_inputs.py'):
   selected['observer/'+case+'/'+name]=BUILD/case/name
  for version in ('packet-module-readback-v1','packet-module-readback-v2'):
   for p in sorted((HERE/version/case).rglob('*')):
    assert not p.is_symlink()
    if p.is_file():selected['readers/'+version+'/'+case+'/'+p.relative_to(HERE/version/case).as_posix()]=p
 for name in ('BINDINGS.json','ACTUAL_TERMINALS.json'):
  selected['observation/'+name]=BUILD/name
 for name in ('prepare_packet_module_readers.py','SYNTAX_MODULE_PUBLISHED.json','ORDINARY_SOURCE_FILES.json','archive_packet_module_originals.py','ARCHIVE_PACKET_SOURCE.diff'):
  selected['evidence/'+name]=HERE/name
 root=Path('/tmp/hia-root-active-38b4/native-packet-peer-v1')
 for name in ('REVIEW.json','FILES.json'):
  selected['root-source-peer/'+name]=root/name
 records={};rows=[]
 for name,p in sorted(selected.items()):
  b,rec=capture(p);records[name]=rec;rows.append({'path':name,'original_path':str(p),'mode':stat.S_IMODE(p.lstat().st_mode),**pin(b)})
 manifest={'schema':'hepta.native-packet-module-capsule.v1','source_commit':cfg['source_candidate'],'files':rows,
           'members':len(rows),'expanded_bytes':sum(r['bytes'] for r in rows),'original_calls':10,'new_calls':0,'hosted_admission_retained':True,'normal_component_production':False,'cold_qualified':False}
 mr=(json.dumps(manifest,indent=2,sort_keys=True)+'\n').encode();(OUT/'MANIFEST.json').write_bytes(mr)
 zpath=OUT/'ORIGINALS.zip'
 with zipfile.ZipFile(zpath,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
  for row in rows:
   b,rec=capture(selected[row['path']]);assert rec==records[row['path']]
   info=zipfile.ZipInfo(row['path'],date_time=(2026,1,1,0,0,0));info.create_system=3;info.external_attr=(stat.S_IFREG|row['mode'])<<16;info.compress_type=zipfile.ZIP_DEFLATED
   z.writestr(info,b,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
 with zipfile.ZipFile(zpath) as z:
  assert z.testzip() is None and len(z.infolist())==len(rows) and set(z.namelist())==set(selected)
  for row in rows:
   i=z.getinfo(row['path']);b=z.read(i);current,rec=capture(selected[row['path']])
   assert b==current and rec==records[row['path']] and pin(b)=={k:row[k] for k in ('bytes','sha256','git_blob')}
   assert stat.S_IMODE(i.external_attr>>16)==row['mode']
 raw=zpath.read_bytes();parts=[]
 for i,at in enumerate(range(0,len(raw),393216)):
  part=raw[at:at+393216];encoded=base64.b64encode(part);name='ORIGINALS.part'+str(i).zfill(2)+'.b64';(OUT/name).write_bytes(encoded)
  parts.append({'path':name,'offset':at,'raw':pin(part),'encoded':pin(encoded)})
 assert b''.join(base64.b64decode((OUT/r['path']).read_bytes(),validate=True) for r in parts)==raw
 result={'schema':'hepta.native-packet-module-custody-readback.v1','passed':True,'archive':pin(raw),'manifest':pin(mr),
         'members':len(rows),'expanded_bytes':manifest['expanded_bytes'],'all_members_crc_full_bytes_and_mode_equal':True,
         'all_custody_inputs_physical_and_bytes_equal':True,'all_base64_parts_reassemble_exactly':True,'parts':parts,
         'original_native_calls':10,'additional_native_calls':0,'emitted_elf_executed':False,'elapsed_ns':time.monotonic_ns()-start}
 (OUT/'READBACK.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n');print(json.dumps({k:v for k,v in result.items() if k!="parts"},sort_keys=True))
if __name__=='__main__':main()
