"""Closed original-final Core -> existing exact native presentation image -> original full reference parser.
No generated target execution, no public/default selection, no new renderer or compiler ABI.
"""
from pathlib import Path
import ctypes,gzip,hashlib,json,sys
from unittest.mock import patch
W=Path(__file__).resolve().parent;ROOT=W.parent
R=Path('/tmp/hia-wave41-immutable-byte-author-joint/source')
h=lambda b:hashlib.sha256(b).hexdigest()
assert h((R/'docs/HIA_SELFHOST_CORE_SUPPORT.json').read_bytes())=='dfe477303f0021393d5593e73414b2bc0f0b7652d3490b65738fff1c643ab4bb'
prior=ROOT/'hia-wave37-native-recomposed-core-downstream-proof'
core=gzip.decompress((prior/'FINAL-CORE.json.gz').read_bytes());expected=gzip.decompress((prior/'FINAL-AUTHOR.hepta.gz').read_bytes())
assert len(core)==1170914 and h(core)=='9f64aa36469582c5dd8671c5f54d63aee9cd5ce52025a2577914eeeef7b5539e'
assert len(expected)==468872 and h(expected)=='30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35'
base=ROOT/'hia-recovered-common-cli-1225/renderer';manifest=base/'manifest.json';image=base/'assembly-renderer.image.bin';source=R/'examples/hia_bootstrap/assembly_renderer.hepta'
pins={'manifest_sha256':'15ff791a65268dbf6baa9ba3aacaa65c1db6e09a617fea344c05a6c3b7a96df9','image_sha256':'dc261f17f069b601fc0a4a70db21af641fdc193d8cabbffa571dda5661c88e90','source_sha256':'53ad69161318e508b2333947b459e1d7b3ce7675a2593e42c0f506a778fbb89e','historical_build_report_sha256':'8a5b91fbeb54b16b297ffa0fbfe3743d890c61d50235eb4b21eca112affeefd8'}
assert h(manifest.read_bytes())==pins['manifest_sha256'] and h(image.read_bytes())==pins['image_sha256'] and h(source.read_bytes())==pins['source_sha256'] and h((base/'build.json').read_bytes())==pins['historical_build_report_sha256']
sys.path.insert(0,str(R))
from hepta.hia_program import verify_program
from hepta import hia_agent_assembly as assembly
from hepta.hia_assembly_renderer_native import installed_renderer,SOURCE
assert SOURCE.resolve()==source.resolve()
checked=verify_program(core);assert checked.canonical_bytes==core
renderer=installed_renderer(str(manifest));assert renderer.image_sha256==pins['image_sha256'] and renderer.admitted_source_sha256==pins['source_sha256'];assert renderer._image_size==221255
assert h(ctypes.string_at(renderer._image_address,renderer._image_size))==pins['image_sha256']
controls=[]
def refuse(name,wire,kwargs):
 try:renderer.render(wire,**kwargs)
 except (ValueError,OverflowError) as e:controls.append({'name':name,'input_sha256':h(wire),'input_bytes':len(wire),'limits':kwargs,'type':type(e).__name__,'message':str(e)})
 else:raise AssertionError('unexpected native formatting success: '+name)
with patch.object(assembly,'_render_assembly_document',side_effect=AssertionError('host renderer entered')) as sentinel:
 actual=renderer.render(checked.canonical_bytes);again=renderer.render(checked.canonical_bytes);assert actual==again==expected
 # Existing pure formatting ABI controls, not claimed to be full semantic admission.
 refuse('truncated-final-wire',core[:-1],{})
 refuse('invalid-utf8',b'\xff',{})
 refuse('duplicate-key',b'{"schema":"hepta.hia.program.v9","schema":"hepta.hia.program.v9"}',{})
 refuse('node-budget-one',core,{'max_nodes':1})
 refuse('depth-budget-zero',core,{'max_depth':0})
 refuse('unknown-format-root',b'{}',{})
 assert sentinel.call_count==0
assert assembly.assemble_program(actual).canonical_bytes==checked.canonical_bytes
assert verify_program(assembly.assemble_program(actual).canonical_bytes).canonical_bytes==core
assert h(ctypes.string_at(renderer._image_address,renderer._image_size))==pins['image_sha256']
assert h(manifest.read_bytes())==pins['manifest_sha256'] and h(image.read_bytes())==pins['image_sha256'] and h(source.read_bytes())==pins['source_sha256']
(W/'ACTUAL-FINAL-AUTHOR.hepta.gz').write_bytes(gzip.compress(actual,compresslevel=9,mtime=0))
report={'status':'ACTUAL_EXISTING_NATIVE_RENDERER_ORIGINAL_FINAL_AUTHOR_BYTES_EXACT','source_tree':'6e8abc278df6a687f5867f3125dba4bfe66153e5','source_support_sha256':'dfe477303f0021393d5593e73414b2bc0f0b7652d3490b65738fff1c643ab4bb','prior_final_core_pr':2229,'historical_compiler_sha256':json.loads(manifest.read_bytes())['compiler_sha256'],'pinned_renderer':pins,'actual_loaded_image_bytes':renderer._image_size,'actual_loaded_image_before_after_exact':True,'actual_input_core_bytes':len(core),'actual_input_core_sha256':h(core),'actual_output_assembly_bytes':len(actual),'actual_output_assembly_sha256':h(actual),'two_actual_renders_byte_exact':True,'original_full_verifier_before_and_after':True,'original_assembly_parser_roundtrip_exact':True,'host_renderer_sentinel_calls':sentinel.call_count,'native_format_refusals':controls,'default_changed':False,'new_current_cold':False,'runtime_execution':False,'whole_native_delivery':False}
(W/'REPORT.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n');print(json.dumps(report,sort_keys=True))
