"""Independent original source AST membership and actual full raw output readback."""
if not __debug__:raise SystemExit('qualification requires active assertions')
import ast,gzip,hashlib,json,struct,sys
from pathlib import Path
R,D,PRIOR=map(lambda x:Path(x).resolve(),sys.argv[1:4]);sys.path.insert(0,str(R))
from tools import generate_hia_selfhost as gen
from tools.hia_selfhost_contract import validate_contract
from hepta.hia_agent_assembly import render_assembly
from schema import frame,MAGIC
from fixtures import modules
from reference import reference_flags
sha=lambda b:hashlib.sha256(b).hexdigest();raw=gzip.decompress((D/'REPORT.json.gz').read_bytes());r=json.loads(raw);contract=validate_contract(R);assert sha((R/'docs/HIA_SELFHOST_CORE_SUPPORT.json').read_bytes())==r['build']['current_support_sha256']
assert sha((D/'built/first.image.bin').read_bytes())==r['build']['actual_image_sha256'] and (D/'built/first.image.bin').read_bytes()==(D/'built/repeat.image.bin').read_bytes()
all_modules={'author':ast.parse(gen.source_program()),**modules()};flags0=None
# Separate original fixed-point rounds: use previous membership only and original
# Builder predicate, no selected raw native decisions.
def rounds(module):
 total=set();scalar=set(gen.TYPES)-{'readbuf','mutbuf','buffer','chain'};step=0
 while True:
  previous=set(total);builder=object.__new__(gen.Builder);builder.total_calls=previous
  def statements(body):
   for s in body:
    if isinstance(s,ast.Return):ok=builder.total_scalar_expression(s.value)
    elif isinstance(s,ast.Assign):ok=len(s.targets)==1 and isinstance(s.targets[0],ast.Name) and builder.total_scalar_expression(s.value)
    elif isinstance(s,ast.If):ok=builder.total_scalar_expression(s.test) and statements(s.body) and statements(s.orelse)
    else:ok=False
    if not ok:return False
   return True
  for n in module.body:
   if isinstance(n,ast.FunctionDef) and isinstance(n.returns,ast.Name) and n.returns.id in scalar and not (n.decorator_list or n.args.defaults or n.args.kw_defaults or n.args.vararg or n.args.kwarg or n.args.kwonlyargs or n.args.posonlyargs) and all(isinstance(a.annotation,ast.Name) and a.annotation.id in scalar for a in n.args.args) and statements(n.body):total.add(n.name)
  step+=1
  if total==previous:return step,total
for row in r['actual_ast_rows']:
 module=all_modules[row['label']];packet,names,objects,bindings,br,er=frame(module);n,e,m,root=struct.unpack_from('<4Q',packet,8)
 assert sha(packet)==row['frame_sha256'] and sha(ast.dump(module,include_attributes=False).encode())==row['module_ast_sha256']
 membership,flags,members=reference_flags(gen,module,names,objects);rr,tt=rounds(module);assert rr==row['fixed_point_rounds'] and membership==tt and sorted(membership)==row['actual_membership']
 expected=struct.pack('<4Q',MAGIC,n,m,rr)+flags+members;actual=bytes.fromhex(row['actual_output_hex']);assert actual==expected and sha(actual)==row['actual_output_sha256'] and sha(flags+members+b'\x6b'*24)==row['actual_workspace_sha256']
 if row['label']=='author':flags0=flags
 assert row['actual_return_bytes']==len(expected)
assert flags0 is not None
for q in r['actual_selected_builder_expression_queries']:assert 1<=q['node']<=len(flags0) and q['expression_total']==(flags0[q['node']-1]==1)
for n in r['actual_raw_refusals']:assert n['actual_status']==0xfffffffd and n['input_and_guards_unchanged'] and n['output_sha256']==sha(b'\xa5'*n['output_bytes']) and n['workspace_sha256']==sha(b'\x6b'*n['workspace_bytes'])
prior=gzip.decompress(PRIOR.read_bytes());assert sha(prior)=='d35f43b463eb12cdfa0c8c39285962828fdef61de32c68586f8b7db1045984c2';p=json.loads(prior);assert r['native_forwarding_receipt']==p['forward_receipt'] and r['native_fold_receipt']==p['native_fold_receipt']
actual=render_assembly(gen.document()[0]).encode();assert actual==(R/'examples/hia_bootstrap/selfhost.hepta').read_bytes() and sha(actual)==r['final_author_sha256'];assert validate_contract(R)==contract
print(json.dumps({'raw_report_sha256':sha(raw),'all_actual_ast_masks_reconstructed':len(r['actual_ast_rows']),'actual_ast_nodes_total':sum(x['node_count'] for x in r['actual_ast_rows']),'author_ast_nodes':r['actual_ast_rows'][0]['node_count'],'actual_selected_builder_expression_queries':len(r['actual_selected_builder_expression_queries']),'actual_raw_negative_count':len(r['actual_raw_refusals']),'exact_prior_2012_forward_and_fold_receipts':True,'final_author_sha256':sha(actual),'matching_current_cold':False},sort_keys=True))
