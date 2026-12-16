"""Static source transformation review only; no project/native image executes."""
import ast, copy, difflib, hashlib, json, pathlib
from textwrap import dedent
ROOT=pathlib.Path(__file__).resolve().parent
SOURCE=ROOT.parent/'target-path-source-001'
def pin(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
def fixed(name,git):
    raw=(SOURCE/name).read_bytes();assert pin(raw)['git_blob']==git;return raw
def assignment(tree,name):
    return ast.literal_eval(next(n.value for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id==name for t in n.targets)))
old=fixed('generate_hia_core_admission.py','34c16bc6e014e881bd008cd417eae85f61ebb673')
diag=fixed('hia_core_diagnostic_authorship.py','58fe1759b3a2d053290fa9b10d42ca315749a794')
keys_raw=fixed('generate_hia_core_json_frontend.py','6687faedaa735f31b596e2cfc7b1d54b35cc53dd')
shape=fixed('generate_hia_function_shape.py','65a59746b610615af8696e6d67fde3235dc4abfc')
program=fixed('generate_hia_program_shape.py','ead0a5cedfb5427653405b8a5c69522d7e2a5d2f')
tree=ast.parse(old);keys=assignment(ast.parse(keys_raw),'KEYS')
raw=(ROOT/'transform.py').read_text();newfn=next(n for n in ast.parse(raw).body if isinstance(n,ast.FunctionDef));addition=ast.get_source_segment(raw,newfn)+'\n\n\n'
candidate=old.decode();anchor='def source_program():\n';assert candidate.count(anchor)==1
candidate=candidate.replace(anchor,addition+anchor,1)
anchor='    body=linear_transfer_walks(body)\n';assert candidate.count(anchor)==1
candidate=candidate.replace(anchor,anchor+'    body=scalar_transfer_capability_guard(body)\n',1)
assert candidate.replace(addition,'',1).replace('    body=scalar_transfer_capability_guard(body)\n','',1)==old.decode()
(ROOT/'original').mkdir(exist_ok=True);(ROOT/'candidate').mkdir(exist_ok=True)
(ROOT/'original/generate_hia_core_admission.py').write_bytes(old)
(ROOT/'candidate/generate_hia_core_admission.py').write_text(candidate)
(ROOT/'SOURCE.diff').write_text(''.join(difflib.unified_diff(old.decode().splitlines(True),candidate.splitlines(True),fromfile='original/tools/generate_hia_core_admission.py',tofile='candidate/tools/generate_hia_core_admission.py')))
old_functions={n.name:ast.get_source_segment(old.decode(),n) for n in tree.body if isinstance(n,ast.FunctionDef)}
new_functions={n.name:ast.get_source_segment(candidate,n) for n in ast.parse(candidate).body if isinstance(n,ast.FunctionDef)}
unchanged=[name for name in old_functions if old_functions[name]==new_functions[name]]
assert set(old_functions)-set(unchanged)=={'source_program'}
assert new_functions['source_program'].replace('    body=scalar_transfer_capability_guard(body)\n','',1)==old_functions['source_program']

# Expand only the existing BODY's fixed diagnostic author as source data.
# Diagnostic literal offsets are opaque to the proposed guard. Full normal
# authorship/rendering, native compilation and semantic gates remain pending.
scope={'ast':ast,'dedent':dedent,'KEYS':keys}
cls=next(n for n in ast.parse(diag).body if isinstance(n,ast.ClassDef) and n.name=='DiagnosticAuthor')
linear=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='linear_transfer_walks')
exec(compile(ast.fix_missing_locations(ast.Module(body=[cls,linear,newfn],type_ignores=[])),'bounded-source-data-authors','exec'),scope)
body=ast.parse(scope['DiagnosticAuthor']().body_source(assignment(tree,'BODY'))).body
error_node=next(n.value for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='ERRORS' for t in n.targets))
errors={}
for k,v in zip(error_node.keys,error_node.values,strict=True):
    key=ast.literal_eval(k)
    if key=='NONE':
        assert ast.dump(v,include_attributes=False)==ast.dump(ast.parse('(1<<64)-1',mode='eval').body,include_attributes=False)
        errors[key]=(1<<64)-1
    else:errors[key]=ast.literal_eval(v)
constants={**errors,**{'K_'+name:1<<i for i,name in enumerate(keys)}}
class Expand(ast.NodeTransformer):
    def visit_Name(self,node):return ast.copy_location(ast.Constant(constants[node.id]),node) if node.id in constants else node
body=Expand().visit(ast.Module(body=body,type_ignores=[])).body
before=scope['linear_transfer_walks'](body);before=copy.deepcopy(before)
after=scope['scalar_transfer_capability_guard'](copy.deepcopy(before))
original_transfer=next(n for n in before if n.name=='transfer')
current_transfer=next(n for n in after if n.name=='transfer')
restored=copy.deepcopy(after);f=next(n for n in restored if n.name=='transfer')
f.body=[n for n in f.body if ast.unparse(n)!='edge_has_capabilities = 0']
guarded=0
for i,n in enumerate(f.body):
    if isinstance(n,ast.If) and ast.unparse(n.test)=='edge_has_capabilities != 0':
        assert len(n.body)==1 and isinstance(n.body[0],ast.While) and not n.orelse
        f.body[i]=n.body[0];guarded+=1
assert guarded==3
first=next(n for n in f.body if isinstance(n,ast.While) and ast.unparse(n.test)=='i < count(w, args)')
assert ast.unparse(first.body[1])=='edge_argument_type = value_type(w, name)'
assert ast.unparse(first.body[3])=='if edge_argument_type > 12:\n    edge_has_capabilities = 1'
del first.body[3];del first.body[1]
first.body[1].test.left=ast.parse('value_type(w, name)',mode='eval').body
assert ast.dump(ast.Module(body=restored,type_ignores=[]),include_attributes=False)==ast.dump(ast.Module(body=before,type_ignores=[]),include_attributes=False)
other=[n.name for n in before if n.name!='transfer']
for name in other:
    assert ast.dump(next(n for n in before if n.name==name),include_attributes=False)==ast.dump(next(n for n in after if n.name==name),include_attributes=False)
original_transfer_raw=(ast.unparse(original_transfer)+'\n').encode();current_transfer_raw=(ast.unparse(current_transfer)+'\n').encode()
(ROOT/'TRANSFER.original.py').write_bytes(original_transfer_raw);(ROOT/'TRANSFER.candidate.py').write_bytes(current_transfer_raw)
(ROOT/'TRANSFER.diff').write_text(''.join(difflib.unified_diff(original_transfer_raw.decode().splitlines(True),current_transfer_raw.decode().splitlines(True),fromfile='original transfer',tofile='candidate transfer')))
# All side effects in a skipped original loop are below its >12 predicate.
loops=[n for n in original_transfer.body if isinstance(n,ast.While) and ast.unparse(n.test)=='i < count(w, args)']
for loop in loops[1:]:
    outside=[n for n in loop.body if not (isinstance(n,ast.If) and ast.unparse(n.test)=='value_type(w, name) > 12')]
    calls={n.func.id for item in outside for n in ast.walk(item) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name)}
    assert calls<= {'definition','next_node'},calls
live_before=[n for n in original_transfer.body if isinstance(n,ast.While) and ast.unparse(n.test)=='i < get(o, 64)']
live_after=[n for n in current_transfer.body if isinstance(n,ast.While) and ast.unparse(n.test)=='i < get(o, 64)']
assert len(live_before)==len(live_after)==1 and ast.dump(live_before[0],include_attributes=False)==ast.dump(live_after[0],include_attributes=False)
report={'schema':'hepta.unactivated-scalar-edge-capability-source-review.v1','status':'STATIC_SOURCE_INVERSE_PASS_ONLY',
 'source_head':'27cf72205df9af0c740f13c1f54acc078ee2b0df','native_product_executed':False,'candidate_integrated':False,
 'original_author':pin(old),'candidate_author':pin(candidate.encode()),'source_diff':pin((ROOT/'SOURCE.diff').read_bytes()),
 'original_top_level_functions':len(old_functions),'unchanged_top_level_functions':unchanged,
 'source_program_only_adds_guard_author_call':True,'full_author_source_inverse_exact':True,
 'diagnostic_author':pin(diag),'keys_source':pin(keys_raw),'shape_source':pin(shape),'program_shape_source':pin(program),
 'body_template_functions':len(before),'only_changed_body_function':'transfer','other_body_functions_ast_identical':other,
 'four_original_type_and_capability_array_passes_retained':True,'three_capability_while_bodies_ast_unchanged':True,
 'original_value_availability_pass_retained':True,'original_live_owner_omission_pass_retained_unconditionally':True,
 'diagnostic_expansion_scope':'BODY only; offsets opaque; not a new complete rendered product',
 'transfer_original':pin(original_transfer_raw),'transfer_candidate':pin(current_transfer_raw),'full_body_ast_inverse_exact':True,
 'all_original_cold_selectors_and_limits_unchanged':True,'no_cross_call_or_cross_source_cache_added':True,
 'capacity_work_opportunity':{'two_actual_accepted_inputs':[148,199],'edges_each':1560,'scalar_edge_arguments_each':24960,'three_empty_pass_lookups_each':74880,'native_gain_measured':False},
 'remaining':['Independent source peer','Current complete normal author rendering and Core/capacity admission','Native old/new full-result equivalence for original complete positive and refusal domain','Same-source normal cold chain at original deadlines'],
 'assumptions_to_review':['Earlier unchanged availability/type checks establish all skipped names and node extents','definition/symbol(insert=0), next_node, and value_type read immutable metadata and do not mutate capability state','No shared mutable caller can alter the private admission buffers during a call']}
b=(json.dumps(report,indent=2,sort_keys=True)+'\n').encode();(ROOT/'STATIC_REVIEW.json').write_bytes(b)
print(json.dumps({'review':pin(b),'candidate':pin(candidate.encode()),'transfer':pin(current_transfer_raw)}))
