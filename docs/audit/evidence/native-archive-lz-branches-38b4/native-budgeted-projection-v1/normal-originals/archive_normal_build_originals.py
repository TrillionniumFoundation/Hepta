"""Lossless data-only custody of the completed three-call native construction."""
from pathlib import Path
import base64,hashlib,json,os,stat,time,zipfile
HERE=Path(__file__).resolve().parent;BUILD=HERE/'normal-build-v1';OUT=HERE/'normal-build-custody-v1'
def pin(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
def capture(p):
 p=Path(p);a=p.lstat();ks=('st_dev','st_ino','st_nlink','st_mode','st_size','st_mtime_ns','st_ctime_ns')
 assert stat.S_ISREG(a.st_mode) and a.st_nlink==1 and not any(x.is_symlink() for x in [p,*p.parents])
 b=p.read_bytes();z=p.lstat();assert all(getattr(a,k)==getattr(z,k) for k in ks)
 return b,{'pin':pin(b),'physical':{k:getattr(z,k) for k in ks}}
def main():
 os.umask(0o077);start=time.monotonic_ns();OUT.mkdir(mode=0o700);cfg=json.loads((BUILD/'INPUTS.json').read_bytes())
 selected={}
 for k,r in cfg['inputs'].items():
  name='inputs/source/'+k[7:] if k.startswith('source:') else 'inputs/data/'+k
  selected[name]=Path(r['path'])
 for p in sorted((BUILD/'attempt001').rglob('*')):
  if p.is_file():selected['actual/'+p.relative_to(BUILD/'attempt001').as_posix()]=p
 for n in ('phase.py','observe.py','INPUTS.json','STATIC.json','phase.py.diff','observe.py.diff','phase_entry.py','process_owner.py','observation_io.py'):
  selected['observer/'+n]=BUILD/n
 for n in ('NORMAL_OUTER_LAUNCH_FAILURE.json','read_normal_build_originals.py','read_normal_build_originals_attempt001.py','NORMAL_BUILD_READER_REPAIR.diff',
           'normal-build-readback-v1/READER_FAILURE.json','normal-build-readback-v2/READBACK.json','normal-build-readback-v2/FILES.json','SOURCE_CUSTODY_PUBLISHED.json','archive_normal_build_originals.py'):
  selected['evidence/'+n]=HERE/n
 root_peer=Path('/tmp/hia-root-core-workspace-001/PROJECTOR_NORMAL_BUILD_PEER.json')
 if root_peer.exists():selected['peer/PROJECTOR_NORMAL_BUILD_PEER.json']=root_peer
 records={};rows=[]
 for name,p in sorted(selected.items()):
  b,rec=capture(p);records[name]=rec;rows.append({'path':name,'original_path':str(p),'mode':stat.S_IMODE(p.lstat().st_mode),**pin(b)})
 manifest={'schema':'hepta.native-budgeted-projector.normal-build-capsule.v1','source_commit':cfg['source_head'],'files':rows,
           'members':len(rows),'expanded_bytes':sum(r['bytes'] for r in rows),'original_calls':3,'new_calls':0}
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
 result={'schema':'hepta.native-budgeted-projector.normal-build-custody-readback.v1','passed':True,'archive':pin(raw),'manifest':pin(mr),
         'members':len(rows),'expanded_bytes':manifest['expanded_bytes'],'all_members_crc_full_bytes_and_mode_equal':True,
         'all_custody_inputs_physical_and_bytes_equal':True,'all_base64_parts_reassemble_exactly':True,'parts':parts,
         'original_native_calls':3,'additional_native_calls':0,'projector_image_executed':False,'elapsed_ns':time.monotonic_ns()-start}
 (OUT/'READBACK.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n');print(json.dumps(result,sort_keys=True))
if __name__=='__main__':main()
