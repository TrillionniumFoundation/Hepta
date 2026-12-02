from pathlib import Path
from hashlib import sha256
import os,sys,json,struct,re,stat,subprocess,time,traceback
source=Path('/home/qian-qi/hia-common-3e6458ec0f3a/f2-unified-source-v2')
root=Path('/home/qian-qi/hia-common-3e6458ec0f3a/f2-source-derived-full-cold-v2')
cold=root/'native-cold/cold'
derivation=Path('/home/qian-qi/hia-common-3e6458ec0f3a/f2-exact-source-derivation-v1')
sys.path.insert(0,str(source))
from tools.hia_native_cold_chain import pin,regular,read_json,retained_evidence_pin,manifest
from tools import build_hia_native_distribution as bridge
head='e606ffaf8d46599650770ad7acd4bf50bbe79865'
tree='afadb0c5085db6cd15e3ce1cc2263fea120bbf20'
def git(*a):return subprocess.check_output(['/usr/bin/git','--no-replace-objects',*a],cwd=source,env=dict(os.environ,GIT_NO_LAZY_FETCH='1',GIT_OPTIONAL_LOCKS='0'),timeout=20).decode().strip()
def save(p,v):
 raw=(json.dumps(v,sort_keys=True,separators=(',',':'))+'\n').encode()
 with p.open('xb') as f:f.write(raw)
 return pin(raw)
assert git('rev-parse','HEAD')==head and git('rev-parse','HEAD^{tree}')==tree and git('status','--porcelain=v1')==''
observer_raw=regular(root/'observer/build.json',65536)
assert pin(observer_raw)=={'bytes':5755,'sha256':'801ef407ed12e4229cd6d8e70f0dd88ef8efaf803e42b37b1b8b493323029e09'}
observer=read_json(observer_raw)
assert observer['native_owner_passed'] is True and observer['whole_cold_readback_complete'] is False and observer['passed'] is False
assert observer['source_head']==head and observer['source_tree']==tree
captured={}
source_rows=bridge._capture_native_sources(source,captured)
assert len(source_rows)==1882
source_manifest_path=root/'native-cold/toolchain/source.manifest.hiasxm'
source_raw=regular(source_manifest_path,1048576,mode=0o400)
assert pin(source_raw)['sha256']=='988606e4750ced7e01deeb0060da0d944224b7b4250da85cd52b986f6fb642bd'
assert manifest(source_raw)==source_rows
sources={n:r['sha256'] for n,r in source_rows.items()}
contract_raw=regular(source/'docs/HIA_SELFHOST_CORE_SUPPORT.json',16777216)
contract=read_json(contract_raw)
assert contract['source_identity']['files']=={n:h for n,h in sources.items() if n!='docs/HIA_SELFHOST_CORE_SUPPORT.json'}
native=contract['native_cold_qualification']
assert native['schema']=='hepta.hia.selfhost-cold-replay.v2'
assert native['qualification_wall_limit_seconds']==180 and native['cleanup_wall_limit_seconds']==3
raw=regular(cold/'final-cold.json',1048576,mode=0o400)
assert pin(raw)=={key:observer['cold_report'][key] for key in ('bytes','sha256')}
result=read_json(raw)
report={'schema':'hepta.hia.source-derived-native-cold-full-readback.v1','passed':False,'whole_cold_qualified':False,'public_committed_delivery_qualified':False,'whole_native_distribution_qualified':False,'source_head':head,'source_tree':tree,'observer':{'path':str(root/'observer/build.json'),**pin(observer_raw)},'cold':{'path':str(cold/'final-cold.json'),**pin(raw)},'source_count':1882,'qualification_wall_limit_seconds':180,'cleanup_wall_limit_seconds':3,'historical_qualification_reused':False,'phases':[]}
started=time.monotonic_ns()
try:
 assert result['schema']==native['schema'] and result['status']=='NATIVE_COLD_SELFHOST_REPLAY_PASS'
 assert type(result['returncode'])is int and result['returncode']==0
 assert result['profile']==contract['profile'] and result['source_manifest']==sources
 assert result['qualification_wall_limit_seconds']==180 and result['cleanup_wall_limit_seconds']==3
 assert 0<result['nested_wall_elapsed_ns']<=180000000000 and 0<=result['cleanup_wall_elapsed_ns']<=3000000000
 assert len(result['checks'])==14 and set(result['checks'])==set(native['checks']) and all(v is True for v in result['checks'].values())
 families={'capacity','cfg','elf','chain','owned','bulk','loan','resource','tail','select','effects','multi','keyword','signed','scalar-casts','explicit-traps','cli','names','exports'}
 assert set(result['qualification_families'])==families
 assert all(row=={'original':True,'modified':True} for row in result['qualification_families'].values())
 scheduler=result['scheduler']
 assert {k:scheduler[k] for k in native['scheduler']}==native['scheduler']
 assert 1<=scheduler['peak_phase_workers']<=2 and scheduler['peak_archive_workers']==1
 assert 0<=scheduler['peak_pending_archives']<=2 and 1<=scheduler['peak_unsealed_phases']<=4
 generations={n:pin(regular(cold/'qualification/base'/(n+'.flat'),1048576,mode=0o400)) for n in ('B0','B1','B2','B3','M1','M2','M3')}
 assert result['seed_sha256']==generations['B0']['sha256']
 assert result['generation_sha256']==[generations[n]['sha256'] for n in ('B1','B2','B3')]
 assert result['modified_generation_sha256']==[generations[n]['sha256'] for n in ('M1','M2','M3')]
 assert generations['B1']==generations['B2']==generations['B3']
 assert generations['M1']!=generations['M2'] and generations['M2']==generations['M3'] and generations['M3']!=generations['B3']
 native_observer=regular(cold/'qualification/base/native-observer.elf',1107,mode=0o400)
 assert len(native_observer)==1107 and native_observer.hex()==result['native_flat_observer_hex']
 owner=regular(cold/'process-owner.receipt',1048576)
 assert pin(owner)=={k:observer['cold_native_owner'][k] for k in ('bytes','sha256')}
 w=struct.unpack_from('<32Q',owner)
 assert owner[:8]==b'HIACOR01' and len(owner)==256+w[16]*40+w[18]*48
 assert w[6:8]==(180,3000000000) and w[1]==0 and w[9]==0 and w[11:14]==(1,1,1)
 assert w[10]==w[14]==w[15]==w[17]==0 and w[21]==0 and w[22]==1 and w[24]==0
 assert w[16]<=16384 and w[18]<=4096 and w[25:32]==(4096,16384,65536,1,0,0,0)
 assert w[5]==w[4]+180000000000 and w[4]<=w[19]<=w[5] and w[20]==w[19]+3000000000 and w[19]<=w[23]<=w[20]
 assert result['nested_wall_elapsed_ns']==w[19]-w[4] and result['cleanup_wall_elapsed_ns']==w[23]-w[19]
 master=regular(cold/'master.receipt',1048576);mh=struct.unpack_from('<16Q',master)
 assert master[:8]==b'HIAQMR01' and mh[1]==60 and len(master)==128+60*192
 assert mh[2]==w[4] and mh[2]<=mh[3]<=w[19] and mh[4:8]==(scheduler['peak_phase_workers'],scheduler['peak_archive_workers'],scheduler['peak_pending_archives'],scheduler['peak_unsealed_phases'])
 assert mh[11]==w[8] and mh[12]==w[2] and mh[13:16]==(0,0,0)
 catalog={row['id']:row for row in native['phase_plan_catalog']}
 assert len(catalog)==len(result['phases'])==60
 by_digest={}
 for name,row in source_rows.items():by_digest.setdefault(row['sha256'],[]).append(name)
 seen=set();base_seen=False
 for i,row in enumerate(result['phases']):
  name=row['id'];assert name in catalog and name not in seen and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,126}',name)
  seen.add(name);expected=catalog[name]
  assert all(row[k]==expected[k] for k in ('kind','family','label','plan_sha256','node_count'))
  assert row['returncode']==0 and row['nodes_retained']==row['node_count'] and row['cleanup_complete'] is True and row['sealed'] is True
  if row['kind']=='reference':assert not base_seen
  elif row['kind']=='base':assert not base_seen;base_seen=True
  elif row['kind']=='qualification':assert base_seen
  else:raise AssertionError(row['kind'])
  archive=cold/'qualification'/(name+'.hiaqar');journal=cold/'qualification'/name/'evidence.hiaqj'
  assert stat.S_IMODE(archive.stat().st_mode)==0o400 and stat.S_IMODE(journal.stat().st_mode)==0o400
  archive_pin=retained_evidence_pin(archive);journal_pin=retained_evidence_pin(journal)
  assert archive_pin['sha256']==row['archive_sha256'] and journal_pin['sha256']==row['journal_sha256']
  offset=128+i*192;words=struct.unpack_from('<24Q',master,offset)
  assert words[0]==i and words[4]==row['node_count'] and words[9]==archive_pin['bytes'] and 1<=words[10]<=4096 and words[11]==0
  assert master[offset+96:offset+128].hex()==row['plan_sha256'] and master[offset+128:offset+160].hex()==row['journal_sha256'] and master[offset+160:offset+192].hex()==row['archive_sha256']
  assert mh[2]<=words[6]<=words[7]<=words[8]<=mh[3]
  plan_names=by_digest.get(row['plan_sha256'],[]);assert plan_names,name
  for plan_name in plan_names:
   plan=regular(source/plan_name,67108864)
   assert len(plan)==words[5] and pin(plan)['sha256']==row['plan_sha256']
  report['phases'].append({'id':name,'kind':row['kind'],'family':row['family'],'label':row['label'],'nodes':row['node_count'],'plan_paths':plan_names,'plan_bytes':words[5],'plan_sha256':row['plan_sha256'],'archive':{'path':str(archive),**archive_pin},'journal':{'path':str(journal),**journal_pin},'archive_members':words[10],'native_timing':{'driver_started_ns':words[6],'driver_reaped_ns':words[7],'sealed_ns':words[8],'driver_interval_ns':words[7]-words[6],'post_driver_until_sealed_ns':words[8]-words[7]},'complete':True})
 assert base_seen and seen==set(catalog)
 nodes=sum(r['node_count'] for r in result['phases']);assert nodes==479882
 actual_sources={p.relative_to(cold/'source').as_posix() for p in (cold/'source').rglob('*') if not p.is_dir()}
 assert actual_sources==set(sources)
 for n,expected in source_rows.items():
  assert pin(regular(source/n,67108864))==expected
  exported=regular(cold/'source'/n,67108864,mode=0o400)
  assert pin(exported)==expected and not exported.startswith(b'\x7fELF')
 trace_path=root/'observer/native-owner.exec.trace'
 if not trace_path.exists():
  candidates=[p for p in (root/'observer').iterdir() if p.name.endswith('.trace')]
  assert len(candidates)==1;trace_path=candidates[0]
 trace=regular(trace_path,67108864)
 call=observer['calls'][0]
 assert len(observer['calls'])==1 and pin(trace)==call['trace']
 lines=trace.decode().splitlines();execs=[line for line in lines if re.search(r'(?:^|\s)execve\(',line)]
 assert len(execs)==1 and str(derivation/'delivery/native/frontend/linux-x86_64/bin/hia-native-distribution') in execs[0]
 assert all('execveat(' not in line or 'AT_EMPTY_PATH' in line or '<unfinished ...>' in line for line in lines)
 assert trace.count(b'execveat(')==call['execveat']==51191 and call['native_descendants_only'] is True and call['returncode']==0 and call['terminal'] is True
 bridge._unchanged(captured)
 assert git('rev-parse','HEAD')==head and git('rev-parse','HEAD^{tree}')==tree and git('status','--porcelain=v1')==''
 report.update(passed=True,whole_cold_qualified=True,phase_count=60,qualification_nodes=nodes,source_manifest={'path':str(source_manifest_path),**pin(source_raw)},source_total_bytes=sum(r['bytes'] for r in source_rows.values()),source_and_export_all_bytes_read=True,source_and_inputs_unchanged=True,contract=pin(contract_raw),generations=generations,native_flat_observer=pin(native_observer),cold_checks=result['checks'],scheduler=scheduler,master={'path':str(cold/'master.receipt'),**pin(master),'header_words':list(mh),'whole_ns':mh[3]-mh[2]},native_owner={'path':str(cold/'process-owner.receipt'),**pin(owner),'work_ns':w[19]-w[4],'cleanup_ns':w[23]-w[19]},native_trace={'path':str(trace_path),**pin(trace),'execve':1,'execveat':51191},archive_total_bytes=sum(p['archive']['bytes'] for p in report['phases']),journal_total_bytes=sum(p['journal']['bytes'] for p in report['phases']),timing_semantics='Native scheduler timestamps: driver launch-to-reap includes scheduling; post-driver-to-sealed includes queue and archive work; neither is a pure CPU duration.',derivation=observer['derivation'],original_entry_elapsed_ns=observer['whole_elapsed_ns'],next_scope='The derived D2 committed public package, ordinary release, installation, MCP and recovery remain separate identities and gates.')
except BaseException:
 report['error']=traceback.format_exc();raise
finally:
 report['readback_elapsed_ns']=time.monotonic_ns()-started
 target=root/'full-readback.json';outpin=save(target,report)
 print(json.dumps({'report':{'path':str(target),**outpin},**{k:report.get(k) for k in ('passed','whole_cold_qualified','phase_count','qualification_nodes','source_count','source_total_bytes','archive_total_bytes','journal_total_bytes','native_owner','native_trace','master','readback_elapsed_ns','error')}}),flush=True)
