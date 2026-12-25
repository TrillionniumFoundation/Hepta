"""Actual W51 selected native typed graph materialization -> fresh fixed HIA final byte output -> existing native renderer.
No historical expected bytes as selected graph or formatting fallback; original full verifier/parser preserved.
"""
from pathlib import Path
import ctypes,gzip,hashlib,json,sys
from unittest.mock import patch
W=Path(__file__).resolve().parent;ROOT=W.parent;R=Path('/tmp/hia-wave41-immutable-byte-author-joint/source')
h=lambda b:hashlib.sha256(b).hexdigest()
assert h((R/'docs/HIA_SELFHOST_CORE_SUPPORT.json').read_bytes())=='dfe477303f0021393d5593e73414b2bc0f0b7652d3490b65738fff1c643ab4bb'
p=ROOT/'hia-wave51-live-transform-materialization-joint-prep/actual-live-proof'
assert h((p/'REPORT.json').read_bytes())=='2a84fa076e36b4bac9f68c81c54385479064c0cb471de07a767f80aa8fb3a27d'
report=json.loads((p/'REPORT.json').read_bytes());assert report['actual_graphs']['after_fold']['sha256']=='9f64aa36469582c5dd8671c5f54d63aee9cd5ce52025a2577914eeeef7b5539e'
assert h((p/'ACTUAL-LIVE-CAPTURE.json.gz').read_bytes())=='b917099f7fb71ec10997ac59f26e5c264c29b3cd2cb92299af331c801cbc7269'
gz=(p/'ACTUAL-FINAL-CORE.json.gz').read_bytes();assert h(gz)=='86d8ad7b889f2c0d8f14f38586721d499cda99e23c2214fc159e513af8ed1471'
raw=gzip.decompress(gz);assert len(raw)==1170914 and h(raw)==report['actual_graphs']['after_fold']['sha256']
helper=ROOT/'hia-wave47-live-postfold-native-final-prep/live_postfold.py';assert h(helper.read_bytes())=='2c8dfd6ad960f7ae399afd0cb149e47e166751452ee94775d524443500c7ef7c'
sys.path[:0]=[str(R),str(helper.parent)]
from hepta.hia_program import verify_program
from hepta import hia_agent_assembly as assembly
from hepta.hia_assembly_renderer_native import installed_renderer,SOURCE
from live_postfold import _emit_live
verified=verify_program(raw);assert verified.canonical_bytes==raw
out=W/'actual-output';out.mkdir(exist_ok=False)
# Current native selected typed graph from W51, not the prior expected graph.
folded=json.loads(raw)
actual,receipt=_emit_live(folded,out);assert actual==raw and h(actual)==verified.sha256
base=ROOT/'hia-recovered-common-cli-1225/renderer';manifest=base/'manifest.json';image=base/'assembly-renderer.image.bin'
assert h(manifest.read_bytes())=='15ff791a65268dbf6baa9ba3aacaa65c1db6e09a617fea344c05a6c3b7a96df9' and h(image.read_bytes())=='dc261f17f069b601fc0a4a70db21af641fdc193d8cabbffa571dda5661c88e90' and h(SOURCE.read_bytes())=='53ad69161318e508b2333947b459e1d7b3ce7675a2593e42c0f506a778fbb89e'
renderer=installed_renderer(str(manifest));assert renderer.image_sha256==h(image.read_bytes()) and renderer.admitted_source_sha256==h(SOURCE.read_bytes());assert h(ctypes.string_at(renderer._image_address,renderer._image_size))==h(image.read_bytes())
with patch.object(assembly,'_render_assembly_document',side_effect=AssertionError('host renderer entered')) as sentinel:
 asm=renderer.render(verify_program(actual).canonical_bytes);assert sentinel.call_count==0
expected=gzip.decompress((ROOT/'hia-wave37-native-recomposed-core-downstream-proof/FINAL-AUTHOR.hepta.gz').read_bytes())
assert asm==expected and h(asm)=='30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35'
assert assembly.assemble_program(asm).canonical_bytes==actual and verify_program(assembly.assemble_program(asm).canonical_bytes).canonical_bytes==actual
assert h(ctypes.string_at(renderer._image_address,renderer._image_size))==h(image.read_bytes())
(out/'ACTUAL-COMPLETE-CORE.json.gz').write_bytes(gzip.compress(actual,compresslevel=9,mtime=0));(out/'ACTUAL-ASSEMBLY.hepta.gz').write_bytes(gzip.compress(asm,compresslevel=9,mtime=0))
result={'status':'ACTUAL_SELECTED_NATIVE_TYPED_GRAPH_TO_FRESH_NATIVE_FINAL_CORE_AND_ASSEMBLY','source_tree':'6e8abc278df6a687f5867f3125dba4bfe66153e5','source_support_sha256':'dfe477303f0021393d5593e73414b2bc0f0b7652d3490b65738fff1c643ab4bb','actual_typed_graph_source_report_sha256':h((p/'REPORT.json').read_bytes()),'actual_typed_graph_input_sha256':h(raw),'actual_typed_graph_input_gzip_sha256':h(gz),'actual_final_native_core_bytes':len(actual),'actual_final_native_core_sha256':h(actual),'actual_assembly_bytes':len(asm),'actual_assembly_sha256':h(asm),'actual_native_formatter_receipt':receipt,'original_full_verifier_parser_exact':True,'host_renderer_sentinel_calls':sentinel.call_count,'prior_expected_bytes_used_as_output':False,'runtime_execution':False,'default_changed':False,'current_cold_admission':False,'whole_native_delivery':False}
(W/'REPORT.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n');print(json.dumps({k:v for k,v in result.items() if k!='actual_native_formatter_receipt'},sort_keys=True))
