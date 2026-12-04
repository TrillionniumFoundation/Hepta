"""Read terminal diagnostic data only; never load or execute any native product."""
from pathlib import Path, PurePosixPath
import gzip,hashlib,io,json,os,re,stat,struct,tarfile,time
BASE=Path('/home/qian-qi/HeptaRuntimeTasks/hia-d29-cold-sync-diagnostic-a0c846c577cc-v1')
ROOT=BASE/'execution'
OUT=BASE/'terminal-data-v1'
FIELDS=('st_dev','st_ino','st_mode','st_nlink','st_uid','st_gid','st_size','st_mtime_ns','st_ctime_ns')
def pin(raw):return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}
def physical(path):
 assert path.is_relative_to(BASE) and not any(p.is_symlink() for p in (path,*path.parents))
 fd=os.open(path,os.O_RDONLY|os.O_CLOEXEC|os.O_NOFOLLOW)
 try:
  before=os.fstat(fd);assert stat.S_ISREG(before.st_mode) and before.st_nlink==1 and before.st_size<=33554432
  with os.fdopen(fd,'rb',closefd=False) as f:raw=f.read(before.st_size+1)
  stamp=lambda x:[getattr(x,n) for n in FIELDS]
  assert len(raw)==before.st_size and stamp(before)==stamp(os.fstat(fd))==stamp(path.lstat())
  return raw,stamp(before)
 finally:os.close(fd)
def save(path,value):
 raw=(json.dumps(value,sort_keys=True,indent=2)+'\n').encode()
 with path.open('xb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
 return pin(raw)
def decimal_ns(s):
 p=s.split('.');assert len(p)==2 and len(p[1])<=9
 return int(p[0])*1000000000+int(p[1].ljust(9,'0'))
def union_ns(intervals):
 total=0;end=None
 for a,b in sorted(intervals):
  if end is None or a>=end:total+=b-a;end=b
  elif b>end:total+=b-end;end=b
 return total
def master(raw,report,expected):
    assert raw[:8]==b'HIAQMR01' and len(raw)==11648
    h=struct.unpack_from('<16Q',raw)
    assert h[1]==len(report['phases'])==len(expected)==60
    assert h[2]<h[3] and h[4:8]==(2,1,2,4) and h[13:]==(0,0,0)
    rows=[]
    for i,(phase,plan) in enumerate(zip(report['phases'],expected)):
        at=128+i*192;w=struct.unpack_from('<12Q',raw,at)
        assert w[0]==i and w[4]==phase['node_count']==plan['node_count']
        assert phase['id']==plan['id'] and w[11]==0
        assert raw[at+96:at+128].hex()==phase['plan_sha256']==plan['plan_sha256']
        assert raw[at+128:at+160].hex()==phase['journal_sha256']
        assert raw[at+160:at+192].hex()==phase['archive_sha256']
        assert h[2]<=w[6]<=w[7]<=w[8]<=h[3] and w[9]>=240 and 1<=w[10]<=4096
        assert phase['returncode']==0 and phase['sealed'] and phase['cleanup_complete']
        rows.append({'id':phase['id'],'kind_code':w[1],'label_code':w[2],
          'family_code':w[3],'node_count':w[4],'plan_bytes':w[5],
          'plan_sha256':phase['plan_sha256'],'journal_sha256':phase['journal_sha256'],
          'archive_sha256':phase['archive_sha256'],'archive_bytes':w[9],'archive_files':w[10],
          'launch_ns':w[6],'driver_done_observed_ns':w[7],'archive_done_observed_ns':w[8],
          'start_relative_ns':w[6]-h[2],'driver_span_ns':w[7]-w[6],
          'after_driver_to_archive_done_ns':w[8]-w[7],'phase_span_ns':w[8]-w[6],
          'archive_done_relative_ns':w[8]-h[2]})
    assert sum(row['node_count'] for row in rows)==479882
    return {'raw':pin(raw),'header_u64':list(h),'phase_count':60,'nodes':479882,
        'master_span_ns':h[3]-h[2],'actual_owner_elapsed_ns':report['nested_wall_elapsed_ns'],
        'actual_cleanup_elapsed_ns':report['cleanup_wall_elapsed_ns'],
        'original_budget_seconds':[report['qualification_wall_limit_seconds'],report['cleanup_wall_limit_seconds']],
        'all_60_row_index_plan_node_journal_archive_pins_match_original_report':True,
        'clock_semantics':'master CLOCK_MONOTONIC observations; after-driver span includes queueing and scheduling; it is not pure archive CPU or fsync duration',
        'phases':rows}

def main():
 started=time.monotonic_ns();OUT.mkdir(mode=0o700,exist_ok=False)
 raw,unused=physical(ROOT/'result.json');assert pin(raw)['sha256']=='05ea2334571fc7372eda52e58cdc17484304f58a22b97d4d217152b7eec64daa'
 result=json.loads(raw);assert result['returncode']==0 and result['source_and_custody_error'] is None
 assert result['source_head']=='52116449269c3d86307ba71d661dce05d5cc5f14' and result['all_source_bytes_modes_nine_field_stamps_and_tools_unchanged']
 assert result['all_original_plan_rows_and_checks_observed_passing_with_instrumentation'] and result['original_qualification_granted'] is False
 originals={}
 for name,expected in result['retained_selected_original_files'].items():
  p=PurePosixPath(name);assert not p.is_absolute() and '..' not in p.parts
  data,stamp=physical(ROOT/name);assert pin(data)==expected
  originals['execution/'+name]=(data,stamp)
 for name in ('result.json','request.json','source-before.json','tools-before.json','original-cold.sh','github-env'):
  originals['execution/'+name]=physical(ROOT/name)
 for name in ('prepare-result.json','resources-before-materialization.json','resources-after-materialization.json','prepared-source-stamps.json','fsck.stdout','fsck.stderr','checkout.stdout','checkout.stderr','index-pack.stdout'):
  originals['preparation/'+name]=physical(BASE/name)
 trace=originals['execution/runtime/hia-cold.native-cold.observer/native-owner.exec.trace'][0]
 assert pin(trace)['sha256']=='7b7f38a1a67237e9e34d7595ef582ff008f20803332bd8eb978bbbd0d1e3aefa'
 lines=trace.decode().splitlines();pending={};sync=[];roles={};unparsed=[];first=None;last=None
 line_rx=re.compile(r'^(\d+)\s+(\d+\.\d+)\s+(.*)$')
 for number,line in enumerate(lines,1):
  m=line_rx.fullmatch(line)
  if not m:unparsed.append({'line':number,'text':line});continue
  pid=int(m[1]);when=decimal_ns(m[2]);body=m[3]
  first=when if first is None else min(first,when);last=when if last is None else max(last,when)
  match=re.search(r'execveat\([^,]+,\s*"[^"]*",\s*\["([^"]+)"',body)
  if match:roles[pid]={'role':match[1],'exec_trace_line':number,'exec_wall_ns':when}
  elif body.startswith('execve('):roles[pid]={'role':'hia-native-distribution','exec_trace_line':number,'exec_wall_ns':when}
  begin=re.match(r'(fsync|fdatasync)\((\d+)',body)
  resumed=re.match(r'<\.\.\. (fsync|fdatasync) resumed>',body)
  if not begin and not resumed:continue
  if begin:
   name,fd=begin[1],int(begin[2]);entry=when;entry_line=number
   if '<unfinished ...>' in body:
    assert pid not in pending;pending[pid]=(name,fd,entry,entry_line);continue
  else:
   assert pid in pending;(name,fd,entry,entry_line)=pending.pop(pid);assert name==resumed[1]
  duration=re.search(r'<(\d+\.\d+)>$',body);returned=re.search(r'=\s*(-?\d+)',body)
  assert duration and returned,(number,body)
  elapsed=decimal_ns(duration[1]);rc=int(returned[1])
  sync.append({'pid':pid,'syscall':name,'fd':fd,'entry_wall_ns':entry,'return_line_wall_ns':when,
   'duration_ns':elapsed,'reported_interval_end_ns':entry+elapsed,'returncode':rc,'entry_trace_line':entry_line,'return_trace_line':number})
 assert not pending and not unparsed
 groups={}
 for call in sync:
  key=(call['pid'],call['syscall']);g=groups.setdefault(key,{'pid':call['pid'],'syscall':call['syscall'],
   'role':roles.get(call['pid'],{}).get('role'),'exec':roles.get(call['pid']), 'count':0,'sum_duration_ns':0,'max_duration_ns':0,'nonzero_returncodes':0})
  g['count']+=1;g['sum_duration_ns']+=call['duration_ns'];g['max_duration_ns']=max(g['max_duration_ns'],call['duration_ns']);g['nonzero_returncodes']+=call['returncode']!=0
 role_groups={}
 for g in groups.values():
  key=(g['role'],g['syscall']);r=role_groups.setdefault(key,{'role':g['role'],'syscall':g['syscall'],'process_count':0,'count':0,'sum_duration_ns':0,'max_duration_ns':0,'nonzero_returncodes':0})
  for field in ('count','sum_duration_ns','nonzero_returncodes'):r[field]+=g[field]
  r['process_count']+=1;r['max_duration_ns']=max(r['max_duration_ns'],g['max_duration_ns'])
 request=json.loads(originals['execution/request.json'][0])
 cold=json.loads(originals['execution/runtime/hia-cold.json'][0])
 expected=json.loads((BASE/'inputs/expected-phases.json').read_bytes())
 m=master(originals['execution/runtime/hia-cold.native-cold/cold/master.receipt'][0],cold,expected)
 records=b''.join((json.dumps(c,sort_keys=True,separators=(',',':'))+'\n').encode() for c in sync)
 with (OUT/'all-sync-calls.ndjson').open('xb') as f:f.write(records)
 report={'schema':'hepta.D29.actual-timed-sync-complete-data-reader.v1','data_only_reader':True,'no_native_rerun':True,
  'source_head':result['source_head'],'base_D29':result['base_D29'],'full_trace':pin(trace),'trace_lines':len(lines),'all_trace_lines_parsed':True,
  'first_trace_wall_ns':first,'last_trace_wall_ns':last,'trace_stamp_span_ns':last-first,
  'syscalls':{name:sum(c['syscall']==name for c in sync) for name in ('fsync','fdatasync')},'complete_sync_call_count':len(sync),
  'all_sync_calls':pin(records),'all_sync_calls_returned_zero':all(c['returncode']==0 for c in sync),
  'sum_sync_duration_ns':sum(c['duration_ns'] for c in sync),'any_sync_active_interval_union_ns':union_ns([(c['entry_wall_ns'],c['reported_interval_end_ns']) for c in sync]),
  'max_sync_duration_ns':max((c['duration_ns'] for c in sync),default=0),'all_call_duration_and_PID_fd_records_retained':True,
  'top_100_calls':sorted(sync,key=lambda c:c['duration_ns'],reverse=True)[:100],
  'by_role':sorted(role_groups.values(),key=lambda g:g['sum_duration_ns'],reverse=True),
  'by_PID':sorted(groups.values(),key=lambda g:g['sum_duration_ns'],reverse=True),
  'master_original_receipt':m,
  'resource_before':request['resource_before'],'resource_after':result['resource_after'],
  'realtime_minus_monotonic_before_ns':request['resource_before']['wall_ns']-request['resource_before']['monotonic_ns'],
  'realtime_minus_monotonic_after_ns':result['resource_after']['wall_ns']-result['resource_after']['monotonic_ns'],
  'all_original_owner_durations':result['owners'],'original_command_elapsed_ns':result['original_command_elapsed_ns'],
  'scope':['This is the single actual current-D29 instrumented run; not a rerun or original qualification.',
   'strace -T values include observation/scheduling effects; sums across PIDs are not wall time or CPU time.',
   'The union is at-least-one recorded sync-call interval using each observed entry timestamp and reported duration; not an exclusive critical-path attribution.',
   'FD numbers are process-local. File identities and exact phase ownership are not inferred from them.',
   'Role names are the actual observed execveat argv[0] strings. Anonymous child roles remain anonymous.',
   'Master after-driver spans include scheduling/queueing and are not pure archive CPU.',
   'This successful observation cannot retroactively identify the cause of a prior uninstrumented timeout.'],
  'elapsed_ns':time.monotonic_ns()-started}
 save(OUT/'timed-sync-summary.json',report)
 originals['derived/all-sync-calls.ndjson']=(records,None)
 originals['derived/timed-sync-summary.json']=(OUT/'timed-sync-summary.json').read_bytes(),None
 index=[]
 with (OUT/'complete-terminal-data.tar.gz').open('xb') as dest:
  with gzip.GzipFile(fileobj=dest,mode='wb',mtime=0,compresslevel=6) as compressed:
   with tarfile.open(fileobj=compressed,mode='w|',format=tarfile.PAX_FORMAT) as archive:
    for name,(data,stamp) in sorted(originals.items()):
     item=tarfile.TarInfo(name);item.size=len(data);item.mode=0o600;item.uid=item.gid=item.mtime=0;archive.addfile(item,io.BytesIO(data))
     index.append({'path':name,**pin(data),'original_nine_field_stamp':stamp})
  dest.flush();os.fsync(dest.fileno())
 packet=(OUT/'complete-terminal-data.tar.gz').read_bytes()
 with tarfile.open(fileobj=io.BytesIO(packet),mode='r:gz') as archive:
  rows=[{'path':i.name,**pin(archive.extractfile(i).read())} for i in archive]
 assert rows==[{k:r[k] for k in ('path','bytes','sha256','git_blob')} for r in index]
 with gzip.GzipFile(fileobj=io.BytesIO(packet),mode='rb') as compressed:
  while compressed.read(1048576):pass
 manifest={'schema':'hepta.D29.actual-timed-sync-terminal-data-packet.v1','data_only_reader':True,'source_head':result['source_head'],
  'input_result':pin(raw),'packet':pin(packet),'members':index,'member_count':len(index),'decoded_bytes':sum(r['bytes'] for r in index),
  'first_complete_packet_decode_verified':True,'trace':pin(trace),'summary':pin((OUT/'timed-sync-summary.json').read_bytes()),
  'no_native_rerun':True,'elapsed_ns':time.monotonic_ns()-started}
 save(OUT/'INDEX.json',manifest)
 print(json.dumps({k:manifest[k] for k in manifest if k!='members'},sort_keys=True),flush=True)
 print(json.dumps({'syscalls':report['syscalls'],'sum_sync_duration_ns':report['sum_sync_duration_ns'],'union_ns':report['any_sync_active_interval_union_ns'],'max_sync_duration_ns':report['max_sync_duration_ns'],'by_role':report['by_role'],'master_span_ns':m['master_span_ns'],'original_command_elapsed_ns':result['original_command_elapsed_ns']},sort_keys=True),flush=True)
if __name__=='__main__':main()
