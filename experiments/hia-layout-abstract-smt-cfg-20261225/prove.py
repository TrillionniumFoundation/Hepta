"""SMT check of abstract HIALAY01 arithmetic/order/memory-range obligations.
This manually relates the source-level contract to formulas. It is NOT a proof
of the HIA binary/compiler, full CFG semantics, or actual call-side aliasing.
"""
import ctypes,hashlib,json,pathlib
P=pathlib.Path;W=P(__file__).resolve().parent;ROOT=W.parent;L=ROOT/'hia-author-layout-planner-prep';sha=lambda b:hashlib.sha256(b).hexdigest();summary=json.load(open(L/'proof/REPORT.json'));source=(L/'author-layout.hepta').read_bytes();image=(L/'proof/first.image.bin').read_bytes();assert sha(source)=='c880231148a462e561ee77a120b1058a83161432d189039a54bbbbebe02dd2f2' and sha(image)=='f2cd7ffc2da587208fe71a56caeafa15c19fcafce77f50633d0df399fd09b493';assert summary['status']=='PASS_HISTORICAL_NATIVE_CLOSED_LAYOUT_REPLAY'
z=ctypes.CDLL('libz3.so.4');z.Z3_mk_config.restype=ctypes.c_void_p;z.Z3_mk_context.argtypes=[ctypes.c_void_p];z.Z3_mk_context.restype=ctypes.c_void_p;z.Z3_del_config.argtypes=[ctypes.c_void_p];z.Z3_del_context.argtypes=[ctypes.c_void_p];z.Z3_eval_smtlib2_string.argtypes=[ctypes.c_void_p,ctypes.c_char_p];z.Z3_eval_smtlib2_string.restype=ctypes.c_char_p;z.Z3_get_version.argtypes=[ctypes.POINTER(ctypes.c_uint)]*4;vers=[ctypes.c_uint() for _ in range(4)];z.Z3_get_version(*[ctypes.byref(x) for x in vers]);version='.'.join(str(x.value) for x in vers)
Q=W/'queries';Q.mkdir(exist_ok=True);rows=[]
def v(x):return f'(_ bv{x} 64)'
def add(a,b):return f'(bvadd {a} {b})'
def mul(a,b):return f'(bvmul {a} {b})'
def lt(a,b):return f'(bvult {a} {b})'
def le(a,b):return f'(bvule {a} {b})'
def ge(a,b):return le(b,a)
def eq(a,b):return f'(= {a} {b})'
def nt(a):return f'(not {a})'
def AND(*a):return '(and '+' '.join(a)+')'
def OR(*a):return '(or '+' '.join(a)+')'
def decl(*a):return '\n'.join(f'(declare-const {x} (_ BitVec 64))' for x in a)
def solve(name,logic,declarations,conditions,violation,expected='unsat'):
 text=f'(set-logic {logic})\n(set-option :timeout 10000)\n'+declarations+'\n'+'\n'.join(f'(assert {c})' for c in conditions)+'\n'+(f'(assert {violation})\n' if violation else '')+'(check-sat)\n';f=Q/(name+'.smt2');f.write_text(text);cfg=z.Z3_mk_config();ctx=z.Z3_mk_context(cfg);z.Z3_del_config(cfg)
 try:out=z.Z3_eval_smtlib2_string(ctx,text.encode()).decode()
 finally:z.Z3_del_context(ctx)
 assert out.strip()==expected,(name,out,expected);rows.append({'query':name,'logic':logic,'expected':expected,'actual_z3_result':out.strip(),'smtlib_sha256':sha(f.read_bytes())})
rowin=lambda i:add(v(64),mul(v(24),i));keyat=lambda n,i:add(rowin(n),mul(v(8),i));extent=lambda n,q:keyat(n,q);rowout=lambda i:add(v(56),mul(v(24),i));boundn=lambda n:le(n,v(256));small=[boundn('n'),boundn('q')]
solve('input_extent_exact_max','QF_BV',decl('n','q'),small,OR(lt(extent('n','q'),v(64)),lt(v(8256),extent('n','q'))))
solve('environment_row_last_byte_in_extent','QF_BV',decl('n','q','i'),small+[lt('i','n')],OR(lt(add(rowin('i'),v(23)),rowin('i')),ge(add(rowin('i'),v(23)),extent('n','q'))))
solve('request_key_last_byte_in_extent','QF_BV',decl('n','q','i'),small+[lt('i','q')],OR(lt(add(keyat('n','i'),v(7)),keyat('n','i')),ge(add(keyat('n','i'),v(7)),extent('n','q'))))
solve('output_extent_exact_max','QF_BV',decl('r'),[boundn('r')],OR(lt(rowout('r'),v(56)),lt(v(6200),rowout('r'))))
solve('output_header_range','QF_BV',decl('r'),[boundn('r')],ge(v(55),rowout('r')))
solve('output_row_last_byte_in_extent','QF_BV',decl('r','i'),[boundn('r'),lt('i','r')],OR(lt(add(rowout('i'),v(23)),rowout('i')),ge(add(rowout('i'),v(23)),rowout('r'))))
base=[ge('s',v(1)),le('s',v(2049)),boundn('n'),le(add('s','n'),v(2049)),lt('b',v(256))]
solve('fresh_counter_and_block_range','QF_BV',decl('s','n','b'),base,OR(lt(add('s','n'),'s'),lt(v(2049),add('s','n')),lt(add('b',v(1)),v(1)),lt(v(256),add('b',v(1)))))
solve('fresh_allocated_id_bounded','QF_BV',decl('s','n','b','i'),base+[lt('i','n')],OR(lt(add('s','i'),'s'),lt(v(2048),add('s','i'))))
solve('fresh_unique_ids','QF_BV',decl('s','n','b','i','j'),base+[lt('i','n'),lt('j','n'),nt(eq('i','j'))],eq(add('s','i'),add('s','j')))
solve('fresh_disjoint_from_all_prior_live_slots','QF_BV',decl('s','n','b','i','old'),base+[lt('i','n'),ge('old',v(1)),lt('old','s')],eq(add('s','i'),'old'))
solve('fresh_empty_at_exhaustion_does_not_advance_slot','QF_BV',decl('s','n','b'),base+[eq('n',v(0)),eq('s',v(2049))],nt(eq(add('s','n'),'s')))
solve('fresh_nonempty_at_exhaustion_impossible','QF_BV',decl('s','n','b'),base+[eq('s',v(2049))],ge('n',v(1)))
solve('fresh_empty_exact_boundary_is_feasible','QF_BV',decl('s','n','b'),base+[eq('s',v(2049)),eq('n',v(0)),eq('b',v(255))],None,'sat')
solve('fresh_maximum_environment_exact_boundary_is_feasible','QF_BV',decl('s','n','b'),base+[eq('n',v(256)),eq('s',v(1793)),eq('b',v(255))],None,'sat')
solve('value_success_next_slot_no_overflow','QF_BV',decl('s'),[ge('s',v(1)),le('s',v(2048))],OR(ge('s',add('s',v(1))),lt(v(2049),add('s',v(1)))))
# Ordered lookup proof obligations: immutable unique environment key map.
# The actual implementation uses first matching index+1, or 0 if absent.
# These are abstract prefix induction obligations, not automated code-to-model equivalence.
D='(declare-const n Int)\n(declare-const i Int)\n(declare-const j Int)\n(declare-const k Int)\n(declare-const keys (Array Int Int))\n(declare-const slots (Array Int Int))\n(declare-const types (Array Int Int))'
finite=['(<= 0 n)','(<= n 256)','(<= 0 i)','(< i n)']
no_prefix='(forall ((x Int)) (=> (and (<= 0 x) (< x i)) (not (= (select keys x) k))))'
solve('lookup_loop_prefix_step','AUFLIA',D,finite+[no_prefix,'(not (= (select keys i) k))'],'(exists ((x Int)) (and (<= 0 x) (< x (+ i 1)) (= (select keys x) k)))')
solve('lookup_unique_matching_row','QF_AUFLIA',D,finite+['(<= 0 j)','(< j n)','(=> (not (= i j)) (not (= (select keys i) (select keys j))))','(= (select keys i) k)','(= (select keys j) k)'],'(not (= i j))')
solve('lookup_exact_selected_slot_type','QF_AUFLIA',D,finite+['(<= 0 j)','(< j n)','(=> (not (= i j)) (not (= (select keys i) (select keys j))))','(= (select keys i) k)','(= (select keys j) k)'],'(or (not (= (select slots i) (select slots j))) (not (= (select types i) (select types j))))')
# Repeated requested keys may match the same row; no allocation is made.
solve('jump_repeat_key_valid_witness','QF_AUFLIA',D,finite+['(<= 0 j)','(< j n)','(= n 1)','(= i 0)','(= j 0)','(= (select keys i) k)','(= (select keys j) k)'],None,'sat')
# Formal model scope and provenance explicitly separate actual machine image semantics.
report={'status':'PASS_ABSTRACT_SMT_OBLIGATIONS_ONLY','z3_version':version,'source_sha256':sha(source),'actual_historical_image_sha256':sha(image),'actual_native_differential_total':45110,'actual_native_controls':58,'query_count':len(rows),'unsat_proof_queries':sum(x['actual_z3_result']=='unsat' for x in rows),'sat_sanity_witness_queries':sum(x['actual_z3_result']=='sat' for x in rows),'queries':rows,'model_assumptions':['existing allocated SSA slots are in [1,next-1] where relevant; alias IDs allowed','ordered env keys unique within one packet; immutable disjoint input/output/workspace during native call','control and cap validation precede every output store in source algorithm; manually inspected source mapping, not machine-code proof','lookup scans prefix; existence and uniqueness established by full prevalidation; no unbounded original Builder claim'],'not_claimed':['verified HIA machine-code implementation','general compiler semantic correctness','proof of actual runtime memory non-aliasing','whole native author or current cold admission','default or Agent changes']};(W/'REPORT.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n');print(json.dumps({k:v for k,v in report.items() if k!='queries'},indent=2))
