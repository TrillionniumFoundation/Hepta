"""Source-only provenance census. No project imports, template evaluation or native execution."""
from pathlib import Path
import ast,hashlib,json,sys
D=Path(__file__).resolve().parent;R=Path(sys.argv[1]).resolve();H=lambda b:hashlib.sha256(b).hexdigest()
g=R/'tools/generate_hia_selfhost.py';raw=g.read_bytes();assert H(raw)=='4e2d0fdfe48669922d96fb182d82e0971f3c22688f67053bf5e3eba1149cf764'
t=ast.parse(raw.decode());imports={}
for n in t.body:
 if isinstance(n,ast.ImportFrom) and n.module and n.module.startswith('tools.hia_selfhost_'):
  for a in n.names:imports[a.asname or a.name]=(n.module,a.name)
def node_meta(src,n):
 text=ast.get_source_segment(src,n);assert text is not None
 return {'line_start':n.lineno,'line_end':n.end_lineno,'syntax_sha256':H(text.encode()),'syntax_bytes':len(text.encode()),'node_kind':type(n).__name__}
components=[]
for n in t.body:
 if isinstance(n,ast.Assign) and any(isinstance(a,ast.Name) and a.id=='SOURCE' for a in n.targets) or isinstance(n,ast.AugAssign) and isinstance(n.target,ast.Name) and n.target.id=='SOURCE':
  v=n.value;row=node_meta(raw.decode(),n);row['ordinal']=len(components)+1;row['value_kind']=type(v).__name__
  if isinstance(v,ast.Constant) and isinstance(v.value,str):row.update({'literal_bytes':len(v.value.encode()),'literal_sha256':H(v.value.encode())})
  elif isinstance(v,ast.Name) or isinstance(v,ast.Call) and isinstance(v.func,ast.Name):
   alias=v.id if isinstance(v,ast.Name) else v.func.id;mod,symbol=imports[alias];p=R/(mod.replace('.','/')+'.py');b=p.read_bytes();st=b.decode();mt=ast.parse(st);row.update({'module':str(p.relative_to(R)),'module_sha256':H(b),'symbol':symbol,'symbol_nodes':[]});
   for x in mt.body:
    matched=isinstance(x,ast.FunctionDef) and x.name==symbol or isinstance(x,ast.Assign) and any(isinstance(a,ast.Name) and a.id==symbol for a in x.targets) or isinstance(x,ast.AugAssign) and isinstance(x.target,ast.Name) and x.target.id==symbol
    if matched:row['symbol_nodes'].append(node_meta(st,x))
   assert row['symbol_nodes']
  else:raise AssertionError(ast.dump(v)[:160])
  components.append(row)
assert len(components)==14
sp=next(x for x in t.body if isinstance(x,ast.FunctionDef) and x.name=='source_program')
# Exact syntactic inventory only; no execution/importing of the generator.
transform_nodes=[]
for x in ast.walk(sp):
 if isinstance(x,ast.Call):
  if isinstance(x.func,ast.Attribute) and x.func.attr in ('replace','sub','subn'):
   transform_nodes.append({'method':x.func.attr,**node_meta(raw.decode(),x)})
assert len(transform_nodes)==10
extra={}
for alias in ('keyword_source','effect_source','MAX_INSTRUCTIONS','MAX_CORE_NODES','MAX_RELOCATIONS','SCHEMA_STATE'):
 mod,sym=imports[alias];p=R/(mod.replace('.','/')+'.py');b=p.read_bytes();extra[alias]={'module':str(p.relative_to(R)),'symbol':sym,'sha256':H(b)}
report={'status':'STATIC_ORIGINAL_SOURCE_PROVENANCE_NOT_TEMPLATE_CAPTURE','generator_sha256':H(raw),'source_components':components,'source_program':node_meta(raw.decode(),sp),'text_transform_call_sites':sorted(transform_nodes,key=lambda q:q['line_start']),'extra_imported_producers_and_constants':extra,'raw_pretransform_source_captured':False,'legacy_selected_default_changed':False,'native_executed':False}
p=D/'STATIC-PROVENANCE.json';assert not p.exists();p.write_text(json.dumps(report,sort_keys=True,indent=2)+'\n');print('components',len(components),'transform_call_sites',len(transform_nodes),'report_sha256',H(p.read_bytes()))
