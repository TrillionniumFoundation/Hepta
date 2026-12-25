"""Independent raw-key and original Builder full trace readback (no native calls)."""
if not __debug__:raise SystemExit('qualification requires active assertions')
import gzip,hashlib,json,struct,sys
from pathlib import Path
from unittest.mock import patch
R,D,PRIOR=map(lambda x:Path(x).resolve(),sys.argv[1:4]);sys.path.insert(0,str(R))
from tools import generate_hia_selfhost as gen
from tools.hia_selfhost_contract import validate_contract
from hepta.hia_agent_assembly import render_assembly
from schema import Relay,slot,OP_NAMES,TYPES,MAGIC,ROW
from fixtures import builder_node,controls
sha=lambda b:hashlib.sha256(b).hexdigest();raw=gzip.decompress((D/'REPORT.json.gz').read_bytes());r=json.loads(raw);contract=validate_contract(R);assert sha((R/'docs/HIA_SELFHOST_CORE_SUPPORT.json').read_bytes())==r['build']['current_support_sha256']
assert sha((D/'built/first.image.bin').read_bytes())==r['build']['actual_image_sha256'] and (D/'built/first.image.bin').read_bytes()==(D/'built/repeat.image.bin').read_bytes()
# Independent original dictionary semantics from raw fields; no eligibility or
# digest precomputation used by the selected engine. Exact original Python numeric
# equality on attrs, bool/int type distinction on c, typed SSA argument order.
total={'int.add.wrap','int.sub.wrap','int.mul.wrap','bit.and','bit.or','bit.xor','bit.not','bool.and','bool.or','bool.not','compare.eq','compare.ne','compare.lt','compare.le','compare.gt','compare.ge','select'};type_names={v:k for k,v in TYPES.items()}
def key(row):
 kind,block,op,t,argc,ac,ck,sign,val,result,*fields=struct.unpack('<42Q',row);opname=OP_NAMES[op-1];typ=type_names.get(t);args=tuple((a>>8,a&255) for a in fields[:argc]);attrs=[]
 for j in range(ac):
  ident,k,s,v=fields[16+4*j:20+4*j]
  if k==1:vv=-v if s else v
  elif k==2:vv=bool(v)
  elif k==3:vv=('str',v)
  else:vv=None
  attrs.append((ident,vv))
 attrs=tuple(attrs)
 if kind==1:return (block,'c',typ,ck,(-val if sign else val))
 if typ not in TYPES or typ in {'readbuf','mutbuf','buffer','chain'}:return None
 if opname not in total and not (opname=='int.cast' and attrs==((1,('str',1)),)):return None
 return (block,'op',opname,typ,args,attrs)
count=0
for name,events in r['actual_event_rows'].items():
 cache={};relay=Relay()
 for e in events:
  row=bytes.fromhex(e['row_hex']);nextid=e['next_id'];t=struct.unpack_from('<Q',row,24)[0];k=key(row);reuse=int(k is not None and k in cache);result=cache[k] if reuse else nextid if t else 0
  packet=relay.packet(row,nextid);assert sha(packet)==e['frame_sha256']
  actual=bytes.fromhex(e['actual_output_hex']);expected=struct.pack('<4Q',MAGIC,reuse,result,len(relay.history)+1);assert actual==expected and sha(actual)==e['actual_output_sha256'] and e['actual_workspace_sha256']==sha(b'\x6b'*40) and e['reuse']==reuse and e['result_id']==result
  if k is not None and not reuse:cache[k]=result
  relay.record(row,result);count+=1
# Independently reobserve actual original Builder calls and exact raw event ledger.
orig_op=gen.Builder.op;orig_c=gen.Builder.c;positions={}
def prep(b,op,args,t,attrs,v=None,c=False):
 if not hasattr(b,'_rb'):b._rb=Relay()
 row=b._rb.event(b.block['id'],op,args,t,attrs,v,c);nextid=b.serial+1;return row,nextid,b._rb.packet(row,nextid)
def finish(b,row,nextid,packet,result):
 rid=slot(result[0]) if result is not None else 0;reuse=int(rid>0 and b.serial+1==nextid);b._rb.record(row,rid);i=positions.get(b.node.name,0);actual=r['actual_event_rows'][b.node.name][i];assert (row.hex(),nextid,sha(packet),reuse,rid)==(actual['row_hex'],actual['next_id'],actual['frame_sha256'],actual['reuse'],actual['result_id']);positions[b.node.name]=i+1
def op(b,k,args,t=None,**attrs):
 if getattr(b,'_rb_in_c',False):return orig_op(b,k,args,t,**attrs)
 row,n,p=prep(b,k,args,t,attrs);v=orig_op(b,k,args,t,**attrs);finish(b,row,n,p,v);return v
def c(b,v,t='u64'):
 row,n,p=prep(b,'const',[],t,{},v,True);b._rb_in_c=True
 try:result=orig_c(b,v,t)
 finally:b._rb_in_c=False
 finish(b,row,n,p,result);return result
with patch.object(gen.Builder,'op',op),patch.object(gen.Builder,'c',c):
 doc,names=gen.document(compact=False);b=gen.Builder(builder_node(),{},{});controls(b)
assert positions=={k:len(v) for k,v in r['actual_event_rows'].items()}
actual=render_assembly(gen.fold_authoring_constants(gen.compact_authoring_cfg(doc))).encode();assert actual==(R/'examples/hia_bootstrap/selfhost.hepta').read_bytes() and sha(actual)==r['final_author_sha256']
prior=gzip.decompress(PRIOR.read_bytes());assert sha(prior)=='f8d3b506153e93963290c88e9ae3979c54fc4b83aac0050cd1241668ce122b6a';p=json.loads(prior);assert r['native_totality_receipt']==p['direct_ast_receipts'][0] and r['native_totality_queries']==p['totality_receipt']['selected_builder_expression_queries'] and r['native_forwarding_receipt']==p['forward_receipt'] and r['native_fold_receipt']==p['native_fold_receipt']
for n in r['actual_raw_refusals']:assert n['actual_status']==0xfffffffd and n['input_and_guards_unchanged'] and n['output_sha256']==sha(b'\xa5'*n['output_bytes']) and n['workspace_sha256']==sha(b'\x6b'*n['workspace_bytes'])
assert validate_contract(R)==contract
print(json.dumps({'raw_report_sha256':sha(raw),'all_raw_event_decisions_reconstructed':count,'all_original_builder_calls_reobserved':count,'actual_raw_negative_count':len(r['actual_raw_refusals']),'exact_prior_2020_totality_forward_fold_receipts':True,'final_author_sha256':sha(actual),'matching_current_cold':False},sort_keys=True))
