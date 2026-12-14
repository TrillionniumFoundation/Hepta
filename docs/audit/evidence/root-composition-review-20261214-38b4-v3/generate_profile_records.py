from pathlib import Path
import hashlib,json,subprocess,sys,time
ROOT=Path(__file__).resolve().parent
AUTHORS=ROOT.parent/'hepta-agent-profile-narrow-38b4-ast-v1/source/tools'
EXPECTED={'tools/generate_hia_agent_native_contract.py':'7aec6f690beb241a55370f63dc16bc3cf34f2e93','tools/generate_hia_agent_native_contract_c703.py':'35e1edc72fa137906f29266f3474cb60ae0bfbf1','tools/generate_hia_agent_native_contract_extended.py':'13c087170b6fb04398bfa46b0aa089cb1ebe57c0','tools/hia_retained_proof_method.py':'80bffadbd695e81604db6b182aaba2ac3c7488ab','docs/HIA_AGENT_NATIVE_RUNTIME_CONTRACT.md':'2001e06d67e2df68ab20ef17bdfba25d4a9573df'}
def pin(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
inputs={}
for rel,expected in EXPECTED.items():
 name=Path(rel).name;p=(AUTHORS/name) if name.startswith('generate_') else ROOT/'catalog-inputs'/name
 b=p.read_bytes();assert pin(b)['git_blob']==expected,rel;inputs[rel]=b
out=ROOT/'normal-catalog-generation-v1';out.mkdir(exist_ok=False);records=[]
for profile in ('native-c703-v1','agent-extended-v1'):
 work=out/profile;work.mkdir()
 for rel,b in inputs.items():
  target=work/rel;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(b)
 cmd=[sys.executable,'-B','-m','tools.generate_hia_agent_native_contract','--contract-profile',profile]
 start=time.monotonic();r=subprocess.run(cmd,cwd=work,capture_output=True,timeout=60)
 (work/'stdout.log').write_bytes(r.stdout);(work/'stderr.log').write_bytes(r.stderr)
 assert r.returncode==0,r.stderr.decode()
 assert all((work/p).read_bytes()==b for p,b in inputs.items())
 outputs={}
 for name in ('HIA_AGENT_NATIVE_TOOL_CATALOG.json','HIA_AGENT_NATIVE_CONTRACT_SCHEMA_CHECK.json','HIA_AGENT_NATIVE_CONTRACT_PROFILE.json'):
  outputs['docs/'+name]=pin((work/'docs'/name).read_bytes())
 data=json.loads((work/'docs/HIA_AGENT_NATIVE_CONTRACT_PROFILE.json').read_bytes());assert data['profile']==profile
 report=json.loads((work/'docs/HIA_AGENT_NATIVE_CONTRACT_SCHEMA_CHECK.json').read_bytes());assert report['runtime_catalog_check']['status']=='not_run'
 record={'profile':profile,'argv':cmd,'returncode':r.returncode,'elapsed_seconds':time.monotonic()-start,'inputs':{p:pin(b) for p,b in inputs.items()},'outputs':outputs,'schema_check_count':report['check_count'],'claims':report['claims'],'runtime_catalog_check':report['runtime_catalog_check'],'source_unchanged':True,'stdout':pin(r.stdout),'stderr':pin(r.stderr)}
 records.append(record);print(json.dumps(record),flush=True)
result={'schema':'hepta.audit.normal-profile-record-generation.v1','source_candidate':'3a5230d33cb4dc780295ab7aaa96a70bb38f2cbf','authoring_only_directory':True,'records':records,'full_source_composition_captured':False,'whole_release_qualified':False,'product_implementation_executed':False,'normal_author_and_design_schema_checks_executed':True,'future_full_composition_generation_still_required':True}
(out/'RESULT.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
