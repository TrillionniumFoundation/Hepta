"""Prospective actual selected17 native operation record composition.
No generated user program execution.
"""
if not __debug__:raise SystemExit('requires assertions')
import argparse,ast,builtins,gzip,hashlib,json,struct,sys,tokenize
from pathlib import Path
from unittest.mock import patch
from collections import Counter
from copy import deepcopy
H=lambda b:hashlib.sha256(b).hexdigest()
def need(v,m):
 if not v:raise AssertionError(m)
def norm(v):return json.loads(json.dumps(v,sort_keys=True))
def main():
 p=argparse.ArgumentParser()
 for k in ('root','package','map5','map6','join','layout','action','residual','prior16','capture','replay','operation','output'):
  p.add_argument('--'+k,type=lambda v:Path(v).resolve(),required=True)
 a=p.parse_args()
 need(sys.version_info[:3]==(3,12,16),'frozen original P312')
 sys.path[:0]=[str(a.package),str(a.root)]
 from hepta import hia_original_author_source_statement_residual_native as selected
 from tools import generate_hia_selfhost as gen
 from hepta.hia_author_cache_frame import OP_NAMES,TYPES
 from hepta.hia_agent_assembly import render_assembly
 from hepta.hia_program import verify_program
 need(Path(gen.__file__).resolve()==(a.root/'tools/generate_hia_selfhost.py').resolve(),'exact generator source origin')
 need(Path(selected.__file__).resolve()==(a.package/'hepta/hia_original_author_source_statement_residual_native.py').resolve(),'exact source composition origin')
 prior_raw=gzip.decompress(a.prior16.read_bytes())
 need(H(prior_raw)=='d397df52d503a83048f7d99ab3f9915bbd785eced0b0cda7ef65da3413a83361','exact actual prior combined16 raw')
 prior=json.loads(prior_raw)
 pairs={**json.loads(a.map5.read_bytes()),**json.loads(a.map6.read_bytes())['selections']}
 for k,v in (('join',a.join),('layout',a.layout),('action',a.action),('residual',a.residual)):
  pairs[k]={'manifest':str(v),'manifest_sha256':H(v.read_bytes())}
 args={}
 for k,v in pairs.items():
  f=Path(v['manifest']);need(H(f.read_bytes())==v['manifest_sha256'],'exact selected native manifest')
  args[k+'_manifest']=f;args[k+'_manifest_sha256']=v['manifest_sha256']
 need(len(pairs)==15,'exact fifteen selected images')
 observed_capture=gzip.decompress(a.capture.read_bytes());need(H(observed_capture)=='f6917f1f6accc62b72b41cd4ba2a39211efe259b4c6f21e161c452d80c1554f3','original exact event capture')
 replay_raw=gzip.decompress(a.replay.read_bytes());need(H(replay_raw)=='f47fb0189e3bd44619220c3c11b5ac0d2a32133fec0c001f74b4f3921a662115','actual native replay exact')
 expected_events=json.loads(observed_capture)['actual_events'];expected_replay=json.loads(replay_raw)
 args['operation_manifest']=a.operation;args['operation_manifest_sha256']=H(a.operation.read_bytes())
 from hepta import hia_author_operation_record_native as opmod
 factory=opmod.make_operation_author_builder;records=[];by_scope={}
 def slot(v):
  need(type(v) is str and v.startswith('v') and v[1:].isdigit() and v=='v'+str(int(v[1:])),'exact original numeric SSA label')
  return int(v[1:])+1
 def scalar(x):
  need(type(x) in (int,bool) and abs(x)<1<<64,'actual bounded static literal')
  return 2 if type(x) is bool else 1,int(x<0),abs(int(x))
 def observed_factory(base,owner,operation,predicate):
  original=factory(base,owner,operation,predicate)
  class ObservedMemo(original):
   def _memo_event(self,op,args,t,attrs,v=None,c=False):
    fn=self.node.name;b=self.block;serial=self.serial;blockcount=len(self.blocks);index=len(b['ops'])
    oldlen=len(owner._events[fn]);typed_args=[list(x) for x in args];ordered_attrs=list(attrs.items())
    result=super()._memo_event(op,args,t,attrs,v,c)
    need(self.block is b and len(self.blocks)==blockcount,'original memo operation does not change block')
    need(len(owner._events[fn])==oldlen+1,'exact actual native memo decision event')
    observed=owner._events[fn][-1];row=struct.unpack('<42Q',bytes.fromhex(observed['row_hex']))
    returned=struct.unpack('<4Q',bytes.fromhex(observed['actual_output_hex']))
    need(row[0]==int(c) and row[1]==int(b['id'][1:])+1 and row[2]==OP_NAMES.index(op)+1 and row[3]==(TYPES[t] if t else 0) and row[4]==len(args) and row[5]==len(attrs),'actual memo neutral row exact')
    need(row[6:9]==(scalar(v) if c else (0,0,0)) and row[9]==0,'actual raw static constant row')
    typed=[(slot(x)<<8)|TYPES[y] for x,y in args]
    need(row[10:26]==tuple(typed+[0]*(16-len(typed))),'actual ordered typed numeric args')
    props=[]
    for k,value in sorted(attrs.items()):
     kid=self._native_relay.keys[k]
     if type(value) is str:prop=(kid,3,0,self._native_relay.strings[value])
     elif type(value) in (int,bool):prop=(kid,*scalar(value))
     elif value is None:prop=(kid,4,0,0)
     else:raise AssertionError('unfamiliar original static attr')
     props.extend(prop)
    need(row[26:42]==tuple(props+[0]*(16-len(props))),'actual original typed attributes')
    need(observed['next_id']==serial+1 and returned[1:]==(observed['reuse'],observed['result_id'],oldlen+1),'actual upstream native result exact')
    need(H(bytes.fromhex(observed['actual_output_hex']))==observed['actual_output_sha256'],'actual native result digest')
    reused=bool(observed['reuse']);rows=len(b['ops'])-index
    if reused:
     need(rows==0 and self.serial==serial and result is not None and slot(result[0])==observed['result_id'] and result[1]==t,'actual reuse/no operation')
     # A prior actual raw operation allocated this SSA in the same block.
     need(any(out=={'name':result[0],'type':result[1]} for op0 in b['ops'][:index] for out in op0['out']),'actual previous same-block result')
     actual_op=None
    else:
     need(rows==1 and self.serial==serial+int(t is not None),'actual emit exact counter increment')
     actual_op=deepcopy(b['ops'][index])
     need(actual_op['op']==op and actual_op['args']==[x[0] for x in args],'actual ordered raw Core operation/args')
     need(list(actual_op['attrs'].items())==([('value',v)] if c else ordered_attrs),'actual raw static attrs insertion order')
     if t is None:
      need(result is None and observed['result_id']==0 and actual_op['out']==[],'no result operation')
     else:
      need(result is not None and slot(result[0])==observed['result_id'] and result[1]==t and actual_op['out']==[{'name':result[0],'type':result[1]}],'actual typed output record')
    rec={'coordinate':len(records),'function':fn,'block':b['id'],'memo_ordinal':oldlen,
       'before':{'serial':serial,'block_count':blockcount,'operation_count':index},
       'after':{'serial':self.serial,'block_count':len(self.blocks),'operation_count':len(b['ops'])},
       'input_op':op,'typed_args':typed_args,'type':t,'ordered_attrs':ordered_attrs,'constant':{'value':v,'is_constant':c},
       'actual_memo_row_hex':observed['row_hex'],'actual_memo_receipt_hex':observed['actual_output_hex'],'actual_memo_frame_sha256':observed['frame_sha256'],
       'actual_memo_receipt_sha256':observed['actual_output_sha256'],'reuse':reused,'result':list(result) if result is not None else None,
       'ordered_attribute_ids':[(k,self._native_relay.keys[k],self._native_relay.strings[value] if type(value) is str else None) for k,value in attrs.items()],
       'raw_operation':actual_op}
    records.append(rec);by_scope.setdefault(fn,[]).append(rec['coordinate'])
    return result
  return ObservedMemo
 sentinel=[];original_compile=builtins.compile
 def forbid(*a,**k):sentinel.append('prohibited hosted original author decision');raise AssertionError(sentinel[-1])
 def compile_guard(source,filename,mode,flags=0,*a,**kw):
  if flags & ast.PyCF_ONLY_AST:return forbid()
  return original_compile(source,filename,mode,flags,*a,**kw)
 with patch.object(opmod,'make_operation_author_builder',observed_factory),patch.object(selected,'make_memo_author_builder',forbid),patch.object(ast,'parse',forbid),patch.object(tokenize,'tokenize',forbid),patch.object(tokenize,'generate_tokens',forbid),patch.object(builtins,'compile',compile_guard),patch('hepta.hia_author_canonical_ast.canonical',forbid),patch.multiple(gen.Builder,expr=forbid,statements=forbid,total_scalar_expression=forbid,op=forbid,c=forbid,_join_if_environment=forbid,value=forbid,param=forbid,fresh=forbid,jump=forbid,branch_term=forbid),patch.multiple(gen,_source_function_names=forbid,total_scalar_functions=forbid,compact_authoring_cfg=forbid,fold_authoring_constants=forbid):
  result=gen.document_native_original_author_source_statement_residual_operation(**args)
 need(not sentinel,'original selected sentinel not reached')
 raw,folded,names,tr,mr,er,jr,lr,fr,cr,lay,native,branch,action,residual,opr=result
 need(opr['records']==expected_replay,'exact 9052 live numeric packet/output/coordinate records')
 legacy=dict(zip(('totality_receipt','memo_receipt','expression_receipt','join_receipts','liveness_receipts','forward_receipt','fold_receipt'),(tr,mr,er,jr,lr,fr,cr),strict=True))
 need(norm(legacy)==prior['actual_legacy_seven'] and norm(lay)==prior['actual_layout_receipt'] and norm(native)==prior['actual_parser_canonical_receipt'] and norm(branch)==prior['actual_branch_receipt'] and norm(action)==prior['actual_statement_action_receipt'] and norm(residual)==prior['actual_residual_receipt'],'all original selected16 actual receipts exact')
 need(verify_program(raw).sha256==prior['original_raw_core_sha256'] and verify_program(folded).sha256==prior['original_final_core_sha256'] and H(render_assembly(folded).encode())==prior['original_final_author_sha256'],'raw final author exact')
 blocks={f['name']:{b['id']:b for b in f['blocks']} for f in raw['functions']}
 all_ops={(fn,bid,i) for fn,bs in blocks.items() for bid,b in bs.items() for i in range(len(b['ops']))}
 seen=set();counts=Counter();attrs=Counter()
 for r in records:
  fn,bid=r['function'],r['block'];memo=mr['events'][fn][r['memo_ordinal']]
  need(r['actual_memo_row_hex']==memo['row_hex'] and r['actual_memo_receipt_hex']==memo['actual_output_hex'],'independent actual memo receipt relation')
  if r['reuse']:counts['reuse-no-row']+=1
  else:
   k=(names[fn],bid,r['before']['operation_count']);need(k not in seen and k in all_ops,'unique operation coordinate')
   seen.add(k);need(blocks[k[0]][bid]['ops'][k[2]]==r['raw_operation'],'exact raw Core operation location')
   counts['emit-typed' if r['result'] is not None else 'emit-no-output']+=1
   attrs[str(tuple(k for k,v in r['raw_operation']['attrs'].items()))]+=1
 need(seen==all_ops and len(records)==9052 and counts=={'reuse-no-row':825,'emit-typed':8190,'emit-no-output':37},'complete 9052 actual memo events and all raw operations')
 need(all([records[j]['memo_ordinal'] for j in ids]==list(range(len(mr['events'][fn]))) for fn,ids in by_scope.items()),'complete actual per-function memo order')
 need(norm(records)==expected_events,'all original complete actual events and emission/reuse states exact')
 for name,mod in sys.modules.items():
  if (name=='hepta' or name.startswith('hepta.')) and hasattr(mod,'__file__'):
   need(Path(mod.__file__).resolve().is_relative_to(a.package/'hepta'),('exact package origin',name))
 report={'status':'ACTUAL_SELECTED17_NATIVE_MEMO_RAW_OPERATION_MATERIALIZATION','prior16_raw_sha256':H(prior_raw),'original_raw_core_sha256':verify_program(raw).sha256,'original_final_core_sha256':verify_program(folded).sha256,'original_final_author_sha256':H(render_assembly(folded).encode()),'all_selected16_receipts_exact':True,
  'actual_events':records,'actual_event_counts':dict(counts),'all_raw_operations_joined':len(seen),'attribute_shape_counts':dict(attrs),'all_per_function_order_exact':True,'all_reuses_no_raw_operation':True,'hosted_sentinel_calls':sentinel,'native_materializer_implemented':True,'actual_operation_receipt':opr,'all_live_replay_records_exact':True,'generated_program_execution':False,'default_changed':False}
 a.output.mkdir();body=json.dumps(report,sort_keys=True,separators=(',',':')).encode();(a.output/'REPORT.json.gz').write_bytes(gzip.compress(body,mtime=0))
 summary={k:v for k,v in report.items() if k!='actual_events'};summary.update({'raw_sha256':H(body),'gzip_sha256':H((a.output/'REPORT.json.gz').read_bytes()),'actual_events':len(records)})
 (a.output/'SUMMARY.json').write_text(json.dumps(summary,indent=2,sort_keys=True)+'\n');print(json.dumps(summary,sort_keys=True))
if __name__=='__main__':main()
