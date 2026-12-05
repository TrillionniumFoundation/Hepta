"""D32 original verified journal/plan and stopped-archive full data reader.
Imports the exact pre-existing bounded reader unchanged. No artifact execution.
"""
from pathlib import Path,PurePosixPath
from collections import Counter
import hashlib,json,os,stat,struct,sys,time,zipfile,zlib,urllib.request,traceback
BASE=Path('/tmp/d32-ci-original-recovery-v2')
FORMAL=BASE/'verified-v1'
OUT=BASE/'verified-phase-semantics-v1'
REF=BASE/'inputs'
HEAD='495810ff84ad91b2dd5547251274af2658d09f05'
def pin(b):
 return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
def write(p,b):
 p.parent.mkdir(parents=True,exist_ok=True)
 with p.open('xb') as f:f.write(b)
 assert p.read_bytes()==b
def save(p,o):write(p,(json.dumps(o,sort_keys=True,indent=2)+'\n').encode())
def filepin(p):
 n=p.stat().st_size;a=hashlib.sha256();b=hashlib.sha1(b'blob '+str(n).encode()+b'\0')
 with p.open('rb') as f:
  for d in iter(lambda:f.read(1048576),b''):a.update(d);b.update(d)
 return {'bytes':n,'sha256':a.hexdigest(),'git_blob':b.hexdigest()}
def samepin(actual,row):assert actual=={k:row[k] for k in ('bytes','sha256','git_blob')},(actual,row)
def acquire_original(spec):
 assert not FORMAL.exists();FORMAL.mkdir(mode=0o700)
 secret=BASE/'download-reference.private.json'
 assert stat.S_IMODE(secret.stat().st_mode)==0o600
 link=json.loads(secret.read_bytes())
 assert link['artifact_id']==15913627917 and spec['artifact_id']==15913627917
 target=FORMAL/'original.zip';n=0;a=hashlib.sha256();g=hashlib.sha1(b'blob 230935262\0')
 with urllib.request.urlopen(link['download_url'],timeout=60)as src,target.open('xb')as dst:
  while True:
   chunk=src.read(1048576)
   if not chunk:break
   n+=len(chunk);assert n<=230935262;dst.write(chunk);a.update(chunk);g.update(chunk)
  dst.flush();os.fsync(dst.fileno())
 assert n==230935262 and a.hexdigest()==spec['archive_sha256']
 archive={'bytes':n,'sha256':a.hexdigest(),'git_blob':g.hexdigest()}
 rows=[]
 with zipfile.ZipFile(target)as z:
  infos=z.infolist();assert 0<len(infos)<10000 and len({i.filename for i in infos})==len(infos)
  assert sum(i.file_size for i in infos)<34359738368
  for i in infos:
   p=PurePosixPath(i.filename);assert not p.is_absolute()and all(x not in ('','.','..')for x in p.parts)
   assert not i.flag_bits&1 and not i.is_dir()
   total=0;crc=0;a=hashlib.sha256();g=hashlib.sha1(b'blob '+str(i.file_size).encode()+b'\0')
   selected=(i.filename.endswith('/process-owner.receipt')or i.filename.endswith('/source.manifest.hiasxm')or
    i.filename.endswith('/master.receipt')or i.filename.endswith('.exec.trace')or
    i.filename.endswith('.observer/build.json'))
   dst=None
   if selected:
    assert i.file_size<=16777216
    path=FORMAL/'selected'/i.filename;path.parent.mkdir(parents=True,exist_ok=True);dst=path.open('xb')
   try:
    with z.open(i)as f:
     for chunk in iter(lambda:f.read(1048576),b''):
      total+=len(chunk);assert total<=i.file_size;crc=zlib.crc32(chunk,crc);a.update(chunk);g.update(chunk)
      if dst:dst.write(chunk)
   finally:
    if dst:dst.close()
   assert total==i.file_size and crc&0xffffffff==i.CRC
   rows.append({'path':i.filename,'bytes':total,'sha256':a.hexdigest(),'git_blob':g.hexdigest(),
    'original_zip_crc32':i.CRC,'original_zip_attributes':i.external_attr,'original_zip_compressed_bytes':i.compress_size})
  owners=[i.filename for i in infos if i.filename.endswith('/cold/process-owner.receipt')and '.native-cold/'in i.filename]
  assert len(owners)==1
  prefix=owners[0][:-len('cold/process-owner.receipt')]
  source=z.read(prefix+'toolchain/source.manifest.hiasxm')
 save(FORMAL/'all-raw-members.json',rows)
 report={'archive':archive,'members':len(rows),'raw_bytes':sum(r['bytes']for r in rows),
  'complete_inventory':pin((FORMAL/'all-raw-members.json').read_bytes()),'source_manifest':pin(source),
  'native_prefix':prefix,'passed_data_read':True,'native_executed':False,'original_gate_reclassified':False}
 save(FORMAL/'full-readback.json',report)
 print(json.dumps({'data_read_complete':True,'members':len(rows),'raw_bytes':report['raw_bytes'],
  'native_prefix':prefix,'archive':archive}),flush=True)

def main():
 started=time.monotonic_ns();spec=json.loads(sys.stdin.buffer.read())
 assert spec['head']==HEAD and not OUT.exists();OUT.mkdir(mode=0o700)
 acquire_original(spec)
 save(OUT/'request.json',spec);write(OUT/'reader.py',Path(__file__).read_bytes())
 for name,oid,source in (
  ('bounded_original_journal.py','66071e7c4c6353052ea9f20a8cfe54b1235aed38',spec['bounded_reader_source']),
  ('decode_cold_receipts.py','7dac08f605ef359df1285608db62ac12a963fb2a',(REF/'decode_cold_receipts.py').read_text())):
  assert pin(source.encode())['git_blob']==oid
  write(OUT/name,source.encode())
 sys.dont_write_bytecode=True;sys.path.insert(0,str(OUT))
 from bounded_original_journal import semantic_prefix,Plan,q,stamp
 from decode_cold_receipts import source_manifest,decode_owner
 raw=(FORMAL/'all-raw-members.json').read_bytes()
 inventory=json.loads(raw);assert inventory and len(inventory)<10000
 indexed={r['path']:r for r in inventory};assert len(indexed)==len(inventory)
 full=(FORMAL/'full-readback.json').read_bytes()
 prior=json.loads(full);assert prior['passed_data_read'] and prior['archive']['sha256']==spec['archive_sha256']
 assert prior['complete_inventory']==pin(raw) and prior['members']==len(inventory)
 archive_path=FORMAL/'original.zip';before=stamp(archive_path.lstat())
 assert before[6]==230935262
 samepin(filepin(archive_path),prior['archive'])
 phase_rows=spec['phases'];assert len(phase_rows)==60 and sum(p['node_count'] for p in phase_rows)==479882
 byphase={p['id']:p for p in phase_rows};assert len(byphase)==60
 frozen={r['path']:r for r in spec['frozen_plan_blobs']};assert len(frozen)==68
 frozen_inventory=json.loads(Path(spec['frozen_inventory_path']).read_bytes())
 frozen_rows={r['path']:r for r in frozen_inventory};assert len(frozen_rows)==8603
 assert pin(Path(spec['frozen_inventory_path']).read_bytes())==spec['frozen_inventory_pin']
 for name,row in frozen.items():
  assert frozen_rows[name]['git_blob']==row['sha'] and frozen_rows[name]['bytes']==row['size']
 result=[];archive_reports=[];unsealed_archive_reports=[];planbind=[];prefix=prior['native_prefix']+'cold/qualification/'
 with zipfile.ZipFile(archive_path) as z:
  infos={x.filename:x for x in z.infolist()};assert set(infos)==set(indexed)
  owner_name=prior['native_prefix']+'cold/process-owner.receipt'
  owner_raw=z.read(owner_name);samepin(pin(owner_raw),indexed[owner_name])
  owner=decode_owner(owner_raw);deadline=q(owner_raw,40)[0];cold_start=q(owner_raw,32)[0]
  source_name=prior['native_prefix']+'toolchain/source.manifest.hiasxm'
  source_raw=z.read(source_name);samepin(pin(source_raw),indexed[source_name])
  sources=source_manifest(source_raw);assert len(sources)==1897
  assert all(frozen_rows[p]['sha256']==r['sha256'] and frozen_rows[p]['bytes']==r['bytes']for p,r in sources.items())
  assert pin(source_raw)==prior['source_manifest']
  plan_raws={}
  for phase in phase_rows:
   matches=[p for p,r in sources.items() if r['sha256']==phase['plan_sha256']]
   assert matches,(phase['id'],'missing frozen plan')
   copies=[]
   for path in matches:
    assert path in frozen
    members=[name for name,row in indexed.items() if '/source/' in name and name.endswith('/'+path)]
    assert members,(path,'missing original copied source')
    for member in members:
     p=z.read(member);actual=pin(p);samepin(actual,indexed[member])
     assert actual['sha256']==phase['plan_sha256'] and actual['git_blob']==frozen[path]['sha'] and actual['bytes']==frozen[path]['size']
     assert actual['bytes']==sources[path]['bytes'] and Plan(p).count==phase['node_count']
     if phase['id'] in plan_raws:assert plan_raws[phase['id']]==p
     plan_raws[phase['id']]=p;copies.append({'source_path':path,'original_member':member,'pin':actual})
   planbind.append({'id':phase['id'],'node_count':phase['node_count'],'copies':copies})
  save(OUT/'all60-original-plan-bindings.json',planbind)
  journals={Path(n).parts[-2]:n for n in indexed if n.startswith(prefix) and n.endswith('/evidence.hiaqj')}
  archives={Path(n).stem:n for n in indexed if n.startswith(prefix) and n.endswith('.hiaqar')}
  assert set(journals)<=set(byphase) and set(archives)<=set(journals)
  hot=[n for n in ['original-scalar-casts','modified-scalar-casts','original-signed','modified-signed']if n in journals]
  ordered=hot+[p['id'] for p in phase_rows if p['id'] in journals and p['id'] not in hot]
  for phase_id in ordered:
   begin=time.monotonic_ns();member=journals[phase_id];row=indexed[member]
   destination=OUT/'encoded-journals'/phase_id/'evidence.hiaqj'
   destination.parent.mkdir(parents=True,exist_ok=True)
   n=0;crc=0;a=hashlib.sha256();b=hashlib.sha1(b'blob '+str(row['bytes']).encode()+b'\0')
   with z.open(member) as src,destination.open('xb') as dst:
    for d in iter(lambda:src.read(1048576),b''):
     dst.write(d);n+=len(d);crc=zlib.crc32(d,crc);a.update(d);b.update(d)
   assert crc&0xffffffff==row['original_zip_crc32']
   samepin({'bytes':n,'sha256':a.hexdigest(),'git_blob':b.hexdigest()},row)
   procpath=OUT/'process-receipts'/(phase_id+'.ndjson');procpath.parent.mkdir(parents=True,exist_ok=True)
   with procpath.open('x') as target:report=semantic_prefix(destination,plan_raws[phase_id],global_deadline=deadline,process_output=target)
   samepin(report['journal']['encoded'],row)
   assert report['planned_records']==byphase[phase_id]['node_count']
   report.update(phase=phase_id,source_head=HEAD,original_member=member,original_cold_start_ns=cold_start,
     original_cold_deadline_ns=deadline,original_archive_present=phase_id in archives,
     data_copy_identity_is_not_original_CI_inode=True,process_report=filepin(procpath),
     reader_elapsed_ns=time.monotonic_ns()-begin)
   save(OUT/'phase-reports'/(phase_id+'.json'),report)
   summary={k:report[k] for k in ('phase','complete_records','planned_records','whole_plan_consumed','status_counts','operation_counts',
    'first_unjournaled_plan_node','partial_decoded_record','last_complete_records','process_calls',
    'sum_recorded_ordinary_process_elapsed_ns','earliest_unclamped_ordinary_request_start_ns',
    'latest_unclamped_ordinary_process_end_ns','reader_elapsed_ns','process_report')}
   summary.update(encoded=report['journal']['encoded'],decoded_bytes=report['journal']['decoded_complete_chunks_bytes'],
     complete_physical_chunks=report['journal']['physical_complete_chunks'],modes=report['journal']['modes'],
     physical_partial=report['journal']['partial_physical_chunk'],archive_present=phase_id in archives)
   result.append(summary)
   print(json.dumps({'phase':phase_id,'records':report['complete_records'],'planned':report['planned_records'],
    'statuses':report['status_counts'],'process_ns':report['sum_recorded_ordinary_process_elapsed_ns'],
    'first_start':report['earliest_unclamped_ordinary_request_start_ns'],'last_end':report['latest_unclamped_ordinary_process_end_ns'],
    'pending':None if report['first_unjournaled_plan_node'] is None else {k:report['first_unjournaled_plan_node'][k] for k in ('sequence','op','id','argc','data_size')},
    'reader_ns':report['reader_elapsed_ns']}),flush=True)
  for phase_id,member in archives.items():
   try:
    row=indexed[member];crc=0;n=0;a=hashlib.sha256();b=hashlib.sha1(b'blob '+str(row['bytes']).encode()+b'\0')
    entries=[];previous=b''
    with z.open(member) as stream:
     def take(count):
      nonlocal n,crc
      d=stream.read(count);assert len(d)==count
      n+=len(d);crc=zlib.crc32(d,crc);a.update(d);b.update(d);return d
     header=take(64);assert header[:8]==b'HIAQAR01'
     count,nodes,planbytes=struct.unpack_from('<3Q',header,8)
     assert 1<=count<=65536 and nodes==byphase[phase_id]['node_count'] and planbytes==len(plan_raws[phase_id])
     assert header[32:64].hex()==byphase[phase_id]['plan_sha256']
     for ordinal in range(count):
      entry=take(176);namelen,size=struct.unpack_from('<2Q',entry)
      assert 0<namelen<128 and not any(entry[48+namelen:])
      name=entry[48:48+namelen];assert previous<name and not name.startswith(b'.')
      assert all(48<=x<=57 or 65<=x<=90 or 97<=x<=122 or x in b'-._' for x in name)
      previous=name;actual_member=prefix+phase_id+'/'+name.decode('ascii');assert actual_member in indexed
      physical=indexed[actual_member];assert size==physical['bytes']
      eh=hashlib.sha256();eg=hashlib.sha1(b'blob '+str(size).encode()+b'\0');left=size
      while left:
       d=take(min(left,1048576));eh.update(d);eg.update(d);left-=len(d)
      ep={'bytes':size,'sha256':eh.hexdigest(),'git_blob':eg.hexdigest()}
      assert eh.digest()==entry[16:48];samepin(ep,physical)
      entries.append({'name':name.decode(),'pin':ep,'original_member':actual_member})
     assert not stream.read(1) and n==row['bytes']
    assert crc&0xffffffff==row['original_zip_crc32']
    samepin({'bytes':n,'sha256':a.hexdigest(),'git_blob':b.hexdigest()},row)
    archive_reports.append({'phase':phase_id,'original_member':member,'raw':{k:row[k] for k in ('bytes','sha256','git_blob')},
     'node_count':nodes,'plan_bytes':planbytes,'plan_sha256':header[32:64].hex(),'file_count':count,'entries':entries,
     'whole_archive_header_entries_payloads_match_original_plan_and_original_raw_files':True})
   except (AssertionError,EOFError,struct.error) as error:
    unsealed_archive_reports.append({'phase':phase_id,'original_member':member,
     'raw':{k:indexed[member][k]for k in ('bytes','sha256','git_blob')},
     'consumed_archive_bytes':n,'not_sealed_or_invalid':True,'qualification_granted':False,
     'error':traceback.format_exc()})
  assert stamp(archive_path.lstat())==before
 summary={'schema':'hepta.d32.original-verified-cold-plan-journal-archive-data.v1','head':HEAD,'archive':prior['archive'],
  'original_cold_owner':owner,'original_cold_owner_pin':pin(owner_raw),'original_source_manifest':pin(source_raw),
  'all60_original_plans_fullbyte_bound':True,'all60_original_nodes':479882,'phase_count':len(result),
  'completed_records':sum(r['complete_records'] for r in result),'complete_plans':sum(r['whole_plan_consumed'] for r in result),
  'decoded_bytes':sum(r['decoded_bytes'] for r in result),'archive_count':len(archive_reports),
  'present_archive_count':len(archives),'unsealed_archive_reports':unsealed_archive_reports,
  'archived_node_count':sum(r['node_count'] for r in archive_reports),'phase_reports':result,'archive_reports':archive_reports,
  'native_executed':False,'original_gate_reclassified':False,'qualification_granted':False,'elapsed_ns':time.monotonic_ns()-started}
 save(OUT/'SUMMARY.json',summary)
 print(json.dumps({'summary':str(OUT/'SUMMARY.json'),'pin':filepin(OUT/'SUMMARY.json'),'phases':len(result),
   'completed_records':summary['completed_records'],'complete_plans':summary['complete_plans'],
   'archives':len(archive_reports),'archived_nodes':summary['archived_node_count'],
   'decoded_bytes':summary['decoded_bytes'],'elapsed_ns':summary['elapsed_ns']}),flush=True)
if __name__=='__main__':main()
