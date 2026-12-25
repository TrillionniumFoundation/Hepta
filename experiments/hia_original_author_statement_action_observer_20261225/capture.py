"""Independent original-only statement action trace; no native action implementation."""
if not __debug__:raise SystemExit('requires assertions')
import ast,builtins,gzip,hashlib,inspect,json,struct,sys,tokenize
from pathlib import Path
from unittest.mock import patch

R,O,MAP5,MAP6,JOIN,LAYOUT,LEX,MOD,PRIOR,OUT=map(lambda p:Path(p).resolve(),sys.argv[1:11])
assert sys.version_info[:3]==(3,12,16) and not OUT.exists();OUT.mkdir()
sha=lambda b:hashlib.sha256(b).hexdigest()
pack=lambda v:json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode('ascii')
read=lambda p:json.loads(gzip.decompress(p.read_bytes()))
sys.path.insert(0,str(R))
import hepta,tools
hepta.__path__.insert(0,str(O/'hepta'));tools.__path__=[str(O/'tools'),*tools.__path__]
import hepta.hia_original_author_source_layout_native as selected
from hepta import hia_original_author_expression_frame as ex
from hepta.hia_agent_assembly import render_assembly
from hepta.hia_program import verify_program
from tools import generate_hia_selfhost as gen
assert Path(selected.__file__).resolve()==O/'hepta/hia_original_author_source_layout_native.py' and Path(gen.__file__).resolve()==O/'tools/generate_hia_selfhost.py'
pairs={**json.loads(MAP5.read_bytes()),**json.loads(MAP6.read_bytes())['selections']}
pairs.update(join={'manifest':str(JOIN),'manifest_sha256':sha(JOIN.read_bytes())},layout={'manifest':str(LAYOUT),'manifest_sha256':sha(LAYOUT.read_bytes())})
args={}
for k,v in pairs.items():
 p=Path(v['manifest']);assert sha(p.read_bytes())==v['manifest_sha256'];args[k+'_manifest']=p;args[k+'_manifest_sha256']=v['manifest_sha256']
prior=read(PRIOR);assert sha(gzip.decompress(PRIOR.read_bytes()))=='f069bd2b5f7bce1ee99d154c8c96e1cbdc38f5d4de1238900971fb13de68a93d'
lex=gzip.decompress(LEX.read_bytes());headers=gzip.decompress(MOD.read_bytes())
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
def observed_parse(source,native):
 module,receipt=orig_parse(source,native);assert receipt['lex_sha256']==sha(lex) and receipt['header_sha256']==sha(headers)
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

lines,first=inspect.getsourcelines(gen.Builder.statements)
def line(text,occ=0):
 matches=[first+i for i,s in enumerate(lines) if s.strip()==text];assert len(matches)>occ,(text,matches);return matches[occ]
stopline=line("if 'term' in self.block: break")
resume=line("if 'term' not in self.block: self.jump(entry,self.env,keys)")
actions={line('self.env[s.targets[0].id]=self.expr(s.value)'):'ASSIGN',line('elif isinstance(s,ast.Expr): self.expr(s.value)'):'EXPR',line('val=self.cast(self.expr(s.value),self.returns)'):'RETURN',line('condition = self.expr(s.test)',0):'IF_GUARD_HELPER',line('target = arm.targets[0].id'):'IF_ASSIGN_SELECT',line('condition = self.expr(s.test)',2):'IF_RETURN_SELECT',line('cond=self.expr(s.test); base=dict(self.env); keys=list(base)'):'IF_BRANCH',line('base=dict(self.env); keys=list(base)'):'WHILE'}
# Three matching lines exist: guard, assignment, return. Assignment already selected on target line.
assert len(actions)==8
stmt_code=gen.Builder.statements.__code__;expr_code=gen.Builder.expr.__code__
active={};visits=[];queries=[]
def state(builder):
 return {'block':builder.block['id'],'serial':builder.serial,'block_count':len(builder.blocks),'terminated':'term' in builder.block,'term':builder.block.get('term'),'ordered_env':[[k,list(v)] for k,v in builder.env.items()]}
def finalize(frame):
 if frame in active:
  rec=active.pop(frame);assert rec['action'];rec['after']=state(frame.f_locals['self'])
def stmt_trace(frame,event,arg):
 if event=='line':
  num=frame.f_lineno
  if num==stopline:
   finalize(frame);builder=frame.f_locals['self'];s=frame.f_locals['s'];ref=stmt_map[id(s)];suite=frame.f_locals['statements'];index=frame.f_locals['index'];assert suite[index] is s
   rec={'coordinate':len(visits),'statement_ref':ref,'current_suite_rows':[stmt_map[id(v)]['row'] for v in suite],'suite_index':index,'next_same_suite':stmt_map[id(suite[index+1])]['row'] if index+1<len(suite) else None,'before':state(builder),'function':builder.node.name,'returns':builder.returns,'action':'STOP' if 'term' in builder.block else None,'action_line':num if 'term' in builder.block else None,'classifier_queries':[]}
   visits.append(rec);active[frame]=rec
  elif num in actions:
   rec=active[frame];s=frame.f_locals['s'];action=actions[num]
   if action=='EXPR' and type(s) is not ast.Expr:return stmt_trace
   assert rec['action'] is None,(rec,action);rec['action']=action;rec['action_line']=num
  elif num==resume:
   rec=active[frame];assert rec['action']=='WHILE';before=state(frame.f_locals['self']);rec['while_continuation']={'state':before,'actual_selected_backedge':not before['terminated'],'line':num}
 elif event=='return':finalize(frame)
 return stmt_trace
def predicate_trace(frame,event,arg):
 if event=='return':
  e=frame.f_locals['e'];idx=frame.f_locals['idx'];ref=expr_map[id(e)];assert idx==ref['totality_node'] and type(arg) is bool and arg==(ref['actual_native_flag']==1)
  f=frame.f_back.f_back;classifier=f.f_code is stmt_code
  actual={'coordinate':len(queries),'node':idx,'expression_total':arg,'expression_ref':ref,'classifier_direct_statement_query':classifier}
  if classifier:
   rec=active[f];actual['statement_coordinate']=rec['coordinate'];rec['classifier_queries'].append(actual['coordinate'])
  queries.append(actual)
 return predicate_trace
def trace(frame,event,arg):
 if event=='call':
  if frame.f_code is stmt_code:return stmt_trace
  if frame.f_code.co_name=='predicate' and frame.f_code.co_filename==str(O/'hepta/hia_original_author_source_layout_native.py'):return predicate_trace
 return None
sentinel=[];compile_original=builtins.compile
def forbidden(*a,**k):sentinel.append('host parse');raise AssertionError('host parse reached')
def compile_guard(source,filename,mode,flags=0,*a,**kw):
 if flags & ast.PyCF_ONLY_AST:return forbidden()
 return compile_original(source,filename,mode,flags,*a,**kw)
with patch.object(selected,'_parse_source',observed_parse),patch.object(selected,'plan_author_scalar_totality',observed_total),patch.object(ast,'parse',forbidden),patch.object(tokenize,'tokenize',forbidden),patch.object(tokenize,'generate_tokens',forbidden),patch.object(builtins,'compile',compile_guard):
 sys.settrace(trace)
 try:res=gen.document_native_original_author_source_layout(**args)
 finally:sys.settrace(None)
assert not active and not sentinel and len(parse_capture)==len(flags_capture)==1
raw,folded,names,tr,mr,er,jr,lr,fr,cr,layout,native=res
assert verify_program(raw).sha256==prior['original_raw_core_sha256'] and verify_program(folded).sha256==prior['original_final_core_sha256'] and sha(render_assembly(folded).encode())==prior['original_final_author_sha256']
legacy=dict(zip(('totality_receipt','memo_receipt','expression_receipt','join_receipts','liveness_receipts','forward_receipt','fold_receipt'),(tr,mr,er,jr,lr,fr,cr),strict=True));assert json.loads(pack(legacy))==prior['actual_legacy_seven'] and json.loads(pack(layout))==prior['actual_layout_receipt'] and native==prior['actual_parser_canonical_receipt']
assert len(queries)==332 and [{'node':q['node'],'expression_total':q['expression_total']} for q in queries]==tr['selected_builder_expression_queries']
from collections import Counter
counts=Counter(v['action'] for v in visits);subset=sum(q['classifier_direct_statement_query'] for q in queries)
report={'status':'ACTUAL_ORIGINAL_HOST_STATEMENT_ACTION_TRACE_NO_NATIVE_CLASSIFIER_CLAIM','source_tree':'bd681547c4ae5c22ce911c5cc77cce1fdb72931d','source_sha256':native['source_sha256'],'native_layout_prior_sha256':sha(gzip.decompress(PRIOR.read_bytes())),'native_totality':flags_capture[0],'native_function_headers':fn_refs,'native_statement_rows_by_function':raw_stmt_by_function,'native_expression_rows_by_statement':list(raw_expr_by_statement.values()),'native_expr_bindings':sorted(expr_map.values(),key=lambda r:(r['function'],r['statement_row'],r['node'])),'actual_visits':visits,'actual_global_totality_queries':queries,'action_counts':dict(sorted(counts.items())),'actual_classifier_query_subset':subset,'actual_global_query_count':len(queries),'original_raw_core_sha256':verify_program(raw).sha256,'original_final_core_sha256':verify_program(folded).sha256,'original_author_sha256':sha(render_assembly(folded).encode()),'hosted_parse_sentinel_calls':sentinel,'runtime_branch_execution':False,'default_changed':False,'native_statement_action_implemented':False}
b=pack(report);(OUT/'REPORT.json.gz').write_bytes(gzip.compress(b,mtime=0));(OUT/'summary.json').write_text(json.dumps({'status':report['status'],'actual_visits':len(visits),'action_counts':report['action_counts'],'actual_classifier_query_subset':subset,'actual_global_query_count':len(queries),'raw_sha256':sha(b),'gzip_sha256':sha((OUT/'REPORT.json.gz').read_bytes()),'raw_bytes':len(b)},sort_keys=True,indent=2)+'\n');print((OUT/'summary.json').read_text())
