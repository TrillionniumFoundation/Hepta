from pathlib import Path, PurePosixPath
from hashlib import sha256, sha1
import json, os, stat, sys, time, urllib.request, zipfile
t=json.load(sys.stdin)
started=time.monotonic()
work=Path(t['work'])
assert work.is_absolute()
work.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
work.mkdir(mode=0o700)
def pin(b):
 return {'bytes':len(b),'sha256':sha256(b).hexdigest(),'git_blob':sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
def write(name,v):
 (work/name).write_text(json.dumps(v,sort_keys=True,indent=2)+'\n')
result={'schema':'hepta.current-base-ndu.original-reader.v1','status':'RUNNING','project_imported':False,'native_calls':0,'source_head':t['source_head'],'artifact_id':t['artifact_id'],'run_id':t['run_id']}
_argv=Path('/proc/self/cmdline').read_bytes().decode().split('\0')
(work/'READER.py').write_text(_argv[_argv.index('-c')+1])
try:
 archive=work/'original.zip'
 h=sha256(); count=0
 with urllib.request.urlopen(t['url'],timeout=30) as response, archive.open('xb') as out:
  assert response.status==200
  while True:
   b=response.read(1048576)
   if not b: break
   count+=len(b); assert count<=t['bytes']
   h.update(b);out.write(b)
 assert count==t['bytes'] and h.hexdigest()==t['sha256']
 result['archive']={'bytes':count,'sha256':h.hexdigest()}
 before=archive.stat()
 rows=[];selected={};total=0
 wanted={'RESULT.json','product/report.json','product/native-calls.json','product/SOURCE_BEFORE.json','product/SOURCE_AFTER.json','product/successor-contract.json'}
 with zipfile.ZipFile(archive) as z:
  names=z.namelist(); assert len(names)==len(set(names))
  for info in z.infolist():
   name=info.filename;p=PurePosixPath(name)
   assert not p.is_absolute() and '..' not in p.parts
   mode=info.external_attr>>16
   assert not stat.S_ISLNK(mode)
   if info.is_dir(): continue
   total+=info.file_size;assert total<=1073741824
   h=sha256();g=sha1(b'blob '+str(info.file_size).encode()+b'\0');n=0;parts=[]
   with z.open(info) as stream:
    while True:
     b=stream.read(1048576)
     if not b:break
     n+=len(b);h.update(b);g.update(b)
     if name in wanted:parts.append(b)
   assert n==info.file_size
   row={'path':name,'bytes':n,'sha256':h.hexdigest(),'git_blob':g.hexdigest(),'mode':mode,'crc':info.CRC,'compressed_bytes':info.compress_size}
   rows.append(row)
   if name in wanted:
    raw=b''.join(parts);selected[name]=raw
    dst=work/'selected'/name;dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(raw)
 assert set(selected)==wanted,sorted(set(selected))
 after=archive.stat()
 assert (before.st_dev,before.st_ino,before.st_size,before.st_mtime_ns,before.st_ctime_ns)==(after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns,after.st_ctime_ns)
 write('MANIFEST.json',{'members':rows,'files':len(rows),'expanded_bytes':total,'all_member_crc_checked':True})
 outer=json.loads(selected['RESULT.json']);r=json.loads(selected['product/report.json']);calls=json.loads(selected['product/native-calls.json'])
 assert outer['status']=='PASS' and outer['source_head']==t['source_head']
 assert r['passed'] and r['construction_completed'] and r['source_unchanged'] and r['source_modified'] is False
 assert r['source_head']==t['source_head'] and r['source_tree']==t['source_tree']
 assert r['source_base']=='1c220c2be4a640d2861fea48610cb55d8998d1d3'
 assert r['native_calls']==len(calls)==205 and [x['ordinal'] for x in calls]==list(range(205))
 from collections import Counter
 assert dict(Counter(x['phase'] for x in calls))=={'native-source-builder':5,'current-discovery':64,'original-complete-construction-1':68,'original-complete-construction-2':68}
 assert all(x['status']=='returned' and x['returncode']==0 and 0<=x['seconds']<120 and x['stderr']['bytes']==0 for x in calls)
 assert len(r['phases'])==5 and all(x['passed'] and x['original_limit_seconds']==180 and x['seconds']<180 for x in r['phases'])
 assert r['independent_seed_invocations']==11 and r['independent_constructions']==2 and r['independent_normalizer_constructions']==3
 assert r['all_eight_complete_products_equal'] and len(r['products'])==2 and r['products'][0]==r['products'][1] and len(r['products'][0])==8
 byname={x['path']:x for x in rows}
 for ordinal,products in enumerate(r['products'],1):
  for name,p in products.items():
   item=byname['product/construction-'+str(ordinal)+'/'+name]
   assert {k:item[k] for k in p}==p
 assert selected['product/SOURCE_BEFORE.json']==selected['product/SOURCE_AFTER.json']
 for label in ['BEFORE','AFTER']:
  b=selected['product/SOURCE_'+label+'.json'];m=json.loads(b)
  assert len(m['files'])==11348 and sum(x['bytes'] for x in m['files'])==722402927 and not m['errors']
  p=r['source_'+label.lower()]
  assert p['bytes']==len(b) and p['sha256']==sha256(b).hexdigest()
  assert m['state']['head']==t['source_head'] and m['state']['tree']==t['source_tree']
 assert all(x is False for x in [r['whole_cold_qualified'],r['whole_native_release_qualified'],r['installed_release_qualified'],r['worker_qualified'],r['historical_qualification_reused']])
 assert not r['postflight']['after_errors'] and r['postflight']['captured_inputs_unchanged']
 import gzip
 expected={}
 for x in calls:
  for k in ['program','input','stdout','stderr']:
   p=x[k];assert p['sha256'] not in expected or expected[p['sha256']]==p
   expected[p['sha256']]=p
 cas_rows=[];cas_total=0
 with zipfile.ZipFile(archive) as z:
  cas_names=[n for n in z.namelist() if n.startswith('product/native-cas/') and n.endswith('.gz')]
  assert {PurePosixPath(n).stem for n in cas_names}==set(expected)
  for name in cas_names:
   p=expected[PurePosixPath(name).stem];h=sha256();n=0
   with z.open(name) as compressed, gzip.GzipFile(fileobj=compressed) as stream:
    while True:
     b=stream.read(1048576)
     if not b:break
     n+=len(b);assert n<=p['bytes'];h.update(b)
   assert n==p['bytes'] and h.hexdigest()==p['sha256']
   cas_rows.append({'archive_member':name,**p});cas_total+=n
 write('CAS_READBACK.json',{'files':cas_rows,'unique_files':len(cas_rows),'bytes':cas_total,'all_205_call_program_input_stdout_stderr_pins_verified':True})
 derived={}
 for name in ['report','native-calls']:
  raw=selected['product/'+name+'.json'];b=gzip.compress(raw,compresslevel=9,mtime=0)
  (work/'selected'/'product'/(name+'.json.gz')).write_bytes(b);derived[name]=pin(b)
 binding={'report_gzip':derived['report'],'calls_gzip':derived['native-calls'],'report_expanded':pin(selected['product/report.json']),'calls_expanded':pin(selected['product/native-calls.json']),'rank':pin(selected['product/successor-contract.json']),'source_head':r['source_head'],'source_tree':r['source_tree'],'source_map':r['source_before'],'captured_inputs_count':len(r['captured_inputs']),'root_receipt':r['root_receipt']}
 write('SELECTOR_BINDINGS.json',binding)
 result.update(status='COMPLETE_ORIGINAL_READBACK_PASS',files=len(rows),expanded_bytes=total,all_zip_members_crc_and_bytes_read=True,all_call_cas_verified=True,unique_cas=len(cas_rows),cas_bytes=cas_total,normal_calls=205,phases=5,whole_compiler_or_release_qualified=False,complete_source_byte_mode_git_before_after_equal=True,all_original_sources_physical_identity_claimed=False,selected={k:pin(v) for k,v in selected.items()},bindings=binding)
except BaseException:
 import traceback
 result.update(status='FAIL',error=traceback.format_exc())
 traceback.print_exc()
finally:
 result['seconds']=time.monotonic()-started
 write('RESULT.json',result)
 print(json.dumps(result,sort_keys=True),flush=True)
sys.exit(0 if result['status']=='COMPLETE_ORIGINAL_READBACK_PASS' else 1)
