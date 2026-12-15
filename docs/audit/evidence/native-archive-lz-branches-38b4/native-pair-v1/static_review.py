from pathlib import Path
import ast,difflib,hashlib,json
ROOT=Path(__file__).resolve().parent
def pin(raw):
 return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),git_blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest())
def body(raw,node):return b''.join(raw.splitlines(keepends=True)[node.lineno-1:node.end_lineno])
def defs(raw):
 tree=ast.parse(raw); result={}
 def walk(nodes,parent=''):
  for n in nodes:
   if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef)):
    name=parent+n.name; assert name not in result
    result[name]=n;walk(n.body,name+'.')
   else:walk(list(ast.iter_child_nodes(n)),parent)
 walk(tree.body)
 return tree,result
def transform(raw,items,inverse=False):
 for e in (reversed(items) if inverse else items):
  a=e['after' if inverse else 'before'].encode();b=e['before' if inverse else 'after'].encode()
  assert raw.count(a)==e['count'],(a[:100],raw.count(a))
  raw=raw.replace(a,b)
 return raw
old=(ROOT/'before/observe_component.py').read_bytes()
new=(ROOT/'after/observe_component.py').read_bytes()
ow=(ROOT/'before/.github/workflows/hia-native-journal-component-v3.yml').read_bytes()
nw=(ROOT/'after/.github/workflows/hia-native-archive-lz-branches-component-v1.yml').read_bytes()
edits=json.loads((ROOT/'EXACT_REPLACEMENTS.json').read_bytes())
for before,after,key in ((old,new,'observer'),(ow,nw,'workflow')):
 assert transform(before,edits[key])==after
 assert transform(after,edits[key],True)==before
ot,od=defs(old);nt,nd=defs(new);assert od.keys()==nd.keys()
changed=[];same=[]
for name in od:(same if body(old,od[name])==body(new,nd[name]) else changed).append(name)
assert changed==['durable_begin','component','observe'],changed
for name in ('snapshot','plans','expected_journal','load_decoder','decode_journal','sealed','check_fd','component.CapturedSeeds.invoke','component.remaining','component.call_native','component.run_driver','component.run_archive','component.source','component.native_packer','component.publish','component.save'):
 assert name in same,name
marker=b"    before=None; started=time.monotonic_ns()\n"
tail=old[old.index(marker):];assert tail==new[new.index(marker):]
pack=old[old.index(b"        driver_packer=native_packer"):old.index(b"        drivers={}")]
assert pack==new[new.index(b"        driver_packer=native_packer"):new.index(b"        driver_source=")]
assert b"qualification_seconds=180,cleanup_seconds=3" in tail
assert b"timeout=remaining(30)" in body(new,nd['component.CapturedSeeds.invoke'])
assert b"timeout=remaining(183)" in body(new,nd['component.call_native'])
for token in (b"('old',source('cold_master_archive')),('new',read(candidate))",
 b"driver==read(bootstrap/'hia-cold-qualification-driver')",
 b"receipt,archives[tag],74)",b"retained_coalescing_eligible_records=eligible",
 b"'physical_chunks','backrefs','raw_chunks'",b"whole_cold_qualified=False",
 b"runtime_pair_qualified=False"):
 assert token in new,token
assert b"physical_chunks']-" not in new
assert b"child.stdout==b'' and archive_raw==b''" in body(new,nd['component.run_archive'])
constants={}
for n in nt.body:
 if isinstance(n,ast.Assign) and len(n.targets)==1 and isinstance(n.targets[0],ast.Name):
  try:constants[n.targets[0].id]=ast.literal_eval(n.value)
  except (ValueError,TypeError):pass
assert constants['HEAD']=='aa91273099b1b7e4b358d7e4e19bb2b3263753d3'
assert constants['TREE']=='4631ffb3b1c0f1459361e0c22c1bf33d5c4dc94b'
assert constants['CANDIDATE_COMMIT']=='50703155fb5593e5d402b62092489cd6e5bab40e'
assert constants['CANDIDATE_GENERATION_HEAD']=='307db4c5cc79d931f86914a502f2dde0895095b8'
candidate=(ROOT.parent/'archive-lz-branches-v1/normal-pair-v2/candidate.hepta').read_bytes()
n=next(n for n in nt.body if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id=='CANDIDATE')
assert isinstance(n.value,ast.Call) and isinstance(n.value.func,ast.Name) and n.value.func.id=='dict'
assert pin(candidate)=={e.arg:ast.literal_eval(e.value) for e in n.value.keywords}
lines=nw.decode().splitlines();inline=[];i=0
while i<len(lines):
 if "<<'PY'" in lines[i]:
  start=i+1;end=start
  while end<len(lines) and lines[end].strip()!='PY':end+=1
  assert end<len(lines)
  raw=('\n'.join(s[10:] if s.startswith('          ') else s for s in lines[start:end])+'\n').encode()
  ast.parse(raw);inline.append(pin(raw));i=end
 i+=1
assert len(inline)==2
diff=''.join(difflib.unified_diff(old.decode().splitlines(True),new.decode().splitlines(True),fromfile='before/observe_component.py',tofile='after/observe_component.py'))
diff+=''.join(difflib.unified_diff(ow.decode().splitlines(True),nw.decode().splitlines(True),fromfile='before/.github/workflows/hia-native-journal-component-v3.yml',tofile='after/.github/workflows/hia-native-archive-lz-branches-component-v1.yml'))
(ROOT/'SOURCE.diff').write_bytes(diff.encode())
result=dict(schema='hepta.audit.archive-lz-native-pair-static.v1',passed=True,
 scope='Exact source/data review; no candidate/native/compiler/source gate execution',
 old_observer=pin(old),new_observer=pin(new),old_workflow=pin(ow),new_workflow=pin(nw),
 whole_forward_and_inverse=True,observer_replacements=len(edits['observer']),workflow_replacements=len(edits['workflow']),
 changed_definition_bodies=changed,exact_definition_bodies=same,
 unchanged_owner_acceptance_finally_and_cli_tail=pin(tail),
 unchanged_native_packer_and_sha_construction=pin(pack),inline_workflow_python_bodies=inline,
 candidate=pin(candidate),source_head=constants['HEAD'],source_tree=constants['TREE'],
 candidate_evidence_commit=constants['CANDIDATE_COMMIT'],candidate_generation_head=constants['CANDIDATE_GENERATION_HEAD'],
 exact_guards={name:pin(body(new,nd[name])) for name in ('plans','expected_journal','snapshot','component.run_driver','component.run_archive','component.CapturedSeeds.invoke','component.call_native')},
 expected_compilation_profile_inventory=dict(v1=2,word=2,cold_endian_shift=1,cold_bulk_word=3),
 expected_native_controls=dict(unchanged_driver=4,archive_acceptance=4,changed_journal_refusal=2),
 first_product_call_not_executed=True,runner_ref_created=False,diff=pin(diff.encode()))
(ROOT/'STATIC.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
print(json.dumps(result,sort_keys=True,indent=2))
