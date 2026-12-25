"""Future offline diagnostic reader; never qualification admission."""
import argparse,hashlib,json,sys
from pathlib import Path
assert __debug__
P=argparse.ArgumentParser();P.add_argument('--lane',type=Path,required=True);P.add_argument('--pins',type=Path,required=True);P.add_argument('--out',type=Path,required=True);P.add_argument('--approval',type=Path,required=True);P.add_argument('--plan',type=Path,required=True);a=P.parse_args();L=a.lane.resolve();assert not a.out.exists();H=lambda b:hashlib.sha256(b).hexdigest();J=lambda p:json.loads(p.read_bytes());pins=J(a.pins)
W=Path(__file__).resolve().parent;cp=J(W/'CONCRETE-PINS.json');ok=J(a.approval);plan=J(a.plan)
assert sys.dont_write_bytecode and sys.version_info[:3]==(3,12,16) and H(Path(sys.executable).read_bytes())==plan['original_P312_sha256']
assert ok['status']=='APPROVED_DISTINCT_FIVE_DIAGNOSTIC_FIRST_ONLY' and H((W/'CONCRETE-PINS.json').read_bytes())==ok['concrete_pins_sha256']
assert H(Path(__file__).read_bytes())==ok['active_diagnostic_reader_sha256']==cp['future_guard_removed_reader_sha256']
assert H(a.pins.read_bytes())==cp['reviewed_r2_pins_sha256'] and H(a.plan.read_bytes())==cp['launch_plan_sha256']==ok['launch_plan_sha256']
assert L==Path(plan['cwd']).resolve() and a.out.parent.resolve()==L and a.out.name=='DIAGNOSTIC-INDEPENDENT-READBACK.json'
assert H((W/'run-diagnostic.py').read_bytes())==ok['active_launcher_sha256']==cp['future_guard_removed_launcher_sha256'] and H((W/'qualify-five-wrapper.py').read_bytes())==ok['active_wrapper_sha256']==plan['future_wrapper_sha256']
process=J(L/'PROCESS.json');cmd=J(L/'EXACT-COMMAND.json')
assert cmd['argv']==process['argv']==plan['argv']==ok['exact_argv'] and cmd['cwd']==plan['cwd']==ok['exact_cwd'] and cmd['env']==plan['env']==ok['exact_env']
assert cmd['approval_sha256']==H(a.approval.read_bytes()) and process['command_sha256']==H((L/'EXACT-COMMAND.json').read_bytes())
assert cmd['timeout']==process['timeout']==480 and process['status']in ('returned','timeout','launch_exception','process_observation_exception') and process['diagnostic_only']
assert process['stdout_sha256']==H((L/'stdout.log').read_bytes()) and process['stderr_sha256']==H((L/'stderr.log').read_bytes())
assert type(process['elapsed_ns'])is int and process['elapsed_ns']==process['ended_monotonic_ns']-process['started_monotonic_ns']>=0
if process['status'] in ('returned','timeout'):
 start=J(L/'START.json');assert process['pid']==start['pid'] and process['started_monotonic_ns']==start['started_monotonic_ns'] and type(start['pid'])is int and start['pid']>0 and process['error_type']is None
 if process['status']=='returned':assert type(process['exit'])is int and process['killed_wait_returncode']is None
 else:assert process['exit']is None and type(process['killed_wait_returncode'])is int and process['elapsed_ns']>=480*10**9
elif process['status']=='launch_exception':assert process['exit']is None and process['pid']is None and process['error_type'] and not(L/'START.json').exists()
else:
 assert process['exit']is None and type(process['pid'])is int and process['error_type']
 if (L/'START.json').exists():
  start=J(L/'START.json');assert start['pid']==process['pid'] and start['started_monotonic_ns']==process['started_monotonic_ns']
pre=J(L/'PRE-SOURCE-CUSTODY.json');post=J(L/'POST-SOURCE-CUSTODY.json') if (L/'POST-SOURCE-CUSTODY.json').exists() else None
assert pre=={'source_rows':3558,'exact_original_overlay_custody_sha256':plan['old_custody_sha256'],'all_original_four_base_overlay_bytes_modes_exact':True}
actual_terminal=process['status']=='returned' and process['exit']==0
source_post_exact=post==pre
# Diagnostic evidence never overrides a missing original terminal or post-source/reader.
f=L/'DIAGNOSTIC-PHASE-TIMING.jsonl';rows=[];incomplete_line=False
if f.exists():
 b=f.read_bytes();assert len(b)<=pins['max_checkpoint_rows']*pins['max_checkpoint_bytes'];lines=b.splitlines(keepends=True)
 for i,x in enumerate(lines):
  if not x.endswith(b'\n'):
   assert i==len(lines)-1;incomplete_line=True;break
  assert len(x)<=pins['max_checkpoint_bytes'];rows.append(json.loads(x))
keys=pins['aggregate_keys'];labels=pins['ordered_checkpoint_labels'];seen=[];prev=None
for i,r in enumerate(rows,1):
 assert type(r['elapsed_ns'])is int and 0<=r['elapsed_ns']<=process['elapsed_ns'] and r['ordinal']==i and r['label']in labels and r['label']not in seen and r['file_content_fsync_requested_not_process_return'] is True and r['directory_entry_fsync_not_performed'] is True
 if seen:assert labels.index(r['label'])>labels.index(seen[-1]);assert r['elapsed_ns']>=prev['elapsed_ns']
 assert set(r['stats'])==set(keys) and r['counter_schema']==['count','inclusive_total_ns','max_ns','exceptions']
 for k,q in r['stats'].items():
  assert len(q)==4 and all(type(n)is int and 0<=n<2**64 for n in q) and q[0]<=1000000 and q[3]<=q[0] and q[2]<=q[1]
  if prev:assert all(n>=m for n,m in zip(q,prev['stats'][k],strict=True)),k
 assert len(r['gc_counts'])==3 and r['gc_counter_schema']==['starts','stops','total_observed_ns','open_start_ns','anomalies'];assert all(len(q)==5 and all(type(n)is int and n>=0 for n in q) and q[1]<=q[0] for q in r['gc_counts'])
 assert type(r['observation_unavailable_or_overflow'])is bool and type(r['gc_same_settings'])is bool;seen.append(r['label']);prev=r
result={'status':'OBSERVED_DISTINCT_DIAGNOSTIC_TIMINGS_NOT_AN_ACCEPTANCE_READER','actual_original_process_status':process['status'],'actual_original_process_exit':process['exit'],'actual_original_process_elapsed_ns':process.get('elapsed_ns'),'actual_normal_process_returned_zero':actual_terminal,'actual_source_postreadback_exact':source_post_exact,'actual_source_postreadback_present':post is not None,'actual_process_receipt_sha256':H((L/'PROCESS.json').read_bytes()),'actual_exact_command_sha256':H((L/'EXACT-COMMAND.json').read_bytes()),'killed_wait_returncode':process['killed_wait_returncode'],'original_eight_acceptance_readers_not_executed_by_this_reader':True,'diagnostic_file_present':f.exists(),'actual_checkpoint_count':len(rows),'last_observed_checkpoint':seen[-1]if seen else None,'actual_checkpoint_labels':seen,'incomplete_terminal_diagnostic_line':incomplete_line,'actual_aggregate_counters_last_observed':prev['stats']if prev else None,'actual_gc_last_observed':prev['gc_counts']if prev else None,'diagnostic_unavailable_or_overflow':not rows or incomplete_line or any(r['observation_unavailable_or_overflow']or not r['gc_same_settings']for r in rows),'final_summary_persist_return_observed':'after_final_summary_persist'in seen,'original_atexit_entry_observed':'original_atexit_enter'in seen,'original_atexit_callback_return_observed':'original_atexit_return'in seen,'original_atexit_exception_observed':'original_atexit_exception'in seen,'interpreter_shutdown_beyond_observer_unavailable':True,'nested_timers_not_disjoint':True,'diagnostic_file_content_fsync_only_directory_entry_not_guaranteed_after_reboot':True,'no_acceptance_inferred':True,'no_native_execution_by_reader':True}
with a.out.open('x')as f:json.dump(result,f,sort_keys=True,indent=2);f.write('\n')
