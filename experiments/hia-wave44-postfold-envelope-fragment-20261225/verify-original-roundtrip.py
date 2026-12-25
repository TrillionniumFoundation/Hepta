"""Current verifier/parser original input roundtrip after exact native envelope validation.
Not the three-owner recomposition; that must consume all actual native output bytes.
"""
from pathlib import Path
import gzip,hashlib,json,sys
W=Path(__file__).resolve().parent;R=W.parent/'hia-wave33-operation-envelope-joint/source';D=W/'actual-proof'
H=lambda b:hashlib.sha256(b).hexdigest()
original=gzip.decompress((W.parent/'hia-wave37-native-recomposed-core-downstream-proof/FINAL-CORE.json.gz').read_bytes());report=json.loads((D/'REPORT.json').read_bytes());rr=gzip.decompress((D/'ROWS.json.gz').read_bytes());concat=gzip.decompress((D/'NATIVE-ENVELOPE.bin.gz').read_bytes())
assert H(original)==report['original_final_core_sha256'] and H(rr)==report['actual_rows_raw_sha256'] and H(concat)==report['actual_envelope_concat_sha256']
rows=json.loads(rr);cursor=0
for r in rows:
    a=r['raw_fragment_offset'];b=r['native_concat_offset'];n=r['actual_output_bytes'];assert b==cursor and original[a:a+n]==concat[b:b+n] and H(concat[b:b+n])==r['actual_output_sha256'];cursor+=n
assert cursor==len(concat)==65238 and len(rows)==11456
sys.path.insert(0,str(R));from hepta import hia_program;from hepta.hia_program import verify_program;from hepta.hia_agent_assembly import render_assembly,assemble_program
assert Path(hia_program.__file__).resolve()==(R/'hepta/hia_program.py').resolve()
checked=verify_program(original);assert checked.canonical_bytes==original
asm=render_assembly(json.loads(original)).encode();assert H(asm)=='30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35' and assemble_program(asm).canonical_bytes==original
out={'status':'CURRENT_ORIGINAL_FULL_VERIFIER_PARSER_ROUNDTRIP_AND_ALL_ACTUAL_ENVELOPE_OFFSETS_EXACT','actual_envelope_report_sha256':H((D/'REPORT.json').read_bytes()),'actual_native_envelope_concat_sha256':H(concat),'actual_original_final_core_sha256':H(original),'actual_original_final_author_assembly_sha256':H(asm),'current_source_support_sha256':H((R/'docs/HIA_SELFHOST_CORE_SUPPORT.json').read_bytes()),'verifier_source_sha256':H((R/'hepta/hia_program.py').read_bytes()),'three_owner_final_recomposition_performed':False,'runtime_execution':False,'default_changed':False}
(D/'CURRENT-VERIFIER-READBACK.json').write_text(json.dumps(out,sort_keys=True,indent=2)+'\n');print(json.dumps(out,sort_keys=True))
