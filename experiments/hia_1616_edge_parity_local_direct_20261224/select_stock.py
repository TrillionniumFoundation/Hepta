"""Select only exact existing empty-effect scalar function bodies; no codegen.

Sum exports originate in the actual original native B3 stock export fixture.
Branch/affine and pure loop are exact other stock functions, explicitly selected
for a fresh current B3 admission; not presumed to have prior B3 coverage.
"""
from pathlib import Path
from hashlib import sha256
import ast,copy,json,sys
from hepta.hia_agent_assembly import assemble_program,render_assembly
from hepta.hia_program import verify_program
from tools.hia_selfhost_exports_cases import document as stock_export_document,assembly as stock_export_assembly
EXPORTS=['sum_2','sum_8','affine17','branch_mix','edge_swap']

def sha(x):return sha256(x).hexdigest()
def require(x,m):
 if not x:raise RuntimeError(m)
def param(n,t):return {'name':n,'type':t}
def operation(op,args=(),out=(),**attrs):return {'op':op,'args':list(args),'out':[param(n,t) for n,t in out],'attrs':attrs}
def constant(n,t,v):return operation('const',out=[(n,t)],value=v)
def block(n,params,ops,term):return {'id':n,'params':[param(k,t) for k,t in params],'ops':ops,'term':term}
def function(n,params,returns,effects,blocks):return {'name':n,'params':[param(k,t) for k,t in params],'returns':returns,'effects':effects,'entry':'entry','blocks':blocks}
def ret(*v):return {'op':'ret','values':list(v)}
def jump(target,*args):return {'op':'jump','target':target,'args':list(args)}
def branch(cond,yes,ya,no,na):return {'op':'branch','cond':cond,'then':{'target':yes,'args':ya},'else':{'target':no,'args':na}}
HELPERS={x.__name__:x for x in (operation,constant,block,function,ret,jump,branch)}

def select_edge(raw):
 # Evaluate only this explicitly known pure stock fixture's literal AST helper
 # calls; never import/run the whole test module or construct unrelated fixtures.
 code=raw.decode();tree=ast.parse(code);fn=next(x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name=='scalar_document');params=None;calls=[]
 for node in fn.body:
  if isinstance(node,ast.Assign) and len(node.targets)==1 and isinstance(node.targets[0],ast.Name) and node.targets[0].id=='params':
   try:params=ast.literal_eval(node.value)
   except (ValueError,SyntaxError):params=None
  if isinstance(node,ast.Expr) and isinstance(node.value,ast.Call) and isinstance(node.value.func,ast.Attribute) and node.value.func.attr=='append' and len(node.value.args)==1:
   c=node.value.args[0]
   if isinstance(c,ast.Call) and isinstance(c.func,ast.Name) and c.func.id=='function' and c.args and isinstance(c.args[0],ast.Constant) and c.args[0].value=='edge_swap':calls.append((c,params))
 require(len(calls)==1 and calls[0][1]==[('a','u64'),('b','u64'),('n','u64')],'exact selected stock pure loop')
 def literal(n):
  if isinstance(n,ast.Constant):return n.value
  if isinstance(n,ast.Name):require(n.id=='params','only known params');return calls[0][1]
  if isinstance(n,(ast.List,ast.Tuple)):return (list if isinstance(n,ast.List) else tuple)(literal(z) for z in n.elts)
  if isinstance(n,ast.Call):
   require(isinstance(n.func,ast.Name) and n.func.id in HELPERS and all(x.arg is not None for x in n.keywords),'only known pure fixture constructors')
   return HELPERS[n.func.id](*[literal(z) for z in n.args],**{x.arg:literal(x.value) for x in n.keywords})
  raise RuntimeError('unexpected AST')
 f=literal(calls[0][0]);return f,sha(ast.get_source_segment(code,calls[0][0]).encode())

def selection(repo):
 exp=repo/'tools/hia_selfhost_exports_cases.py';branchpath=repo/'tests/fixtures/hia_x64_acyclic_branch/branch.hepta';affpath=repo/'tests/fixtures/hia_x64_scaled_affine/affine.hepta';edgepath=repo/'tests/test_hia_program_native.py'
 doc=stock_export_document();stock=stock_export_assembly(doc);sums={f['name']:f for f in doc['functions']};branchdoc=assemble_program(branchpath.read_bytes()).as_dict();affdoc=assemble_program(affpath.read_bytes()).as_dict();edge,edge_ast_sha=select_edge(edgepath.read_bytes())
 fs=[copy.deepcopy(sums['sum_2']),copy.deepcopy(sums['sum_8']),next(f for f in affdoc['functions'] if f['name']=='affine17'),next(f for f in branchdoc['functions'] if f['name']=='branch_mix'),edge]
 for f in fs:
  require(f['effects']==[] and f['returns']==['u64'] and all(p['type']=='u64' for p in f['params']) and all(p['type']=='u64' for b in f['blocks'] for p in b['params']) and all(o['op'] in {'const','int.add.wrap','int.sub.wrap','int.mul.wrap','compare.lt','compare.ne'} for b in f['blocks'] for o in b['ops']) and all(b['term']['op'] in {'ret','branch','jump'} for b in f['blocks']),'pure scalar arithmetic/branch/loop only')
 combined={'schema':'hepta.hia.program.v8','module':'stock_arithmetic_comparison','exports':EXPORTS,'functions':fs};checked=verify_program(combined);raw=render_assembly(checked).encode();q=assemble_program(raw)
 require(q.canonical_bytes==checked.canonical_bytes and q.as_dict()['functions']==fs and q.as_dict()['exports']==EXPORTS,'exact stock function body and export projection')
 report={'schema':'hepta.audit.stock-pure-arithmetic-source-selection.v1','source_module':'stock_arithmetic_comparison','source_sha256':sha(raw),'canonical_core_sha256':q.sha256,'exports':EXPORTS,'source_files':{str(p.relative_to(repo)):sha(p.read_bytes()) for p in (exp,branchpath,affpath,edgepath)},'stock_original_explicit_export_assembly_sha256':sha(stock),'edge_swap_selected_stock_ast_sha256':edge_ast_sha,'all_function_bodies_exact_selected_stock':True,'no_effect_modification':True,'functions':len(fs),'blocks':sum(len(f['blocks']) for f in fs),'ops':sum(len(b['ops']) for f in fs for b in f['blocks']),'signature_arity':{f['name']:len(f['params']) for f in fs},'previous_B3_stock_exports':['sum_2','sum_8'],'new_current_B3_admission_required':['affine17','branch_mix','edge_swap']}
 return raw,q,report,fs
if __name__=='__main__':
 repo=Path(sys.argv[1]);dest=Path(sys.argv[2]);dest.mkdir(exist_ok=False);raw,core,r,fs=selection(repo);(dest/'stock.hepta').write_bytes(raw);(dest/'selection.json').write_text(json.dumps(r,sort_keys=True,indent=2)+'\n');print(json.dumps(r,sort_keys=True))
