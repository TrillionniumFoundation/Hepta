"""Independent read-only source checks for the fixed normal-original transport.

This checker reads source as bytes and ASTs. It does not import the transport,
execute the embedded data reader, make network requests or execute project code.
"""
from pathlib import Path
import argparse
import ast
import hashlib
import json

BASE = Path('/workspace/scratch/38b49c2e4241/native-continuation-001')

def pin(raw):
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest(),
        git_blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest())

def function_map(raw):
    text=raw.decode()
    return {node.name:ast.get_source_segment(text,node) for node in ast.parse(text).body
            if isinstance(node,ast.FunctionDef)}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',type=Path)
    parser.add_argument('--expected-git-blob',required=True)
    args=parser.parse_args()
    raw=args.source.read_bytes()
    assert pin(raw)['git_blob']==args.expected_git_blob
    original=(BASE/'normal53-original-data-unbound-001/read_normal53_original.py').read_bytes()
    assert pin(original)['git_blob']=='5774699d65c4599bb428e6195e5029bdd229ff24'
    begin,end=b'# BEGIN PINNED ORIGINAL READER\n',b'# END PINNED ORIGINAL READER\n'
    assert raw.count(begin)==raw.count(end)==1
    embedded=raw.split(begin,1)[1].split(end,1)[0]
    assert embedded.count(b'def read_original_main():')==1
    restored=embedded.replace(b'def read_original_main():',b'def main():',1)
    restored+=b"if __name__ == '__main__':\n    main()\n"
    assert restored==original
    functions=function_map(raw)
    old_functions=function_map(original)
    for name,body in old_functions.items():
        new_name='read_original_main' if name=='main' else name
        actual=functions[new_name]
        if name=='main':actual=actual.replace('def read_original_main():','def main():',1)
        assert actual==body,name
    baseline=(BASE/'source53-original-data-bound-001/read_source53_original.py').read_bytes()
    assert pin(baseline)['git_blob']=='a021350a22d8f7f73779fc13b79106f7a4e70b1f'
    assert functions['publish_blob']==function_map(baseline)['publish_blob']
    tree=ast.parse(raw)
    allowed_imports={'argparse','ast','base64','binascii','contextlib','gzip','hashlib','io','json',
        'os','pathlib','stat','struct','sys','traceback','urllib.parse','urllib.request','zipfile'}
    imports=set()
    for node in ast.walk(tree):
        if isinstance(node,ast.Import):imports.update(alias.name for alias in node.names)
        elif isinstance(node,ast.ImportFrom):
            assert node.level==0
            imports.add(node.module)
        elif isinstance(node,ast.Call):
            if isinstance(node.func,ast.Name):assert node.func.id not in {'eval','exec','compile','__import__'}
            if isinstance(node.func,ast.Attribute) and isinstance(node.func.value,ast.Name):
                if node.func.value.id=='os':
                    assert not node.func.attr.startswith(('exec','spawn','fork'))
                    assert node.func.attr not in {'system','popen'}
    assert imports==allowed_imports
    values={node.targets[0].id:node.value for node in tree.body if isinstance(node,ast.Assign)
            and len(node.targets)==1 and isinstance(node.targets[0],ast.Name)}
    assert ast.literal_eval(values['INPUTS_PIN']) is None
    assert ast.literal_eval(values['DATA_TOKEN']) is None
    assert ast.literal_eval(values['REPOSITORY'])=='TrillionniumFoundation/Hepta'
    assert isinstance(values['PART_MAX_BYTES'],ast.BinOp) and ast.dump(values['PART_MAX_BYTES'])==ast.dump(ast.parse('6 << 20',mode='eval').body)
    assert isinstance(values['GIT_BLOB_MAX_BYTES'],ast.BinOp) and ast.dump(values['GIT_BLOB_MAX_BYTES'])==ast.dump(ast.parse('32 << 20',mode='eval').body)
    main_text=functions['transport_main']
    assert main_text.index('require(INPUTS_PIN is not None') < main_text.index('ordinary(here') < main_text.index('validate_inputs(binding') < main_text.index('output.mkdir(')
    result=dict(schema='hia.normal53-transport-pure-static-peer.v1',source=pin(raw),
        embedded_original=pin(restored),embedded_full_inverse=True,
        original_top_functions_preserved=len(old_functions),fixed_blob_publisher_complete_equal=True,
        publisher_ast_segment=pin(functions['publish_blob'].encode()),
        imports=sorted(imports),only_stdlib_imports=True,no_product_dynamic_execution_calls_found=True,
        unbound_guard_precedes_file_reads_and_output_creation=True,
        reader_executed=False,product_executed=False,network_used=False,
        acceptance_scope='Structural checks only; failure custody and qualification decisions need explicit source peer review.')
    print(json.dumps(result,sort_keys=True,indent=2))

if __name__=='__main__':main()
