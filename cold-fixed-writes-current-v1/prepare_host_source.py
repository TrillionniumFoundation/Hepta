from pathlib import Path
import ast,difflib,hashlib,json
B=Path('/workspace/scratch/a0c846c577cc/cold-fixed-writes-current-v1')
def pin(b):return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),git_blob=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest())
def write(p,b):
 p.parent.mkdir(parents=True,exist_ok=True)
 with p.open('xb') as f:f.write(b)
 assert p.read_bytes()==b
original=Path('/tmp/hia-cold-fixed-writes-source-review-a0c846c577cc-v1/tests/test_hia_cold_codec_loops.py').read_bytes()
assert pin(original)['git_blob']=='84a3e5d7cb41a148acfea934e9b39aa6168ed949'
text=original.decode();edits=[
 ("import ast\n","import ast\nfrom hashlib import sha256\n"),
 ("from tools.hia_cold_codec_loops import specialize\n","from tools.hia_cold_codec_loops import specialize\nfrom tools import hia_cold_fixed_write_groups as fixed_writes\n"),
 ("""def original(author, function):
    with patch.object(author, 'specialize', lambda source, **kwargs: source):
        return function()
""","""def original(author, function):
    with patch.object(author, 'specialize', lambda source, **kwargs: source):
        if author is driver:
            # This source-only codec view predates the separately checked
            # fixed-write layer. Its complete original bytes remain pinned.
            with patch.object(fixed_writes, 'guarded_literal_write_groups',
                              lambda source: (source, ())):
                source = function()
            if sha256(source.encode()).hexdigest() != '3f37c6d525d5f96ae7bdb675aa982438d5e95c0183a2f055948ebbf0a6a67036':
                raise ValueError('complete historical unspecialized codec view differs')
            return source
        return function()


def specialized(author, function):
    source = function()
    # The native-document assertion below consumes the complete current text.
    # Only codec shape assertions use the full, source-pinned inverse here.
    return fixed_writes.original_source(source) if author is driver else source
"""),
 ("            after = functions(function())\n","            after = functions(specialized(author, function))\n")]
after=text
for before,new in edits:
 assert after.count(before)==1
 after=after.replace(before,new,1)
restored=after
for before,new in reversed(edits):
 assert restored.count(new)==1
 restored=restored.replace(new,before,1)
assert restored.encode()==original
old_tree,new_tree=ast.parse(text),ast.parse(after)
old_class=next(n for n in old_tree.body if isinstance(n,ast.ClassDef))
new_class=next(n for n in new_tree.body if isinstance(n,ast.ClassDef))
assert old_class.name==new_class.name and len(old_class.body)==len(new_class.body)==3
for a,c in zip(old_class.body,new_class.body):
 assert a.name==c.name
 if a.name!='test_other_actor_logic_and_all_original_decoder_tests_stay_equal':
  assert ast.dump(a,include_attributes=False)==ast.dump(c,include_attributes=False)
 else:
  witness=ast.parse(ast.get_source_segment(after,c).replace('functions(specialized(author, function))','functions(function())'))
  assert ast.dump(witness.body[0],include_attributes=False)==ast.dump(a,include_attributes=False)
assert len([n for n in ast.walk(old_class) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr.startswith('assert')])==len([n for n in ast.walk(new_class) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr.startswith('assert')])
write(B/'before/tests/test_hia_cold_codec_loops.py',original)
write(B/'candidate/tests/test_hia_cold_codec_loops.py',after.encode())
write(B/'codec-test.patch',''.join(difflib.unified_diff(text.splitlines(True),after.splitlines(True),fromfile='a/tests/test_hia_cold_codec_loops.py',tofile='b/tests/test_hia_cold_codec_loops.py')).encode())
payload=json.loads(Path('/workspace/scratch/a0c846c577cc/f26-core-static-policy-v1/native-authoring-v2/payload.json').read_text())
host=next(r for r in payload['overlays'] if r['path']=='tools/hia_selfhost_contract.py')
hostraw=host['content'].encode();assert pin(hostraw)==host['candidate'] and pin(hostraw)['git_blob']=='d4a5426ff6944b4528dcb584411bee31f484901b'
line="    'tools/hia_cold_driver_frame.py',\n"
addition="    'tools/hia_cold_fixed_write_groups.py',\n"
assert hostraw.decode().count(line)==1 and addition not in hostraw.decode()
newhost=hostraw.decode().replace(line,line+addition,1)
assert newhost.replace(addition,'',1).encode()==hostraw
a1,a2=ast.parse(hostraw),ast.parse(newhost)
def remove_entry(tree):
 assignments=[n for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='SOURCE_FILES' for t in n.targets)]
 assert len(assignments)==1
 node=assignments[0].value
 assert isinstance(node,ast.Tuple)
 hits=[n for n in node.elts if isinstance(n,ast.Constant) and n.value=='tools/hia_cold_fixed_write_groups.py'];assert len(hits)==1
 node.elts.remove(hits[0]);return tree
assert ast.dump(a1,include_attributes=False)==ast.dump(remove_entry(a2),include_attributes=False)
write(B/'before/tools/hia_selfhost_contract.py',hostraw)
write(B/'candidate/tools/hia_selfhost_contract.py',newhost.encode())
write(B/'host-source-files.patch',''.join(difflib.unified_diff(hostraw.decode().splitlines(True),newhost.splitlines(True),fromfile='a/tools/hia_selfhost_contract.py',tofile='b/tools/hia_selfhost_contract.py')).encode())
report=dict(schema='hepta.cold-fixed-write.host-source-candidate-review.v1',passed=True,
 frozen_baseline_commit='3e09c2e943706e049a8bfdc65a85aaa705ce9e6b',
 frozen_baseline_tree='a1e9a0546f6a5a4c5932a4d1535f991f50087266',
 codec_test=dict(before=pin(original),after=pin(after.encode()),complete_text_inverse=True,all3_original_methods_retained=True,first2_methods_ast_exact=True,third_method_only_intermediate_view_call_changed=True,all_original_assertions_retained=True,original_test_unmodified_claimed=False,inverse_edits=[dict(before=a,after=b) for a,b in edits]),
 host_source_files=dict(before=pin(hostraw),after=pin(newhost.encode()),added_path='tools/hia_cold_fixed_write_groups.py',complete_text_inverse=True,entire_AST_inverse=True,f26_static_helper_and_test_entries_preserved=True),
 native_or_hia_program_executed=False,whole_cold_qualified=False)
write(B/'host-source-review.json',(json.dumps(report,indent=2,sort_keys=True)+'\n').encode())
target=Path('/tmp/hia-cold-fixed-writes-codec-controls-a0c846c577cc-v1/source/tests/test_hia_cold_codec_loops.py')
assert target.read_bytes()==original;target.write_bytes(after.encode());assert target.read_bytes()==after.encode()
print(json.dumps({k:report[k] for k in ('passed','codec_test','host_source_files')},sort_keys=True))
