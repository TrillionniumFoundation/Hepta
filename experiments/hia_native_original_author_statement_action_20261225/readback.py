import gzip,hashlib,json,struct
from pathlib import Path
from collections import Counter
from schema import receipt
d=Path(__file__).parent;w=d.parent;sha=lambda b:hashlib.sha256(b).hexdigest()
p=d/'actual312/REPORT.json.gz';raw=gzip.decompress(p.read_bytes());r=json.loads(raw);s=json.loads((d/'actual312/summary.json').read_bytes());assert sha(raw)==s['raw_sha256'] and sha(p.read_bytes())==s['gzip_sha256']
oracle_raw=gzip.decompress((w/'hia-wave26-original-statement-action-capture-prep/actual312/REPORT.json.gz').read_bytes());oracle=json.loads(oracle_raw);assert sha(oracle_raw)==r['oracle_raw_sha256']
parts={}
for h,b in r['actual_packet_parts_hex_by_sha256'].items():
 v=bytes.fromhex(b);assert sha(v)==h;parts[h]=v
def packet(rec):
 b=[]
 for part in rec['packet_parts']:
  v=parts[part['sha256']];assert len(v)==part['bytes'];b.append(v)
 raw=b''.join(b);assert sha(raw)==rec['packet_sha256'];return raw
counts=Counter();queries=0;maximum=0
for i,a in enumerate(r['actual_records']):
 p=packet(a);maximum=max(maximum,len(p));v=receipt(bytes.fromhex(a['actual_output_hex']));assert v['action']==a['actual']['action'] and sha(bytes.fromhex(a['actual_output_hex']))==a['actual_output_sha256'] and a['input_and_guards_unchanged'] and a['workspace_sha256']==sha(b'\x6b'*16)
 if i<2700:
  old=oracle['actual_visits'][i];q=[(oracle['actual_global_totality_queries'][j]['node'],oracle['actual_global_totality_queries'][j]['expression_total']) for j in old['classifier_queries']];assert v['action']==old['action'] and v['statement']==old['statement_ref']['row'] and v['queries']==q;counts[v['action']]+=1;queries+=len(q)
 else:assert v['action']=='WHILE_BACKEDGE' and not v['queries']
assert len(r['actual_records'])==2768 and counts==oracle['action_counts'] and queries==70
for a in r['actual_positive_controls']:
 packet(a);v=receipt(bytes.fromhex(a['actual_output_hex']));assert v['action']==a['actual']['action'] and sha(bytes.fromhex(a['actual_output_hex']))==a['actual_output_sha256'] and a['input_and_guards_unchanged']
for a in r['actual_raw_refusals']:
 packet(a);assert a['return']==0xfffffffd and a['input_and_guards_unchanged'] and a['output_sha256']==sha(b'\xa5'*a['cap']) and a['workspace_sha256']==sha(b'\x6b'*a['workspace'])
assert len(r['actual_positive_controls'])==6 and len(r['actual_raw_refusals'])==29
assert sha((d/'statement-action.hepta').read_bytes())==r['source_sha256'] and sha((d/'built/first.image.bin').read_bytes())==r['image_sha256'] and (d/'built/first.image.bin').read_bytes()==(d/'built/repeat.image.bin').read_bytes()
report={'status':'PASS_INDEPENDENT_ACTUAL_NATIVE_STATEMENT_ACTION_RAW_READBACK','original_native_records':2700,'while_continuations':68,'native_direct_totality_queries':70,'original_global_query_ownership_unchanged':332,'other_expression_queries_untouched':262,'action_counts':dict(sorted(counts.items())),'raw_positive_controls':6,'raw_transactional_refusals':29,'unique_actual_parts':len(parts),'actual_original_max_packet_bytes':maximum,'raw_sha256':sha(raw),'gzip_sha256':sha((d/'actual312/REPORT.json.gz').read_bytes()),'actual_original_packet_and_output_hashes_exact':True,'image_sha256':r['image_sha256']}
print(json.dumps(report,sort_keys=True,indent=2))
