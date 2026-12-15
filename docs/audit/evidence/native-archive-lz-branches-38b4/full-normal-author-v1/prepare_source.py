from pathlib import Path
import ast,difflib,hashlib,json
root=Path('/workspace/scratch/38b49c2e4241/native-1913-38b4/archive-lz-normal-author-v1')
name='tools/generate_hia_cold_master_archive.py'
before=(root/'source-original'/name).read_text()
old_import='from tools.hia_cold_archive_lz_word import specialize_archive_lz_word\n'
new_import=old_import+'from tools.hia_cold_archive_lz_branches import specialize_archive_lz_branches\n'
old_return=' return specialize_archive_lz_word(specialize_archive_payload(specialize(accelerate(text,bulk=True,word=True))))\n'
new_return=' return specialize_archive_lz_branches(specialize_archive_lz_word(specialize_archive_payload(specialize(accelerate(text,bulk=True,word=True)))))\n'
assert before.count(old_import)==before.count(old_return)==1
after=before.replace(old_import,new_import).replace(old_return,new_return)
inverse=after.replace(new_import,old_import).replace(new_return,old_return)
assert inverse==before
def body(text,name):
    node=next(n for n in ast.parse(text).body if isinstance(n,ast.FunctionDef) and n.name==name)
    return ''.join(text.splitlines(keepends=True)[node.lineno-1:node.end_lineno])
assert body(before,'main')==body(after,'main')
for kind,text in [('before',before),('after',after)]:
    p=root/kind/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(text)
helper=(root/'after/tools/hia_cold_archive_lz_branches.py').read_text()
diff=''.join(difflib.unified_diff(before.splitlines(keepends=True),after.splitlines(keepends=True),fromfile='a/'+name,tofile='b/'+name))
diff+=''.join(difflib.unified_diff([],helper.splitlines(keepends=True),fromfile='/dev/null',tofile='b/tools/hia_cold_archive_lz_branches.py'))
(root/'SOURCE.diff').write_text(diff)
def pin(raw):
    if isinstance(raw,str):raw=raw.encode()
    return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}
review={'source_commit':'307db4c5cc79d931f86914a502f2dde0895095b8','source_tree':'39b5a497fcc637141674e1d05c0ac973175a1c37','normal_entry':'python -I -B -c import runpy,sys; sys.path.insert(0,SOURCE); runpy.run_module(\"tools.generate_hia_cold_master_archive\",run_name=\"__main__\")','module_before':pin(before),'module_after':pin(after),'helper':pin(helper),'source_diff':pin(diff),'complete_module_inverse':inverse==before,'normal_main_complete_bytes_unchanged':True,'main':pin(body(before,'main')),'expected_output_changes':['examples/hia_bootstrap/cold_master_archive.hepta'],'unchanged_output':'examples/hia_bootstrap/cold_master_archive_packer.hepta','scope':'ordinary full Python module generation only; no HIA/native execution; pending actual run','registration_pending':['tools/hia_selfhost_contract.py:SOURCE_FILES','MANIFEST.in']}
(root/'SOURCE_REVIEW.json').write_text(json.dumps(review,indent=2,sort_keys=True)+'\n')
print(json.dumps(review,sort_keys=True))
