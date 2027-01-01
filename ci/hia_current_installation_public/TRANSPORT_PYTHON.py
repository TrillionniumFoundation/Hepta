"""Transport a pinned official Python 3.14.10 archive source to a private prefix.
This explicit profile is separate from the setup-python public-prefix transport.
Source transport is observational; only the strict private derivative is qualified.
The sole derived executable change relocates its admitted ELF library-search string.
This script runs no project imports or tests and does not mutate public tools.
"""
import hashlib,json,os,stat,subprocess,sys,time,traceback
from pathlib import Path
SOURCE=Path(sys.base_prefix).resolve(strict=True)
DEST=Path(sys.argv[1])
META=Path(sys.argv[2]);META.mkdir(mode=0o700)
ORIGIN_REPORT=Path(sys.argv[3]);ORIGIN_BYTES=int(sys.argv[4]);ORIGIN_SHA256=sys.argv[5]
ORIGIN_PROFILE='actions-python-versions-3.14.10-40336797752-linux-26.04-x64'
COMPILED_LIB='/opt/hostedtoolcache/Python/3.14.10/x64/lib'
FIELDS=('st_dev','st_ino','st_mode','st_uid','st_gid','st_nlink','st_size','st_mtime_ns','st_ctime_ns')
BEGAN=time.monotonic()
def require(v,m):
 if not v:raise ValueError(m)
def stamp(s):return {k:getattr(s,k) for k in FIELDS}
def sha(b):return hashlib.sha256(b).hexdigest()
def wire(v):return (json.dumps(v,sort_keys=True,indent=2)+'\n').encode()

# This explicit AI395 profile reads only the listed root-owned system files.
# All private/source inputs retain the original single-link rule.
SYSTEM_TOOL_PROFILE = 'hepta.audit.ai395-root-owned-system-tool-pins.v1'
SYSTEM_TOOL_PINS = {'/usr/lib/x86_64-linux-gnu/libcrypto.so.3': {'bytes': 6390624, 'sha256': 'd4e13113857c082b6b514a32e32e88eb160a4cfb654478f3fcb2078db8cc2622', 'mode': 420, 'uid': 0, 'gid': 0, 'nlink': 2}}
SYSTEM_CAPTURES = {}

def system_tool_pin(path, before):
    expected = SYSTEM_TOOL_PINS.get(str(path))
    if expected is None:
        return None
    require(stat.S_ISREG(before['st_mode'])
         and before['st_uid'] == expected['uid'] == 0
         and before['st_gid'] == expected['gid'] == 0
         and stat.S_IMODE(before['st_mode']) == expected['mode']
         and before['st_nlink'] == expected['nlink'] == 2
         and before['st_size'] == expected['bytes'],
         'explicit AI395 system-tool native identity differs: ' + str(path))
    return expected

def system_tool_bytes(reference):
    expected = system_tool_pin(reference['path'], reference['native9'])
    require(expected is not None
         and reference['bytes'] == expected['bytes']
         and reference['sha256'] == expected['sha256'],
         'explicit AI395 complete system-tool bytes differ: ' + reference['path'])
    return expected

def ordinary(p,*,system_tool=False):
 p=Path(p);require(p.resolve(strict=True)==p,'private path alias')
 fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
 try:
  a=os.fstat(fd);tool=system_tool_pin(p,stamp(a)) if system_tool else None
  require(stat.S_ISREG(a.st_mode) and (a.st_nlink==1 or tool is not None) and a.st_uid in (0,os.geteuid()) and not a.st_mode&0o022,'private ordinary guard')
  with os.fdopen(fd,'rb',closefd=False) as f:b=f.read(a.st_size+1)
  require(len(b)==a.st_size and stamp(a)==stamp(os.fstat(fd))==stamp(p.stat()),'private file changed')
 finally:os.close(fd)
 reference={'path':str(p),'bytes':len(b),'sha256':sha(b),'native9':stamp(a)}
 if tool is not None:
  system_tool_bytes(reference);require(SYSTEM_CAPTURES.setdefault(str(p),reference)==reference,'captured system-tool identity changed')
 return b,reference
def system_tools_recheck():
 after={};errors=[]
 for path,expected in tuple(SYSTEM_CAPTURES.items()):
  try:
   _,actual=ordinary(Path(path),system_tool=True);require(actual==expected,'system-tool tail differs');after[path]=actual
  except BaseException as error:errors.append({'path':path,'error':repr(error)})
 return after,errors
def save(p,b,mode=0o600,mtime_ns=None):
 p.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
 fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,mode)
 with os.fdopen(fd,'wb') as f:
  f.write(b);f.flush()
  if mtime_ns is not None:
   require(type(mtime_ns) is int,'private source mtime must be an integer')
   os.utime(f.fileno(),ns=(os.fstat(f.fileno()).st_atime_ns,mtime_ns))
  os.fsync(f.fileno())
 rb,ref=ordinary(p);require(rb==b,'private complete readback differs')
 require(mtime_ns is None or ref['native9']['st_mtime_ns']==mtime_ns,'private source mtime differs')
 return ref
def transport_read(p):
 require(p.is_absolute() and p.resolve(strict=True)==p and p.is_relative_to(SOURCE),'source transport escaped prefix')
 fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
 try:
  a=os.fstat(fd)
  require(stat.S_ISREG(a.st_mode) and a.st_uid in (0,os.geteuid()) and 0<=a.st_size<=536870912,'unsupported public source file')
  with os.fdopen(fd,'rb',closefd=False) as f:b=f.read(a.st_size+1)
  require(len(b)==a.st_size and stamp(a)==stamp(os.fstat(fd))==stamp(p.stat()),'public transport source changed')
 finally:os.close(fd)
 return b,{'path':str(p),'bytes':len(b),'sha256':sha(b),'native9':stamp(a)}
def source_snapshot():
 rows={};total=0
 def walk(p,ancestry):
  nonlocal total
  require(time.monotonic()-BEGAN<=180,'tool transport metadata deadline')
  s=p.lstat();real=p.resolve(strict=True)
  require(real.is_relative_to(SOURCE),'public alias leaves prefix')
  t=real.stat();name=p.relative_to(SOURCE).as_posix()
  require(name not in rows and len(rows)<50000,'public source domain limit')
  row={'source_path':str(p),'resolved':str(real),'lstat':stamp(s),'target':stamp(t),'link':os.readlink(p) if stat.S_ISLNK(s.st_mode) else None}
  if stat.S_ISDIR(t.st_mode):
   ident=(t.st_dev,t.st_ino);require(ident not in ancestry,'public directory alias cycle')
   row['kind']='directory';rows[name]=row
   for child in sorted(p.iterdir(),key=lambda x:x.name):walk(child,(*ancestry,ident))
  else:
   raw,ref=transport_read(real);total+=len(raw)
   require(total<=2147483648,'public prefix byte bound')
   row.update(kind='file',reference=ref);rows[name]=row
 walk(SOURCE,())
 return rows
def relocate_python_elf(raw,source_lib):
 import struct
 def need(v,m):
  if not v:raise ValueError('private ELF relocation: '+m)
 def unpack(fmt,at):
  size=struct.calcsize(fmt);need(0<=at<=len(raw)-size,'truncated structure')
  return struct.unpack_from(fmt,raw,at)
 need(len(raw)>=64 and raw[:7]==b'\x7fELF\x02\x01\x01','ELF64 little-endian required')
 kind,machine=unpack('<HH',16);need(kind in (2,3) and machine==62,'x86_64 executable required')
 phoff=unpack('<Q',32)[0];ehsize,entsize,count=unpack('<HHH',52)
 need(ehsize==64 and entsize==56 and 1<=count<=256 and phoff+count*56<=len(raw),'program headers')
 segments=[]
 for i in range(count):
  typ,flags,offset,address,physical,size,memory,alignment=unpack('<IIQQQQQQ',phoff+i*56)
  need(offset+size<=len(raw),'segment file bounds')
  if typ==1:need(size<=memory,'load size')
  segments.append((typ,offset,address,size))
 dynamic=[x for x in segments if x[0]==2];need(len(dynamic)==1,'one dynamic segment')
 _,offset,address,size=dynamic[0];need(size and size%16==0,'dynamic entry bounds')
 tags=[];ended=False
 for at in range(offset,offset+size,16):
  tag,value=unpack('<qQ',at)
  if tag==0:ended=True;break
  tags.append((tag,value))
 need(ended,'dynamic terminator')
 def single(tag):
  values=[v for t,v in tags if t==tag];need(len(values)==1,'unique dynamic tag '+str(tag))
  return values[0]
 table=single(5);table_size=single(10);need(1<=table_size<=1<<20,'dynamic string capacity')
 maps=[off+table-addr for typ,off,addr,sz in segments if typ==1 and addr<=table and table+table_size<=addr+sz]
 need(len(maps)==1,'one complete string mapping');table_offset=maps[0]
 paths=[(t,v) for t,v in tags if t in (15,29)];need(len(paths)==1,'one RPATH or RUNPATH')
 tag,index=paths[0];need(index<table_size,'loader string index')
 start=table_offset+index;end=raw.find(b'\0',start,table_offset+table_size)
 need(end>=start and end-start<=4096,'terminated loader string')
 old=raw[start:end];expected=source_lib.encode('ascii')
 need(old==expected,'loader string differs from the admitted public prefix')
 replacement=b'$ORIGIN/../lib';need(len(replacement)<=len(old),'replacement capacity')
 string_tags={1,14,0x6ffffefb,0x6ffffefc,0x7ffffffd,0x7fffffff}
 for t,v in tags:
  if t not in string_tags:continue
  need(v<table_size,'other dynamic string index')
  first=table_offset+v;last=raw.find(b'\0',first,table_offset+table_size)
  need(last>=first and (last<start or first>end),'loader string aliases another dynamic string')
 changed=raw[:start]+replacement+b'\0'*(end-start+1-len(replacement))+raw[end+1:]
 need(len(changed)==len(raw),'complete file length')
 need(changed[:start]+raw[start:end+1]+changed[end+1:]==raw,'full inverse')
 differences=[i for i,(a,b) in enumerate(zip(raw,changed)) if a!=b]
 need(differences and all(start<=i<=end for i in differences),'only loader string bytes')
 return changed,{'dynamic_tag':tag,'offset':start,'capacity_with_nul':end-start+1,
  'before_text':old.decode('ascii'),'after_text':replacement.decode('ascii'),
  'before_field_hex':raw[start:end+1].hex(),'after_field_hex':changed[start:end+1].hex(),
  'changed_offsets':differences,'before_sha256':sha(raw),'after_sha256':sha(changed),
  'bytes':len(raw),'complete_inverse_equal':True,'code_and_all_other_file_bytes_unchanged':True}
def relocation_controls():
 import struct
 prefix='/opt/hostedtoolcache/Python/3.14.10/x64/lib'
 b=bytearray(1024);b[:16]=b'\x7fELF\x02\x01\x01'+b'\0'*9
 struct.pack_into('<HHIQQQIHHHHHH',b,16,3,62,1,0,64,0,0,64,56,2,0,0,0)
 struct.pack_into('<IIQQQQQQ',b,64,1,5,0,0x400000,0,1024,1024,4096)
 struct.pack_into('<IIQQQQQQ',b,120,2,6,512,0x400200,0,80,80,8)
 for n,pair in enumerate(((5,0x400300),(10,256),(1,0),(29,64),(0,0))):struct.pack_into('<qQ',b,512+n*16,*pair)
 b[768:789]=b'libpython3.14.so.1.0\0';b[832:832+len(prefix)+1]=prefix.encode()+b'\0'
 raw=bytes(b);changed,relation=relocate_python_elf(raw,prefix)
 require(changed!=raw and changed[832:848]==b'$ORIGIN/../lib\0\0','relocation positive control')
 require(changed[:832]+raw[832:832+len(prefix)+1]+changed[832+len(prefix)+1:]==raw,'relocation inverse control')
 cases={}
 def mutated(label,at,fmt,value):
  x=bytearray(raw);struct.pack_into(fmt,x,at,value);cases[label]=bytes(x)
 mutated('wrong_magic',0,'<I',0);mutated('wrong_class',4,'<B',1)
 mutated('wrong_endian',5,'<B',2);mutated('wrong_machine',18,'<H',183)
 mutated('wrong_type',16,'<H',1);mutated('bad_phentsize',54,'<H',48)
 mutated('bad_phnum',56,'<H',0);mutated('truncated_phdr',32,'<Q',1000)
 mutated('load_filesz_beyond_file',96,'<Q',1025)
 mutated('missing_dynamic',120,'<I',0);mutated('bad_dynamic_size',152,'<Q',79)
 mutated('unterminated_dynamic',512+4*16,'<q',1)
 mutated('missing_strtab',512,'<q',99);mutated('bad_strtab_address',520,'<Q',0x900000)
 mutated('bad_string_capacity',536,'<Q',(1<<20)+1)
 mutated('missing_rpath',560,'<q',99);mutated('bad_rpath_index',568,'<Q',256)
 mutated('other_string_alias',552,'<Q',64)
 x=bytearray(raw);x[832:]=b'X'*(len(x)-832);cases['unterminated_rpath']=bytes(x)
 x=bytearray(raw);x[832]=ord('X');cases['different_source_prefix']=bytes(x)
 for label,value in cases.items():
  try:relocate_python_elf(value,prefix)
  except ValueError:continue
  raise ValueError('relocation rejection control accepted: '+label)
 return {'positive':['loader_field_only','complete_inverse'],'negative':sorted(cases),'count':len(cases)+2}
def admitted_record(reference,maximum=16<<20):
 require(type(reference) is dict and set(reference)=={'path','bytes','sha256','native9'},
         'complete official origin physical reference required')
 require(type(reference['bytes']) is int and 0<=reference['bytes']<=maximum
         and type(reference['sha256']) is str and len(reference['sha256'])==64,
         'bounded official origin reference required')
 require(Path(reference['path']).lstat().st_size==reference['bytes'],'official origin declared size differs')
 raw,observed=ordinary(Path(reference['path']))
 require(observed==reference,'complete official origin reference differs')
 return raw
def origin_source_recheck(captured):
 require(time.monotonic()-BEGAN<=180,'official origin metadata deadline')
 raw,ref=ordinary(ORIGIN_REPORT)
 require(ref==captured['report'] and sha(raw)==ORIGIN_SHA256 and len(raw)==ORIGIN_BYTES,
         'complete official dependency origin changed')
 manifest=admitted_record(captured['source_manifest'])
 require(manifest==captured['manifest_raw'],'complete official origin manifest changed')
 rows=json.loads(manifest);require(type(rows) is dict and 1<=len(rows)<=50000,'official origin domain bound')
 actual={'.',*(p.relative_to(SOURCE).as_posix() for p in SOURCE.rglob('*'))}
 require(set(rows)==actual,'complete official source origin domain differs')
 total=0
 for name,row in rows.items():
  require(time.monotonic()-BEGAN<=180,'official source origin metadata deadline')
  require(name=='.' or name and not name.startswith('/') and '\\' not in name
          and '..' not in Path(name).parts and Path(name).as_posix()==name,'official source origin path refused')
  p=SOURCE if name=='.' else SOURCE/name;s=p.lstat()
  if row['kind']=='directory':
   require(stat.S_ISDIR(s.st_mode) and stamp(s)==row['native9'],'official source directory changed')
  elif row['kind']=='symlink':
   target=p.resolve(strict=True)
   require(stat.S_ISLNK(s.st_mode) and target.is_relative_to(SOURCE)
           and stamp(s)==row['native9'] and os.readlink(p)==row['link']
           and str(target)==row['resolved'] and stamp(target.stat())==row['target_native9'],
           'official source alias changed')
  else:
   require(row['kind']=='file' and row['reference']['path']==str(p),'official source file relation differs')
   content=admitted_record(row['reference'],512<<20);total+=len(content)
   require(total<=2<<30,'official source prefix byte bound')
 return {'report':captured['report'],'source_manifest':captured['source_manifest'],
         'source_prefix':str(SOURCE),'profile':ORIGIN_PROFILE,'complete_equal':True}
def admit_origin():
 require(ORIGIN_REPORT.is_absolute() and ORIGIN_REPORT.resolve(strict=True)==ORIGIN_REPORT
         and 0<ORIGIN_BYTES<=1<<20 and len(ORIGIN_SHA256)==64,
         'explicit complete official dependency origin required')
 require(ORIGIN_REPORT.lstat().st_size==ORIGIN_BYTES,'official origin report declared size differs')
 raw,reference=ordinary(ORIGIN_REPORT)
 require(len(raw)==ORIGIN_BYTES and sha(raw)==ORIGIN_SHA256,'explicit official dependency report pin differs')
 origin=json.loads(raw)
 require(origin['schema']=='hepta.audit.ai395-official-python31410-fixed-dependencies.v1'
         and origin['system_tool_profile']==SYSTEM_TOOL_PROFILE
         and set(origin['system_tools_before'])==set(SYSTEM_TOOL_PINS)
         and origin['system_tools_before']==origin['system_tools_after']
         and origin['status']=='PASS_FIXED_PYTHON31410_DEPENDENCIES' and origin['closure']==[]
         and origin['project_executions']==0 and origin['shared_mutations']==0
         and origin['original_source_mutations']==0 and origin['source_prefix']==str(SOURCE)
         and origin['observed']['version']==[3,14,10]
         and origin['observed']['prefix']==str(SOURCE) and origin['observed']['base_prefix']==str(SOURCE),
         'actual official dependency prefix relation differs')
 require(origin['dependency_versions']=={'jsonschema':'4.26.0','z3-solver':'4.15.4.0',
                                       'setuptools':'78.1.1','wheel':'0.46.3'},
         'original four fixed dependency versions required')
 extraction=json.loads(admitted_record(origin['origin_report'],1<<20))
 require(extraction['schema']=='hepta.audit.ai395-official-python31410-source-extraction.v1'
         and extraction['system_tool_profile']==SYSTEM_TOOL_PROFILE
         and set(extraction['system_tools_before'])==set(SYSTEM_TOOL_PINS)
         and extraction['system_tools_before']==extraction['system_tools_after']
         and extraction['status']=='PASS_OFFICIAL_PYTHON31410_SOURCE' and extraction['closure']==[]
         and extraction['project_executions']==0 and extraction['official_installer_executions']==0
         and extraction['probe']['observed']['version']==[3,14,10]
         and extraction['archive_before']['bytes']==111103265
         and extraction['archive_before']['sha256']=='a4b03a22c609f6dd69228aee1b40d245d8b904724d7311d1c4d84c9cc38247cd'
         and extraction['archive_after']==extraction['archive_before'],
         'complete actual official archive source relation differs')
 for record in (origin,extraction):
  for path,expected in record['system_tools_before'].items():
   system_tool_bytes(expected);require(ordinary(Path(path),system_tool=True)[1]==expected,'official system-library origin differs')
 manifest=admitted_record(origin['source_after'])
 captured={'report':reference,'source_manifest':origin['source_after'],'manifest_raw':manifest,
           'extraction_report':origin['origin_report']}
 origin_source_recheck(captured)
 return captured
def mapped_observations(names):
 rows={}
 for name in sorted(names):
  row={'path':name,'euid':os.geteuid(),'rejection_reasons':[]}
  reasons=row['rejection_reasons']
  try:
   p=Path(name);s=p.lstat();real=p.resolve(strict=True);t=real.lstat()
   row.update(lstat=stamp(s),resolved=str(real),target_lstat=stamp(t),
    canonical=p.is_absolute() and real==p,regular=stat.S_ISREG(s.st_mode),
    single_link=s.st_nlink==1,owner_admitted=s.st_uid in (0,os.geteuid()),
    group_other_write_clear=not bool(s.st_mode&0o022))
   tool=system_tool_pin(p,stamp(s))
   row['system_tool_profile']=SYSTEM_TOOL_PROFILE if tool is not None else None
   row['link_admitted']=row['single_link'] or tool is not None
   for key in ('canonical','regular','link_admitted','owner_admitted','group_other_write_clear'):
    if not row[key]:reasons.append(key)
   if real.is_relative_to(SOURCE):reasons.append('original_public_prefix')
  except BaseException as e:reasons.append('physical_observation');row['error']=repr(e)
  rows[name]=row
 return rows
report={'schema':'hepta.audit.ai395-official-python-private-transport.v1','system_tool_profile':SYSTEM_TOOL_PROFILE,'source_origin_profile':ORIGIN_PROFILE,'status':'STARTED','source':str(SOURCE),'destination':str(DEST),'project_executions':0,'source_mutations':0,'public_permissions_changed':False,'public_source_qualification_transferred':False,'metadata_whole_seconds':180,'closure':[]}
before=None;origin_capture=None
try:
 require(sys.version_info[:3]==(3,14,10),'public Python version differs')
 report['system_tools_before']={path:ordinary(Path(path),system_tool=True)[1] for path in SYSTEM_TOOL_PINS}
 origin_capture=admit_origin()
 report['origin_report']=origin_capture['report'];report['origin_source_manifest']=origin_capture['source_manifest']
 report['origin_extraction_report']=origin_capture['extraction_report']
 require(DEST.is_absolute() and not DEST.exists() and DEST.parent.resolve(strict=True)==DEST.parent,'destination must be fresh and canonical')
 report['relocation_controls']=relocation_controls()
 before=source_snapshot()
 report['source_before']=save(META/'SOURCE_BEFORE.json',wire(before))
 DEST.mkdir(mode=0o700)
 copied={}
 for name,row in before.items():
  if name=='.':continue
  target=DEST/name
  if row['kind']=='directory':
   target.mkdir(mode=0o700,parents=True,exist_ok=True);continue
  raw,ref=transport_read(Path(row['resolved']))
  require(ref==row['reference'],'source changed between initial observation and copy')
  mode=0o755 if ref['native9']['st_mode']&0o111 else 0o644
  copied[name]=save(target,raw,mode,mtime_ns=ref['native9']['st_mtime_ns'])
 require(before==source_snapshot(),'complete public source domain changed after copy')
 executable=DEST/'bin/python3.14'
 require(str(executable) in {r['path'] for r in copied.values()},'private Python executable missing')
 original,original_ref=ordinary(executable)
 report['original_private_executable']=save(META/'ORIGINAL_PYTHON_EXECUTABLE.bin',original)
 report['copied_before_relocation']=save(META/'PRIVATE_COPIES_BEFORE_RELOCATION.json',wire(copied))
 patched,layout=relocate_python_elf(original,COMPILED_LIB)
 derived={}
 for name,reference in list(copied.items()):
  if reference['bytes']!=len(original) or reference['sha256']!=sha(original):continue
  target=DEST/name;old_raw,old_ref=ordinary(target);require(old_raw==original and old_ref==reference,'executable alias differs')
  fd=os.open(target,os.O_WRONLY|os.O_NOFOLLOW)
  with os.fdopen(fd,'wb') as f:
   require(stamp(os.fstat(f.fileno()))==old_ref['native9'],'private derivative before stamp')
   f.write(patched);f.flush();os.fsync(f.fileno())
  actual,new_ref=ordinary(target);require(actual==patched,'private derivative complete readback')
  derived[name]={'before':old_ref,'after':new_ref};copied[name]=new_ref
 require('bin/python3.14' in derived and derived,'private executable derivative missing')
 report['loader_relocation']=save(META/'LOADER_RELOCATION.json',wire({'layout':layout,'files':derived,'original':report['original_private_executable'],'scope':'exact loader-search-string bytes only; no source or code changes'}))
 clean={'HOME':os.environ['HOME'],'PATH':'/usr/bin:/bin','LANG':'C.UTF-8','LC_ALL':'C.UTF-8','TMPDIR':os.environ['TMPDIR'],'PYTHONDONTWRITEBYTECODE':'1','PYTHONNOUSERSITE':'1'}
 probe="import sys,sysconfig,json,pathlib,math,ctypes,ssl,sqlite3,bz2,lzma,zlib; paths=sorted({line.split()[-1] for line in pathlib.Path('/proc/self/maps').read_text().splitlines() if line.split()[-1].startswith('/')}); print(json.dumps({'version':list(sys.version_info[:3]),'executable':sys.executable,'prefix':sys.prefix,'base_prefix':sys.base_prefix,'stdlib':sysconfig.get_path('stdlib'),'mapped_files':paths},sort_keys=True))"
 start=time.monotonic();result=subprocess.run([str(executable),'-I','-B','-c',probe],env=clean,capture_output=True,timeout=20,check=False)
 report['probe']={'argv':[str(executable),'-I','-B','-c',probe],'env':clean,'seconds':time.monotonic()-start,'returncode':result.returncode,'stdout':save(META/'PROBE.stdout',result.stdout),'stderr':save(META/'PROBE.stderr',result.stderr)}
 require(result.returncode==0,'private Python clean-environment probe failed')
 observed=json.loads(result.stdout);require(observed['version']==[3,14,10] and Path(observed['executable'])==executable and Path(observed['prefix'])==DEST and Path(observed['base_prefix'])==DEST and Path(observed['stdlib']).is_relative_to(DEST),'private Python relocation identity differs')
 observations=mapped_observations(observed['mapped_files'])
 report['mapped_file_observations']=save(META/'MAPPED_FILE_OBSERVATIONS.json',wire(observations))
 print('HIA_PRIVATE_PYTHON_MAPPED_PHYSICAL '+json.dumps(observations,sort_keys=True),flush=True)
 refusals={p:r['rejection_reasons'] for p,r in observations.items() if r['rejection_reasons']}
 report['mapped_file_refusals']=refusals
 require(not refusals,'one or more complete mapped-file physical checks refused')
 loaded={}
 for name in observed['mapped_files']:
  p=Path(name).resolve(strict=True);loaded[str(p)]=ordinary(p,system_tool=True)[1]
  require(not p.is_relative_to(SOURCE),'private Python loaded original public prefix')
 require(any('libpython3.14' in Path(p).name and Path(p).is_relative_to(DEST) for p in loaded),'private libpython not observed')
 for name,ref in copied.items():require(ordinary(DEST/name)[1]==ref,'private copied tool changed')
 require({p.relative_to(DEST).as_posix() for p in DEST.rglob('*') if p.is_file() or p.is_symlink()}==set(copied),'private file domain changed')
 after=source_snapshot();require(after==before,'complete public prefix changed')
 report['source_after']=save(META/'SOURCE_AFTER.json',wire(after))
 report['copied_files']=save(META/'PRIVATE_FILES.json',wire(copied))
 report['actual_loader_files']=loaded;report['executable']=copied['bin/python3.14'];report['file_count']=len(copied);report['bytes']=sum(x['bytes'] for x in copied.values())
 report['official_origin_after']=origin_source_recheck(origin_capture)
 report['system_tools_after'],system_errors=system_tools_recheck()
 report['closure'].extend(system_errors);require(not system_errors,'system-tool tail failed')
 report['elapsed_seconds']=time.monotonic()-BEGAN;require(report['elapsed_seconds']<=180,'metadata publication deadline')
 report['status']='PASS_PRIVATE_PYTHON_RELOCATION'
 save(META/'REPORT.json',wire(report))
 print(json.dumps({k:report[k] for k in ('status','file_count','bytes','elapsed_seconds','project_executions','source_mutations')},sort_keys=True))
except BaseException:
 report['status']='FAIL_PRIVATE_PYTHON_RELOCATION';report['error']=traceback.format_exc()
 if origin_capture is not None:
  try:report['official_origin_failed_after']=origin_source_recheck(origin_capture)
  except BaseException as e:report['closure'].append('official origin: '+repr(e))
 if before is not None:
  try:
   after=source_snapshot();report['source_failed_after']=save(META/'SOURCE_FAILED_AFTER.json',wire(after))
   if after!=before:report['closure'].append('public source changed')
  except BaseException as e:report['closure'].append(repr(e))
 report['system_tools_after'],system_errors=system_tools_recheck();report['closure'].extend(system_errors)
 if not (META/'REPORT.json').exists():save(META/'REPORT.json',wire(report))
 raise
