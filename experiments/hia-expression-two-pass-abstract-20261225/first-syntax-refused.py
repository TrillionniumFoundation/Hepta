"""Independent source-level two-pass noninterference structure + abstract SMT.
No generated user program execution. Manual source-to-model boundary explicit.
"""
import ast,collections,ctypes,hashlib,importlib.util,json,pathlib,sys
P=pathlib.Path;W=P(__file__).resolve().parent;ROOT=W.parent;S=ROOT/'hia-wave23-native-author-expression-ast-prep';R=ROOT/'hia-wave17-recovered/wave19-preview/source';sha=lambda b:hashlib.sha256(b).hexdigest();source=(S/'expression-ast.hepta').read_bytes();image=(S/'built/first.image.bin').read_bytes();assert sha(source)=='b04dcf1206d5caffe6bdf06c0cfcc9c46693c2516983a9b6df10d05673acb3fb' and sha(image)=='4eaa0c93d82730434f1e8546c708ec8f24533fa6707bf026410a1cdf7a294664'
# Original generator is used only for its exact closed source text, not a selected AST author decision.
sys.path[:0]=[str(S),str(R)];spec=importlib.util.spec_from_file_location('frozen_expr_generator',S/'generate.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod);src=mod.BASE+'\n'+'\n'.join(mod.body(d,p) for d in range(5) for p in range(10));tree=ast.parse(src);functions={n.name:n for n in tree.body};assert len(functions)==73
formal={n:[a.arg for a in f.args.args] for n,f in functions.items()};writers={'new_node','child','node_finish'};entry='expression_plan';parents={child:node for root in functions.values() for node in ast.walk(root) for child in ast.iter_child_nodes(node)};graph=collections.defaultdict(set);mode_refs=collections.Counter();o_refs=collections.Counter();w_refs=collections.Counter();write_calls=collections.Counter();source_shape={}
def fname(call):assert isinstance(call.func,ast.Name);return call.func.id
def parent_argument(node,expected):
 par=parents[node];assert isinstance(par,ast.Call);name=fname(par);assert name in formal and expected in formal[name];idx=formal[name].index(expected);assert len(par.args)>idx and par.args[idx] is node;return name
for name,f in functions.items():
 for node in ast.walk(f):
  if isinstance(node,ast.Call):
   callee=fname(node)
   if callee in formal:graph[name].add(callee)
   else:assert callee in ('length','load_word','store_word','fill_range'),(name,callee)
   if callee in ('store_word','fill_range'):
    write_calls[name]+=1;assert name in writers|{entry};assert isinstance(node.args[0],ast.Name) and node.args[0].id=='o'
  if not isinstance(node,ast.Name) or not isinstance(node.ctx,ast.Load):continue
  if node.id=='mode':
   mode_refs[name]+=1
   if name in writers:
    assert isinstance(parents[node],ast.Compare) and parents[node] is f.body[0].test and ast.unparse(parents[node])=='mode != 0'
   else:parent_argument(node,'mode')
  if node.id=='o':
   o_refs[name]+=1;par=parents[node];assert isinstance(par,ast.Call);callee=fname(par)
   if callee in ('store_word','fill_range'):
    assert par.args[0] is node and name in writers|{entry}
   elif callee=='length':assert name in ('valid',entry) and par.args[0] is node
   else:parent_argument(node,'o')
  if node.id=='w':
   w_refs[name]+=1;par=parents[node];assert isinstance(par,ast.Call);callee=fname(par)
   if callee=='length':assert name=='valid' and par.args[0] is node
   else:assert name==entry and parent_argument(node,'w')=='valid'
  if node.id=='s':
   par=parents[node];assert isinstance(par,ast.Call);callee=fname(par)
   if callee in ('length','load_word'):assert par.args[0] is node
   else:parent_argument(node,'s')
 # No mode/array reassignment in the pure source DSL; no effectful operation beyond declared output stores.
 for node in ast.walk(f):
  if isinstance(node,ast.Name) and isinstance(node.ctx,ast.Store):assert node.id not in ('mode','s','o','w'),(name,node.id)
# Writers have one mode-controlled mutation block and a mode-independent return, including no return inside mutation block.
for name,expected in {'new_node':'id','child':'1','node_finish':'id'}.items():
 f=functions[name];assert len(f.body)==2 and isinstance(f.body[0],ast.If) and f.body[0].orelse==[] and ast.unparse(f.body[0].test)=='mode != 0' and isinstance(f.body[1],ast.Return) and ast.unparse(f.body[1].value)==expected
 assert not any(isinstance(x,(ast.Return,ast.While,ast.Break,ast.Continue)) for x in ast.walk(f.body[0]))
# Exactly one count-mode invocation, gate, and one emit-mode invocation with identical other arguments.
f=functions[entry];p1=f.body[2];gate=f.body[3];p2=f.body[4];assert isinstance(p1,ast.Assign) and ast.unparse(p1)=='plan = parse_0_0(s, o, 0, p, 0)';assert isinstance(gate,ast.If) and len(gate.body)==1 and ast.unparse(gate.body[0])=='return FAIL';assert isinstance(p2,ast.Expr) and ast.unparse(p2)=='parse_0_0(s, o, 1, p, 0)';assert '64 + 256 * node_count(plan) > length(o)' in ast.unparse(gate.test);assert ast.unparse(f.body[-1])=='return 64 + 256 * node_count(plan)';assert len(f.body[5:-1])==8 and all(isinstance(n,ast.Expr) and isinstance(n.value,ast.Call) and fname(n.value)=='store_word' for n in f.body[5:-1])
# Call graph acyclic despite bounded per-function loops. Induct on topological depth for mode-erased return behavior, conditional on memory-safe stores and immutable inputs.
visiting=set();done={}
def depth(n):
 if n in done:return done[n]
 assert n not in visiting;visiting.add(n);d=1+max((depth(c) for c in graph[n]),default=0);visiting.remove(n);done[n]=d;return d
for n in functions:depth(n)
# Actual generated Core second independent static readback: exact canonical hash and physical block/operation counts, memory-op roster.
from hepta.hia_agent_assembly import assemble_program
core=assemble_program(source.decode());assert core.sha256=='be91c847a5997d1a56febf83947b4ecf1536a55bafe6c31ab365c42d7db8e1e1';d=json.loads(core.canonical_bytes);assert len(d['functions'])==73 and sum(len(f['blocks']) for f in d['functions'])==870;roster=collections.Counter(o['op'] for f in d['functions'] for b in f['blocks'] for o in b['ops']);assert sum(roster.values())==2722
# Z3 abstract bitvector arithmetic obligations, actual native source correspondence manual.
z=ctypes.CDLL('libz3.so.4');z.Z3_mk_config.restype=ctypes.c_void_p;z.Z3_mk_context.argtypes=[ctypes.c_void_p];z.Z3_mk_context.restype=ctypes.c_void_p;z.Z3_del_config.argtypes=[ctypes.c_void_p];z.Z3_del_context.argtypes=[ctypes.c_void_p];z.Z3_eval_smtlib2_string.argtypes=[ctypes.c_void_p,ctypes.c_char_p];z.Z3_eval_smtlib2_string.restype=ctypes.c_char_p;z.Z3_get_version.argtypes=[ctypes.POINTER(ctypes.c_uint)]*4;vrs=[ctypes.c_uint() for _ in range(4)];z.Z3_get_version(*[ctypes.byref(x) for x in vrs]);version='.'.join(str(x.value) for x in vrs)
Q=W/'queries';Q.mkdir(exist_ok=True);rows=[]
def v(x):return f'(_ bv{x} 64)'
def op(n,a,b):return f'({n} {a} {b})'
def add(a,b):return op('bvadd',a,b)
def mul(a,b):return op('bvmul',a,b)
def sub(a,b):return op('bvsub',a,b)
def lt(a,b):return op('bvult',a,b)
def le(a,b):return op('bvule',a,b)
def eq(a,b):return op('=',a,b)
def nt(a):return f'(not {a})'
def OR(*a):return '(or '+' '.join(a)+')'
def decl(*a):return '\n'.join(f'(declare-const {x} (_ BitVec 64))' for x in a)
def solve(name,variables,conds,bad=None,expected='unsat'):
 text='(set-logic QF_BV)\n(set-option :timeout 10000)\n'+decl(*variables)+'\n'+'\n'.join(f'(assert {x})' for x in conds)+'\n'+(f'(assert {bad})\n' if bad else '')+'(check-sat)\n';p=Q/(name+'.smt2');p.write_text(text);cfg=z.Z3_mk_config();ctx=z.Z3_mk_context(cfg);z.Z3_del_config(cfg)
 try:actual=z.Z3_eval_smtlib2_string(ctx,text.encode()).decode().strip()
 finally:z.Z3_del_context(ctx)
 assert actual==expected,(name,actual,expected);rows.append({'name':name,'expected':expected,'actual':actual,'query_sha256':sha(p.read_bytes())})
n128=[le(v(1),'n'),le('n',v(128))];tok=lambda i:add(v(64),mul(v(32),i));out=lambda n:add(v(64),mul(v(256),n));row=lambda i:out(sub(i,v(1)))
solve('token_packet_extent',('n',),n128,OR(lt(tok('n'),v(96)),lt(v(4160),tok('n'))))
solve('token_word_range',('n','i'),n128+[lt('i','n')],OR(lt(add(tok('i'),v(31)),tok('i')),le(tok('n'),add(tok('i'),v(31)))))
solve('result_packet_extent',('n',),n128,OR(lt(out('n'),v(320)),lt(v(32832),out('n'))))
solve('allocated_row_full_fill_within_output',('n','id'),n128+[le(v(1),'id'),le('id','n')],OR(lt(row('id'),v(64)),le(out('n'),add(row('id'),v(255)))))
solve('max_child_argument_index_within_record',('i',),[le('i',v(16))],le(v(256),add(add(v(48),mul(v(8),'i')),v(7))))
solve('global_token_coordinate_no_overflow',('base','n','i'),n128+[le(v(1),'base'),le(add('base','n'),v(32766)),le('base',v(32766)),lt('i','n')],OR(lt(add('base','i'),'base'),lt(v(32765),add('base','i')))))
solve('node_id_append_bound',('n',),[lt('n',v(128))],OR(lt(add('n',v(1)),v(1)),lt(v(128),add('n',v(1)))))
packed=add(add(add(add('p',op('bvshl','n',v(8))),op('bvshl','r',v(16))),op('bvshl','a',v(24))),op('bvshl','b',v(32)))
constraints=[le('p',v(128)),le(v(1),'n'),le('n',v(128)),le(v(1),'r'),le('r','n'),le('a',v(127)),le('b',v(127)),le('a','b')]
errs=[]
for name,shift in [('p',0),('n',8),('r',16),('a',24),('b',32)]:errs.append(nt(eq(op('bvand',op('bvlshr',packed,v(shift)),v(255)),name)))
solve('packed_result_exact_field_roundtrip',('p','n','r','a','b'),constraints,OR(*errs,eq(packed,v(0))))
solve('exact_capacity_boundary_positive',('n','id'),[eq('n',v(128)),eq('id',v(128))],None,'sat')
report={'status':'PASS_SOURCE_MODE_ERASURE_STRUCTURE_AND_ABSTRACT_BOUNDS','native_source_sha256':sha(source),'native_image_sha256':sha(image),'canonical_core_sha256':core.sha256,'generator_file_sha256':sha((S/'generate.py').read_bytes()),'expanded_pre_constant_dsl_sha256':sha(src.encode()),'actual_core_functions':73,'actual_core_blocks':870,'actual_core_operations':2722,'max_acyclic_source_call_depth':max(done.values()),'source_call_graph':{k:sorted(v) for k,v in graph.items()},'source_mode_load_refs':dict(mode_refs),'source_output_resource_refs':dict(o_refs),'source_workspace_refs':dict(w_refs),'source_write_call_sites':dict(write_calls),'actual_core_memory_opcode_roster':{k:v for k,v in roster.items() if k.startswith('buffer.')},'actual_entry_two_pass_same_args_except_mode_and_explicit_gate':True,'writer_helpers_mode_only_write_and_return_mode_independent':True,'parser_no_output_content_read_or_input_workspace_writes':True,'z3_version':version,'actual_queries':rows,'limitations':['static structural mode-erasure audit of generator DSL and manually mapped bounds; does not mechanically prove all node-allocation invariants or compiled Core/machine refinement','conditional mode agreement assumes immutable disjoint input/output/workspace and no trap from output writes; local row range bounds assume valid allocated id<=plan count and child index<=16','actual B2b differential and native no-write observations are separate evidence; no generic Python or current/default/Agent admission'],'generated_program_execution':False};(W/'REPORT.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items() if k not in ('source_call_graph','source_mode_load_refs','source_output_resource_refs','source_workspace_refs','actual_queries')},indent=2))
