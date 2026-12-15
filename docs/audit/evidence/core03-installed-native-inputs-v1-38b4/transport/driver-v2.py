import fcntl,hashlib,importlib.util,io,json,lzma,os,stat,sys,tarfile,time,traceback
from pathlib import Path
spec=importlib.util.spec_from_file_location("installed_profile",sys.argv[1]);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
BASE=Path("/home/qq/hia-audit-38b4-20261213/native-unified-1889-prepared-v1-38b4/frozen-81635e24-v1")
OUT=Path("/home/qq/hia-audit-38b4-20261213/core03-input-transport-v2")
CAP=80*1024*1024;RESERVE=256*1024*1024
OUT.mkdir(mode=0o700)
result={"schema":"hepta.audit.installed-native-input-transport.v1","passed":False,"source_head":"81635e24f56c18120f7430bece161452324a6718","source_supplier_modified":False,"archive_limit":CAP,"disk_reserve":RESERVE}
try:
 post_raw=m.capture(BASE/"chain/qualification.json",1048576)[0];construction_raw=m.capture(BASE/"construction/qualification.json",1048576)[0]
 assert m.pin(post_raw)["sha256"]=="01fae7a860c21fb8a087f45774e489f3850b2d34db03eb2a71bc5f70799eaa2c"
 assert m.pin(construction_raw)["sha256"]=="c9a2799b968863e09794264f43b8cc914d1018fbbc01926a4c072f6310ef248c"
 post,construction=m.read_json(post_raw),m.read_json(construction_raw)
 packet=m.capture(BASE/"chain/source-bootstrap/source.manifest.hiasxm",m.MAX_FILE,mode=0o400)[0]
 source_rows=m.source_manifest(packet);rows={"native-source-export/run/source/"+name:dict(**row,mode=0o400,single_link=True) for name,row in source_rows.items()}
 def row(relative,pin,mode=0o400,single_link=True):rows[relative]=dict(**{k:pin[k] for k in ("bytes","sha256")},mode=mode,single_link=single_link)
 row("chain/release/store.hiapack",post["ordinary_release"],single_link=False)
 row("native-cold-storage/cold/final-cold.json",post["cold"])
 row("native-cold-storage/cold/qualification/base/B3.flat",post["generations"]["B3"])
 row("chain/source-bootstrap/source.manifest.hiasxm",m.pin(packet))
 row("chain/source-bootstrap/hia-release-set",post["post_bootstrap"]["installed"]["hia-release-set"],mode=0o500)
 row("construction/toolchain/hia-cold-source-export",construction["installed"]["hia-cold-source-export"],mode=0o500)
 row("chain/qualification.json",m.pin(post_raw),mode=0o644)
 row("construction/qualification.json",m.pin(construction_raw),mode=0o644)
 assert len(rows)==len(source_rows)+8
 class Bounded(io.BytesIO):
  def write(self,raw):
   if self.tell()+len(raw)>CAP:raise ValueError("bounded transport archive exceeds 80MiB")
   return super().write(raw)
 archive=Bounded();before={};started=time.monotonic()
 class BoundReader:
  def __init__(self,fd):self.fd=fd;self.digest=hashlib.sha256();self.count=0
  def read(self,n):
   raw=os.read(self.fd,n);self.count+=len(raw);self.digest.update(raw);return raw
 with lzma.LZMAFile(archive,"w",format=lzma.FORMAT_XZ,preset=7) as compressed:
  with tarfile.open(fileobj=compressed,mode="w|",format=tarfile.PAX_FORMAT) as tar:
   for number,name in enumerate(sorted(rows)):
    expected=rows[name];path=BASE/name;parent=m.open_directory(path.parent);fd=None
    try:
     fd=os.open(path.name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=parent);info=os.fstat(fd)
     assert stat.S_ISREG(info.st_mode) and info.st_uid==os.getuid()
     assert stat.S_IMODE(info.st_mode)==expected["mode"] and info.st_size==expected["bytes"]
     assert not expected["single_link"] or info.st_nlink==1
     before[name]=m.identity(info)
     item=tarfile.TarInfo("retained/"+name);item.size=info.st_size;item.mode=expected["mode"];item.uid=item.gid=0;item.mtime=0
     reader=BoundReader(fd);tar.addfile(item,reader)
     assert reader.count==expected["bytes"] and reader.digest.hexdigest()==expected["sha256"],name
     assert m.identity(os.fstat(fd))==before[name]==m.identity(os.stat(path.name,dir_fd=parent,follow_symlinks=False)),name
    finally:
     if fd is not None:os.close(fd)
     os.close(parent)
    if number%300==0:print("CAPTURED",number,"COMPRESSED",archive.tell(),flush=True)
 after={}
 for name in rows:
  path=BASE/name;parent=m.open_directory(path.parent)
  try:after[name]=m.identity(os.stat(path.name,dir_fd=parent,follow_symlinks=False))
  finally:os.close(parent)
 assert before==after
 raw=archive.getvalue()
 assert 0<len(raw)<=CAP
 inventory={"schema":"hepta.audit.installed-native-input-capsule.v1","source_head":result["source_head"],"original_prefix":str(BASE),"files":rows,"file_count":len(rows),"source_count":len(source_rows),"total_bytes":sum(x["bytes"] for x in rows.values()),"archive":m.pin(raw)}
 lock=os.open("/home/qq/hia-audit-38b4-20261213/transport-capacity.lock",os.O_RDWR|os.O_CREAT|os.O_NOFOLLOW,0o600)
 try:
  info=os.fstat(lock);assert stat.S_ISREG(info.st_mode) and info.st_nlink==1 and info.st_uid==os.getuid()
  fcntl.flock(lock,fcntl.LOCK_EX)
  fs=os.statvfs(OUT);free=fs.f_bavail*fs.f_frsize
  assert free-len(raw)-4*1024*1024>=RESERVE,("actual transport capacity",free,len(raw),RESERVE)
  m.create(OUT/"payload.tar.xz",raw,mode=0o400)
  m.create(OUT/"INVENTORY.json",m.json_bytes(inventory))
  m.create(OUT/"SOURCE_PHYSICAL_BEFORE.json",m.json_bytes(before))
  m.create(OUT/"SOURCE_PHYSICAL_AFTER.json",m.json_bytes(after))
 finally:
  os.close(lock)
 fs=os.statvfs(OUT);result.update(passed=True,archive=m.pin(raw),inventory=m.pin(m.json_bytes(inventory)),files=len(rows),source_count=len(source_rows),total_bytes=inventory["total_bytes"],original_physical_equal=True,physical_sha256=m.sha256(m.json_bytes(before)).hexdigest(),elapsed_seconds=time.monotonic()-started,available_bytes=fs.f_bavail*fs.f_frsize)
except BaseException:result["error"]=traceback.format_exc();raise
finally:m.create(OUT/"RESULT.json",m.json_bytes(result));print(json.dumps(result,sort_keys=True),flush=True)
