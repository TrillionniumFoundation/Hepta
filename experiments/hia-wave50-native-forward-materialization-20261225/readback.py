import base64,gzip,hashlib,json,sys
from pathlib import Path
from generate import OUT
import struct
H=lambda x:hashlib.sha256(x).hexdigest()
D=Path(__file__).resolve().parent;A=D/'actual-proof'
c=json.loads(gzip.decompress((D/'CORPUS.json.gz').read_bytes()));k=json.loads(gzip.decompress((D/'CONTROLS.json.gz').read_bytes()))
r=json.loads((A/'REPORT.json').read_bytes());raw=gzip.decompress((A/'ROWS.json.gz').read_bytes());cr=gzip.decompress((A/'CONTROLS.json.gz').read_bytes());n=gzip.decompress((A/'NATIVE-RECORDS.bin.gz').read_bytes())
assert H(raw)==r['actual_rows_raw_sha256'] and H(cr)==r['actual_controls_raw_sha256'] and H(n)==r['native_records_sha256']
pos=ni=no=ne=0
for a,b in zip(c['rows'],json.loads(raw),strict=True):
 p=base64.b64decode(a['packet'],validate=True);e=base64.b64decode(a['expected'],validate=True);actual=n[pos:pos+len(e)]
 assert a['function']==b['function']
 assert b['native_offset']==pos and H(p)==a['packet_sha256']==b['packet_sha256'] and actual==e and H(actual)==a['expected_sha256']==b['actual_output_sha256']
 assert b['actual_status']==len(actual) and b['all_guards_input_workspace_tail_exact']
 assert H(actual+bytes([b['output_fill']])*(b['output_capacity']-len(actual)))==b['actual_full_output_sha256']
 assert H(bytes([b['workspace_fill']])*b['workspace_capacity'])==b['actual_workspace_sha256']
 m,ver,f,i,o,t,entry,res=struct.unpack_from('<8Q',actual);assert m==OUT and ver==1 and res==0;ni+=i;no+=o;ne+=t;pos+=len(actual)
assert pos==len(n)==213376 and (ni,no,ne)==(1777,1520,1796)
for a,b in zip(k['rows'],json.loads(cr),strict=True):
 p=base64.b64decode(a['packet'],validate=True);e=base64.b64decode(a['expected'],validate=True)
 assert a['name']==b['name'] and H(p)==b['packet_sha256'] and H(e)==b['actual_output_sha256'] and b['actual_status']==a['status']
 assert H(e+bytes([b['output_fill']])*(b['output_capacity']-len(e)))==b['actual_full_output_sha256'] and H(bytes([b['workspace_fill']])*b['workspace_capacity'])==b['actual_workspace_sha256']
 assert b['all_guards_input_workspace_tail_exact']
i=(A/'first.image.bin').read_bytes();assert i==(A/'second.image.bin').read_bytes() and H(i)==r['image_sha256']
for s in ('first','second'):
 q=json.loads((A/(s+'.receipt.json')).read_bytes());assert q['produced_sha256']==H(i) and H((A/(s+'.output.bin')).read_bytes())==q['output_sha256']
g=gzip.decompress((A/'ACTUAL-RECOMPOSED-CORE.json.gz').read_bytes());assert H(g)==c['after_graph_sha256']==r['actual_after_forwarding_core_sha256']
out={'actual_native_records_all_independently_read_back_exact':True,'actual_native_records_sha256':H(n),'actual_original_rows':len(c['rows']),'actual_original_input_blocks':ni,'actual_original_output_blocks':no,'actual_retained_edges':ne,'actual_controls_exact':len(k['rows']),'two_actual_original_build_artifacts_exact':True,'actual_after_forwarding_core_sha256':H(g),'actual_report_sha256':H((A/'REPORT.json').read_bytes()),'raw_receipt_hashes_verified':True,'scope':'fixed historical forwarding decision materialization; not live integration or current admission'}
(A/'INDEPENDENT-READBACK.json').write_text(json.dumps(out,sort_keys=True,indent=2)+'\n');print(json.dumps(out,sort_keys=True))
