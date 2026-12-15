"""Reconstruct pinned author text; no assembler, HIA VM or native execution."""
from pathlib import Path
from hashlib import sha1, sha256
import ast, json, sys
ROOT=Path(__file__).absolute().parent
BASE=ROOT/'baseline'
pins=json.loads((ROOT/'SOURCE_PINS.json').read_bytes())
for name,p in pins.items():
    b=(BASE/name).read_bytes()
    assert len(b)==p['bytes'] and sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==p['git_blob']
def literal(path,name):
    result=None
    for node in ast.parse((BASE/path).read_bytes()).body:
        if isinstance(node,ast.Assign) and any(isinstance(t,ast.Name) and t.id==name for t in node.targets):
            assert result is None
            result=ast.literal_eval(node.value)
        elif isinstance(node,ast.AugAssign) and isinstance(node.target,ast.Name) and node.target.id==name:
            assert isinstance(node.op,ast.Add)
            result+=ast.literal_eval(node.value)
    assert result is not None
    return result
policy=literal('tools/generate_hia_release_owner.py','POLICY')
names=literal('tools/generate_hia_cold_master_common.py','HELPER_NAMES')
nodes={n.name:ast.get_source_segment(policy,n) for n in ast.parse(policy).body if isinstance(n,ast.FunctionDef)}
nodes['uint']='def uint(s:readbuf,at:u64,count:u64) -> u64:\n    value = 0\n    i = 0\n    while i < count:\n        value = value | (byte(s,at+i) << (i*8))\n        i = i+1\n    return value\n'
helpers='\n\n'.join(nodes[n] for n in names).replace('return getn(w, at, 8)','return word_load(w, at)')
text=literal('tools/generate_hia_cold_master_archive.py','SOURCE')+'\n'+literal('tools/generate_hia_cold_master_common.py','DECODER')+'\n'+literal('tools/hia_cold_journal_backrefs.py','HELPERS')+'\n'+helpers
module=ast.parse((BASE/'tools/generate_hia_cold_master_archive.py').read_bytes())
author=next(n for n in module.body if isinstance(n,ast.FunctionDef) and n.name=='source')
replacement_loop=next(n for n in author.body if isinstance(n,ast.For))
for key,raw in ast.literal_eval(replacement_loop.iter):
    text=text.replace('@'+key+'@',str(int.from_bytes(raw,'little')))
# Only retained stdlib AST transforms are loaded. The product author,
# renderer, compiler, carrier template and packer are not executed.
sys.path.insert(0,str(BASE))
from tools.hia_cold_byte_loops import accelerate
from tools.hia_cold_codec_loops import specialize
from tools.hia_cold_archive_payload import specialize_archive_payload
from tools.hia_cold_archive_lz_word import specialize_archive_lz_word
from tools.hia_cold_archive_lz_branches import specialize_archive_lz_branches
text=specialize_archive_lz_branches(specialize_archive_lz_word(specialize_archive_payload(specialize(accelerate(text,bulk=True,word=True)))))
(ROOT/'original_author_text.py.txt').write_text(text)
tree=ast.parse(text)
get=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='get')
calls={n.name:sum(isinstance(c,ast.Call) and isinstance(c.func,ast.Name) and c.func.id=='get' for c in ast.walk(n)) for n in tree.body}
report={'schema':'hepta.archive-get-pinned-text-reconstruction.v1','source':'1c4823c96d1223ced35020124fc4467e92bdf9c5','source_pins':pins,'text_bytes':len(text.encode()),'text_sha256':sha256(text.encode()).hexdigest(),'text_git_blob':sha1(b'blob '+str(len(text.encode())).encode()+b'\0'+text.encode()).hexdigest(),'get':ast.get_source_segment(text,get),'functions':len(tree.body),'call_sites':sum(calls.values()),'per_function':calls,'normal_author_rerun':False,'native_or_vm_or_assembler_executed':False,'whole_cold_qualified':False}
(ROOT/'TEXT_RECONSTRUCTION.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
print(json.dumps(report,indent=2,sort_keys=True))
