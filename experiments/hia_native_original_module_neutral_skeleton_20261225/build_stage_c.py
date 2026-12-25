"""Future two actual independent original historical #2017 B3 development builds.
Requires source passed static lowering. Original current-cold/admission never inferred.
"""
from pathlib import Path
import json,hashlib,sys
W=Path(__file__).resolve().parent;sha=lambda b:hashlib.sha256(b).hexdigest()
COLD='17173c2544d901332146b3fa52a4b83faa1ff711cd251423491e94298bf4656f';B3='b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96'
def go():
 if not __debug__:raise SystemExit('active checks required')
 p=Path(sys.argv[1]).resolve();assert p.name=='REVIEWED-BUILD-PREREG.json';f=json.loads(p.read_bytes());assert f['status']=='EXACT_REVIEWED_STAGE_C_BUILD_NOT_STARTED' and sha(Path(__file__).read_bytes())==f['build_script_sha256']
 r=Path(f['historical_source_root']).resolve();cbp=Path(f['historical_B3']).resolve();crp=Path(f['historical_original_outer']).resolve();assert sha((r/'docs/HIA_SELFHOST_CORE_SUPPORT.json').read_bytes())=='6fda67dc69d21cbe03bb539db627e8d41137610411a029ef6efff4cfd375c50a'
 cb=cbp.read_bytes();cr=crp.read_bytes();assert sha(cb)==B3 and sha(cr)==COLD
 lower=Path(sys.argv[2]).resolve();srcp=lower/'topology.hepta';src=srcp.read_bytes();lr=json.loads((lower/'LOWERING.json').read_bytes());assert lr['status']=='ACTUAL_HOSTED_LOWERING_IN_ORIGINAL_STATIC_CAPS' and lr['reviewed_prereg_sha256']==sha(p.read_bytes()) and lr['source_sha256']==sha(src) and lr['dsl_sha256']==f['dsl_sha256']
 sys.path.insert(0,str(r))
 from tools.qualify_hia_selfhost import compile_stage
 from tools.build_hia_json_preflight import admit_cold_build
 from tools.hia_selfhost_contract import validate_contract
 from hepta.hia_agent_assembly import assemble_program
 core=assemble_program(src);assert core.sha256==lr['core_sha256']
 original=admit_cold_build(cb,cr);contract=validate_contract(r);assert len(original)==5418 and sha(src) not in original.values()
 out=Path(sys.argv[3]).resolve();assert not out.exists();out.mkdir()
 # No alternate emitter, no cap/owner/profile changes. Original compile_stage
 # checks observed source/input/image/forbidden module and ABI status.
 first,a=compile_stage(out,'first',cbp,src);second,b=compile_stage(out,'repeat',cbp,src)
 im=first.read_bytes();assert im==second.read_bytes() and SHA_EQ(im,a,b)
 assert validate_contract(r)==contract and admit_cold_build(cbp.read_bytes(),crp.read_bytes())==original and cbp.read_bytes()==cb and crp.read_bytes()==cr and srcp.read_bytes()==src
 report=dict(status='PASS_TWO_ORIGINAL_HISTORICAL_B3_DEVELOPMENT_BUILDS',historical_2017_head='ce21ea3563628dc4388d56e6217e59b0d09ebbd9',historical_cold_sha256=COLD,historical_B3_sha256=B3,actual_matching_historical_admission=True,historical_source_manifest_members=len(original),new_source_absent_historical_cold=True,development_only=True,matching_current_cold=False,source_sha256=sha(src),core_sha256=core.sha256,actual_image_sha256=sha(im),actual_image_bytes=len(im),actual_lowering_report_sha256=sha((lower/'LOWERING.json').read_bytes()),first_receipt={k:v for k,v in a.items()if k!='produced_image'},repeat_receipt={k:v for k,v in b.items()if k!='produced_image'})
 (out/'BUILD.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n');print('PASS',sha(im),len(im))
def SHA_EQ(im,a,b):return sha(im)==a['produced_sha256']==b['produced_sha256']
if __name__=='__main__':go()
