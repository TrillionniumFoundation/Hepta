"""Independent bounded offline canonical token and raw native/legacy readback."""
if not __debug__:raise SystemExit('qualification requires active assertions')
import gzip,hashlib,json,struct,sys
from pathlib import Path
D=Path(sys.argv[1]);sha=lambda b:hashlib.sha256(b).hexdigest();runtime_dirs=[D/'actual312',D/'actual314'];summaries=[json.loads((p/'summary.json').read_bytes()) for p in runtime_dirs];raw=lambda p,f:gzip.decompress((p/f).read_bytes());modules=[raw(p,'canonical-module.json.gz') for p in runtime_dirs];new=[raw(p,'canonical-receipt.json.gz') for p in runtime_dirs];old=[raw(p,'original-legacy-receipts.json.gz') for p in runtime_dirs];assert modules[0]==modules[1] and new[0]==new[1] and old[0]!=old[1];assert sha(modules[0])=='f9d7a8839e586479ed6bf9bcad43966d00c787e9c12691c0bf7c4ed54f150bf6' and sha(new[0])=='75b33bfdf9b3df68565794eac4bed5b9677f3305e612dbf0a0c8136c5492182c';assert [sha(x) for x in old]==['ebb16741b6111f871271b7ac2ac28a319e7ba39a7724de3890754401d4a7be83','d40bd7855f12f4eebb68cb7f777b681a823162895360f09c4ed49256f525be89']
# Independent decoder uses its own explicit field-name and source-position roster.
fields={'Module':'body,type_ignores','FunctionDef':'name,args,body,decorator_list,returns,type_comment,type_params','arguments':'posonlyargs,args,vararg,kwonlyargs,kw_defaults,kwarg,defaults','arg':'arg,annotation,type_comment','Assign':'targets,value,type_comment','BinOp':'left,op,right','BoolOp':'op,values','Call':'func,args,keywords','Compare':'left,ops,comparators','Constant':'value,kind','Expr':'value','If':'test,body,orelse','Name':'id,ctx','Return':'value','While':'test,body,orelse'};operator={'Add','And','BitAnd','BitOr','BitXor','Eq','Gt','GtE','LShift','Load','Lt','LtE','Mult','NotEq','Or','RShift','Store','Sub'};pos=('lineno','col_offset','end_lineno','end_col_offset')
def count_record(data):
 schema,tree=json.loads(data);assert schema=='hepta.hia.author-ast-canonical.v1';count=0
 def walk(t,d=0):
  nonlocal count
  assert d<=128 and isinstance(t,list);tag=t[0]
  if tag=='none':assert len(t)==1
  elif tag=='bool':assert len(t)==2 and type(t[1]) is int and t[1] in (0,1)
  elif tag=='int':assert len(t)==2 and str(int(t[1]))==t[1] and abs(int(t[1]))<1<<64
  elif tag=='str':assert len(t)==2 and type(t[1]) is str and len(t[1].encode())<=4096
  elif tag=='list':
   assert len(t)==2 and len(t[1])<=65536
   for v in t[1]:walk(v,d+1)
  else:
   assert tag=='ast' and len(t)==4;kind=t[1];count+=1;assert kind in fields or kind in operator;f=fields.get(kind);assert [x[0] for x in t[2]]==([] if f is None else f.split(','));expected=[] if kind in operator or kind in ('Module','arguments') else list(pos);assert [x[0] for x in t[3]]==expected
   for _,v in t[2]+t[3]:walk(v,d+1)
   if expected:
    assert all(v[0]=='int' for _,v in t[3]);l,c,e,k=[int(v[1]) for _,v in t[3]];assert l>=1 and 0<=c<1<<32 and 0<=k<1<<32 and (e>l or e==l and k>=c)
 walk(tree);assert count<=65536;return count
assert count_record(modules[0])==30514
r=json.loads(new[0]);a,b=map(json.loads,old);assert a['legacy_expression_ast_text_differing_events']==0 and b['legacy_expression_ast_text_differing_events']==2630;assert a['original_legacy_totality_full_receipt_exact'] and a['original_legacy_expression_full_receipt_exact'] and not b['original_legacy_totality_full_receipt_exact'] and not b['original_legacy_expression_full_receipt_exact'];totkeys={k for k in a['native_totality'] if a['native_totality'][k]!=b['native_totality'][k]};assert totkeys=={'module_ast_sha256'}
for key in ('native_memo','native_memo_synthetic','native_liveness','native_forwarding','native_fold'):assert a[key]==b[key]
aev=a['native_expression']['events']+a['native_expression_synthetic']['events'];bev=b['native_expression']['events']+b['native_expression_synthetic']['events'];assert len(aev)==len(bev)==len(r['canonical_event_ledger'])==4218;diff=0;total_nodes=0;m=int.from_bytes(b'HIAEXP01','little')
for i,(x,y,z) in enumerate(zip(aev,bev,r['canonical_event_ledger'],strict=True)):
 assert z['coordinate']==i and z['scope']==x['scope']==y['scope'];p=z['canonical_ast_ascii'].encode('ascii');assert sha(p)==z['canonical_ast_sha256'] and len(p)==z['canonical_ast_bytes'] and count_record(p)==z['canonical_ast_nodes'];total_nodes+=z['canonical_ast_nodes'];dk={k for k in x if x[k]!=y[k]};assert dk<= {'ast'};diff+=int(bool(dk));assert z['actual_native_operation']=={k:x[k] for k in ('scope','arg_ids_types','frame_hex','receipt_hex','plan')};frame=bytes.fromhex(x['frame_hex']);out=bytes.fromhex(x['receipt_hex']);assert len(frame)==392 and len(out)==184 and struct.unpack_from('<Q',frame)[0]==struct.unpack_from('<Q',out)[0]==m
assert diff==2630 and len(r['actual_native_raw_refusals'])==41 and len(r['canonical_distinct_controls'])==6 and len(r['canonical_refusal_controls'])==9;assert r['author_sha256']=='30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35'
report={'status':'INDEPENDENT_COMPLETE_CROSS_RUNTIME_CANONICAL_AST_READBACK_PASS','canonical_module_bytes':len(modules[0]),'canonical_module_nodes':30514,'canonical_module_sha256':sha(modules[0]),'complete_new_canonical_receipt_raw_sha256':sha(new[0]),'canonical_receipt_bytes':len(new[0]),'original_legacy_312_raw_sha256':sha(old[0]),'original_legacy_314_raw_sha256':sha(old[1]),'legacy_totality_different_fields':sorted(totkeys),'legacy_expression_ast_text_different_events':diff,'canonical_event_records':4218,'canonical_event_node_occurrences':total_nodes,'native_raw_packets_and_outputs_exact':True,'original_native_memo_liveness_forward_fold_exact':True,'canonical_distinct_controls':6,'canonical_refusal_controls':9,'raw_transactional_refusals':41,'original_314_complete_profile_not_admitted':True,'whole_admission':False,'author_sha256':r['author_sha256']};out=D/'independent-readback.json';assert not out.exists();out.write_text(json.dumps(report,sort_keys=True,indent=2)+'\n');print(json.dumps(report,sort_keys=True));print('receipt_sha256',sha(out.read_bytes()))
