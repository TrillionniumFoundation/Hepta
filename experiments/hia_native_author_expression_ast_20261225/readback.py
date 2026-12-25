import gzip,hashlib,json,struct
from pathlib import Path
d=Path(__file__).parent
sha=lambda b:hashlib.sha256(b).hexdigest()
r=[];raw=[];can=[]
for v in ('312','314'):
 p=d/f'actual{v}'
 b=gzip.decompress((p/'REPORT.json.gz').read_bytes()); c=gzip.decompress((p/'canonical-module.json.gz').read_bytes())
 t=json.loads(b); meta=json.loads((p/'runtime.json').read_text()); assert meta['raw_report_sha256']==sha(b)
 assert sha(b)=='81d205148085f32219c09833eb13d42f7982ea4c240e7cc4f36b4e3d51e7f7d7'
 assert sha(c)==t['full_native_reconstructed_canonical_module_sha256']=='f9d7a8839e586479ed6bf9bcad43966d00c787e9c12691c0bf7c4ed54f150bf6'
 assert len(c)==3703519
 r.append(t);raw.append(b);can.append(c)
assert raw[0]==raw[1] and can[0]==can[1]
t=r[0]; pos=t['actual_expression_records']; neg=t['actual_raw_refusals']; assert len(pos)==2804 and len(neg)==40
assert sum(x['native_nodes'] for x in pos[:2782])==15575
for x in pos:
 p=bytes.fromhex(x['packet_hex']); o=bytes.fromhex(x['actual_output_hex'])
 assert sha(p)==x['packet_sha256'] and sha(o)==x['actual_output_sha256'] and x['input_and_guards_unchanged']
 count=struct.unpack_from('<Q',o,8)[0];assert count==x['native_nodes'] and len(o)==64+256*count
 assert x['workspace_sha256']==sha(b'\x6b'*16)
for x in neg:
 assert sha(bytes.fromhex(x['packet_hex']))==x['packet_sha256'] and x['input_and_guards_unchanged'] and x['status']==0xfffffffd
 assert x['workspace_sha256']==sha(b'\x6b'*x['workspace']) and x['output_sha256']==sha(b'\xa5'*x['capacity'])
assert (d/'built/first.image.bin').read_bytes()==(d/'built/repeat.image.bin').read_bytes()
assert sha((d/'built/first.image.bin').read_bytes())==t['native_expr_image_sha256']
assert sha((d/'expression-ast.hepta').read_bytes())==t['native_expr_source_sha256']
report={'status':'PASS_INDEPENDENT_ACTUAL_RAW_READBACK','raw_report_sha256':sha(raw[0]),'raw_report_bytes':len(raw[0]),'canonical_module_sha256':sha(can[0]),'both_actual_runtime_raw_equal':True,'positive_records':len(pos),'negative_records':len(neg),'original_ast_nodes':15575,'original_native_serializer_chunks':len(t['actual_full_module_serializer_chunks']),'actual_gzip':{v:{s:sha((d/f'actual{v}'/s).read_bytes()) for s in ('REPORT.json.gz','canonical-module.json.gz')} for v in ('312','314')},'unchanged_full_refusal_canaries':True}
print(json.dumps(report,sort_keys=True,indent=2))
