"""Explicit classic source-only f37 direct checked read inlining at frozen caller groups."""
import argparse,ast,hashlib,json,sys,collections
from pathlib import Path
D=Path(__file__).resolve().parent
GEN='2830c3ff7a19c40132b49b554d1abbbff8c41d7a566f956fc8967a1cd6172bb8'
ORIG='30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35'
def h(b):return hashlib.sha256(b).hexdigest()
def j(p,v):p.write_text(json.dumps(v,sort_keys=True,indent=2)+'\n')
def transform(text,selected):
 assert text.isascii();a=ast.parse(text).body;assert len(a)==126
 offsets=[0]
 for l in text.splitlines(keepends=True):offsets.append(offsets[-1]+len(l))
 def calls(f,name):return [n for n in ast.walk(f) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id==name]
 chosen={x['author']:x['sites'] for x in selected};edits=[];roster=[]
 for f in a:
  if f.name not in chosen:continue
  c=calls(f,'get');assert len(c)==chosen[f.name]
  # The selected original functions may also contain preexisting direct loads.
  # Mark exact replacement source spans, then independently reverse by matching
  # the unchanged original AST call order, not every direct load indiscriminately.
  for n in c:
   assert len(n.args)==2 and not n.keywords
   x=n.func;begin=offsets[x.lineno-1]+x.col_offset;end=offsets[x.end_lineno-1]+x.end_col_offset
   assert text[begin:end]=='get';edits.append((begin,end,'load_word'));roster.append({'caller':f.name,'line':n.lineno,'column':n.col_offset,'arguments':[ast.dump(v) for v in n.args]})
 assert len(edits)==26
 new=text
 for b,e,s in sorted(edits,reverse=True):new=new[:b]+s+new[e:]
 nodes=ast.parse(new).body;assert len(nodes)==len(a)
 # Structural reverse using parallel recursive original/new ASTs.
 seen=[]
 def compare(o,n,caller):
  if isinstance(o,ast.Call) and isinstance(o.func,ast.Name) and o.func.id=='get' and caller in chosen:
   assert isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=='load_word'
   n.func.id='get';seen.append(caller)
  assert type(o)==type(n)
  if isinstance(o,ast.AST):
   for field in o._fields:compare(getattr(o,field),getattr(n,field),caller)
  elif isinstance(o,list):
   assert len(o)==len(n)
   for x,y in zip(o,n):compare(x,y,caller)
  else:assert o==n
 for o,n in zip(a,nodes):compare(o,n,o.name)
 assert collections.Counter(seen)==chosen and all(ast.dump(x)==ast.dump(y) for x,y in zip(a,nodes))
 return new,roster
def generate(root,out):
 sys.path.insert(0,str(root));import tools.generate_hia_selfhost as base
 from hepta.hia_agent_assembly import assemble_program,render_assembly
 from tools.hia_selfhost_limits import MAX_FUNCTIONS,MAX_BLOCKS,MAX_INSTRUCTIONS
 assert h((root/'tools/generate_hia_selfhost.py').read_bytes())==GEN
 original=(root/'examples/hia_bootstrap/selfhost.hepta').read_bytes();assert h(original)==ORIG
 f=json.loads((D/'publish/frozen-target.json').read_bytes());assert f['status']=='FROZEN_TARGET_BEFORE_SOURCE_EDIT' and f['selected_callsite_count']==26 and f['selected_actual_calls']==9267
 selected=f['selected_groups'];text=base.source_program();new,roster=transform(text,selected)
 old,names=base.document();assert render_assembly(old).encode()==original and names['get']=='f37'
 nodes=ast.parse(new).body;oldnodes=ast.parse(text).body;assert base.total_scalar_functions(oldnodes)==base.total_scalar_functions(nodes)
 raw,n2=base.document(compact=False);assert n2==names
 sigs={n.name:([x.annotation.id for x in n.args.args],n.returns.id) for n in nodes};total=base.total_scalar_functions(nodes)
 # Replace only selected authored functions using original Builder, leaving raw
 # original f37 and every unrelated authored function byte-identical.
 byname={n.name:n for n in nodes};which={x['core'] for x in selected}
 for x in selected:
  n=byname[x['author']];b=base.Builder(n,names,sigs,total);b.statements(n.body)
  raw['functions'][x['ordinal']]={'name':names[n.name],'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['read','write','trap'],'entry':'b0','blocks':b.blocks}
 candidate=base.fold_authoring_constants(base.compact_authoring_cfg(raw))
 assert candidate['functions'][37]==old['functions'][37]
 changed={n['name'] for p,n in zip(old['functions'],candidate['functions']) if p!=n};assert changed==which
 def get_sites(doc):return [(f['name'],b['id'],i) for f in doc['functions'] for b in f['blocks'] for i,o in enumerate(b['ops']) if o['op']=='call' and o['attrs']['function']=='f37']
 assert len(get_sites(old))==249 and len(get_sites(candidate))==223
 assert [x for x in get_sites(old) if x[0] not in which]==get_sites(candidate)
 # Direct read count increases by exactly 26; no existing reads removed.
 def count_word(doc,f=''):return sum(o['op']=='buffer.load.u64.le' for x in doc['functions'] if not f or x['name']==f for b in x['blocks'] for o in b['ops'])
 assert count_word(candidate)-count_word(old)==26
 for x in selected:assert count_word(candidate,x['core'])-count_word(old,x['core'])==x['sites']
 assert render_assembly(base.document()[0]).encode()==original
 blocks=lambda d:sum(len(f['blocks']) for f in d['functions'])
 instr=lambda d:sum(len(b['ops']) for f in d['functions'] for b in f['blocks'])
 counts={'original_functions':len(old['functions']),'candidate_functions':len(candidate['functions']),'original_blocks':blocks(old),'candidate_blocks':blocks(candidate),'original_instructions':instr(old),'candidate_instructions':instr(candidate),'max_functions':MAX_FUNCTIONS,'max_blocks':MAX_BLOCKS,'max_instructions':MAX_INSTRUCTIONS}
 within=counts['candidate_functions']<=MAX_FUNCTIONS and counts['candidate_blocks']<=MAX_BLOCKS and counts['candidate_instructions']<=MAX_INSTRUCTIONS
 result=render_assembly(candidate).encode();out.mkdir();(out/'candidate.hepta').write_bytes(result);(out/'candidate-author.txt').write_text(new)
 j(out/'callsites.json',{'frozen_target_sha256':h((D/'publish/frozen-target.json').read_bytes()),'roster':roster,'selected_core_functions':sorted(which),'original_f37_calls':249,'candidate_f37_calls':223,'new_direct_checked_word_reads':26,'original_f37_unchanged':True,'unchanged_nonselected_calls':True,'source_ast_reverse_exact':True})
 checked=assemble_program(result) if within else None
 report={'status':'PASS_STATIC_EXPLICIT_F37_INLINE' if within else 'REFUSED_ORIGINAL_CAPACITY_NO_WIDEN','counts':counts,'source_sha256':h(result),'core_sha256':checked.sha256 if checked else None,'changed_functions':sorted(changed),'original_f37_unchanged':True,'direct_word_reads_added':26,'dynamic_materiality_only_from_original_profile':9267,'default_unchanged':True,'timing_claim':False}
 j(out/'result.json',report);print(report)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();generate(a.root.resolve(),a.out.resolve())
