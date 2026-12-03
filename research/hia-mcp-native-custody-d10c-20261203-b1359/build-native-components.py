import pathlib,sys,json,hashlib,stat,time
base=pathlib.Path('/home/qq/HeptaRuntimeTasks/hia-d10c0-mcp-custody-20261203-b1359-v1');root=base/'source';out=base/'fresh-mcp-components'
sys.path.insert(0,str(root))
from tools.hia_cold_compiler import read_cold_build_inputs
from tools.build_hia_json_preflight import build as build_image
from tools.build_hia_agent_read_page import build as build_stdio
from tools.qualify_hia_selfhost_cli import inspect_executable
cold=base/'fresh-cold.json';inputs=read_cold_build_inputs(cold);compiler=inputs.compiler
def pin(path):
 raw=path.read_bytes();return {'path':str(path),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'mode':stat.S_IMODE(path.stat().st_mode)}
rows=[];names=['mcp-request','mcp-reply','mcp-terminal','mcp-negotiation','mcp-connection','mcp-catalog','mcp-uri','read-page','mcp-input-schema','mcp-response-schema','mcp-proof-schema']
profiles={'read-page':'agent-read-page','mcp-input-schema':'agent-schema','mcp-response-schema':'agent-response-schema','mcp-proof-schema':'agent-verify-response-schema'}
for name in names:
 start=time.monotonic_ns();profile=profiles.get(name,name);manifest=build_image(out/(name+'-image'),compiler,cold,candidate=profile)
 target=build_stdio(out/(name+'-stdio'),compiler,cold,manifest,kind=name)
 report_path=target.parent/'build.json';report=json.loads(report_path.read_bytes());manifest_data=json.loads(manifest.read_bytes());image=manifest.parent/manifest_data['image_path']
 assert report['host_authoring_is_native_qualified'] is False and report['whole_native_delivery_qualified'] is False
 elf=inspect_executable(target.read_bytes())
 row={'kind':name,'profile':profile,'elapsed_ns':time.monotonic_ns()-start,'manifest':pin(manifest),'image':pin(image),'executable':pin(target),'report':pin(report_path),'elf':elf,'component_input_custody':report['component_input_custody']}
 rows.append(row);(out/'BUILD_RESULTS.json').write_text(json.dumps(rows,sort_keys=True,indent=2)+'\n')
 print(json.dumps({'kind':name,'elapsed_ns':row['elapsed_ns'],'executable':row['executable'],'source_custody_bound':True}),flush=True)
inputs.unchanged()
result={'source_head':'d10c0bf86a84590871a2382ba9a2068aa6078030','compiler':pin(compiler),'cold_report':pin(cold),'components':len(rows),'all_built':len(rows)==11,'actual_native_compiler_and_packer_executed':True,'original_business_11_tools_executed':False,'whole_native_delivery_qualified':False}
(out/'BUILD_SUMMARY.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n');print(json.dumps(result),flush=True)
