#!/usr/bin/env python3
"""Join original bytes, captured source pins and terminal owners; read-only inputs."""
import hashlib
import json
from pathlib import Path
import struct
import time
import zipfile

HERE=Path(__file__).resolve().parent
SOURCE=Path('/home/hia-explicit-env-source-20261204-b1359-v1/source')
ARCHIVE=Path('/home/hia-formal-original-47400591951-b1359-v1/ORIGINAL.zip')
AUTHOR=Path('/home/hia-explicit-source-author-original-47404531676-b1359-v1/members')
started=time.monotonic_ns()
def pin(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def get(name):return (HERE/name).read_bytes()
archive=ARCHIVE.read_bytes()
assert pin(archive)=={'bytes':31156607,'sha256':'40a1c5c53209a09e630190bece645222d54bed752d319f98ee4d0dc29d902533'}
z=zipfile.ZipFile(ARCHIVE)
diagnostic=json.loads(get('FROZEN-READER-ALL-STAGES.json'))
assert pin(get('FROZEN-READER-ALL-STAGES.json'))=={'bytes':600788,'sha256':'7a08b51d032c7996111a5dc032b92b330ad319dfaff1a4d6761ebd2b9260463d'}
own=json.loads(get('JOURNAL-6.json'))['stages'][0]
build=json.loads(get('ORIGINAL-BUILD-PLAN.json'))
changes=json.loads(get('CONTRACT-DIFF.json'))['changes']
git=json.loads(get('GIT-SOURCE-READBACK.json'))
stage_summary=[]
for i,s in enumerate(diagnostic['stages']):
    assert s['stage']==i and s['diagnostic_complete'] is True
    assert s['partial_record'] is None and s['partial_physical_chunk'] is None
    assert all(r['returncode']==r['stop_reason']==0 and r['output_complete']==r['output_durable']==r['child_reaped']==1 for r in s['runs'])
    if i<6:
        receipt=z.read(f'hia-formal-cold.native-cold/toolchain/build-evidence/s{i}/driver.receipt')
        words=struct.unpack('<8Q',receipt)
        assert words[1]==s['complete_records']==build['stages'][i]['nodes']
        assert words[2]==build['stages'][i]['plan_bytes'] and words[3]==s['physical_bytes']
        assert receipt[32:].hex()==s['physical_sha256'] and receipt[:8]==b'HIAQOK01'
    else:
        assert s['driver_receipt'] is None and s['complete_records']==36
        assert s['physical_sha256']==own['journal']['sha256'] and s['physical_chunks']==own['physical_chunks']
    stage_summary.append({k:s[k] for k in ('stage','complete_records','complete_run_records','complete_target_elapsed_ns','physical_bytes','physical_sha256','physical_chunks','diagnostic_complete','driver_receipt')})

manifest=get('captured-source-manifest.bin');inventory=get('actual-source-inventory.bin')
assert pin(manifest)==own['nodes'][8]['result'] and pin(inventory)==own['nodes'][14]['result']
assert manifest[:8]==b'HIASXM01' and inventory[:8]==b'HIASPI01'
count=struct.unpack_from('<Q',manifest,8)[0];assert count==1910 and struct.unpack_from('<Q',inventory,8)[0]==count
cursor=32; captured={}
for _ in range(count):
    n,size=struct.unpack_from('<2Q',manifest,cursor);digest=manifest[cursor+16:cursor+48].hex();name=manifest[cursor+48:cursor+48+n].decode()
    assert name not in captured;captured[name]={'bytes':size,'sha256':digest};cursor+=48+n
assert cursor==len(manifest)
cursor=16; converted={}
for _ in range(count):
    n=struct.unpack_from('<Q',inventory,cursor)[0];digest=inventory[cursor+8:cursor+40].hex();name=inventory[cursor+40:cursor+40+n].decode()
    assert name not in converted;converted[name]=digest;cursor+=40+n
assert cursor==len(inventory) and converted=={k:r['sha256'] for k,r in captured.items()}
for s in build['stages']:
    assert captured[s['plan']]=={'bytes':s['plan_bytes'],'sha256':s['plan_sha256']}
stage=build['stages'][6];plan=(SOURCE/stage['plan']).read_bytes()
assert pin(plan)==captured[stage['plan']]
assert plan[:8]==b'HIAQPL01' and struct.unpack_from('<3Q',plan,8)==(151,0,0)
at=32; nodes=[]
for i in range(151):
    op,identifier,n,size=struct.unpack_from('<4Q',plan,at);args=list(struct.unpack_from('<'+'Q'*n,plan,at+32))
    begin=at+32+n*8;payload=plan[begin:begin+size]
    row={'op':op,'id':identifier,'args':args,'payload':pin(payload)}
    if i<36:assert all(row[k]==own['nodes'][i][k] for k in row)
    nodes.append(row);at=begin+size
assert at==len(plan) and nodes[36]['op']==6 and nodes[36]['id']==0 and nodes[36]['args']==[22,19,0]

native=get('native-generated-contract.json');frozen=get('captured-frozen-contract.json')
assert pin(native)==own['nodes'][29]['result'] and pin(frozen)==own['nodes'][35]['result'] and native!=frozen
assert len(native)==len(frozen)==373314 and len(changes)==5
native_doc=json.loads(native);frozen_doc=json.loads(frozen)
assert native_doc['source_identity']['files']=={k:v for k,v in converted.items() if k!='docs/HIA_SELFHOST_CORE_SUPPORT.json'}
inverse=native
for change in changes:
    path=change['path'].removeprefix('/source_identity/files/')
    assert captured[path]['sha256']==change['native']
    source=next(x for x in git['files'] if x['path']==path)
    assert captured[path]=={k:source[k] for k in ('bytes','sha256')}
    assert native_doc['source_identity']['files'][path]==change['native']
    assert frozen_doc['source_identity']['files'][path]==change['frozen']
    assert inverse.count(change['native'].encode())==1
    inverse=inverse.replace(change['native'].encode(),change['frozen'].encode())
assert inverse==frozen
assert native==(AUTHOR/'authored/docs/HIA_SELFHOST_CORE_SUPPORT.json').read_bytes()
assert native==(AUTHOR/'preparation/native-contract-producer.stdout').read_bytes()

owner_raw=z.read('hia-formal-cold.native-cold/toolchain/process-owner.receipt')
w=struct.unpack('<32Q',owner_raw[:256]);assert owner_raw[:8]==b'HIACOR01'
assert len(owner_raw)==256+w[16]*40+w[18]*48
assert (w[1],w[9],w[10],w[11],w[12],w[13],w[15],w[21],w[24])==(1,1,0,1,1,1,0,0,0)
assert w[6]==180 and w[7]==3000000000 and w[4]<w[19]<=w[23]<w[5]
owner={'raw_pin':pin(owner_raw),'raw_hex':owner_raw.hex(),'status':w[1],'leader_returncode':w[9],
    'work_started_ns':w[4],'work_observed_end_ns':w[19],'cleanup_observed_end_ns':w[23],
    'original_work_deadline_ns':w[5],'original_work_seconds':w[6],'original_cleanup_ns':w[7],
    'work_elapsed_ns':w[19]-w[4],'cleanup_elapsed_ns':w[23]-w[19],
    'timed_out':bool(w[10]),'leader_reaped':bool(w[11]),'process_group_empty':bool(w[12]),'echild':bool(w[13]),
    'external_signal':w[15],'cleanup_timed_out':bool(w[21]),'remaining_processes':w[24],
    'event_count':w[16],'process_record_count':w[18]}
outer_raw=z.read('hia-formal-cold.native-cold.observer/build.json');outer=json.loads(outer_raw)
assert outer['passed'] is False and outer['source_head']==git['commit']
assert len(outer['calls'])==1 and outer['calls'][0]['returncode']==74 and outer['calls'][0]['terminal'] is True
assert outer['calls'][0]['elapsed_ns']==96465497124
assert z.read('hia-formal-cold.native-cold.observer/native-owner.stdout')==z.read('hia-formal-cold.native-cold.observer/native-owner.stderr')==b''
trace=z.read('hia-formal-cold.native-cold.observer/native-owner.exec.trace')
report={'schema':'hepta.original-native-owner-stale-contract-root-cause.v1',
    'original_run':47400591951,'original_job':145277649252,'original_artifact':15878270635,
    'original_source':git['commit'],'original_archive':pin(archive),
    'conclusion':'The original s6 descriptor-and-entries stage stops at zero-based plan node 36: an exact-byte comparison of its actually generated source contract with the captured frozen contract. The two 373314-byte documents differ only in five source-file digests. This is a stale frozen source contract; the failure is preserved.',
    'proof_chain':{'all_1910_source_manifest_rows_equal_native_inventory':True,
        'all_seven_plans_bound_to_actual_captured_source':True,'s6_first_36_plan_nodes_equal_complete_journal':True,
        's6_first_unjournaled_node_index':36,'s6_first_unjournaled_node':nodes[36],
        's6_plan':pin(plan),'s6_original_plan_node_denominator':151,
        'generated_contract':pin(native),'captured_frozen_contract':pin(frozen),
        'replacing_only_five_digest_strings_recovers_entire_original_frozen_bytes':True,
        'all_five_actual_digests_equal_original_commit_full_file_readbacks':True,
        'independent_normal_author_run':47404531676,'independent_normal_author_and_producer_entire_bytes_equal':True},
    'exact_differences':changes,'stages':stage_summary,'owner':owner,
    'original_outer':{'pin':pin(outer_raw),'returncode':74,'terminal':True,'elapsed_ns':96465497124,'stdout_bytes':0,'stderr_bytes':0,'trace_pin':pin(trace)},
    'complete_nested_run_records':sum(s['complete_run_records'] for s in stage_summary),
    'all_complete_nested_runs_return_zero_durable_reaped':True,
    'nested_elapsed_sum_ns':sum(s['complete_target_elapsed_ns'] for s in stage_summary),
    'nested_elapsed_sum_is_not_total_wall_cost':True,
    'source_semantics':'The exact original driver compare_step finishes with exit 1 on byte difference before journal_start. Consequently no failing node record or final s6 driver receipt is expected at this boundary. Original trace observes the final hia-cold-build exit 1, its owner exit 1 and outer wrapper return 74.',
    'scope':'Read-only original ZIP/records, complete pure three-profile decoder, original Git files and separate normal-author output. No native execution, command replay, qualification repair, source or budget mutation.',
    'partial_original_plan_preserved':True,'native_reexecution':0,'model_calls':0,'original_gate_qualified':False,
    'candidate_after_further_sixth_source_change_requires_new_contract':True,
    'started_ns':started,'ended_ns':time.monotonic_ns()}
(HERE/'ROOT-CAUSE.json').write_bytes((json.dumps(report,sort_keys=True,indent=2)+'\n').encode())
print(json.dumps({'conclusion':'stale-five-source-frozen-contract','records':5279,'nested_runs':report['complete_nested_run_records'],
    'native_reexecution':0,'root_cause':pin((HERE/'ROOT-CAUSE.json').read_bytes())}))
