"""Independent actual sdist->wheel closed resource packaging proof; no default activation."""
import argparse,ast,base64,csv,hashlib,json,os,pathlib,shutil,subprocess,sys,tarfile,tomllib,zipfile
P=pathlib.Path; ap=argparse.ArgumentParser();ap.add_argument('--source',type=P,required=True);ap.add_argument('--output',type=P,required=True);ap.add_argument('--reference-sdist-readback',type=P,required=True);ap.add_argument('--reference-wheel-report',type=P,required=True);ap.add_argument('--stage-root',type=P,required=True);ap.add_argument('--expected-delta',type=P,required=True);args=ap.parse_args();root=args.source.resolve();out=args.output.resolve();out.mkdir();home=out/'home';home.mkdir();stage=args.stage_root.resolve();assert not stage.exists() and stage.is_relative_to(P('/tmp'));stage.mkdir();tmp=stage/'tmp';tmp.mkdir();env={**os.environ,'HOME':str(home),'TMPDIR':str(tmp),'PYTHONDONTWRITEBYTECODE':'1','PIP_NO_INDEX':'1','PIP_DISABLE_PIP_VERSION_CHECK':'1'}
def sha(b):return hashlib.sha256(b).hexdigest()
expected=json.loads(args.expected_delta.read_bytes());assert expected['status']=='FROZEN_EXACT_PRE_BUILD_SOURCE_AND_PACKAGE_DELTA' and expected['old_direct_resource_count']==34 and expected['new_direct_resource_count']==42 and expected['original_agent_resources_unchanged']==205 and expected['current_default_changed'] is False
def data(p):return {'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())}
ref_sdist_raw=args.reference_sdist_readback.read_bytes();ref_wheel_raw=args.reference_wheel_report.read_bytes()
assert sha(ref_sdist_raw)=='9e57ccc8da48da93e4eb348c9fff715b470222325584a9dac49992dfb62815c8'
assert sha(ref_wheel_raw)=='94a8bae4365ae57cf72f3a3b1f034075fae10841c0ed61b6902bfff304fdc4b3'
ref_sdist=json.loads(ref_sdist_raw);ref_wheel=json.loads(ref_wheel_raw)
assert ref_sdist['archive']['sha256']=='a26f7777a4caad293be05bb0eee942b216843a56e8b0b764e3314ac5396e002d'
assert ref_wheel['wheel']['sha256']=='44b04d871aceb8b981d5f82d891cc9a507d526e55a0a268f7187c779fd8a933e'
assert ref_sdist['regular']==3487 and ref_wheel['wheel_members']==663
# Original complete roster and direct resource declarations remain byte-exact.
fixed={'hepta/hia_agent_contract.py':'7a89735911e2756f13a81bdd75df5e839ae6e95632187a63dd7f8c3216118a16','setup.py':'e2920080a1716784a550888e7372b9a2b44b2fbe8838d87def10894f7460bd24'}
assert all(sha((root/n).read_bytes())==v for n,v in fixed.items())
overlay_pins=expected['changed_source_file_sha256']
assert all(sha((root/n).read_bytes())==v for n,v in overlay_pins.items())
added_developer=expected['expected_sdist_added_paths']
source_copy=stage/'sdist-build';shutil.copytree(root,source_copy,symlinks=True);sd=out/'sdist';sd.mkdir();w=out/'wheels';w.mkdir();inst=out/'installed';inst.mkdir();records=[]
def run(label,argv,cwd,limit):
 r=subprocess.run(argv,cwd=cwd,env=env,capture_output=True,timeout=limit);logs={}
 for key,b in [('stdout',r.stdout),('stderr',r.stderr)]:
  p=out/(label+'.'+key);p.write_bytes(b);logs[key]=data(p)
 records.append({'label':label,'returncode':r.returncode,'logs':logs});(out/'processes.json').write_text(json.dumps(records,indent=2)+'\n');assert r.returncode==0,(label,r.stderr[-2000:])
run('sdist-build',[sys.executable,'-B','setup.py','sdist','--dist-dir',str(sd)],source_copy,180);arc,=sd.glob('*.tar.gz')
source_pins=json.loads((root/'docs/HIA_SELFHOST_CORE_SUPPORT.json').read_bytes())['source_identity']['files'];assert len(source_pins)==expected['source_support_pins'] and all(sha((root/n).read_bytes())==v for n,v in source_pins.items())
# Exact original resource roster, no edit to the build hook or resource list.
roster=[];t=ast.parse((root/'hepta/hia_agent_contract.py').read_bytes());names=('DISCOVERY_FILES','NATIVE_SOURCE_FILES','SOURCE_BUILD_FILES','COMPILER_BUILD_FILES','SCALAR_LEAF_BUILD_FILES','PUBLICATION_BUILD_FILES','BACKEND_BUILD_FILES','EMITTER_BUILD_FILES','BYTE_WRAPPER_BUILD_FILES','MACHINE_OBJECT_BUILD_FILES','EXECUTION_OBSERVATION_BUILD_FILES','CONTINUATION_BUILD_FILES','OBJECT_VALIDATION_FILES')
for name in names:
 nodes=[x for x in t.body if isinstance(x,ast.Assign) and any(isinstance(v,ast.Name) and v.id==name for v in x.targets)];assert len(nodes)==1;roster.extend('docs/'+x if name=='DISCOVERY_FILES' else x for x in ast.literal_eval(nodes[0].value))
assert len(roster)==len(set(roster))==205
pd=tomllib.loads((root/'pyproject.toml').read_text())['tool']['setuptools']['package-data']['hepta'];assert len(pd)==len(set(pd))==42 and pd==expected['exact_direct_resource_paths']
selected=['docs/HIA_NATIVE_AUTHOR_CANONICAL_AST_API.md', 'docs/HIA_NATIVE_AUTHOR_LAYOUT_API.md', 'docs/HIA_NATIVE_AUTHOR_SEVEN_OWNER_API.md', 'hepta/hia_author_layout.hepta', 'hepta/hia_author_layout_frame.py', 'hepta/hia_author_layout_native.py', 'hepta/hia_original_author_ast_relay.py', 'hepta/hia_original_author_expression_frame.py', 'hepta/hia_original_author_header.hepta', 'hepta/hia_original_author_lexer.hepta', 'hepta/hia_original_author_parser.hepta', 'hepta/hia_original_author_pins.py', 'hepta/hia_original_author_serializer.hepta', 'hepta/hia_original_author_serializer_frame.py', 'hepta/hia_original_author_source_native.py', 'hepta/hia_original_author_statement.hepta', 'hepta/hia_original_author_statement_frame.py', 'tests/__init__.py', 'tests/test_hia_author_canonical_ast.py', 'tests/test_hia_author_layout_native.py', 'tests/test_hia_author_seven_owner_api.py', 'tests/test_hia_original_author_source_native.py', 'tools/HIA_ORIGINAL_AUTHOR_NATIVE_SOURCE_PROFILE.md', 'tools/generate_hia_author_layout.py', 'tools/generate_hia_selfhost.py', 'tools/hia_selfhost_chain_elf.py', 'tools/hia_selfhost_cli.py', 'tools/hia_selfhost_effects.py', 'tools/hia_selfhost_exports.py', 'tools/hia_selfhost_keywords.py', 'tools/hia_selfhost_limits.py', 'tools/hia_selfhost_multi_results.py', 'tools/hia_selfhost_names.py', 'tools/hia_selfhost_owned_elf.py', 'tools/hia_selfhost_returned_loans.py', 'tools/hia_selfhost_signed.py', 'tools/hia_selfhost_traps.py', 'tools/hia_selfhost_word_memory.py', 'tools/qualify_hia_author_canonical_ast_api.py', 'tools/qualify_hia_author_eight_owner_api.py', 'tools/qualify_hia_author_seven_owner_api.py', 'tools/qualify_hia_original_author_source_native.py', 'docs/HIA_NATIVE_AUTHOR_INLINE_BRANCH_API.md', 'docs/HIA_NATIVE_ORIGINAL_AUTHOR_SOURCE_LAYOUT_API.md', 'hepta/hia_original_author_source_layout_native.py', 'tests/test_hia_author_inline_branch_api.py', 'tools/qualify_hia_author_inline_branch_api.py', 'tools/qualify_hia_original_author_source_layout_native.py', 'docs/HIA_NATIVE_ORIGINAL_AUTHOR_SOURCE_LAYOUT_BRANCH_API.md', 'tools/qualify_hia_original_author_source_layout_branch_api.py', 'docs/HIA_NATIVE_ORIGINAL_AUTHOR_STATEMENT_ACTION_API.md', 'hepta/hia_author_statement_action.hepta', 'hepta/hia_author_statement_action_frame.py', 'hepta/hia_author_statement_action_native.py', 'hepta/hia_original_author_header_table.py', 'hepta/hia_original_author_source_statement_action_native.py', 'tools/qualify_hia_original_author_source_statement_action_native.py', 'docs/HIA_NATIVE_AUTHOR_RESIDUAL_EXPRESSION_API.md', 'docs/HIA_NATIVE_ORIGINAL_AUTHOR_STATEMENT_RESIDUAL_API.md', 'hepta/hia_author_residual_expression.hepta', 'hepta/hia_author_residual_expression_native.py', 'hepta/hia_original_author_source_statement_residual_native.py', 'tests/test_hia_author_residual_expression_native.py', 'tools/generate_hia_author_residual_expression.py', 'tools/qualify_hia_author_residual_expression_live.py', 'tools/qualify_hia_original_author_source_statement_residual_native.py', 'docs/HIA_NATIVE_AUTHOR_OPERATION_RECORD_API.md', 'docs/HIA_NATIVE_ORIGINAL_AUTHOR_ENVELOPE_AND_OPERATION_JSON_API.md', 'hepta/hia_author_envelope_frame.py', 'hepta/hia_author_envelope_native.py', 'hepta/hia_author_envelope_writer.hepta', 'hepta/hia_author_operation_json.hepta', 'hepta/hia_author_operation_json_native.py', 'hepta/hia_author_operation_record.hepta', 'hepta/hia_author_operation_record_native.py', 'hepta/hia_original_author_source_envelope_native.py', 'tools/qualify_hia_author_operation_record_live.py', 'tools/qualify_hia_original_author_source_envelope_native.py', 'tools/qualify_hia_original_author_source_envelope_verify_bytes.py']+expected['new_selected_developer_paths']
member={};generated={};directories=[]
with tarfile.open(arc,'r:gz') as tar:
 allrows=tar.getmembers();assert len({x.name for x in allrows})==len(allrows);prefix=allrows[0].name.split('/')[0]+'/'
 for m in allrows:
  assert m.name==prefix[:-1] or m.name.startswith(prefix)
  n=m.name.removeprefix(prefix)
  if m.isdir():directories.append(m.name);continue
  assert m.isfile() and n and not n.startswith('/') and '..' not in P(n).parts,(m.name,m.type)
  b=tar.extractfile(m).read();assert len(b)==m.size;rec={'bytes':len(b),'sha256':sha(b),'mode':oct(m.mode)};member[n]=rec
  if (root/n).is_file():assert b==(root/n).read_bytes(),n;rec['checkout_exact']=True
  else:generated[n]=rec
 assert all(n in member and member[n].get('checkout_exact') for n in roster+['hepta/'+n for n in pd]+selected)
 old_member=ref_sdist['member_details']
 assert set(member)-set(old_member)==set(added_developer) and not set(old_member)-set(member)
 changed_members=sorted(n for n in old_member if member[n]['sha256']!=old_member[n]['sha256'])
 assert set(changed_members)==set(expected['expected_sdist_changed_existing_paths']),changed_members
 assert len(member)==expected['expected_sdist_members']
 # Only bounded explicit developer source route; original full validator remains separate.
 developer_author_sdist_present='tools/generate_hia_selfhost.py' in member;assert developer_author_sdist_present;present_support={n for n in source_pins if n in member};assert all(member[n]['sha256']==source_pins[n] for n in present_support);assert len(present_support)==expected['expected_sdist_support_present'] and len(source_pins)-len(present_support)==expected['expected_sdist_support_missing']
 (out/'SDIST-READBACK.json').write_text(json.dumps({'archive':data(arc),'members':len(allrows),'regular':len(member),'checkout_exact':sum(x.get('checkout_exact',False) for x in member.values()),'generated':generated,'all_205_agent_resources_exact':True,'all_42_direct_data_exact':True,'selected_developer_files_exact':selected,'developer_author_generator_present_in_sdist':developer_author_sdist_present,'source_support_present_count':len(present_support),'source_support_missing_count':len(source_pins)-len(present_support),'actual_member_additions':sorted(set(member)-set(old_member)),'actual_changed_existing_members':changed_members,'member_details':member},indent=2,sort_keys=True)+'\n')
run('from-sdist-wheel',[sys.executable,'-B','-m','pip','wheel','--no-index','--no-cache-dir','--no-deps','--no-build-isolation','--wheel-dir',str(w),str(arc)],out,180);wheel,=w.glob('*.whl')
with zipfile.ZipFile(wheel) as z:
 ns=z.namelist();assert len(ns)==len(set(ns)) and z.testzip() is None
 for n in roster:assert z.read('hepta/_data/'+n)==(root/n).read_bytes(),n
 for n in pd:assert z.read('hepta/'+n)==(root/'hepta'/n).read_bytes(),n
 for n in ns:
  if n.startswith('hepta/') and not n.startswith('hepta/_data/') and not n.endswith('/'):
   assert (root/n).is_file() and z.read(n)==(root/n).read_bytes(),n
 wheel_members={n:{'bytes':len(b),'sha256':sha(b)} for n in ns if not n.endswith('/') for b in [z.read(n)]}
 old_wheel=ref_wheel['wheel_members_detail']
 assert set(wheel_members)-set(old_wheel)==set(expected['expected_wheel_added_paths']) and not set(old_wheel)-set(wheel_members)
 changed_wheel=sorted(n for n in old_wheel if wheel_members[n]!=old_wheel[n])
 assert set(changed_wheel)==set(expected['expected_wheel_changed_existing_paths']),changed_wheel
 assert len(wheel_members)==expected['expected_wheel_members'] and not any(n.startswith(('tools/','tests/','examples/')) for n in wheel_members)
 record='hia_core-0.3.0.dist-info/RECORD';record_rows={n:(h,size) for n,h,size in csv.reader(z.read(record).decode().splitlines())};assert set(record_rows)==set(wheel_members)
 for n,(h,size) in record_rows.items():
  if n==record:assert (h,size)==('','')
  else:
   b=z.read(n);assert h=='sha256='+base64.urlsafe_b64encode(hashlib.sha256(b).digest()).decode().rstrip('=') and size==str(len(b))
run('wheel-install',[sys.executable,'-B','-m','pip','install','--no-index','--no-cache-dir','--no-deps','--target',str(inst),str(wheel)],out,120)
for n,rec in wheel_members.items():
 if n.startswith('hepta/'):
  assert data(inst/n)==rec,n
# Exact installed package payload inventory, allowing only generated Python cache files.
actual_hepta={q.relative_to(inst).as_posix() for q in (inst/'hepta').rglob('*') if q.is_file() and not (q.suffix=='.pyc' and '__pycache__' in q.parts)}
expected_hepta={n for n in wheel_members if n.startswith('hepta/')}
assert actual_hepta==expected_hepta,(sorted(actual_hepta-expected_hepta),sorted(expected_hepta-actual_hepta))
for n,rec in wheel_members.items():
 if n.startswith('hia_core-0.3.0.dist-info/') and not n.endswith('/RECORD'):assert data(inst/n)==rec,n
assert all(sha((root/n).read_bytes())==v for n,v in source_pins.items())
report={'status':'ACTUAL_SDIST_TO_WHEEL_RESOURCE_AND_PACKAGE_READBACK_PASS','source_support_sha256':sha((root/'docs/HIA_SELFHOST_CORE_SUPPORT.json').read_bytes()),'source_pins':len(source_pins),'sdist':data(arc),'sdist_regular_members':len(member),'wheel':data(wheel),'wheel_members':len(wheel_members),'all_205_resources':True,'all_42_direct_data':True,'selected_developer_files':selected,'developer_author_generator_present_in_sdist':developer_author_sdist_present,'source_support_present_count':len(present_support),'source_support_missing_count':len(source_pins)-len(present_support),'actual_wheel_additions':sorted(set(wheel_members)-set(old_wheel)),'actual_changed_existing_wheel_members':changed_wheel,'all_wheel_record_hash_sizes_exact':True,'wheel_members_detail':wheel_members,'all_installed_hepta_bytes_exact':True,'exact_installed_noncache_hepta_membership':True,'original_wheel_dist_info_except_installer_record_exact':True,'processes':records,'default_changed':False,'current_cold_admission':False,'whole_native_delivery':False}
(out/'REPORT.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items() if k!='wheel_members_detail'},sort_keys=True))
