"""Prospective live selected residual author expression exact ownership proof.
No native compilation. Execute only after explicit CPU release.
"""
if not __debug__:raise SystemExit('requires assertions')
import argparse,ast,builtins,gzip,hashlib,inspect,json,struct,sys,tokenize
from pathlib import Path
from unittest.mock import patch
from collections import Counter
from copy import deepcopy
p=argparse.ArgumentParser()
for k in ('root','package','map5','map6','join','layout','lex','module-header','prior14','prior-statement','prior-capture','v2-rows','residual-manifest','output'):
 p.add_argument('--'+k,type=lambda x:Path(x).resolve(),required=True)
p.add_argument('--overlay',type=lambda x:Path(x).resolve());p.add_argument('--prior-overlay',type=lambda x:Path(x).resolve())
a=p.parse_args();assert sys.version_info[:3]==(3,12,16) and not a.output.exists()
sha=lambda b:hashlib.sha256(b).hexdigest()
pack=lambda v:json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode('ascii')
read=lambda p:json.loads(gzip.decompress(p.read_bytes()))
sys.path[:0]=[str(a.package),str(a.root)]
if a.overlay:
 import hepta,tools
 roots=[a.overlay]+([a.prior_overlay] if a.prior_overlay else [])
 hepta.__path__[:0]=[str(r/'hepta') for r in roots];tools.__path__=[*[str(r/'tools') for r in roots],*tools.__path__]
import hepta.hia_original_author_source_layout_native as selected
from hepta import hia_original_author_source_native as srcowner
from hepta import hia_original_author_expression_frame as ex
from hepta import hia_author_expression_plan_native as exprnative
from hepta import hia_author_layout_native as layoutnative
from hepta import hia_author_cache_native as cache
from hepta import hia_author_residual_expression_native as residualnative
from hepta.hia_agent_assembly import render_assembly
from hepta.hia_program import verify_program
from tools import generate_hia_selfhost as gen
assert Path(selected.__file__).resolve()==((a.overlay or a.package)/'hepta/hia_original_author_source_layout_native.py').resolve()
assert Path(gen.__file__).resolve()==((a.overlay or a.root)/'tools/generate_hia_selfhost.py').resolve()
pairs={**json.loads(a.map5.read_bytes()),**json.loads(a.map6.read_bytes())['selections']}
pairs.update(join={'manifest':str(a.join),'manifest_sha256':sha(a.join.read_bytes())},layout={'manifest':str(a.layout),'manifest_sha256':sha(a.layout.read_bytes())})
args={}
for k,v in pairs.items():
 f=Path(v['manifest']);assert sha(f.read_bytes())==v['manifest_sha256'];args[k+'_manifest']=f;args[k+'_manifest_sha256']=v['manifest_sha256']
prior=read(a.prior14);assert sha(gzip.decompress(a.prior14.read_bytes()))=='7debf2c71f45adbb698188cb0302b927be7aae547ec30abed155696389dc67cd'
prior_capture=read(a.prior_capture);assert sha(gzip.decompress(a.prior_capture.read_bytes()))=='cf81bd569273dc92ea36dbc82f4393bcbd00ebdcf19aca78b8c3642239816718'
v2_rows=read(a.v2_rows);assert sha(gzip.decompress(a.v2_rows.read_bytes()))=='0c2e0bb750f56b7d0463caaefc65602545792e96600102e85179327c3d57c8c1'
args.update(residual_manifest=a.residual_manifest,residual_manifest_sha256=sha(a.residual_manifest.read_bytes()))

statement=read(a.prior_statement);assert sha(gzip.decompress(a.prior_statement.read_bytes()))=='f5e642d4982098a4ff56c89637ee2614f944a8b8ee7e6e607627094a5f0df514'
lex=gzip.decompress(a.lex.read_bytes());headers=gzip.decompress(a.module_header.read_bytes())
assert sha(lex)=='66b7fe2a0f2947f85d86967208260360882a6a81c53f1f8756f453ca9dd2be5e' and sha(headers)=='58b1918130c916d6dd5ddb94a00321865e2e61b90702f678820d0004e636876b'
def token(i):return struct.unpack_from('<4Q',lex,64+32*i)
def tspan(i,j):
 a=token(i)[2];b=token(j)[2];return (a&65535,(a>>16)&65535,(b>>32)&65535,b>>48)
def spans(n):return (n.lineno,n.col_offset,n.end_lineno,n.end_col_offset)
def tokname(source,i):
 a=token(i)[1];return source[a&0xffffffff:a>>32].decode('ascii')
ST={ast.Assign:1,ast.Return:2,ast.Expr:3,ast.If:4,ast.While:5}
EX={ast.Name:1,ast.Constant:2,ast.BinOp:3,ast.Compare:4,ast.BoolOp:5,ast.Call:6}
stmt_map={};expr_map={};fn_refs={};raw_stmt_by_function={};raw_expr_by_statement={};native_types={};parse_capture=[];flags_capture=[]
orig_parse=selected._parse_source;orig_total=selected.plan_author_scalar_totality
def observed_parse(source,native,**kw):
 module,receipt=orig_parse(source,native,**kw);assert receipt['lex_sha256']==sha(lex) and receipt['header_sha256']==sha(headers)
 assert receipt==prior['actual_parser_canonical_receipt']['parse']
 iterator=iter(receipt['expressions'])
 for j,(fn,st) in enumerate(zip(module.body,receipt['statements'],strict=True)):
  m=struct.unpack_from('<48Q',headers,64+384*j);assert tokname(source,m[1])==fn.name and tspan(m[0],m[7])==spans(fn)
  fn_refs[fn.name]={'ordinal':j+1,'header_row_hex':headers[64+384*j:64+384*(j+1)].hex()}
  stmts={}
  for n in ast.walk(fn):
   if type(n) in ST:
    key=(ST[type(n)],n.lineno,n.col_offset);assert key not in stmts;stmts[key]=n
  raw=bytes.fromhex(st['actual_output_hex']);rows=[struct.unpack_from('<16Q',raw,64+128*i) for i in range(struct.unpack_from('<Q',raw,8)[0])]
  raw_stmt_by_function[fn.name]=raw.hex()
  for i,row in enumerate(rows,1):
   k,a,b,x,y,target,*rest=row
   if k==6:continue
   pos=tspan(a,b);n=stmts.pop((k,pos[0],pos[1]));assert type(n) in (ast.If,ast.While) or spans(n)==pos
   stmt_map[id(n)]={'function':fn.name,'row':i,'kind':k,'statement_span':list(spans(n)),'row_hex':raw[64+128*(i-1):64+128*i].hex()}
   expr=n.test if type(n) in (ast.If,ast.While) else n.value
   rec=next(iterator);assert rec['label']=='original:'+fn.name+':'+str(i);wire=bytes.fromhex(rec['actual_output_hex']);root=rec['native_root_node'];cnt=rec['native_nodes'];ds=[ex.decode(wire[p:p+256]) for p in range(64,len(wire),256)]
   assert len(ds)==cnt
   byspan={}
   for e in ast.walk(expr):
    if type(e) in EX:
     key=(EX[type(e)],spans(e));assert key not in byspan;byspan[key]=e
   for q,desc in enumerate(ds,1):
    e=byspan.pop((desc['kind'],tspan(desc['start_token'],desc['end_token'])));expr_map[id(e)]={'function':fn.name,'statement_row':i,'node':q,'kind':desc['kind'],'span':list(spans(e))}
    if q==root:assert e is expr
   assert not byspan
   raw_expr_by_statement[(fn.name,i)]=rec
  assert not stmts
 try:next(iterator);raise AssertionError('extra native expression record')
 except StopIteration:pass
 assert len(stmt_map)==2782 and len(expr_map)==15575
 parse_capture.append(receipt)
 return module,receipt
def observed_total(module,**kw):
 result=orig_total(module,**kw);total,flags,binding,receipt=result
 for oid,ref in expr_map.items():
  idx=binding.get(oid);assert idx is not None and 1<=idx<=len(flags);ref['totality_node']=idx;ref['actual_native_flag']=flags[idx-1]
 flags_capture.append({'flags_hex':flags.hex(),'flags_sha256':sha(flags),'native_totality_receipt':receipt,'original_native_membership':sorted(total)})
 return result

# Actual events attributed to the outer selected expression wrapper exactly
# once. A nested ordinary base.expr on same node marks residual ownership.
stmt_code=gen.Builder.statements.__code__;base_code=gen.Builder.expr.__code__
expr_file=str(Path(exprnative.__file__).resolve())
layout_file=str(Path(layoutnative.__file__).resolve())
cache_file=str(Path(cache.__file__).resolve())
source_file=str(Path(srcowner.__file__).resolve())
compose_file=str(Path(selected.__file__).resolve())
residual_file=str(Path(residualnative.__file__).resolve())
lines,first=inspect.getsourcelines(gen.Builder.expr)
def line(text):
 matches=[first+i for i,s in enumerate(lines) if s.strip()==text];assert len(matches)==1,(text,matches);return matches[0]
total_line=line('val = self.expr(e.values[0])')
short_line=line('val=self.expr(e.values[0])')
visits=[];stack=[];effects=[];query_order=[];nonclassifier=[];native_plan_indices=[];residual_plan_indices=[];direct_statement=0
def state(b):
 return {'block':b.block['id'],'serial':b.serial,'block_count':len(b.blocks),'ordered_env':[[k,list(v)] for k,v in b.env.items()]}
def ssa(v):
 if v is None:return None
 assert type(v) is tuple and len(v)==2 and type(v[0]) is str and type(v[1]) is str
 return list(v)
def selected_expr_trace(frame,event,arg):
 if event=='return':
  rec=visits[stack.pop()]
  assert rec['node_identity']==id(frame.f_locals['e']) and rec['function']==frame.f_locals['self'].node.name
  rec['after']=state(frame.f_locals['self']);rec['result']=ssa(arg);rec['effect_end']=len(effects)
  assert 'route' in rec
 return selected_expr_trace
def residual_plan_trace(frame,event,arg):
 if event=='return':
  rec=visits[stack[-1]]
  assert rec['route']=='NATIVE_RESIDUAL' and rec['node_identity']==id(frame.f_locals['e'])
  owner=frame.f_locals['self'];idx=len(owner.records)-1
  assert idx==len(residual_plan_indices)
  residual_plan_indices.append(rec['coordinate'])
  action,value,typ,count=arg
  if rec['kind']=='BoolOp':
   assert action in (3,4)
   rec['bool_policy']='EAGER_TOTAL' if action==3 else 'SHORT_CIRCUIT_CFG'
 return residual_plan_trace
def pred_trace(frame,event,arg):
 global direct_statement
 if event=='return':
  e=frame.f_locals['e'];idx=frame.f_locals['idx'];ref=expr_map[id(e)]
  assert idx==ref['totality_node'] and type(arg) is bool and arg==(ref['actual_native_flag']==1)
  caller=frame.f_back.f_back
  q={'node':idx,'expression_total':arg,'classifier_direct_statement_query':caller.f_code is stmt_code}
  coordinate=len(query_order);query_order.append(q)
  if q['classifier_direct_statement_query']:direct_statement+=1
  else:
   assert caller.f_code.co_filename==residual_file and caller.f_code.co_name=='plan' and stack
   rec=visits[stack[-1]];assert rec['kind']=='BoolOp' and rec['node_identity']==id(e)
   assert not rec['query_coordinates']
   rec['query_coordinates'].append(coordinate);nonclassifier.append({'coordinate':coordinate,'expression_visit':rec['coordinate'],'expression_ref':ref,**q})
 return pred_trace
def plan_trace(frame,event,arg):
 if event=='return':
  rec=visits[stack[-1]]
  assert rec['route']=='NATIVE_SELECTED' and rec['node_identity']==id(frame.f_locals['node'])
  owner=frame.f_locals['self'];i=len(owner._events)-1
  assert i==len(native_plan_indices) and len(owner.native_records)==i+1
  native_plan_indices.append(rec['coordinate']);rec['native_plan_index']=i
 return plan_trace
def effect_trace(kind,entry,b):
 def local(frame,event,arg):
  if event=='return':
   rec=effects[entry]
   if kind=='memo':
    block=b.block;before=rec['before_op_count'];assert block['id']==rec['block']
    n=len(block['ops']);assert n in (before,before+1)
    rec['result']=ssa(arg);rec['emitted']=n==before+1
    if rec['emitted']:
     rec['raw_operation_index']=before;rec['raw_operation']=deepcopy(block['ops'][before])
    else:rec['raw_operation_index']=None
   elif kind=='fresh':
    block,env=arg;rec['result']={'block':block['id'],'params':deepcopy(block['params']),'ordered_env':[[k,list(v)] for k,v in env.items()]}
   elif kind=='jump':
    rec['result']=deepcopy(b.block['term'])
   else:
    rec['result']=deepcopy(arg)
   rec['after']=state(b)
  return local
 return local
def trace(frame,event,arg):
 if event!='call':return None
 code=frame.f_code;name=code.co_name;file=code.co_filename
 if name=='expr' and file==expr_file and 'NativeExpressionBuilder.expr' in code.co_qualname:
  b=frame.f_locals['self'];e=frame.f_locals['e'];ref=expr_map[id(e)];kind=type(e).__name__
  coord=len(visits);parent=stack[-1] if stack else None
  rec={'coordinate':coord,'node_identity':id(e),'function':b.node.name,'kind':kind,'expression_ref':ref,
       'parent':parent,'children':[],'direct_effects':[],'query_coordinates':[],'before':state(b),'effect_start':len(effects),
       'route':'NATIVE_SELECTED' if isinstance(e,exprnative.SELECTED_AST) else None}
  if isinstance(e,ast.Name):rec['name']=e.id
  elif isinstance(e,ast.Constant):rec['literal']={'type':type(e.value).__name__,'value':e.value}
  elif isinstance(e,ast.BoolOp):rec['bool_operator']=type(e.op).__name__;rec['operand_count']=len(e.values)
  elif isinstance(e,ast.Call):rec['callee']=e.func.id
  caller=frame.f_back
  while caller is not None and caller.f_code is not stmt_code:caller=caller.f_back
  if caller is not None:rec['statement_origin']=stmt_map[id(caller.f_locals['s'])]
  else:rec['statement_origin']=None
  if parent is not None:visits[parent]['children'].append(coord)
  visits.append(rec);stack.append(coord);return selected_expr_trace
 if name=='expr' and file==residual_file and 'ResidualExpressionBuilder.expr' in code.co_qualname:
  rec=visits[stack[-1]];e=frame.f_locals['e'];assert rec['node_identity']==id(e) and rec['route'] is None
  assert type(e) in (ast.Name,ast.Constant,ast.BoolOp)
  rec['route']='NATIVE_RESIDUAL';return None
 if name=='plan' and file==residual_file and 'AuthorResidualExpressionImage.plan' in code.co_qualname:
  return residual_plan_trace
 if name=='predicate' and file==compose_file:return pred_trace
 if name=='plan' and file==source_file and '_Expression.plan' in code.co_qualname:return plan_trace
 if stack and ((file==cache_file and name=='_memo_event') or (file==layout_file and name in ('fresh','jump','branch_term'))):
  b=frame.f_locals['self'];rec=visits[stack[-1]];kind='memo' if name=='_memo_event' else 'branch' if name=='branch_term' else name
  entry=len(effects);v={'coordinate':entry,'expression_visit':rec['coordinate'],'kind':kind,'function':b.node.name,'before':state(b),'block':b.block['id']}
  if kind=='memo':
   loc=frame.f_locals;v.update({'before_op_count':len(b.block['ops']),'opcode':loc['op'],'typed_args':[ssa(x) for x in loc['args']],'type':loc['t'],'attrs':deepcopy(loc['attrs']),'constant':loc['v'],'is_constant':loc['c']})
  elif kind=='fresh':v['input_env']=[[k,list(x)] for k,x in frame.f_locals['env'].items()]
  elif kind=='jump':v.update({'target':frame.f_locals['b']['id'],'input_env':[[k,list(x)] for k,x in frame.f_locals['env'].items()],'keys':list(frame.f_locals['keys'])})
  else:v.update({'condition':frame.f_locals['cond'],'then_target':frame.f_locals['then']['id'],'else_target':frame.f_locals['otherwise']['id'],'input_env':[[k,list(x)] for k,x in frame.f_locals['env'].items()]})
  effects.append(v);rec['direct_effects'].append(entry);return effect_trace(kind,entry,b)
 return None
sentinel=[];compiled=builtins.compile
def forbid(*a,**kw):sentinel.append('forbidden hosted source parser');raise AssertionError(sentinel[-1])
def compile_guard(source,filename,mode,flags=0,*a,**kw):
 if flags & ast.PyCF_ONLY_AST:return forbid()
 return compiled(source,filename,mode,flags,*a,**kw)
with patch.object(selected,'_parse_source',observed_parse),patch.object(selected,'plan_author_scalar_totality',observed_total),patch.object(ast,'parse',forbid),patch.object(tokenize,'tokenize',forbid),patch.object(tokenize,'generate_tokens',forbid),patch.object(builtins,'compile',compile_guard),patch('hepta.hia_author_canonical_ast.canonical',forbid),patch.multiple(gen.Builder,expr=forbid,total_scalar_expression=forbid,op=forbid,c=forbid,_join_if_environment=forbid,value=forbid,param=forbid,fresh=forbid,jump=forbid,branch_term=forbid),patch.multiple(gen,total_scalar_functions=forbid,compact_authoring_cfg=forbid,fold_authoring_constants=forbid,_source_function_names=forbid):
 sys.settrace(trace)
 try:result=gen.document_native_original_author_source_layout_branch_residual(**args)
 finally:sys.settrace(None)
assert not stack and not sentinel and len(parse_capture)==len(flags_capture)==1
raw,folded,names,tr,mr,er,jr,lr,fr,cr,lay,native,branch,residual=result
assert verify_program(raw).sha256==prior['original_raw_core_sha256'] and verify_program(folded).sha256==prior['original_final_core_sha256'] and sha(render_assembly(folded).encode())==prior['original_final_author_sha256']
legacy=dict(zip(('totality_receipt','memo_receipt','expression_receipt','join_receipts','liveness_receipts','forward_receipt','fold_receipt'),(tr,mr,er,jr,lr,fr,cr),strict=True))
assert json.loads(pack(legacy))==prior['actual_legacy_seven'] and json.loads(pack(lay))==prior['actual_layout_receipt'] and native==prior['actual_parser_canonical_receipt'] and branch==prior['actual_branch_receipt']
assert len(query_order)==332 and direct_statement==70 and len(nonclassifier)==262
assert [{'node':q['node'],'expression_total':q['expression_total']} for q in query_order]==tr['selected_builder_expression_queries']
assert [q['classifier_direct_statement_query'] for q in query_order]==[q['classifier_direct_statement_query'] for q in statement['actual_global_totality_queries']]
assert len(visits)==13410 and len(native_plan_indices)==4068
assert sum(v['route']=='NATIVE_RESIDUAL' for v in visits)==9342
# Independently join every actual raw operation/fresh block/edge effect to
# verified uncompact Core. No emitted program execution.
rawfn={f['name']:{b['id']:b for b in f['blocks']} for f in raw['functions']}
for e in effects:
 blocks=rawfn[names[e['function']]];b=blocks[e['block']]
 if e['kind']=='memo' and e['emitted']:assert b['ops'][e['raw_operation_index']]==e['raw_operation']
 elif e['kind']=='fresh':assert blocks[e['result']['block']]['params']==e['result']['params']
 elif e['kind'] in ('jump','branch'):assert b['term']==e['result']
for r in visits:
 assert r['after'] and r['effect_end']>=r['effect_start']
 direct=[effects[i] for i in r['direct_effects']]
 if r['route']=='NATIVE_RESIDUAL':
  if r['kind']=='Name':
   assert not direct and r['before']==r['after'] and r['result']==dict(r['before']['ordered_env'])[r['name']]
  elif r['kind']=='Constant':
   assert len(direct)==1 and direct[0]['kind']=='memo' and direct[0]['is_constant'] and direct[0]['result']==r['result']
   assert direct[0]['type']==('bool' if r['literal']['type']=='bool' else 'u64')
  else:
   assert r['kind']=='BoolOp' and len(r['children'])==r['operand_count'] and len(r['query_coordinates'])==1
   q=query_order[r['query_coordinates'][0]];n=r['operand_count']-1
   if r['bool_policy']=='EAGER_TOTAL':
    assert q['expression_total'] and len(direct)==n and all(x['kind']=='memo' and x['opcode']==('bool.and' if r['bool_operator']=='And' else 'bool.or') for x in direct)
   else:
    assert r['bool_policy']=='SHORT_CIRCUIT_CFG' and not q['expression_total']
    assert Counter(x['kind'] for x in direct)==Counter({'fresh':2*n,'branch':n,'jump':n})
 else:assert r['route']=='NATIVE_SELECTED' and r['native_plan_index']>=0
 # Original runtime memory address is incidental, do not publish it.
 del r['node_identity']
# Native selected event-index binding preserves exact existing expression
# owner transaction order; descriptors and effects are separate observation.
assert native_plan_indices==[v['coordinate'] for v in sorted((x for x in visits if x['route']=='NATIVE_SELECTED'),key=lambda x:x['native_plan_index'])]
# Independent complete temporal trace comparison: only the owner tag changes;
# actual typed state/results/parent-child/effect ranges remain byte-exact.
normalized=[{**v,'route':'HOST_RESIDUAL' if v['route']=='NATIVE_RESIDUAL' else v['route']} for v in visits]
assert normalized==prior_capture['actual_expression_visits']
assert effects==prior_capture['actual_direct_effects']
assert nonclassifier==prior_capture['nonclassifier_totality_queries']
assert native_plan_indices==prior_capture['native_plan_visit_order']
assert all(len(residual['events'])==len(v2_rows)==len(residual_plan_indices)==9342 for _ in (0,))
assert residual['native_visits']==9342 and residual['native_totality_queries']==262
assert residual['counts']=={1:4827,2:4253,3:180,4:82}
for coord,rec,expected in zip(residual_plan_indices,residual['events'],v2_rows,strict=True):
 assert coord==expected['visit'] and rec['function']==expected['function']
 ref=expected['expression_ref'];assert (rec['statement_row'],rec['node'],rec['totality_node'],rec['kind'])==(ref['statement_row'],ref['node'],ref['totality_node'],ref['kind'])
 assert rec['action']==expected['action'] and rec['frame_sha256']==expected['frame_sha256'] and rec['actual_output_sha256']==expected['actual_output_sha256'] and rec['native_return']==64
short=[v for v in visits if v.get('bool_policy')=='SHORT_CIRCUIT_CFG']
assert len(short)==82
short_effect_indices=[i for v in short for i in v['direct_effects']]
short_effects=[effects[i] for i in short_effect_indices]
assert Counter(e['kind'] for e in short_effects)==Counter({'fresh':222,'branch':111,'jump':111})
report={'status':'PASS_NATIVE_RESIDUAL_EXPRESSION_LIVE_ORIGINAL_SOURCE','source_sha256':native['source_sha256'],
 'prior14_raw_sha256':sha(gzip.decompress(a.prior14.read_bytes())),'prior_statement_raw_sha256':sha(gzip.decompress(a.prior_statement.read_bytes())),
 'actual_expression_visits':visits,'actual_direct_effects':effects,'native_plan_visit_order':native_plan_indices,
 'nonclassifier_totality_queries':nonclassifier,'global_query_order_sha256':sha(pack(query_order)),
 'global_totality_queries':332,'statement_classifier_queries_omitted':70,'nonclassifier_query_count':262,
 'descriptor_bindings':len(expr_map),'raw_core_sha256':verify_program(raw).sha256,'final_core_sha256':verify_program(folded).sha256,
 'final_assembly_sha256':sha(render_assembly(folded).encode()),'all_prior14_receipts_exact':True,
 'actual_raw_effect_locations_exact':True,'all_original_expression_visits_and_effects_exact':True,'all_v2_actual_replay_frames_exact':True,
 'prior_capture_raw_sha256':sha(gzip.decompress(a.prior_capture.read_bytes())),'v2_rows_raw_sha256':sha(gzip.decompress(a.v2_rows.read_bytes())),
 'actual_residual_receipt':residual,'short_circuit_effects_sha256':sha(pack(short_effects)),'short_circuit_visits':82,
 'hosted_selected_sentinels_not_reached':True,'hosted_source_parser_sentinel_not_reached':True,
 'runtime_expression_evaluation':False,'generated_program_execution':False,'new_native_expression_router_implemented':True,'default_changed':False}
b=pack(report);a.output.mkdir();(a.output/'REPORT.json.gz').write_bytes(gzip.compress(b,mtime=0))
summary={'status':report['status'],'raw_sha256':sha(b),'gzip_sha256':sha((a.output/'REPORT.json.gz').read_bytes()),
 'visits':len(visits),'unique_descriptors_visited':len(set((x['function'],x['expression_ref']['statement_row'],x['expression_ref']['node']) for x in visits)),
 'routes':dict(Counter(x['route'] for x in visits)),'kinds_by_route':{k:dict(Counter(x['kind'] for x in visits if x['route']==k)) for k in ('NATIVE_RESIDUAL','NATIVE_SELECTED')},
 'bool_policies':dict(Counter(x['bool_policy'] for x in visits if x['kind']=='BoolOp')),
 'effect_counts':dict(Counter(x['kind'] for x in effects)),'direct_statement_omitted':70,'nonclassifier_queries':len(nonclassifier),
 'raw_core_sha256':report['raw_core_sha256'],'final_core_sha256':report['final_core_sha256'],'all_prior14_receipts_exact':True,'all_original_expression_visits_and_effects_exact':True,'all_v2_actual_replay_frames_exact':True,
 'short_circuit_effects_sha256':report['short_circuit_effects_sha256'],'short_circuit_visits':82}
(a.output/'SUMMARY.json').write_text(json.dumps(summary,indent=2,sort_keys=True)+'\n');print(json.dumps(summary,sort_keys=True))
