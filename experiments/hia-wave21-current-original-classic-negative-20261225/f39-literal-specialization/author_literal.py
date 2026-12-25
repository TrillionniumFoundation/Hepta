"""Explicit classic v9 literal f39 callsite specialization; ordinary source unchanged."""
import argparse,ast,collections,hashlib,json,sys
from pathlib import Path
ROOT_PIN='30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35'
GEN_PIN='2830c3ff7a19c40132b49b554d1abbbff8c41d7a566f956fc8967a1cd6172bb8'
OFFSETS=(0,8,24,40,56,80,88,96,112,120,224,240,248,456,472,480)
EXPECTED={0:5,8:47,24:7,40:37,56:43,80:5,88:11,96:5,112:3,120:3,224:4,240:2,248:2,456:2,472:2,480:1}
HELPER='''def state_get32_literal_end(w:mutbuf, end:u64) -> u64:
    at = end - 8
    if length(w) >= end:
        return load_word(w, at) & 4294967295
    return state_get32(w, at)
'''
def h(b):return hashlib.sha256(b).hexdigest()
def calls(nodes,target):
 out=[]
 for f in nodes:
  for n in ast.walk(f):
   if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id==target:
    assert len(n.args)==2 and not n.keywords
    out.append((f,n))
 return out
def transform(text):
 assert text.isascii();orig=ast.parse(text).body;assert len(orig)==126 and not any(n.name=='state_get32_literal_end' for n in orig)
 offsets=[0]
 for line in text.splitlines(keepends=True):offsets.append(offsets[-1]+len(line))
 def span(n):return offsets[n.lineno-1]+n.col_offset,offsets[n.end_lineno-1]+n.end_col_offset
 edits=[];roster=[];dynamic=[]
 for f,n in calls(orig,'state_get32'):
  a=n.args[1]
  if isinstance(a,ast.Constant):
   assert type(a.value) is int and a.value in OFFSETS
   end=a.value+8;assert 8<=end<=488
   edits.extend([(*span(n.func),'state_get32_literal_end'),(*span(a),str(end))])
   roster.append({'caller':f.name,'line':n.lineno,'column':n.col_offset,'at':a.value,'end':end})
  else:dynamic.append((f.name,ast.dump(a)))
 assert len(roster)==179 and collections.Counter(x['at'] for x in roster)==EXPECTED
 assert len(dynamic)==3 and {x[0] for x in dynamic}=={'same_identifier','lookup_identifier','read_value_name'}
 new=text
 for begin,end,replacement in sorted(edits,reverse=True):new=new[:begin]+replacement+new[end:]
 new=new.rstrip()+'\n\n'+HELPER
 nodes=ast.parse(new).body;assert len(nodes)==127 and all(f.name==g.name for f,g in zip(orig,nodes))
 old=next(f for f in orig if f.name=='state_get32');newold=next(f for f in nodes if f.name=='state_get32');assert ast.dump(old)==ast.dump(newold)
 # Independently reverse only exact chosen new callsite transformations in original nodes.
 direct=calls(nodes,'state_get32_literal_end');assert len(direct)==179
 assert collections.Counter(n.args[1].value-8 for _,n in direct)==EXPECTED
 for f,n in direct:
  assert isinstance(n.args[1],ast.Constant) and type(n.args[1].value) is int
  n.func.id='state_get32';n.args[1].value-=8
 assert all(ast.dump(f)==ast.dump(g) for f,g in zip(orig,nodes[:-1]))
 # Reparse true candidate; only helper fallback calls f39 in addition to original three dynamic.
 nodes=ast.parse(new).body
 dc=[(f.name,ast.dump(n.args[1])) for f,n in calls(nodes[:-1],'state_get32')]
 assert dc==dynamic
 assert len(calls(nodes[-1:],'state_get32'))==1 and not calls(nodes[-1:],'state_get32_literal_end')
 return new,roster,dynamic
def generate(root,out):
 sys.path.insert(0,str(root));import tools.generate_hia_selfhost as base
 from tools.hia_selfhost_limits import MAX_FUNCTIONS,MAX_BLOCKS,MAX_INSTRUCTIONS
 from hepta.hia_agent_assembly import assemble_program,render_assembly
 assert h((root/'tools/generate_hia_selfhost.py').read_bytes())==GEN_PIN
 original=(root/'examples/hia_bootstrap/selfhost.hepta').read_bytes();assert h(original)==ROOT_PIN
 text=base.source_program();new,roster,dynamic=transform(text)
 old,names=base.document();assert render_assembly(old).encode()==original and names['state_get32']=='f39'
 nodes=ast.parse(new).body;n2=base._source_function_names(nodes);assert all(n2[k]==v for k,v in names.items()) and n2['state_get32_literal_end']=='f126'
 sigs={n.name:([x.annotation.id for x in n.args.args],n.returns.id) for n in nodes};total=base.total_scalar_functions(nodes);functions=[]
 for n in nodes:
  b=base.Builder(n,n2,sigs,total);b.statements(n.body)
  functions.append({'name':n2[n.name],'params':[b.param(x) for x in b.params],'returns':[b.returns],'effects':['read','write','trap'],'entry':'b0','blocks':b.blocks})
 raw={'schema':base.AUTHORING_SCHEMA,'module':'selfhost','functions':functions};candidate=base.fold_authoring_constants(base.compact_authoring_cfg(raw));assert candidate['functions'][39]==old['functions'][39]
 blocks=lambda d:sum(len(f['blocks']) for f in d['functions'])
 instructions=lambda d:sum(len(b['ops']) for f in d['functions'] for b in f['blocks'])
 counts={'original_functions':len(old['functions']),'candidate_functions':len(candidate['functions']),'original_blocks':blocks(old),'candidate_blocks':blocks(candidate),'original_instructions':instructions(old),'candidate_instructions':instructions(candidate),'max_functions':MAX_FUNCTIONS,'max_blocks':MAX_BLOCKS,'max_instructions':MAX_INSTRUCTIONS}
 capacity=counts['candidate_functions']<=MAX_FUNCTIONS and counts['candidate_blocks']<=MAX_BLOCKS and counts['candidate_instructions']<=MAX_INSTRUCTIONS
 result=render_assembly(candidate).encode();out.mkdir()
 (out/'candidate.hepta').write_bytes(result);(out/'candidate-author.txt').write_text(new)
 (out/'callsites.json').write_text(json.dumps({'literal':roster,'dynamic_original':dynamic,'original_author_sha256':h(text.encode()),'candidate_author_sha256':h(new.encode())},sort_keys=True,indent=2)+'\n')
 checked=None
 if capacity:checked=assemble_program(result)
 assert render_assembly(base.document()[0]).encode()==original
 report={'status':'PASS_STATIC_EXPLICIT_LITERAL_SPECIALIZATION' if capacity else 'REFUSED_ORIGINAL_CAPACITY_NO_WIDEN','counts':counts,'source_sha256':h(result),'core_sha256':checked.sha256 if checked else None,'unchanged_f39':True,'literal_calls':len(roster),'dynamic_calls_original':len(dynamic),'max_end':488,'default_unchanged':True,'classic_only':True,'timing_claim':False}
 (out/'result.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n');print(report)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();generate(a.root.resolve(),a.out.resolve())
