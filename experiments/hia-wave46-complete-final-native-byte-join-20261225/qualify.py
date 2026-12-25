"""Independent exact final-byte join from three actual fixed compiler native leaf result streams.
The prior final graph is only an equality oracle after assembling all observed output bytes.
No current cold, default, runtime execution, or general source production claim.
"""
from pathlib import Path
import argparse,ctypes,gzip,hashlib,json,sys
from unittest.mock import patch
W=Path(__file__).resolve().parent;ROOT=W.parent
p=argparse.ArgumentParser()
for label in ('term-rows','term-fragments','operation-rows','operation-fragments','envelope-rows','envelope-fragments'):
 p.add_argument('--'+label,required=True,type=lambda x:Path(x).resolve())
a=p.parse_args()
h=lambda b:hashlib.sha256(b).hexdigest()
prior=ROOT/'hia-wave37-native-recomposed-core-downstream-proof'
oracle=gzip.decompress((prior/'FINAL-CORE.json.gz').read_bytes())
assert len(oracle)==1170914 and h(oracle)=='9f64aa36469582c5dd8671c5f54d63aee9cd5ce52025a2577914eeeef7b5539e'
expected={'term':(1520,380073),'operation':(8057,725603),'envelope':(11456,65238)}
pins={'term':('89cd2bee72011a1ecb46a476f6f00d05f31cd30fc18a656eb5b4f13b9b489cfc','e4abef21b023cd8690610eb0340670286d7fe4acbc787e8edd45ba18a8dc2cc0','8e9c6d1baa48a87ef10124da2e287d535938c81804f1c77aa59562208248f159','eaf5ef293a5db87fdc4e76636cd8857ee1b0d02e4d85160d4541c4f5e102a347'),'operation':('4e61bb06ff969153013bb760cf527a4e32943db2a92a4ac38bdd0c46f4652267','87cc1f0578769eaa32353097e98cfffa29b531d5a1e843db2db0acfcfaf714c5','89939df729328d15b694ad6006448c06ddb8aec411b0d8fae16148e5fc9da927','01b4b994637d17c3ee066e5c437513941ba1b8af2b445dc2ae8bf64f51918463')}
pins['envelope']=('6371b104618a374bed9ae1980cc5e48cbe39fec793cb01e4dbaa28bde050e2f2','a05e988a4858c7fc132c4c9171fcf9041f732f91a2f77b0471d447b6adea56bc','dbce3f772b4ce00a62f1b3a0f9baf35866ebb575d8ab0f91bd8d17956ad08348','1996113b755a5556b6c50161d3483ba53372dc4aabcab73bef972aadf2c0e395')
part_gzip=(ROOT/'hia-wave44-postfold-envelope-fragment-prep/DISJOINT-PARTITION.json.gz').read_bytes();part_raw=gzip.decompress(part_gzip)
assert h(part_gzip)=='74739005f00e261602572260972a091bba6300f96e114a291abd718e676c78aa' and h(part_raw)=='e618f7bfa2d947587bb70acfec7267e6964f3d7644c586dedcf8bd6f06d6f534'
part=json.loads(part_raw);assert part['original_bytes']==1170914 and part['original_sha256']==h(oracle) and len(part['sequence'])==21033
alias={'term':'fbt','operation':'fop','envelope':'fen'}
pieces=[];reports={}
for role,(count,extent) in expected.items():
 rp=getattr(a,role+'_rows');bp=getattr(a,role+'_fragments')
 rb=rp.read_bytes();nb=bp.read_bytes();rr=gzip.decompress(rb);raw=gzip.decompress(nb);assert role in pins,(role,'actual native evidence must be independently pinned first');assert (h(rb),h(rr),h(nb),h(raw))==pins[role];rows=json.loads(rr);assert isinstance(rows,list)
 # Stable native-output stream must contain actual corpus rows only; synthetic positives are receipt-only.
 actual=[r for r in rows if r.get('owner')=='fen'] if role=='envelope' else [r for r in rows if r['kind']=='actual'];assert len(actual)==count;assert len(raw)==extent
 off=0
 for i,r in enumerate(actual):
  n=r['actual_output_bytes'];origin=r['raw_fragment_offset'];assert type(n) is int and n>0 and type(origin) is int and 0<=origin<=1170914-n
  assert r['actual_status']==n and r['all_guards_input_workspace_tail_exact'] is True
  if role=='envelope':assert r['owner_row']==i and r['native_concat_offset']==off
  b=raw[off:off+n];assert len(b)==n and h(b)==r['actual_output_sha256'];pieces.append((origin,n,role,b,r.get('label'),i,off));off+=n
 assert off==len(raw)
 reports[role]={'actual_native_rows':len(actual),'actual_native_bytes':len(raw),'actual_native_bytes_sha256':h(raw),'actual_rows_raw_sha256':h(gzip.decompress(rp.read_bytes())),'actual_rows_gzip_sha256':h(rp.read_bytes()),'actual_native_gzip_sha256':h(bp.read_bytes())}
# Exact disjoint coverage: this join never reads oracle slices as output, and refuses any gap/overlap.
pieces.sort(key=lambda x:x[0]);cursor=0;output=[]
assert len(pieces)==len(part['sequence'])==21033
for (origin,n,role,b,label,i,off),row in zip(pieces,part['sequence'],strict=True):
 assert origin==cursor,(role,label,origin,cursor);assert (alias[role],i,off,origin,n,h(b))==(row['owner'],row['owner_row'],row['owner_concat_offset'],row['raw_offset'],row['bytes'],row['sha256']);output.append(b);cursor+=n
assert cursor==1170914
final=b''.join(output);assert final==oracle
R=Path('/tmp/hia-wave41-immutable-byte-author-joint/source')
assert h((R/'docs/HIA_SELFHOST_CORE_SUPPORT.json').read_bytes())=='dfe477303f0021393d5593e73414b2bc0f0b7652d3490b65738fff1c643ab4bb'
sys.path.insert(0,str(R))
from hepta.hia_program import verify_program
from hepta import hia_agent_assembly as assembly
from hepta.hia_assembly_renderer_native import installed_renderer,SOURCE
verified=verify_program(final);assert verified.canonical_bytes==final
base=ROOT/'hia-recovered-common-cli-1225/renderer';manifest=base/'manifest.json';image=base/'assembly-renderer.image.bin'
assert h(manifest.read_bytes())=='15ff791a65268dbf6baa9ba3aacaa65c1db6e09a617fea344c05a6c3b7a96df9' and h(image.read_bytes())=='dc261f17f069b601fc0a4a70db21af641fdc193d8cabbffa571dda5661c88e90' and h(SOURCE.read_bytes())=='53ad69161318e508b2333947b459e1d7b3ce7675a2593e42c0f506a778fbb89e'
renderer=installed_renderer(str(manifest));assert renderer.image_sha256==h(image.read_bytes()) and renderer.admitted_source_sha256==h(SOURCE.read_bytes());assert h(ctypes.string_at(renderer._image_address,renderer._image_size))==h(image.read_bytes())
with patch.object(assembly,'_render_assembly_document',side_effect=AssertionError('unexpected host formatting')) as sentinel:
 result=renderer.render(verified.canonical_bytes)
 assert sentinel.call_count==0
expected_assembly=gzip.decompress((prior/'FINAL-AUTHOR.hepta.gz').read_bytes())
assert len(result)==468872 and result==expected_assembly and h(result)=='30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35'
assert assembly.assemble_program(result).canonical_bytes==verified.canonical_bytes and verify_program(assembly.assemble_program(result).canonical_bytes).canonical_bytes==final
assert h(ctypes.string_at(renderer._image_address,renderer._image_size))==h(image.read_bytes())
(W/'ACTUAL-COMPLETE-NATIVE-FINAL-CORE.json.gz').write_bytes(gzip.compress(final,compresslevel=9,mtime=0));(W/'ACTUAL-NATIVE-FINAL-AUTHOR.hepta.gz').write_bytes(gzip.compress(result,compresslevel=9,mtime=0))
report={'status':'ACTUAL_COMPLETE_POSTFOLD_CLOSED_ORIGINAL_CORE_NATIVE_BYTE_PARTITION_AND_RENDERER','source_tree':'6e8abc278df6a687f5867f3125dba4bfe66153e5','source_support_sha256':'dfe477303f0021393d5593e73414b2bc0f0b7652d3490b65738fff1c643ab4bb','actual_native_leaf_receipts':reports,'actual_fragment_count':len(pieces),'independent_disjoint_partition_raw_sha256':h(part_raw),'all_actual_offsets_extents_per_row_sha_match_partition':True,'actual_gap_count':0,'actual_overlap_count':0,'prior_expected_bytes_used_to_construct_output':False,'actual_complete_native_core_bytes':len(final),'actual_complete_native_core_sha256':h(final),'actual_native_assembly_bytes':len(result),'actual_native_assembly_sha256':h(result),'original_full_verifier_before_and_after':True,'original_parser_roundtrip_exact':True,'host_renderer_sentinel_calls':sentinel.call_count,'actual_loaded_image_before_after_exact':True,'mechanical_host_join_only':True,'postfold_input_graph_host_materialization_removed':False,'native_owned_all_original_final_canonical_format_bytes':True,'whole_native_delivery':False,'runtime_execution':False,'current_cold_admission':False,'default_changed':False}
(W/'REPORT.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n');print(json.dumps(report,sort_keys=True))
