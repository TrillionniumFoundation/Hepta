import ast
import ctypes
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import time
from unittest.mock import patch

BASE = Path(__file__).resolve().parent
ROOT = BASE / 'author-subset'
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT))
from tools import generate_hia_cold_master_archive as archive
from tools import generate_hia_cold_qualification_driver as driver
from hepta.hia_agent_assembly import render_assembly
from hepta.hia_json_preflight_native import NativeHiaJsonImage
from tools.generate_hia_cold_document import bulk_word_document, bulk_document

out = BASE / 'authored-native-02'
out.mkdir(mode=0o700, exist_ok=False)
expected = json.loads((BASE / 'original-native-files.json').read_text())
compiler_bytes = (BASE.parent / 'native-D3-formal-47142578422/compiler-02/hia-formal-cold.native-cold/cold/qualification/base/B3.flat').read_bytes()
compiler_sha = hashlib.sha256(compiler_bytes).hexdigest()
assert compiler_sha == 'acb6478d1a466d17210611c5fcbbd5aeec3109b0813e917f0bb5c8419f3c33a9'
compiler = NativeHiaJsonImage(compiler_bytes, compiler_sha)
candidate = BASE / 'final-hia_cold_codec_loops.py'
candidate_sha = hashlib.sha256(candidate.read_bytes()).hexdigest()
assert candidate_sha == '481d60e442275d1bc90b338c1b2cacba929495ac80fac3158e8f92c47dadeba1'
spec = importlib.util.spec_from_file_location('candidate_codec_loops_final', candidate)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
report = {'schema': 'hepta.cold-codec-final-current-source-authoring.v1',
          'base_head': 'ddb768c8a2bd627b8fc0fd7c25296d1bc13cd1ea',
          'candidate_generator_sha256': candidate_sha,
          'compiler_sha256': compiler_sha, 'development_only': True,
          'whole_cold_qualified': False, 'passed': False, 'products': {}}


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def compile_body(body):
    source = ctypes.create_string_buffer(body)
    output = ctypes.create_string_buffer(1 << 20)
    state = ctypes.create_string_buffer(1 << 20)
    size = int(compiler._entry(source, len(body), output, len(output), state, len(state)))
    assert 0 < size < 1 << 20, (size, state.raw[:64].hex())
    return output.raw[:size]


started = time.monotonic()
try:
    for name, author, make_source in (('cold_master_archive', archive, archive.source),
                                      ('cold_qualification_driver', driver, driver.policy_source)):
        original_source = make_source()
        original_doc = author.document(original_source, name)
        original = render_assembly(original_doc).encode()
        original_pin = pin(original)
        entry = next(e for e in expected if e['path'] == f'examples/hia_bootstrap/{name}.hepta')
        assert original_pin['git_blob'] == entry['sha'] and original_pin['bytes'] == entry['size'], (name, original_pin, entry)
        with patch.object(author, 'specialize', module.specialize):
            changed_source = make_source()
        doc = author.document(changed_source, name)
        changed = render_assembly(doc).encode()
        assert len(doc['functions']) == len(original_doc['functions'])
        p = out / 'examples/hia_bootstrap' / (name + '.hepta')
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(changed)
        (out / (name + '.policy.py')).write_text(changed_source)
        image = compile_body(changed)
        (out / (name + '.policy.flat')).write_bytes(image)
        report['products'][name] = {'original': original_pin, 'candidate': pin(changed),
                                  'native_policy': pin(image), 'functions': len(doc['functions']),
                                  'blocks': sum(len(f['blocks']) for f in doc['functions']),
                                  'ops': sum(len(b['ops']) for f in doc['functions'] for b in f['blocks'])}
        print(json.dumps({'role': name, **report['products'][name]}), flush=True)
    with patch.object(archive, 'specialize', module.specialize):
        source = archive.source()
    names = ('unpack_chunk_rle', 'unpack_chunk', 'copy_forward', 'copyw', 'get', 'put')
    nodes = {n.name: ast.get_source_segment(source, n) for n in ast.parse(source).body}
    entry = '''def probe(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(s) != 8 or length(w) != 4194304:
        return 4294967295
    return unpack_chunk(w,word_load(s,0))
'''
    probe = entry + '\n\n'.join(nodes[n] for n in names)
    body = render_assembly(bulk_word_document(probe, 'codec_candidate')).encode()
    image = compile_body(body)
    assert hashlib.sha256(body).hexdigest() == 'c658e82ca4db85a0e5a6c3fa70b547e37051bd6a537a81d3e21e8d9d982f6611'
    assert hashlib.sha256(image).hexdigest() == '1dc1f5e364d0cdaa760be3f611e792287790f81103cd22dde999709c72142249'
    report['final_generator_probe_matches_tested_candidate02'] = {'source': pin(body), 'image': pin(image)}
    original_nonword = driver.policy_source(word=False)
    with patch.object(driver, 'specialize', module.specialize):
        changed_nonword = driver.policy_source(word=False)
    def word_stores(source):
        return sum(isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == 'word_store'
                   for n in ast.walk(ast.parse(source)))
    assert word_stores(original_nonword) == word_stores(changed_nonword) == 0
    nodes = {n.name: ast.get_source_segment(changed_nonword, n) for n in ast.parse(changed_nonword).body}
    probe = entry + '\n\n'.join(nodes[n] for n in names)
    nonword_body = render_assembly(bulk_document(probe, 'codec_nonword')).encode()
    nonword_image = compile_body(nonword_body)
    (out / 'nonword-probe.flat').write_bytes(nonword_image)
    report['nonword_profile_no_new_word_store'] = {'source': pin(nonword_body), 'image': pin(nonword_image)}
    report['passed'] = True
finally:
    report['elapsed_seconds'] = time.monotonic() - started
    (out / 'report.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({'passed': report['passed'], 'report': str(out / 'report.json'),
                      'elapsed_seconds': report['elapsed_seconds']}), flush=True)
