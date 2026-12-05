"""Complete data-only custody of two original Actions ZIPs; never execute their contents."""
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path, PurePosixPath
import base64,gzip,hashlib,io,json,os,stat,subprocess,sys,tarfile,time,zipfile,zlib
BASE=Path('/home/alex/HeptaRuntimeTasks/hia-f31-original-derivation-readback-a0c846c577cc-v1')
OUT=BASE/'custody-v1'
REPO='TrillionniumFoundation/Hepta'
CHUNK=524288
START=time.monotonic_ns()
def pin(b):
 return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
def filepin(path):
 s=path.lstat();assert stat.S_ISREG(s.st_mode) and s.st_nlink==1
 a=hashlib.sha256();b=hashlib.sha1(b'blob '+str(s.st_size).encode()+b'\0');n=0
 with path.open('rb') as f:
  for chunk in iter(lambda:f.read(1048576),b''):n+=len(chunk);a.update(chunk);b.update(chunk)
 t=path.lstat()
 assert (s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns)==(t.st_dev,t.st_ino,t.st_size,t.st_mtime_ns,t.st_ctime_ns) and n==s.st_size
 return {'bytes':n,'sha256':a.hexdigest(),'git_blob':b.hexdigest()}
def write(path,b):
 with path.open('xb') as f:f.write(b)
 assert path.read_bytes()==b
def save(path,obj):write(path,(json.dumps(obj,sort_keys=True,indent=2)+'\n').encode())
def api(label,args):
 with (OUT/'api'/(label+'.stdout.json')).open('xb') as o,(OUT/'api'/(label+'.stderr')).open('xb') as e:
  r=subprocess.run(['/usr/bin/gh','api',*args],stdout=o,stderr=e,timeout=60,check=False)
 assert r.returncode==0,(label,r.returncode)
 return json.loads((OUT/'api'/(label+'.stdout.json')).read_bytes())
def upload(part):
 n=part['ordinal'];name='%04d'%n
 original=(OUT/'carriers'/(name+'.b64')).read_bytes()
 assert pin(original)==part['carrier']
 request=OUT/'api'/(name+'.input.json')
 save(request,{'encoding':'utf-8','content':original.decode('ascii')})
 before=time.monotonic_ns()
 created=api(name+'.create',['--method','POST','repos/'+REPO+'/git/blobs','--input',str(request)])
 assert created['sha']==part['carrier']['git_blob']
 fresh=api(name+'.fresh',['repos/'+REPO+'/git/blobs/'+part['carrier']['git_blob']])
 assert fresh['sha']==part['carrier']['git_blob'] and fresh['encoding']=='base64' and fresh['size']==len(original)
 body=base64.b64decode(''.join(fresh['content'].splitlines()),validate=True)
 assert body==original and pin(body)==part['carrier']
 raw=base64.b64decode(body.strip(),validate=True)
 assert pin(raw)==part['decoded']
 write(OUT/'fresh'/(name+'.bin'),raw)
 row={**part,'created_sha':created['sha'],'fresh_read_full_equal':True,'elapsed_ns':time.monotonic_ns()-before}
 save(OUT/'results'/(name+'.json'),row)
 return row
def raw_zip_check(path,kind):
 expected={x['path']:x for x in json.loads((BASE/kind/'all-raw-members.json').read_bytes())}
 total=0
 with zipfile.ZipFile(path) as z:
  infos=z.infolist();assert len(infos)==len(expected) and {x.filename for x in infos}==set(expected)
  for x in infos:
   row=expected[x.filename];assert not x.is_dir()
   a=hashlib.sha256();b=hashlib.sha1(b'blob '+str(x.file_size).encode()+b'\0');crc=0;n=0
   with z.open(x) as f:
    for data in iter(lambda:f.read(1048576),b''):
     n+=len(data);a.update(data);b.update(data);crc=zlib.crc32(data,crc)
   assert {'bytes':n,'sha256':a.hexdigest(),'git_blob':b.hexdigest()}=={k:row[k] for k in ('bytes','sha256','git_blob')}
   assert crc&0xffffffff==x.CRC==row['original_zip_crc32']
   assert x.compress_size==row['compress_size'] and x.compress_type==row['compress_type'] and x.external_attr==row['external_attr']
   total+=n
 return {'members':len(expected),'raw_bytes':total,'all_CRC_SHA_Git_complete':True}
def main():
 payload=sys.stdin.buffer.read();spec=json.loads(payload)
 assert spec['source_head']=='d21c6f7e9d1ff317a58124d03a3cc5c66e8ddd95'
 assert spec['delivery_head']=='2d0cf5335de666620396eb809aad4d53b8ec7c19'
 assert not OUT.exists()
 free=os.statvfs(BASE);assert free.f_bavail*free.f_frsize>=1073741824,'owned-data-custody-requires-1GiB-free'
 OUT.mkdir(mode=0o700)
 for name in ('carriers','api','fresh','results','reconstructed'): (OUT/name).mkdir(mode=0o700)
 write(OUT/'original-input.json',payload)
 rows=[]
 for path in sorted(BASE.rglob('*')):
  rel=path.relative_to(BASE)
  if rel.parts[0] in ('custody-v1','product','selected'):continue
  assert not path.is_symlink(),str(path)
  if path.is_dir():continue
  row={'path':rel.as_posix(),**filepin(path),'mode':stat.S_IMODE(path.stat().st_mode)}
  rows.append(row)
 assert len({r['path'] for r in rows})==len(rows)
 bypath={r['path']:r for r in rows}
 for kind,p in spec['original_zip_pins'].items():
  assert {k:bypath[kind+'.zip'][k] for k in ('bytes','sha256','git_blob')}==p
 packet=OUT/'complete-original-artifacts-and-readers.tar.gz'
 with packet.open('xb') as f,gzip.GzipFile(filename='',mode='wb',fileobj=f,compresslevel=1,mtime=0) as g,tarfile.open(mode='w|',fileobj=g,format=tarfile.PAX_FORMAT) as t:
  for row in rows:
   item=tarfile.TarInfo(row['path']);item.size=row['bytes'];item.mode=row['mode'];item.mtime=0
   with (BASE/row['path']).open('rb') as r:t.addfile(item,r)
 for row in rows:assert filepin(BASE/row['path'])=={k:row[k] for k in ('bytes','sha256','git_blob')}
 packet_pin=filepin(packet);parts=[]
 with packet.open('rb') as f:
  n=0
  while True:
   b=f.read(CHUNK)
   if not b:break
   text=base64.b64encode(b)+b'\n'
   write(OUT/'carriers'/('%04d.b64'%n),text)
   parts.append({'ordinal':n,'carrier_path':'carriers/%04d.b64'%n,'decoded':pin(b),'carrier':pin(text)});n+=1
 index={'schema':'hepta.f31.original-derivation-complete-custody-index.v1','source_head':spec['source_head'],
        'delivery_head':spec['delivery_head'],'source_run':47455748940,'source_job':145468640029,
        'packet':packet_pin,'packet_format':'gzip tar with complete original ZIP containers plus complete reader/API metadata',
        'metadata_member_count':len(rows),'metadata_raw_bytes':sum(x['bytes'] for x in rows),'members':rows,
        'carriers':parts,'carrier_decoded_byte_limit':CHUNK,'original_zip_pins':spec['original_zip_pins'],
        'original_artifact_members':1020,'original_artifact_raw_bytes':229844862,
        'omitted_duplicate_directories':{'product':'All thirteen complete bytes in original delivery ZIP delivery.tar; direct copies omitted.',
                                         'selected':'All original selected bytes in complete original evidence ZIP; direct copies omitted.'},
        'native_artifacts_executed':False,'whole_cold_qualified':False}
 save(OUT/'INDEX.json',index)
 print(json.dumps({'phase':'packed','packet':packet_pin,'members':len(rows),'carriers':len(parts)}),flush=True)
 completed=[]
 with ThreadPoolExecutor(max_workers=3) as pool:
  for future in as_completed([pool.submit(upload,p) for p in parts]):
   completed.append(future.result())
   if len(completed)%10==0 or len(completed)==len(parts):print(json.dumps({'phase':'Git-full-fresh','completed':len(completed),'total':len(parts)}),flush=True)
 completed.sort(key=lambda x:x['ordinal'])
 restored=OUT/'fresh-reconstructed.tar.gz'
 with restored.open('xb') as f:
  for row in completed:
   b=(OUT/'fresh'/('%04d.bin'%row['ordinal'])).read_bytes();assert pin(b)==row['decoded'];f.write(b)
 assert filepin(restored)==packet_pin
 verified=[]
 with tarfile.open(restored,mode='r:gz') as t:
  actual=t.getmembers();assert len(actual)==len(rows) and {x.name for x in actual}==set(bypath)
  for m in actual:
   assert m.isfile()
   expected=bypath[m.name];assert m.mode==expected['mode']
   a=hashlib.sha256();b=hashlib.sha1(b'blob '+str(m.size).encode()+b'\0');n=0
   target=None
   if m.name in ('delivery.zip','evidence.zip'):target=(OUT/'reconstructed'/m.name).open('xb')
   with t.extractfile(m) as f:
    for chunk in iter(lambda:f.read(1048576),b''):
     n+=len(chunk);a.update(chunk);b.update(chunk)
     if target:target.write(chunk)
   if target:target.close()
   result={'bytes':n,'sha256':a.hexdigest(),'git_blob':b.hexdigest()}
   assert result=={k:expected[k] for k in result}
   verified.append({'path':m.name,**result})
 original={k:raw_zip_check(OUT/'reconstructed'/(k+'.zip'),k) for k in ('delivery','evidence')}
 assert sum(x['members'] for x in original.values())==1020 and sum(x['raw_bytes'] for x in original.values())==229844862
 report={'schema':'hepta.f31.original-derivation-all-original-data-Git-custody.v1','passed':True,
   'source_head':spec['source_head'],'delivery_head':spec['delivery_head'],'run_id':47455748940,'job_id':145468640029,
   'packet':packet_pin,'INDEX':filepin(OUT/'INDEX.json'),'all_carriers_created_and_full_fresh_read':completed,
   'all_Git_fresh_carriers_reconstructed_exact_packet':True,'all_complete_packet_members_verified':verified,
   'all_original_two_ZIPs_whole_SHA_Git_equal_after_Git_reconstruction':True,'original_raw_re_read':original,
   'metadata_files_verified':len(verified),'native_artifacts_executed':False,'whole_cold_qualified':False,
   'product_commit_or_ref_created_by_this_job':False,'elapsed_ns':time.monotonic_ns()-START}
 save(OUT/'CUSTODY.json',report)
 print(json.dumps({'phase':'complete','passed':True,'carriers':len(parts),'packet_members':len(verified),'original_members':1020,'original_raw_bytes':229844862,'elapsed_ns':report['elapsed_ns']}),flush=True)
if __name__=='__main__':main()
