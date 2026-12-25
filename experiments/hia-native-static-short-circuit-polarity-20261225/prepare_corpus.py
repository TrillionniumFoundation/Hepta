"""Source-only deterministic fixture projection; no native execution or compilation."""
from pathlib import Path
import gzip,hashlib,json,struct,collections
ROOT=Path(__file__).resolve().parent.parent;OUT=Path(__file__).resolve().parent
H=lambda b:hashlib.sha256(b).hexdigest()
pack=lambda x:(json.dumps(x,sort_keys=True,separators=(',',':'))+'\n').encode()
mag=lambda x:int.from_bytes(x,'little')
MAG=mag(b'HIABRP01');RES=mag(b'HIAREO02');RESP=mag(b'HIABRO01')
def read(rel,expected):
 p=ROOT/rel;b=p.read_bytes();raw=gzip.decompress(b);assert H(raw)==expected
 return json.loads(raw),{'path':rel,'gzip_sha256':H(b),'raw_sha256':H(raw),'raw_bytes':len(raw)}
orig,p0=read('hia-author-residual-expression-capture-prep/actual312/REPORT.json.gz','cf81bd569273dc92ea36dbc82f4393bcbd00ebdcf19aca78b8c3642239816718')
live,p1=read('hia-author-residual-expression-classifier-prep/live-proof/REPORT.json.gz','f8a61917cb8f84d035b884983a7444f1d1820c26c8fae5c25fe5ac6b57afe268')
replay,p2=read('hia-author-residual-expression-classifier-prep/proof-v2/ROWS.json.gz','0c2e0bb750f56b7d0463caaefc65602545792e96600102e85179327c3d57c8c1')
branch,p3=read('hia-author-inline-branch-prep/live-proof/REPORT.json.gz','e334b0dab3012d5e03909f95b03490b1ff2f23d34f6222a56a52a0287ae3de61')
assert orig['actual_direct_effects']==live['actual_direct_effects']
assert len(orig['actual_expression_visits'])==len(live['actual_expression_visits'])==13410
assert all(({**a,'route':'NATIVE_RESIDUAL'} if a['route']=='HOST_RESIDUAL' else a)==b for a,b in zip(orig['actual_expression_visits'],live['actual_expression_visits'],strict=True))
assert live['prior_capture_raw_sha256']==p0['raw_sha256'] and live['v2_rows_raw_sha256']==p2['raw_sha256']
def num(label,prefix):
 assert label.startswith(prefix) and label==prefix+str(int(label[len(prefix):]));return int(label[len(prefix):])+1
def key(x):return (x['function'],x['statement_row'],x['node'],x['totality_node'])
L={key(x):x for x in live['actual_residual_receipt']['events']}; assert len(L)==9342
Q={key(x['expression_ref']):x for x in replay};assert len(Q)==9342
ev=branch['branch_receipt']['events'];assert len(ev)==1360 and branch['branch_receipt']['condition_or_polarity_decided_by_native'] is False
P={}
for i,(a,b) in enumerate(zip(ev[::2],ev[1::2],strict=True)):
 assert a['side']=='then' and b['side']=='else' and (a['function'],a['source_block'],a['condition'])==(b['function'],b['source_block'],b['condition'])
 P[(a['function'],a['source_block'],a['condition'])]=(i,a,b)
assert len(P)==680
T={(x['function'],x['before']['source'],x['condition']):x for x in branch['original_branch_trace']};assert len(T)==680
F={fn:[x for x in events if x['op']==3] for fn,events in branch['layout_receipt']['events'].items()}
assert sum(map(len,F.values()))==1651
E=orig['actual_direct_effects'];rows=[];counts=collections.Counter();visits=collections.Counter();used=set()
for v in orig['actual_expression_visits']:
 if v.get('bool_policy')!='SHORT_CIRCUIT_CFG':continue
 ref=v['expression_ref'];l=L[key(ref)];q=Q[key(ref)]
 op=v['bool_operator'];typ={'And':6,'Or':7}[op];count=v['operand_count'];visits[op]+=1
 assert 2<=count<=16 and l['action']==q['action']==4 and l['native_return']==q['native_return']==64 and q['visit']==v['coordinate']
 assert l['frame_sha256']==q['frame_sha256'] and l['actual_output_sha256']==q['actual_output_sha256']
 # This is a new test projection from retained actual fields, NOT recovered original output bytes.
 projected=struct.pack('<8Q',RES,2,4,ref['node'],ref['totality_node'],0,typ,count)
 assert H(projected)==l['actual_output_sha256']
 seq=[E[i] for i in v['direct_effects']];tail=0
 for k,x in enumerate(seq):
  if x['kind']!='branch':continue
  tail+=1;a,b=seq[k-2:k];assert a['kind']==b['kind']=='fresh'
  fn=x['function'];calc=a['result']['block'];done=b['result']['block'];cond=x['condition'];src=x['block'];pairkey=(fn,src,cond)
  i,yes,no=P[pairkey];t=T[pairkey];assert pairkey not in used;used.add(pairkey)
  assert (x['then_target'],x['else_target'])==(yes['target'],no['target'])==((calc,done) if op=='And' else (done,calc))
  assert x['result']==t['term'] and x['input_env']==t['env']
  assert yes['next_before']==no['next_before']==x['before']['serial']+1 and yes['block_count_before']==no['block_count_before']==x['before']['block_count']
  typed=[p for name,p in x['input_env'] if p[0]==cond];assert typed and all(p[1]=='bool' for p in typed)
  c,d=num(calc,'b'),num(done,'b');blocks=x['before']['block_count'];nxt=x['before']['serial']+1
  assert 1<=num(src,'b')<c and c+1==d==blocks<=256 and 1<=num(cond,'v')<nxt<=2049
  af,bf=F[fn][c-2],F[fn][d-2];assert af['op']==bf['op']==3
  vals=(MAG,1,num(src,'b'),num(cond,'v'),5,nxt,blocks,c,d,tail,ref['node'],ref['totality_node'])
  frame=struct.pack('<12Q',*vals)+projected
  expected=struct.pack('<8Q',RESP,1,ref['node'],ref['totality_node'],tail,num(cond,'v'),num(yes['target'],'b'),num(no['target'],'b'))
  rows.append({'row':len(rows),'function':fn,'descriptor':ref,'original_visit':v['coordinate'],'original_direct_effect':x['coordinate'],'original_branch_pair':i,'tail_index':tail,'operand_count':count,'operator':op,'condition':cond,'source_block':src,'calc_role':calc,'done_role':done,'expected_then':yes['target'],'expected_else':no['target'],'native_residual_actual_output_sha256':l['actual_output_sha256'],'native_residual_actual_frame_sha256':l['frame_sha256'],'native_residual_replay_visit':q['visit'],'calc_actual_fresh_receipt':af,'done_actual_fresh_receipt':bf,'actual_prior_then_receipt':yes,'actual_prior_else_receipt':no,'original_typed_environment':x['input_env'],'source_frame_hex':frame.hex(),'source_frame_sha256':H(frame),'new_test_projection_only_not_original_raw_receipt':True,'expected_output_hex':expected.hex(),'expected_output_sha256':H(expected)})
  counts[op]+=1
 assert tail==count-1
assert len(rows)==111 and counts=={'And':47,'Or':64} and visits=={'And':42,'Or':40}
# Refusal vectors are new synthetic test data, never passed to a native image here.
sample=bytes.fromhex(rows[0]['source_frame_hex']);v=list(struct.unpack('<20Q',sample));controls=[]
def add(name,frame,expected=0xffffffff,cap=81,work=32):
 controls.append({'name':name,'frame_hex':frame.hex(),'frame_sha256':H(frame),'output_cap':cap,'workspace_bytes':work,'expected_status':expected,'expected_input_output_workspace_unchanged_on_refusal':True})
def mut(name,idx,value):
 a=v[:];a[idx]=value;add(name,struct.pack('<20Q',*a))
for name,idx,value in [('bad-magic',0,0),('bad-version',1,2),('source-zero',2,0),('source-calc',2,v[7]),('condition-zero',3,0),('condition-next',3,v[5]),('condition-nonbool',4,1),('next-overflow',5,2050),('block-limit',6,257),('calc-zero',7,0),('calc-duplicate',7,v[8]),('done-not-last',8,v[7]),('tail-zero',9,0),('tail-at-count',9,v[19]),('node-zero',10,0),('totality-out-of-range',11,24577),('receipt-magic',12,0),('receipt-version',13,1),('eager-action-not-short',14,3),('wrong-node',15,v[15]+1),('wrong-totality',16,v[16]+1),('residual-value-nonzero',17,1),('wrong-bool-operator',18,5),('operand-count-one',19,1),('operand-count-too-large',19,17)]:mut(name,idx,value)
add('truncated-frame',sample[:-1]);add('overlong-frame',sample+b'\0')
add('output-short',sample,0xfffffffe,63);add('output-zero',sample,0xfffffffe,0);add('output-over-cap',sample,0xffffffff,257);add('workspace-over-cap',sample,0xffffffff,81,257)
# Positive permutations: this is a new standalone synthetic frame oracle, not actual original evidence.
def pos(name,a):
 b=struct.pack('<20Q',*a);then,otherwise=(a[7],a[8]) if a[18]==6 else (a[8],a[7]);out=struct.pack('<8Q',RESP,1,a[10],a[11],a[9],a[3],then,otherwise)
 return {'name':name,'frame_hex':b.hex(),'expected_status':64,'expected_output_hex':out.hex(),'expected_output_sha256':H(out)}
positive=[]
for typ in (6,7):
 for tail in (1,15):
  a=v[:];a[2]=1;a[3]=2048;a[4]=5;a[5]=2049;a[6]=256;a[7]=255;a[8]=256;a[9]=tail;a[10]=a[15]=128;a[11]=a[16]=24576;a[18]=typ;a[19]=16
  positive.append(pos(f'operator-{typ}-tail-{tail}-bounds',a))
corpus={'schema':'hepta.hia.author-short-circuit-polarity-source-corpus.v1','status':'SOURCE_ONLY_PROJECTED_FROM_RETAINED_ACTUAL_OBSERVATIONS_NO_NATIVE_EXECUTION','provenance':[p0,p1,p2,p3],'original_branch_pairs':680,'excluded_fixed_statement_pairs':569,'actual_short_branch_pairs':111,'short_expression_visits':82,'operator_pairs':dict(counts),'operator_visits':dict(visits),'source_frame_receipt_note':'New deterministic HIAREO02 field projection matched actual original output digest for each observed visit; raw receipt was not captured in prior logs. Never label projection original receipt. Live qualification must relay fresh actual native output bytes.','actual_rows':rows,'synthetic_positive':positive,'synthetic_refusal':controls}
(OUT/'CORPUS.json').write_bytes(pack(corpus))
print(json.dumps({'rows':len(rows),'positive':len(positive),'refusal':len(controls),'corpus_sha256':H((OUT/'CORPUS.json').read_bytes()),'corpus_bytes':(OUT/'CORPUS.json').stat().st_size}))
