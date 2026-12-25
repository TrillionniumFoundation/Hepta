"""Pure data freeze from actual original text observations; no native input execution.
Authentic stage packets' identities are independent witnesses only. Future selected
native stream must feed previous actual native output, never inject expected text.
"""
from pathlib import Path
import gzip,hashlib,json,struct
W=Path(__file__).resolve().parent;D=W/'actual-original-pure-source-first';H=lambda b:hashlib.sha256(b).hexdigest()
rraw=(D/'REPORT.json').read_bytes();assert H(rraw)=='a0af43967fb18bad026ea5f8dc2798e50d6808387c8ccfe19e01c6205aa36537';r=json.loads(rraw)
read=(D/'INDEPENDENT-TRACE-READBACK.json').read_bytes();assert H(read)=='4a6269a58fcbbed340d2792e45feac4f1cf4199d2e83814ff841f790293d471f';witness=json.loads(read)['actual_false']
def shared(name):
 meta=r['actual_raw_template_and_producer_parts'][name];z=(D/name).read_bytes();b=gzip.decompress(z);assert H(z)==meta['gzip_sha256'] and H(b)==meta['raw_sha256'] and len(b)==meta['raw_bytes'];return b
p=json.loads(shared('ACTUAL-PARAMETERS.json.gz'));kw=p['keyword_order'];const=p['numeric_constant_order'];body=shared('ACTUAL-KEYWORD-PRODUCER.bin.gz');templ=shared('RAW-SOURCE-TEMPLATE.bin.gz')
assert len(kw)==103 and len(const)==24 and [v for k,v in kw]==list(range(300,403))
def rec(k,v):
 raw=k.encode('ascii');assert 1<=len(raw)<=32 and b'\0' not in raw and 0<=v<(1<<64);return struct.pack('<2Q32s',v,len(raw),raw)
table=b''.join(rec(k,v)for k,v in kw+const);assert len(table)==6096
meta=r['actual_outputs']['false']['actual_trace'];z=(D/meta['filename']).read_bytes();b=gzip.decompress(z);assert H(z)==meta['gzip_sha256'] and H(b)==meta['raw_sha256'];trace=json.loads(b);states={H(templ):templ}
for x in trace:
 raw=x['text'].encode();assert H(raw)==x['raw_sha256'] and len(raw)==x['raw_bytes'];assert states.setdefault(H(raw),raw)==raw
MAGIC=int.from_bytes(b'HIASTX01','little');CAP=1048576;TEXTCAP=131072;FAIL=0xfffffffd
def packet(stage,prev):
 v=body if stage==0 else b'';assert 0<=stage<173 and len(prev)<=TEXTCAP
 return struct.pack('<16Q',MAGIC,1,stage,len(prev),len(v),103,24,48,len(table),*([0]*7))+table+v+prev
def expected(stage,new,matches):return struct.pack('<8Q',MAGIC,1,stage,stage+1,len(new),matches,int(stage==172),0)+new
rows=[];prev=templ;srcs=[];outs=[]
for stage,row in enumerate(witness['ordered_rule_witness']):
 assert H(prev)==row['input_sha256'];new=states[row['output_sha256']];assert len(new)==row['output_bytes'];b=packet(stage,prev);o=expected(stage,new,row['matches']);srcs.append(b);outs.append(o);rows.append({'stage':stage,'rule_family':row['kind'],'input_previous_text_sha256':H(prev),'input_bytes':len(b),'input_packet_sha256':H(b),'expected_next_text_sha256':H(new),'expected_next_text_bytes':len(new),'expected_matched_occurrences':row['matches'],'expected_native_output_bytes':len(o),'expected_native_output_sha256':H(o)});prev=new
assert len(rows)==173 and H(prev)=='42069a43c4249d7ba114f756f0c4e165d5c289a1d8040f6353ad3da85b1dee71' and sum(x['expected_matched_occurrences'] for x in rows)==709
# Concrete controlled packets by bounded byte edit of authentic packet, all
# output expectations are separately labelled. No actual native execution.
controls=[];seen=set()
def control(label,stage,patches=(),cut=0,extra=b'',capacity=None,positive=False,workspace=16):
 b=bytearray(srcs[stage]);p=[]
 for off,value in patches:
  if type(value)is int:value=struct.pack('<Q',value)
  assert 0<=off<=len(b) and off+len(value)<=len(b);b[off:off+len(value)]=value;p.append([off,value.hex()])
 if cut:del b[-cut:]
 b=bytes(b)+extra;cap=capacity if capacity is not None else len(outs[stage])+17
 trip=(H(b),cap,workspace);assert trip not in seen;seen.add(trip)
 want=outs[stage] if positive else None
 if positive:assert cap>=len(want)
 controls.append({'label':label,'base_stage':stage,'patches':p,'cut':cut,'extra_hex':extra.hex(),'capacity':cap,'workspace':workspace,'packet_bytes':len(b),'packet_sha256':H(b),'positive':positive,'expected_status':len(want)if positive else FAIL,'expected_output_sha256':H(want)if positive else None,'expected_full_output_sha256':H((want+b'\xa5'*(cap-len(want)))if positive else b'\xa5'*cap),'expected_workspace_sha256':H(b'\x6b'*workspace)})
control('bad-magic',0,[(0,0)]);control('bad-version',0,[(8,2)]);control('stage-out-of-domain',0,[(16,173)]);control('text-bound',0,[(24,TEXTCAP+1)]);control('keyword-body-bound',0,[(32,16385)]);control('keyword-count',0,[(40,104)]);control('constant-count',0,[(48,25)]);control('stride',0,[(56,56)]);control('table-extent',0,[(64,6095)]);control('reserved',0,[(72,1)]);control('short-header',0,cut=len(srcs[0])-127);control('short-input',0,cut=1);control('extra-input',0,extra=b'\0');control('wrong-body-on-later-stage',1,[(32,1)]);control('keyword-first-id',0,[(128,301)]);control('keyword-first-length-zero',0,[(136,0)]);control('keyword-first-length-over32',0,[(136,33)]);control('keyword-first-NUL',0,[(144,b'\0')]);control('keyword-first-non-ASCII',0,[(144,b'\xff')]);control('keyword-first-padding',0,[(144+len(kw[0][0]),b'X')]);control('keyword-duplicate-spelling',0,[(128+48+8,struct.pack('<Q',len(kw[0][0]))+kw[0][0].encode().ljust(32,b'\0'))]);co=128+103*48;control('constant-first-key-empty',0,[(co+8,0)]);control('constant-first-key-wrong',0,[(co+16,b'X')]);control('constant-order-swapped-name',0,[(co+8,struct.pack('<Q',len(const[1][0]))+const[1][0].encode().ljust(32,b'\0'))]);control('constant-reserved-padding',0,[(co+16+len(const[0][0]),b'X')]);control('output-short-one',0,capacity=len(outs[0])-1);control('output-over-cap',0,capacity=CAP+1);control('workspace-short',0,workspace=15);control('workspace-long',0,workspace=65)
control('exact-stage0',0,capacity=len(outs[0]),positive=True);control('stage0-one-tail',0,capacity=len(outs[0])+1,positive=True);control('stage0-max-tail',0,capacity=CAP,positive=True);control('stage0-workspace64',0,workspace=64,positive=True)
no=next(x['stage']for x in rows if x['expected_matched_occurrences']==0);control('exact-no-match-stage',no,positive=True);control('exact-keyword-number-stage',1,positive=True);control('exact-private-identifier-pattern',171,positive=True);control('exact-final-private-capability-pattern',172,positive=True)
# No arbitrary pattern/decimal synthetics yet: preserve original fixed scope and
# freeze any additional proposed safe controls after source-level design review.
report={'status':'SOURCE_ONLY_FIXED_NATIVE_STAGE_WITNESSES_AND_CONCRETE_CONTROLS','actual_original_observer_sha256':H(rraw),'actual_original_independent_readback_sha256':H(read),'keyword_constant_table_sha256':H(table),'keyword_constant_table_bytes':len(table),'actual_stage_count':len(rows),'actual_changed_states':len(trace),'total_matches':709,'max_packet_bytes':max(x['input_bytes']for x in rows),'max_output_bytes':max(x['expected_native_output_bytes']for x in rows),'stages':rows,'controls':controls,'native_execution':False,'old_trace_selected_input':False,'legacy_true_unchanged':True}
for name,b in [('AUTHENTIC-KEYWORD-CONSTANT-TABLE.bin',table),('FROZEN-STAGE-WITNESSES.json',json.dumps(report,sort_keys=True,indent=2).encode()+b'\n')]:
 f=W/name;assert not f.exists();f.write_bytes(b);print(name,H(b),len(b))
print('malformed',sum(not x['positive']for x in controls),'positive',sum(x['positive']for x in controls),'max packet',report['max_packet_bytes'],'max output',report['max_output_bytes'])
