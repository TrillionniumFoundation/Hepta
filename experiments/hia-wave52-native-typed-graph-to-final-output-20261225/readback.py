"""Independent actual fresh formatting row readback and exact #2267 reference custody."""
from pathlib import Path
import gzip,json,hashlib,sys,collections
W=Path(__file__).resolve().parent;ROOT=W.parent;R=Path('/tmp/hia-wave41-immutable-byte-author-joint/source');sys.path.insert(0,str(R))
from hepta.hia_program import verify_program
from hepta.hia_agent_assembly import assemble_program
h=lambda b:hashlib.sha256(b).hexdigest()
o=W/'actual-output';prior=ROOT/'hia-wave47-live-postfold-native-final-prep/actual-overlay312'
z=(o/'POSTFOLD-ROWS.json.gz').read_bytes();c=(o/'POSTFOLD-CONTROLS.json.gz').read_bytes()
assert z==(prior/'POSTFOLD-ROWS.json.gz').read_bytes() and h(z)=='ab9eed1bbd09517c8ec750796b12f54d3e5335d2638b15a3674ffdb632a0a34b'
assert c==(prior/'POSTFOLD-CONTROLS.json.gz').read_bytes() and h(c)=='531456818898329a04eba274c6e32279201c701565fcafb413ff385d148ad9ab'
rows=json.loads(gzip.decompress(z));offset=0;counts=collections.Counter();sizes=collections.Counter();parts=[]
for r in rows:
 p,b=bytes.fromhex(r['packet_hex']),bytes.fromhex(r['actual_output_hex']);role=r['role'];assert h(p)==r['packet_sha256'] and h(b)==r['actual_output_sha256'] and len(b)==r['actual_output_bytes']==r['actual_status']>0 and r['all_guards_input_workspace_tail_exact']
 assert r['raw_offset']==offset and r['owner_concat_offset']==sizes[role] and r['owner_row']==counts[role]
 assert h(b+bytes([r['output_fill']])*(r['output_capacity']-len(b)))==r['actual_full_output_sha256']
 assert h(bytes([r['workspace_fill']])*r['workspace_capacity'])==r['actual_workspace_sha256']
 parts.append(b);offset+=len(b);sizes[role]+=len(b);counts[role]+=1
actual=b''.join(parts);gz=(o/'ACTUAL-COMPLETE-CORE.json.gz').read_bytes();asmz=(o/'ACTUAL-ASSEMBLY.hepta.gz').read_bytes();assert len(rows)==21033 and sizes=={'fbt':380073,'fop':725603,'fen':65238} and counts=={'fbt':1520,'fop':8057,'fen':11456}
assert gzip.decompress(gz)==actual and len(actual)==1170914 and verify_program(actual).canonical_bytes==actual
asm=gzip.decompress(asmz);assert assemble_program(asm).canonical_bytes==actual
assert gz==(prior/'ACTUAL-FINAL-CORE.json.gz').read_bytes() and asmz==(prior/'ACTUAL-FINAL-AUTHOR.hepta.gz').read_bytes()
s={'status':'INDEPENDENT_NATIVE_TYPED_GRAPH_FINAL_FORMAT_READBACK_EXACT','actual_live_fragments':len(rows),'actual_fragment_counts':counts,'actual_fragment_bytes':sizes,'actual_rows_gzip_sha256':h(z),'actual_controls_gzip_sha256':h(c),'actual_prior_2267_exact':True,'actual_native_final_core_sha256':h(actual),'actual_native_assembly_sha256':h(asm),'all_actual_packet_output_guard_extent_and_tail_sha_exact':True,'all_actual_raw_offsets_exact':True,'original_full_verifier_parser_exact':True,'current_cold_admission':False,'default_changed':False}
(W/'INDEPENDENT-READBACK.json').write_text(json.dumps(s,sort_keys=True,indent=2)+'\n');print(json.dumps(s,sort_keys=True))
