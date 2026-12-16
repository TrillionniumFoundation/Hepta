"""Pure-data check of the private-header read initialization precondition."""
from pathlib import Path
import ast,hashlib,json,time
P=Path(__file__).resolve().parent
R=Path('/tmp/hia-native-frame-opt-001/private-state/render-observation-001')
S=Path('/tmp/hia-native-frame-opt-001/private-state')
def pin(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
def wire(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()
def calls(f):return [o['attrs']['function'] for b in f['blocks'] for o in b['ops'] if o['op']=='call']
started=time.monotonic_ns()
raw=(R/'candidate.canonical.core.json').read_bytes()
assert pin(raw)['git_blob']=='4411ae7de7fb94ac192cdb5e07f388fd7016caa5'
d=json.loads(raw);fs={f['name']:f for f in d['functions']};f=fs['f0'];blocks={b['id']:b for b in f['blocks']}
pyraw=(S/'CANDIDATE_SOURCE.py.txt').read_bytes();assert pin(pyraw)['git_blob']=='864dbd9a7c2a477b1e577af9ff16e6fa8f3a0c67'
pt=ast.parse(pyraw);pfs={f.name:f for f in pt.body};names=json.loads((R/'candidate.names.json').read_bytes());assert names['private_header_word32']=='f127'
# Symbolic workspace transmission does not establish physical disjointness.
all_wfunctions={n:i for n,p in pfs.items() for i,a in enumerate(p.args.args) if a.arg=='w'}
graph={n:{c.func.id for c in ast.walk(p) if isinstance(c,ast.Call) and isinstance(c.func,ast.Name) and c.func.id in pfs} for n,p in pfs.items()}
relevant={'private_header_word32'}
while True:
 expanded=relevant | {n for n,targets in graph.items() if targets & relevant}
 if expanded==relevant:break
 relevant=expanded
wfunctions={n:i for n,i in all_wfunctions.items() if n in relevant}
assert relevant <= set(wfunctions)
w_edges=[];private=[]
for n,p in pfs.items():
 for node in ast.walk(p):
  if isinstance(node,(ast.Assign,ast.AnnAssign,ast.AugAssign,ast.NamedExpr)):
   targets=node.targets if isinstance(node,ast.Assign) else [node.target]
   assert not any(isinstance(t,ast.Name) and t.id=='w' for t in targets)
  if isinstance(node,ast.Call) and isinstance(node.func,ast.Name):
   target=node.func.id
   if target in wfunctions:
    ix=wfunctions[target]
    assert n in wfunctions and len(node.args)>ix and isinstance(node.args[ix],ast.Name) and node.args[ix].id=='w' and not node.keywords
    w_edges.append({'caller':n,'callee':target,'workspace_argument':ix,'line':node.lineno})
   if target=='private_header_word32':
    assert len(node.args)==2 and isinstance(node.args[1],ast.Constant) and type(node.args[1].value) is int
    at=node.args[1].value;assert 0<=at and at+8<=256
    private.append({'caller':n,'line':node.lineno,'offset':at,'old_extent':at+4,'new_extent':at+8})
assert len(private)==179
# Abstract only the f0 prefix until its actual complete 256-byte initialization.
# Unknown length comparisons branch both ways; phase remains exact zero.
# No target interpreter or source function is imported or executed.
U=('unknown',)
initparams=[('resource',i) for i in range(3)]
queue=[('b0',initparams,[])];seen=set();ends=[];steps=[];prefixcalls=[]
while queue:
 bid,args,path=queue.pop(0);key=(bid,tuple(args));assert key not in seen;seen.add(key)
 b=blocks[bid];assert len(args)==len(b['params']);env={p['name']:v for p,v in zip(b['params'],args)}
 path=path+[bid];initialized=False
 for oi,o in enumerate(b['ops']):
  op=o['op'];a=[env[n] for n in o['args']];val=U
  if op=='const':val=o['attrs']['value']
  elif op=='int.cast':val=a[0]
  elif op=='buffer.len':val=('length',a[0])
  elif op.startswith('compare.'):
   if all(type(x) is int for x in a):
    k=op[8:];val={'lt':a[0]<a[1],'gt':a[0]>a[1],'eq':a[0]==a[1],'ne':a[0]!=a[1],'le':a[0]<=a[1],'ge':a[0]>=a[1]}[k]
  elif op=='buffer.fill_range':
   assert a[0]==('resource',2)
   if a[1:]==[0,256,0]:
    initialized=True;ends.append({'kind':'initialized','path':path,'block':bid,'operation':oi,'region':[0,256],'fill_byte':0});break
   assert a[1:]==[924928,1536,0]
  elif op=='call':
   target=o['attrs']['function'];assert target=='f36' and a==[('resource',2),432,1]
   helper=fs[target];ops=[x for bb in helper['blocks'] for x in bb['ops']]
   assert len(helper['blocks'])==6 and not calls(helper)
   assert {x['op'] for x in ops}=={'buffer.len','int.cast','compare.le','const','int.sub.wrap','bool.and','buffer.store.u64.le','compare.lt','int.add.wrap','buffer.store','int.shr.checked'}
   # The generic writer has a short-range fallback, but no byte/word loads.
   assert not any(x['op'].startswith('buffer.load') for x in ops)
   prefixcalls.append({'block':bid,'operation':oi,'target':target,'arguments':a,'closed_helper_core':pin(wire(helper))})
   val=0
  else:raise AssertionError(('unexpected preinitialization operation',bid,oi,op))
  if o['out']:
   assert len(o['out'])==1;env[o['out'][0]['name']]=val
 if initialized:continue
 term=b['term'];kind=term['op']
 if kind=='ret':ends.append({'kind':'early-return','path':path,'values':[env[v] for v in term['values']]})
 else:
  if kind=='jump':edges=[term]
  else:
   assert kind=='branch';condition=env[term['cond']]
   edges=[term['then']] if condition is True else [term['else']] if condition is False else [term['then'],term['else']]
  for edge in edges:queue.append((edge['target'],[env[v] for v in edge['args']],path))
 steps.append({'block':bid,'path':path})
assert len([x for x in ends if x['kind']=='initialized'])==1
assert sorted(x['values'][0] for x in ends if x['kind']=='early-return')==[4294967294,4294967294,4294967295]
allops=sorted({o['op'] for fn in fs.values() for b in fn['blocks'] for o in b['ops']})
assert not any(x.startswith(('owner.','loan.','region.','chain.')) for x in allops)
result={'schema':'hepta.audit.private-header-initialization-data.v1','status':'LOCAL_HEADER_INITIALIZATION_RELATION_PASS',
 'candidate_core':pin(raw),'candidate_source':pin(pyraw),'entry':'f0','entry_workspace_minimum':1048576,
 'prefix_analysis':{'model':'constant propagation along actual Core prefix until header fill; unknown guards branch both ways','terminal_paths':ends,'prefix_calls':prefixcalls},
 'workspace_function_count':len(wfunctions),'workspace_argument_edges':w_edges,'private_reads':private,
 'entire_read_range_initialized_before_first_reachable_read':True,
 'initialization_is_local_not_a_caller_zero_fill_assumption':True,
 'high_word_is_discarded_by_mask_but_readability_is_separate':True,
 'public_entry_only':'f0; f127 is an internal typed import/export, not a public root',
 'retained_preconditions':['The external workspace is a live, writable and readable borrowed byte region for its declared 1 MiB extent.',
 'The local fill completes before continuation; a fill fault or termination is not treated as successful initialization.',
 'The workspace stays live through the call and is not invalidated or concurrently changed by an external agent.',
 'No arbitrary external call directly to the private helper is qualified.'],
 'nonclaims':['not a general initialized-memory proof for every HIA program','not target-machine or exhausted-budget equivalence','not a proof of physical nonaliasing from symbolic names'],
 'all_actual_core_operations':allops,'project_imports':0,'native_calls':0,'elapsed_ns':time.monotonic_ns()-started}
(P/'HEADER_INITIALIZATION.json').write_text(json.dumps(result,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
print(json.dumps({k:result[k] for k in ('status','workspace_function_count','entire_read_range_initialized_before_first_reachable_read','project_imports','native_calls','elapsed_ns')},ensure_ascii=False))
print(json.dumps({'workspace_edges':len(w_edges),'reads':len(private),'terminals':ends},ensure_ascii=False))
