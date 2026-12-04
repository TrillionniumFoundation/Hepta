from pathlib import Path
import hashlib,json,os,re,stat,time
BASE=Path('/home/qian-qi/HeptaRuntimeTasks/hia-d29-cold-sync-diagnostic-a0c846c577cc-v1')
OUT=BASE/'terminal-stage-v1'
def pin(b):return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),git_blob=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest())
def read(path,sha):
 assert path.is_relative_to(BASE) and not any(p.is_symlink() for p in (path,*path.parents))
 st=path.stat();assert stat.S_ISREG(st.st_mode) and st.st_nlink==1 and st.st_size<33554432
 raw=path.read_bytes();now=path.stat();assert (st.st_ino,st.st_size,st.st_mtime_ns,st.st_ctime_ns)==(now.st_ino,now.st_size,now.st_mtime_ns,now.st_ctime_ns)
 assert pin(raw)['sha256']==sha
 return raw
def dec(s):
 a,b=s.split('.');assert len(b)<=9
 return int(a)*1000000000+int(b.ljust(9,'0'))
def union(rows):
 total=0;end=None
 for a,b in sorted((r['entry_wall_ns'],r['reported_interval_end_ns']) for r in rows):
  if end is None or a>=end:total+=b-a;end=b
  elif b>end:total+=b-end;end=b
 return total
def stats(rows):
 roles={}
 for c in rows:
  role=execs.get(c['pid'],{}).get('role','UNKNOWN');g=roles.setdefault(role,dict(count=0,duration_ns=0,pids=set(),max_duration_ns=0))
  g['count']+=1;g['duration_ns']+=c['duration_ns'];g['pids'].add(c['pid']);g['max_duration_ns']=max(g['max_duration_ns'],c['duration_ns'])
 for g in roles.values():g['process_count']=len(g.pop('pids'))
 return dict(count=len(rows),sum_ns=sum(r['duration_ns'] for r in rows),union_ns=union(rows),by_role=roles,max_ns=max([0]+[r['duration_ns'] for r in rows]))
OUT.mkdir(mode=0o700,exist_ok=False)
result=json.loads(read(BASE/'execution/result.json','05ea2334571fc7372eda52e58cdc17484304f58a22b97d4d217152b7eec64daa'))
summary=json.loads(read(BASE/'terminal-data-v1/timed-sync-summary.json','1300f81954c2ff68e7eece2e6fc8d9ccafebfe724464fe42069c5e7da6394136'))
trace=read(BASE/'execution/runtime/hia-cold.native-cold.observer/native-owner.exec.trace','7b7f38a1a67237e9e34d7595ef582ff008f20803332bd8eb978bbbd0d1e3aefa')
calls=[json.loads(s) for s in read(BASE/'terminal-data-v1/all-sync-calls.ndjson',summary['all_sync_calls']['sha256']).splitlines()]
execs={};terminal={};known=set();rows=[]
for owner in result['owners'].values():
 h=[int(x) for x in owner['header_u64_decimal']];known.update((h[2],h[3],h[8]))
for n,line in enumerate(trace.decode().splitlines(),1):
 m=re.fullmatch(r'(\d+)\s+(\d+\.\d+)\s+(.*)',line);assert m
 pid=int(m[1]);stamp=dec(m[2]);body=m[3]
 ex=re.search(r'execveat\([^,]+,\s*"[^"]*",\s*\["([^"]+)"',body)
 if ex:
  assert pid not in execs,(pid,'PID reexec must be modeled explicitly')
  execs[pid]=dict(pid=pid,role=ex[1],line=n,wall_ns=stamp,text=line)
 elif body.startswith('execve('):
  assert pid not in execs
  execs[pid]=dict(pid=pid,role='hia-native-distribution',line=n,wall_ns=stamp,text=line)
 if '+++ exited with ' in body or '+++ killed by ' in body:terminal.setdefault(pid,[]).append(dict(line=n,wall_ns=stamp,text=line))
 if pid in known:rows.append(dict(line=n,wall_ns=stamp,text=line))
owner_views={}
for name,owner in result['owners'].items():
 h=[int(x) for x in owner['header_u64_decimal']];pids={h[2],h[3],h[8]}
 assert all(p in execs for p in pids)
 leader=next(c for c in owner['children_u64_decimal'] if int(c[0])==h[8])
 assert int(leader[1])>0 and owner['all_recorded_PID_start_identities_reaped'] and owner['kernel_echild'] and owner['final_scan_empty']
 owner_views[name]=dict(owner=owner,anchored_execs=[execs[p] for p in sorted(pids)],pid_start=leader[:2],direct_known_pid_stats=stats([c for c in calls if c['pid'] in pids]),terminal_lines={str(p):terminal.get(p,[]) for p in pids})
cold_cli=int(result['owners']['cold']['header_u64_decimal'][3]);boundary=execs[cold_cli]
birth_after={p for p,e in execs.items() if e['line']>=boundary['line']}
assert not any(e['role']=='hia-cold-build' for p,e in execs.items() if p in birth_after)
cold_section=[c for c in calls if c['pid'] in birth_after]
other=[c for c in calls if c['pid'] not in birth_after]
clock_before=summary['realtime_minus_monotonic_before_ns'];clock_after=summary['realtime_minus_monotonic_after_ns']
master=summary['master_original_receipt'];lower=master['header_u64'][2]+min(clock_before,clock_after);upper=master['header_u64'][3]+max(clock_before,clock_after)
in_window=[c for c in calls if c['entry_wall_ns']>=lower and c['reported_interval_end_ns']<=upper]
out=dict(schema='hepta.D29.actual-timed-sync-stage-data-review.v1',data_only=True,no_native_rerun=True,
 source_head=result['source_head'],trace=pin(trace),original_owner_views=owner_views,
 original_master=master,clock_offset_before_ns=clock_before,clock_offset_after_ns=clock_after,endpoint_offset_delta_ns=clock_after-clock_before,
 cold_cli_exec_boundary=boundary,cold_exec_section=stats(cold_section),before_or_outside_cold_exec_section=stats(other),
 master_endpoint_clock_window_estimate=dict(start_wall_ns=lower,end_wall_ns=upper,stats=stats(in_window)),
 all_known_owner_lines=rows,all_non_child_role_execs=[e for e in execs.values() if e['role'] not in ('child','hia-cold-child','hia-seed-assembly','hia-seed-projector','hia-core-backend')],
 scope=['Direct-known-PID counts are strictly bound to original owner receipt PID/start identity and trace exec.',
 'Cold-exec-section means all traced PIDs whose unique exec occurs at or after the exact cold CLI PGID exec; no fork syscalls were traced, so this is not an observed parent-child graph.',
 'Section-wide attribution requires the preserved coordinator source sequential spawn/wait and owner no-remaining semantics; exact FD file identity remains unknown.',
 'Master clock window is an endpoint-offset estimate only, not proof of constant realtime offset inside the run.',
 'No original qualification, timeout closure, speedup, or earlier failure causality is granted.'])
raw=(json.dumps(out,sort_keys=True,indent=2)+'\n').encode()
with (OUT/'stage-review.json').open('xb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
print(json.dumps(dict(report=pin(raw),cold_boundary=boundary,known={k:dict(exec_pids=[e['pid'] for e in v['anchored_execs']],direct=v['direct_known_pid_stats'],terminal=v['terminal_lines']) for k,v in owner_views.items()},cold_section=out['cold_exec_section'],outside=out['before_or_outside_cold_exec_section'],master_clock_estimate=out['master_endpoint_clock_window_estimate'],offset_delta_ns=clock_after-clock_before),sort_keys=True),flush=True)
