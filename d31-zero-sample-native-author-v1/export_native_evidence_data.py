"""Preserve all exact completed native-author raw bytes; no member execution or API mutation."""
from pathlib import Path,PurePosixPath
import base64,hashlib,json,os,stat,time,traceback,zipfile
BASE=Path('/home/alex/HeptaRuntimeTasks/hia-d31-cold-zero-sample-source-a0c846c577cc-v1')
SOURCE=BASE/'source-authoring-v2/evidence'
OUT=BASE/'source-authoring-export-v1'
INDEX={'bytes':71981,'sha256':'5f89285ebdf23fb51ba40c3fb6e4ec136283e1dbee6076c4720a1d4202e09382','git_blob':'6ba690dce628689acac4a676869d5ac56be3e93a'}
def pin(raw):
 return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}
def wire(value):return (json.dumps(value,sort_keys=True,indent=2)+'\n').encode()
def physical(path):
 a=path.lstat();assert stat.S_ISREG(a.st_mode) and a.st_nlink==1 and not path.is_symlink(),str(path)
 fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW)
 try:
  opened=os.fstat(fd)
  with os.fdopen(fd,'rb',closefd=False) as stream:raw=stream.read()
  ended=os.fstat(fd)
 finally:os.close(fd)
 b=path.lstat()
 def stamp(s):return(s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
 assert stamp(a)==stamp(opened)==stamp(ended)==stamp(b) and len(raw)==a.st_size
 return raw,a
def save(name,raw):
 if not isinstance(raw,bytes):raw=wire(raw)
 p=OUT/name
 with p.open('xb') as f:assert f.write(raw)==len(raw);f.flush();os.fsync(f.fileno())
 assert physical(p)[0]==raw
 return {'path':str(p),**pin(raw)}
def main():
 OUT.mkdir(mode=0o700,exist_ok=False)
 start=time.monotonic_ns()
 report={'schema':'hepta.d31-zero-sample.complete-native-author-data-export.v1','passed':False,'native_executed':False,'artifact_execution':False,'qualification_claimed':False,'source_author_job':'1a244233866-e37d-cfba','script':pin(Path(__file__).read_bytes()),'source_index':INDEX}
 try:
  raw,info=physical(SOURCE/'evidence-index.json');assert pin(raw)==INDEX
  index=json.loads(raw);assert index['file_count']==265 and len(index['files'])==265 and index['bytes']==53362910
  assert index['index_excludes_only_itself'] and index['source_authoring_report_passed']
  assert not index['whole_cold_qualified'] and not index['installed_package_qualified']
  rows=index['files']+[{'path':'evidence-index.json','mode':stat.S_IMODE(info.st_mode),**INDEX}]
  assert len({r['path'] for r in rows})==266
  zpath=OUT/'complete-original-native-author.zip'
  with zipfile.ZipFile(zpath,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
   for row in rows:
    name=row['path'];parts=PurePosixPath(name)
    assert not parts.is_absolute() and '..' not in parts.parts and '.' not in parts.parts and name==parts.as_posix()
    data,attrs=physical(SOURCE/name)
    assert pin(data)=={k:row[k] for k in ('bytes','sha256','git_blob')},name
    assert stat.S_IMODE(attrs.st_mode)==row['mode'],name
    zi=zipfile.ZipInfo(name,(1980,1,1,0,0,0));zi.create_system=3;zi.external_attr=(stat.S_IFREG|row['mode'])<<16;zi.compress_type=zipfile.ZIP_DEFLATED
    z.writestr(zi,data,compress_type=zipfile.ZIP_DEFLATED,compresslevel=6)
  whole,_=physical(zpath);assert len(whole)<67108864
  with zipfile.ZipFile(zpath) as z:
   assert z.namelist()==[r['path'] for r in rows]
   for row in rows:
    data=z.read(row['path']);assert pin(data)=={k:row[k] for k in ('bytes','sha256','git_blob')}
  assert pin(physical(SOURCE/'evidence-index.json')[0])==INDEX
  carriers=[]
  for number,offset in enumerate(range(0,len(whole),524288)):
   data=whole[offset:offset+524288];carrier=base64.b64encode(data)+b'\n'
   carriers.append({'number':number,'offset':offset,'decoded':pin(data),'carrier':save('carrier-%04d.b64'%number,carrier)})
  report.update(passed=True,archive={'path':str(zpath),**pin(whole)},original_raw_members=266,original_raw_bytes=sum(r['bytes'] for r in rows),all_raw_full_sha_git_modes_and_zip_crc_verified=True,carriers=carriers,files=rows,source_index_unchanged=True)
 except BaseException:
  report['error']=traceback.format_exc();raise
 finally:
  report['elapsed_ns']=time.monotonic_ns()-start
  record=save('report.json',report)
  print(json.dumps({'passed':report['passed'],'report':record,'archive':report.get('archive'),'carrier_count':len(report.get('carriers',[])),'artifact_execution':False},sort_keys=True),flush=True)
if __name__=='__main__':main()
