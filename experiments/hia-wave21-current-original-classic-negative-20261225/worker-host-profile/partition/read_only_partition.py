"""Read actual retained original profiles and receipts only; no execution or candidate edit."""
import collections,hashlib,json,pathlib,pstats,zipfile
D=pathlib.Path(__file__).resolve().parent;W=D.parent.parent;S=W/'hia-wave21-native-ingress-layout-joint/source'
def h(b):return hashlib.sha256(b).hexdigest()
def read(p):return json.loads(p.read_bytes())
def statrow(key,v):
 return {'file':key[0],'line':key[1],'name':key[2],'primitive_calls':v[0],'calls':v[1],'self_seconds':v[2],'cumulative_seconds':v[3]}
rows={}
for family in ('signed','names'):
 raw=pathlib.Path('/tmp')/f'hia-wave21-profile-{family}';r=read(raw/'result.json');proc=read(raw/'phase.process.json');archive=pathlib.Path(proc['raw_artifacts']['archive']);profile=raw/'worker.prof'
 assert h(archive.read_bytes())==r['archive_sha256'] and h(profile.read_bytes())==r['profile']['profile_sha256']
 stats=pstats.Stats(str(profile));sha=next((k,v) for k,v in stats.stats.items() if 'openssl_sha256' in k[2]);dg=next((k,v) for k,v in stats.stats.items() if k[2]=='digest' and k[0].endswith('hia_selfhost_native_observer.py'));frame=next((k,v) for k,v in stats.stats.items() if k[2]=='frame' and k[0].endswith('hia_selfhost_native_observer.py'))
 callers=[{'file':k[0],'line':k[1],'name':k[2],'primitive_calls':v[0],'calls':v[1],'self_seconds':v[2],'cumulative_seconds':v[3]} for k,v in sha[1][4].items()]
 c=collections.Counter();duplicate=0
 with zipfile.ZipFile(archive) as z:
  names=set(z.namelist())
  for name in names:
   if not name.endswith('.request.json'):continue
   q=json.loads(z.read(name))
   if q.get('transport')!='HIA-emitted-static-ELF-observer-v2':continue
   rn=name[:-len('.request.json')]+'.receipt.json';assert rn in names;v=json.loads(z.read(rn))
   c['requests']+=1;c['returned']+=v.get('status')=='returned';c['observe_trap_writes']+=bool(q.get('observe_trap_writes'));c['returned_and_observed']+=(v.get('status')=='returned' and bool(q.get('observe_trap_writes')));c['compiler_capture']+=bool(q.get('compiler_function_observation'))
   if v.get('status')=='returned' and q.get('observe_trap_writes'):
    assert v['output_sha256']==v['shared_output_observation']['observed_sha256'];duplicate+=q['capacity']
 expected=5*c['requests']+c['returned']+c['observe_trap_writes']+c['compiler_capture'];assert expected==dg[1][1]
 rows[family]={'profile_sha256':h(profile.read_bytes()),'archive_sha256':h(archive.read_bytes()),'actual_worker_self_child_cpu':r['profile']['actual_process_resource_delta_seconds'],'sha_profile':statrow(*sha),'sha_callers':sorted(callers,key=lambda x:-x['self_seconds']),'observer_digest_profile':statrow(*dg),'frame_profile':statrow(*frame),'exact_observer_receipt_join':dict(c),'exact_digest_count_from_unchanged_source_formula':expected,'only_duplicate_successful_capture_hash_bytes':duplicate,'instrumented_diagnostic_no_speed_bound':True}
reference={}
for family in ('scalar-casts','signed'):
 p=W/'hia-wave36-reference-cpu-profile'/family/'actual.prof';s=pstats.Stats(str(p));summary=[]
 for key,v in s.stats.items():
  if (key[0].endswith('hia_agent_assembly.py') and key[2] in ('_parse_assembly_document','_names','_parameters','_items','_attrs','_source','probe_assembly_header','mark')) or (key[0].endswith('hia_program.py') and key[2] in ('_decode','_bounded_detached_snapshot','_structure','verify_program','as_dict')) or (key[0].endswith('/re/__init__.py') and key[2] in ('_compile','fullmatch')):
   row=statrow(key,v);row['callers']=[statrow(k,x) for k,x in v[4].items()];summary.append(row)
 reference[family]={'actual_prior_profile_sha256':h(p.read_bytes()),'selected_actual_profile_rows':summary,'note':'prior independent instrumented CPU diagnostic, not new execution or uninstrumented savings'}
report={'status':'READ_ONLY_ACTUAL_COST_PARTITION_NO_CANDIDATE_ADOPTED','worker_rows':rows,'original_reference_profiles':reference,'source_pins':{n:h((S/n).read_bytes()) for n in ('tools/hia_selfhost_native_observer.py','tools/hia_selfhost_references.py','hepta/hia_program.py','hepta/hia_agent_assembly.py')},'observer_candidate_rejected':'Only 52 repeated successful digest observations totaling 4456 bytes, after exact returned/capture equality. No material proof-compatible optimization; all other digests are distinct mandatory observations. No source/readback/cache change.','immutable_wire_candidate_denied':'Fresh reference assembly parser returns caller-owned plain dict. Passing immutable wire first requires original bounded node/depth/size checks before serialization, otherwise malformed/overbudget refusal and allocation order change. Public wire verifier would then perform strict decode, structure, canonical encoding and detached decode. No proven material gain or safe snapshot bypass; original verifier unchanged.','pure_lexical_possible_candidate':'Explicit same-pattern precompiled name/parameter regex only, exact fullmatch per token, no result cache. Observed module re.fullmatch and _compile dispatcher exclusive instrumented CPU 1.194/1.834s across prior scalar/signed references, not a native/cold or uninstrumented saving. Candidate optional bounded differential only if separately approved, all parser/semantic/error/source-map and original reference bytes preserved. No actual candidate execution here.','no_current_admission_default_or_new_execution':True}
(D/'partition.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n');print(rows['signed']['only_duplicate_successful_capture_hash_bytes'],rows['names']['only_duplicate_successful_capture_hash_bytes'])
