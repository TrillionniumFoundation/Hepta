"""Actual native expression AST reconstruction and exact original author module replay."""
if not __debug__:raise SystemExit('qualification requires active assertions')
import ast,gzip,hashlib,json,struct,sys,importlib.util
from pathlib import Path
from schema import MAGIC,HEADER,ROW,frame,decode
R,LEXDIR,MODDIR,STMTDIR,SERDIR,MAP,PRIOR,IMAGE,SOURCE,OUT=map(lambda p:Path(p).resolve(),sys.argv[1:11]);sys.path.insert(0,str(R));from hepta.hia_json_preflight_native import NativeHiaJsonImage
from hepta.hia_author_cache_native import _invoke,AuthorMemoImage,make_memo_author_builder
from hepta.hia_author_expression_plan_native import AuthorExpressionImage,make_expression_author_builder
from hepta.hia_author_totality_native import plan_author_scalar_totality
from hepta.hia_author_forwarding_native import compact_authoring_cfg_native_forwarding
from hepta.hia_author_constant_fold_native import fold_authoring_constants_native
from hepta.hia_author_canonical_ast import canonical
from hepta.hia_program import verify_program
from hepta.hia_agent_assembly import render_assembly
from tools import generate_hia_selfhost as gen
from tests.test_hia_author_cache_native import builder_node,controls
sha=lambda b:hashlib.sha256(b).hexdigest();pack=lambda x:json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode('ascii');norm=lambda x:json.loads(json.dumps(x));assert not OUT.exists();OUT.mkdir();v='312' if sys.version_info[:2]==(3,12) else '314';source=(LEXDIR/f'author-{v}.source').read_bytes();assert sha(source)=='42069a43c4249d7ba114f756f0c4e165d5c289a1d8040f6353ad3da85b1dee71' and gen.source_program(byte_word_io=False).encode('ascii')==source;lexraw=gzip.decompress((LEXDIR/f'actual{v}/actual-original-token-ledger.bin.gz').read_bytes());modraw=gzip.decompress((MODDIR/f'actual{v}/actual-module-plan.bin.gz').read_bytes());stmt_raw=gzip.decompress((STMTDIR/f'actual{v}/REPORT.json.gz').read_bytes());assert sha(lexraw)=='66b7fe2a0f2947f85d86967208260360882a6a81c53f1f8756f453ca9dd2be5e' and sha(modraw)=='58b1918130c916d6dd5ddb94a00321865e2e61b90702f678820d0004e636876b' and sha(stmt_raw)=='d59af50c3e4654aaee0650ffe831d38ec5038a8f42ee00ad4d31ed4bd39964d5';stmt=json.loads(stmt_raw)
image=IMAGE.read_bytes();native_source=SOURCE.read_bytes();owner=NativeHiaJsonImage(image,sha(image));owner._bind_manifest_source(sha(native_source));li=(LEXDIR/'built-v2/first.image.bin').read_bytes();lexer=NativeHiaJsonImage(li,sha(li));lexer._bind_manifest_source(sha((LEXDIR/'lexer-v2.hepta').read_bytes()));si=(SERDIR/'built/first.image.bin').read_bytes();serializer=NativeHiaJsonImage(si,sha(si));serializer._bind_manifest_source(sha((SERDIR/'serializer.hepta').read_bytes()));assert sha(li)=='f5857e74efdb6fe58486c8e24d7a44f47b28bde875f603ca77234cef69d02f03' and sha(si)=='b21cfc965610f8ef12ac897e684328cd0d345d67f0193d2f9ca3a0e1d946c313';spec=importlib.util.spec_from_file_location('author_serializer_wire',SERDIR/'wire.py');sw=importlib.util.module_from_spec(spec);sys.modules[spec.name]=sw;spec.loader.exec_module(sw)
prior_legacy_raw=gzip.decompress((PRIOR/f'actual{v}/original-legacy-receipts.json.gz').read_bytes());assert sha(prior_legacy_raw)==('ebb16741b6111f871271b7ac2ac28a319e7ba39a7724de3890754401d4a7be83' if v=='312' else 'd40bd7855f12f4eebb68cb7f777b681a823162895360f09c4ed49256f525be89');prior_legacy=json.loads(prior_legacy_raw);selections=json.loads(MAP.read_bytes())['selections'];args={}
for k,s in selections.items():p=Path(s['manifest']);assert sha(p.read_bytes())==s['manifest_sha256'] and sha(Path(s['image_path']).read_bytes())==s['image_sha256'];args[k+'_manifest']=p;args[k+'_manifest_sha256']=s['manifest_sha256']
records=[];negative=[]
def tok(ledger,i):
 a,b,c,v=struct.unpack_from('<4Q',ledger,64+32*i);return {'kind':a&255,'sub':a>>8,'start':b&0xffffffff,'end':b>>32,'line':c&65535,'col':(c>>16)&65535,'end_line':(c>>32)&65535,'end_col':c>>48,'numeric':v}
def spelling(data,ledger,i):t=tok(ledger,i);return data[t['start']:t['end']].decode('ascii')
def locate(node,ledger,start,end):
 a,b=tok(ledger,start),tok(ledger,end);node.lineno=a['line'];node.col_offset=a['col'];node.end_lineno=b['end_line'];node.end_col_offset=b['end_col'];return node
def raw_name(data,ledger,i,ctx):return locate(ast.Name(id=spelling(data,ledger,i),ctx=ctx()),ledger,i,i)
BIN={6:ast.Add,7:ast.Sub,8:ast.Mult,9:ast.BitAnd,10:ast.BitOr,11:ast.BitXor,19:ast.LShift,20:ast.RShift};CMP={12:ast.Lt,13:ast.Gt,15:ast.Eq,16:ast.NotEq,17:ast.LtE,18:ast.GtE};BOOL={6:ast.And,7:ast.Or}
def materialize(data,ledger,desc,root):
 active=set();seen=set()
 def walk(i):
  assert 1<=i<=len(desc) and i not in active and i not in seen;active.add(i);seen.add(i);r=desc[i-1];k=r['kind'];op=r['subtype'];leaf=r['leaf_token'];children=[walk(j) for j in r['children']]
  if k==1:assert not children and leaf and op==0;node=ast.Name(id=spelling(data,ledger,leaf),ctx=ast.Load())
  elif k==2:
   assert not children and leaf;t=tok(ledger,leaf)
   if op==3:assert t['kind']==1 and t['sub'] in (8,9);value=t['sub']==8
   else:assert t['kind']==2 and t['sub']==op in (1,2);value=t['numeric']
   node=ast.Constant(value=value,kind=None)
  elif k==3:assert leaf==0 and len(children)==2;node=ast.BinOp(left=children[0],op=BIN[op](),right=children[1])
  elif k==4:assert leaf==0 and len(children)==2;node=ast.Compare(left=children[0],ops=[CMP[op]()],comparators=children[1:])
  elif k==5:assert leaf==0 and len(children)>=2;node=ast.BoolOp(op=BOOL[op](),values=children)
  elif k==6:assert leaf==0 and op==0 and children and type(children[0]) is ast.Name;node=ast.Call(func=children[0],args=children[1:],keywords=[])
  else:raise AssertionError('unknown native AST kind')
  active.remove(i);return locate(node,ledger,r['start_token'],r['end_token'])
 result=walk(root);assert len(seen)==len(desc);return result

def native_canonical(node):
 state=sw.State();body=[];receipts=[]
 for rows,final in sw.chunks(sw.neutral_ast_tokens(node)):
  p=sw.frame(state,rows,final);cap=min(sw.MAX_OUTPUT,sw.HEADER+6*len(p)+24);status,out,w=_invoke(serializer,si,p,cap,16);assert sw.HEADER<=status<=cap and out[status:]==b'\xa5'*(cap-status) and w==b'\x6b'*16;raw=out[:status];ns,payload=sw.decode(raw,state,len(rows),final);body.append(payload);receipts.append({'prior_state':[state.depth,state.top,state.root,state.sequence],'packet_sha256':sha(p),'actual_receipt_sha256':sha(raw),'actual_payload_sha256':sha(payload),'next_state':[ns.depth,ns.top,ns.root,ns.sequence]});state=ns
 assert state.root==2 and state.depth==state.top==0;return b''.join(body),receipts

def parse_native(label,data,ledger,x,y,cap=65536):
 assert 1<=x<=y and y-x+1<=128;p=frame(ledger[64+32*x:64+32*(y+1)],x,len(data));status,out,w=_invoke(owner,image,p,cap,16);assert 64<=status<=cap,(label,x,y,status,data[tok(ledger,x)['start']:tok(ledger,y)['end']]);assert out[status:]==b'\xa5'*(cap-status) and w==b'\x6b'*16;actual=out[:status];magic,n,root,tn,base,size,row,z=struct.unpack_from('<8Q',actual);assert magic==MAGIC and 1<=root<=n<=128 and tn==y-x+1 and base==x and size==len(data) and row==ROW and z==0 and len(actual)==64+ROW*n
 desc=[decode(actual[k:k+ROW]) for k in range(64,len(actual),ROW)];assert all(x<=d['start_token']<=d['end_token']<=y for d in desc);node=materialize(data,ledger,desc,root);canon,ser=native_canonical(node);records.append({'label':label,'packet_hex':p.hex(),'packet_sha256':sha(p),'actual_output_hex':actual.hex(),'actual_output_sha256':sha(actual),'native_nodes':n,'native_root_node':root,'actual_canonical_ast_sha256':sha(canon),'actual_canonical_ast_bytes':len(canon),'actual_canonical_serializer_chunks':ser,'input_and_guards_unchanged':True,'workspace_sha256':sha(w)});return node,canon

def module_plan_rows(raw):return [struct.unpack_from('<48Q',raw,64+384*i) for i in range(struct.unpack_from('<Q',raw,8)[0])]
def stmt_plan_rows(raw):return [struct.unpack_from('<16Q',raw,64+128*i) for i in range(struct.unpack_from('<Q',raw,8)[0])]
def build_module():
 fs=[];parsed=[]
 for j,(m,case) in enumerate(zip(module_plan_rows(modraw),stmt['actual_positive_records'][:126],strict=True)):
  rows=stmt_plan_rows(bytes.fromhex(case['actual_output_hex']));params=[]
  for i in range(m[8]):
   a,t=m[16+2*i:18+2*i];params.append(locate(ast.arg(arg=spelling(source,lexraw,a),annotation=raw_name(source,lexraw,t,ast.Load),type_comment=None),lexraw,a,t))
  fn=locate(ast.FunctionDef(name=spelling(source,lexraw,m[1]),args=ast.arguments(posonlyargs=[],args=params,vararg=None,kwonlyargs=[],kw_defaults=[],kwarg=None,defaults=[]),body=[],decorator_list=[],returns=raw_name(source,lexraw,m[2],ast.Load),type_comment=None,type_params=[]),lexraw,m[0],m[7]);map_nodes={}
  for i,r in enumerate(rows):
   k,st,en,x,y,target,nl,parent,branch,depth,attach,*rest=r;id=i+1
   if k==6:assert attach in map_nodes and type(map_nodes[attach]) is ast.If and x==y==target==0;continue
   node,canon=parse_native('original:'+fn.name+':'+str(id),source,lexraw,x,y);parsed.append((node,canon))
   if k==1:s=ast.Assign(targets=[raw_name(source,lexraw,target,ast.Store)],value=node,type_comment=None)
   elif k==2:s=ast.Return(value=node)
   elif k==3:assert type(node) is ast.Call;s=ast.Expr(value=node)
   elif k==4:s=ast.If(test=node,body=[],orelse=[])
   elif k==5:s=ast.While(test=node,body=[],orelse=[])
   else:raise AssertionError('unknown native statement kind')
   locate(s,lexraw,st,en);map_nodes[id]=s
   if parent==0:assert branch==0;fn.body.append(s)
   else:
    parent_node=map_nodes[parent]
    if branch==1 or branch==3:parent_node.body.append(s)
    elif branch==2:assert type(parent_node) is ast.If;parent_node.orelse.append(s)
    else:raise AssertionError('unknown native control branch')
  # Mechanical end-position propagation from the exact last native child; no syntax choice.
  for id,node in reversed(list(map_nodes.items())):
   if isinstance(node,(ast.If,ast.While)):
    children=node.orelse or node.body;assert children;node.end_lineno=children[-1].end_lineno;node.end_col_offset=children[-1].end_col_offset
  assert (fn.end_lineno,fn.end_col_offset)==(fn.body[-1].end_lineno,fn.body[-1].end_col_offset);fs.append(fn)
 return ast.Module(body=fs,type_ignores=[]),parsed

def native_author(module):
 members,flags,bindings,tr=plan_author_scalar_totality(module,manifest=args['totality_manifest'],manifest_sha256=args['totality_manifest_sha256']);queries=[]
 def pred(builder,e):
  assert builder.total_calls==members and id(e) in bindings;idx=bindings[id(e)];decision=flags[idx-1]==1;queries.append({'node':idx,'expression_total':decision});return decision
 names=gen._source_function_names(module.body);sig={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in module.body};fs=[]
 memo=AuthorMemoImage(manifest=args['memo_manifest'],manifest_sha256=args['memo_manifest_sha256']);expr=AuthorExpressionImage(manifest=args['expression_manifest'],manifest_sha256=args['expression_manifest_sha256'])
 with memo,expr:
  Builder=make_expression_author_builder(make_memo_author_builder(gen.Builder,memo,pred),expr)
  for n in module.body:
   b=Builder(n,names,sig,members);b.statements(n.body);fs.append({'name':names[n.name],'params':[b.param(x) for x in b.params],'returns':[b.returns],'effects':['read','write','trap'],'entry':'b0','blocks':b.blocks})
 rawdoc={'schema':gen.AUTHORING_SCHEMA,'module':'selfhost','functions':fs};checked=verify_program(rawdoc);compact,lr,fr=compact_authoring_cfg_native_forwarding(rawdoc,liveness_manifest=args['liveness_manifest'],liveness_manifest_sha256=args['liveness_manifest_sha256'],forward_manifest=args['forward_manifest'],forward_manifest_sha256=args['forward_manifest_sha256']);folded,cr=fold_authoring_constants_native(compact,manifest=args['fold_manifest'],manifest_sha256=args['fold_manifest_sha256']);return folded,names,checked.sha256,{**tr,'selected_builder_expression_queries':queries,'raw_author_core_sha256':checked.sha256},memo.receipt(),expr.receipt(),lr,fr,cr

def reference_expressions(module):
 result=[]
 def walk(body):
  for s in body:
   if isinstance(s,(ast.Assign,ast.Return,ast.Expr)):result.append(s.value)
   elif isinstance(s,(ast.If,ast.While)):result.append(s.test);walk(s.body);walk(s.orelse)
   else:raise AssertionError('outside original author scope')
 for fn in module.body:walk(fn.body)
 return result

def lex(data):
 status,out,w=_invoke(lexer,li,data,1048576,16);assert 64<=status<=1048576 and out[status:]==b'\xa5'*(1048576-status) and w==b'\x6b'*16;return out[:status]
def fixture(expr_text):
 data=('x='+expr_text+'\n').encode('ascii');ledger=lex(data);n=struct.unpack_from('<Q',ledger,8)[0];assert tok(ledger,1)['kind']==1 and tok(ledger,2)['sub']==5 and tok(ledger,n-2)['kind']==4;return data,ledger,3,n-3

def refuse(label,p,cap=1024,work=16):
 status,out,w=_invoke(owner,image,p,cap,work);assert status==0xfffffffd and out==b'\xa5'*cap and w==b'\x6b'*work,(label,status);negative.append({'label':label,'packet_hex':p.hex(),'packet_sha256':sha(p),'capacity':cap,'workspace':work,'status':status,'output_sha256':sha(out),'workspace_sha256':sha(w),'input_and_guards_unchanged':True})
try:
 # Selected path reconstructs from raw native records, no CPython AST parse invocation.
 rebuilt,expressions=build_module();assert len(rebuilt.body)==126 and len(expressions)==2782
 full_canonical,module_ser=native_canonical(rebuilt);assert sha(full_canonical)=='f9d7a8839e586479ed6bf9bcad43966d00c787e9c12691c0bf7c4ed54f150bf6'
 actual,actual_names,rawsha,tr,mr,er,lr,fr,cr=native_author(rebuilt);assert rawsha=='d6cd67d02c481798f941c586a643486b2bb28f38ee574dd1f1b173ed0ed1f463';assert sha(render_assembly(actual).encode())=='30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35';assert norm(tr)==prior_legacy['native_totality'] and norm(mr)==prior_legacy['native_memo'] and norm(er)==prior_legacy['native_expression'] and norm(lr)==prior_legacy['native_liveness'] and norm(fr)==prior_legacy['native_forwarding'] and norm(cr)==prior_legacy['native_fold']
 # Independent CPython reference first invoked after actual native parse, serialize and author production.
 reference=ast.parse(source.decode('ascii'));refexpr=reference_expressions(reference);assert len(refexpr)==len(expressions)==2782
 for i,((x,b),y) in enumerate(zip(expressions,refexpr,strict=True)):
  assert ast.dump(x,include_attributes=True)==ast.dump(y,include_attributes=True),(i,ast.dump(x,include_attributes=True),ast.dump(y,include_attributes=True));assert b==canonical(y)[0]
 assert ast.dump(rebuilt,include_attributes=True)==ast.dump(reference,include_attributes=True) and full_canonical==canonical(reference)[0];assert gen.document()[0]==actual and gen.document(compact=False)[1]==actual_names
 original_count=len(records);assert original_count==2782
 for text in ('a+b*c','(a+b)*c','a+(b*c)','a-b-c','a<<b+1','a&b^c|d','a and b and c','(a and b) and c','a and (b and c)','a or b and c','a==b or c!=d','f()','f(a,g(b),c)','(((a)))','((((a))))','0xffffffffffffffff','18446744073709551615','True','False','f('+','.join('a' for _ in range(16))+')','f((a+b),((b+c)),g(d))','a<(b+c)'):
  data,ledger,x,y=fixture(text);node,b=parse_native('synthetic:'+text,data,ledger,x,y);expected=ast.parse(data.decode('ascii')).body[0].value;assert ast.dump(node,include_attributes=True)==ast.dump(expected,include_attributes=True),(text,ast.dump(node,include_attributes=True),ast.dump(expected,include_attributes=True));assert b==canonical(expected)[0]
 for text in ('a+','a<b<c','a and','a,,b','a b','(a)(b)','f(a,)','f('+','.join('a' for _ in range(17))+')','(((((a)))))','a=1','f(a=1)','f(a)(b)','(a,b)','()','a:b','a->b','a and or b'):
  data,ledger,x,y=fixture(text);refuse('syntax:'+text,frame(ledger[64+32*x:64+32*(y+1)],x,len(data)))
 data,ledger,x,y=fixture('a+b');p=frame(ledger[64+32*x:64+32*(y+1)],x,len(data))
 def mutation(b,w,v):q=bytearray(b);struct.pack_into('<Q',q,8*w,v);return bytes(q)
 for name,w,value in [('magic',0,0),('count-zero',1,0),('count-high',1,129),('base-zero',2,0),('base-high',2,32767),('source-zero',3,0),('source-high',3,1048577),('reserved',4,1),('token-kind-zero',8,0),('token-keyword-unsupported',8,1+256),('token-position-invalid',10,0),('token-numeric-on-name',11,1)]:refuse(name,mutation(p,w,value))
 refuse('truncated',p[:-1]);refuse('trailing',p+b'\0');refuse('input-cap',p+b'\0'*1048576)
 for c in (0,63,64,831,1048577):refuse('capacity-'+str(c),p,c)
 for w in (0,15,65):refuse('workspace-'+str(w),p,1024,w)
finally:owner._mapping.close();lexer._mapping.close();serializer._mapping.close()
report={'status':'SCOPED_NATIVE_ORIGINAL_AUTHOR_EXPRESSION_AST_AND_MODULE_RECONSTRUCTION_PASS','source_sha256':sha(source),'native_expr_source_sha256':sha(native_source),'native_expr_image_sha256':sha(image),'actual_original_expression_ranges':2782,'actual_original_functions':126,'actual_expression_ast_nodes':sum(r['native_nodes'] for r in records[:2782]),'actual_synthetic_expression_cases':len(records)-2782,'actual_raw_refusals':negative,'actual_expression_records':records,'full_native_reconstructed_canonical_module_sha256':sha(full_canonical),'full_native_canonical_module_bytes':len(full_canonical),'actual_full_module_serializer_chunks':module_ser,'original_raw_core_sha256':rawsha,'original_author_sha256':sha(render_assembly(actual).encode()),'original_native_author_receipts_exact':True,'selected_source_module_reconstruction_used_cpython_ast_parse':False,'actual_body_control_end_position_relay':'last native structural child end span, no host syntax parse','generic_python_admission':False,'default_changed':False,'matching_current_cold':False};raw=pack(report);(OUT/'REPORT.json.gz').write_bytes(gzip.compress(raw,mtime=0));(OUT/'canonical-module.json.gz').write_bytes(gzip.compress(full_canonical,mtime=0));(OUT/'runtime.json').write_text(json.dumps({'runtime':sys.version,'raw_report_sha256':sha(raw),'original_legacy_author_receipts_exact_in_this_runtime':True,'old_314_legacy_cross_runtime_profile_not_retagged':True},sort_keys=True,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items() if k not in ('actual_raw_refusals','actual_expression_records','actual_full_module_serializer_chunks')},sort_keys=True));print('raw_refusals',len(negative),'raw_sha256',sha(raw),'gzip_sha256',sha((OUT/'REPORT.json.gz').read_bytes()))
