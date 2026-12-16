"""Read the actual parent/candidate as data and bind the finite f45 rewrite.

This does not execute HIA, the generator, native code, or project Python. The
finite alpha-equivalence reader is a declared trust boundary, not a proved parser.
"""
from pathlib import Path
import ast
import difflib
import hashlib
import importlib.util
import json
import re
import time

ROOT = Path(__file__).resolve().parent
PRIOR = ROOT.parent / 'platform-emitter-semantics-001'
PARENT = '352d4edc034859c31fc18eb33c47b36e7d79ee65'
CANDIDATE = '24fecafeee44f6ab6af1826b016d9765e94792fc'
GENERATOR = 'tools/generate_hia_selfhost.py'
HIA = 'examples/hia_bootstrap/selfhost.hepta'
EXPECTED = {('candidate', GENERATOR): 'a24fa26fdef602a293a85f5363aaddb4a43e4425',
            ('candidate', HIA): 'bae085c6a1f26db6e32bb976cc314f2bc0339629',
            ('parent', GENERATOR): 'a44802ed7a96e21f4efa031980aaf12bec6ffdee',
            ('parent', HIA): '939ff2b759465793faab3d48725ef51a84fb9028'}


def pin(data):
    return {'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest()}


def stamp(path):
    s = path.stat()
    return [s.st_dev, s.st_ino, s.st_mode, s.st_nlink, s.st_uid, s.st_gid,
            s.st_size, s.st_mtime_ns, s.st_ctime_ns]


def function(text, name):
    found = re.findall(r'^fn ' + re.escape(name) + r'\(.*?^end\n', text, re.M | re.S)
    assert len(found) == 1, name
    return found[0]


def blocks(text):
    found = re.findall(r'^block (b[0-9]+)\(([^\n]*)\)\n(.*?)(?=^block |^end\n)', text, re.M | re.S)
    result = {}
    for name, params, body in found:
        assert name not in result
        args = [value.split(':') for value in params.split(',')] if params else []
        assert all(len(value) == 2 for value in args)
        result[name] = (args, body.splitlines())
    return result


def normalize(block, labels):
    args, lines = block
    variables = {name: 'p' + str(index) for index, (name, _) in enumerate(args)}
    result = []
    for raw in lines:
        line = raw.strip()
        assigned = re.match(r'(v[0-9]+):([a-z0-9]+) = ', line)
        if assigned:
            assert assigned[1] not in variables
            variables[assigned[1]] = 'r' + str(len(variables) - len(args))
        for name in re.findall(r'\bv[0-9]+\b', line):
            assert name in variables, (line, name)
        line = re.sub(r'\bv[0-9]+\b', lambda m: variables[m[0]], line)
        line = re.sub(r'\bb[0-9]+\b', lambda m: labels.get(m[0], m[0]), line)
        result.append(line)
    return {'parameters': [typ for _, typ in args], 'instructions': result}


def main():
    started = time.monotonic_ns()
    read_paths = [ROOT / 'PUBLIC_SOURCE_ORIGINALS.json', ROOT / 'PUBLIC_RUNTIME_ORIGINALS.json',
                  ROOT / 'PUBLIC_CANDIDATE_COMMIT.json', Path(__file__),
                  PRIOR / 'extract_byte_primitives.py',
                  PRIOR / 'source/formal/HiaEmitterPrimitivesSource.lean']
    before = {str(path): {**pin(path.read_bytes()), 'physical': stamp(path)} for path in read_paths}
    raw_sources = {}
    for row in json.loads(read_paths[0].read_bytes()):
        key = row['revision'], row['path']
        assert key not in raw_sources and key in EXPECTED
        data = row['structured']['content'].encode('utf-8')
        assert pin(data)['git_blob'] == row['structured']['sha'] == EXPECTED[key]
        raw_sources[key] = data
    assert set(raw_sources) == set(EXPECTED)
    for (revision, path), data in raw_sources.items():
        target = ROOT / 'inputs' / revision / path
        target.parent.mkdir(parents=True, exist_ok=True)
        assert not target.exists()
        target.write_bytes(data)
    meta = json.loads(json.loads(read_paths[2].read_bytes())['raw'])
    assert meta['sha'] == CANDIDATE and [x['sha'] for x in meta['parents']] == [PARENT]
    old_generator = raw_sources['parent', GENERATOR].decode()
    new_generator = raw_sources['candidate', GENERATOR].decode()
    insertion = '            elif remaining == 8:\n                word_store(o, pos, x)\n'
    assert new_generator.count(insertion) == 1
    assert new_generator.replace(insertion, '', 1) == old_generator
    assert "if name=='word_store': return self.op('buffer.store.u64.le',[args[0],self.cast(args[1],'usize'),self.cast(args[2],'u64')])" in new_generator
    author_tree = ast.parse(new_generator)
    source_strings = [node.value.value for node in author_tree.body if isinstance(node, ast.Assign)
                      and any(isinstance(t, ast.Name) and t.id == 'SOURCE' for t in node.targets)
                      and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str)]
    assert len(source_strings) == 1
    high_function = re.findall(r'^def emit_bytes\(.*?(?=^# Kept in a separate HIA function)',
                               source_strings[0], re.M | re.S)
    assert len(high_function) == 1
    old_hia, new_hia = (raw_sources[revision, HIA].decode() for revision in ('parent', 'candidate'))
    old_f, new_f = function(old_hia, 'f45'), function(new_hia, 'f45')
    assert old_hia.replace(old_f, '<f45>') == new_hia.replace(new_f, '<f45>')
    old_blocks, new_blocks = blocks(old_f), blocks(new_f)
    old_labels = {'b19': 'finish', 'b14': 'loop_init', 'b15': 'loop_head', 'b16': 'loop_body'}
    new_labels = {'b22': 'finish', 'b16': 'loop_init', 'b17': 'loop_head', 'b18': 'loop_body',
                  'b14': 'eight_test', 'b15': 'word_store'}
    matching = {name: name for name in ('b0', 'b1', 'b2', 'b3', 'b4', 'b5', 'b6', 'b7', 'b9', 'b10', 'b13')}
    matching.update({'b14': 'b16', 'b15': 'b17', 'b16': 'b18', 'b19': 'b22'})
    matched = []
    for old_name, new_name in matching.items():
        left = normalize(old_blocks[old_name], old_labels)
        right = normalize(new_blocks[new_name], new_labels)
        assert left == right, (old_name, new_name, left, right)
        matched.append({'parent_block': old_name, 'candidate_block': new_name, 'normalized': left})
    left = normalize(old_blocks['b11'], old_labels)
    right = normalize(new_blocks['b11'], new_labels)
    assert left['parameters'] == right['parameters']
    assert [line.replace('loop_init', 'eight_test') for line in left['instructions']] == right['instructions']
    assert normalize(new_blocks['b14'], new_labels) == {
        'parameters': ['mutbuf', 'mutbuf', 'u64', 'u64', 'u64'],
        'instructions': ['r0:u64 = const() {"value":8}', 'r1:bool = compare.eq(p3,r0)',
                         'branch r1 word_store(p0,p1,p2,p3,p4) loop_init(p0,p1,p2,p3,p4)']}
    assert normalize(new_blocks['b15'], new_labels) == {
        'parameters': ['mutbuf', 'mutbuf', 'u64', 'u64', 'u64'],
        'instructions': ['r0:usize = int.cast(p4) {"mode":"wrap"}',
                         '_ = buffer.store.u64.le(p0,r0,p2)', 'jump finish(p0,p1,p3,p4)']}
    assert normalize(new_blocks['b16'], new_labels) == {
        'parameters': ['mutbuf', 'mutbuf', 'u64', 'u64', 'u64'],
        'instructions': ['r0:u64 = const() {"value":0}', 'jump loop_head(p0,p1,p2,p3,p4,r0)']}
    assert normalize(new_blocks['b17'], new_labels) == {
        'parameters': ['mutbuf', 'mutbuf', 'u64', 'u64', 'u64', 'u64'],
        'instructions': ['r0:bool = compare.lt(p5,p3)',
                         'branch r0 loop_body(p0,p1,p2,p3,p4,p5) finish(p0,p1,p3,p4)']}
    assert normalize(new_blocks['b18'], new_labels) == {
        'parameters': ['mutbuf', 'mutbuf', 'u64', 'u64', 'u64', 'u64'],
        'instructions': ['r0:u64 = int.add.wrap(p4,p5)',
                         'r1:usize = int.cast(r0) {"mode":"wrap"}',
                         'r2:u8 = int.cast(p2) {"mode":"wrap"}',
                         '_ = buffer.store(p0,r1,r2)', 'r3:u64 = const() {"value":8}',
                         'r4:u64 = int.shr.checked(p2,r3)', 'r5:u64 = const() {"value":1}',
                         'r6:u64 = int.add.wrap(p5,r5)', 'jump loop_head(p0,p1,r4,p3,p4,r6)']}
    assert normalize(new_blocks['b22'], new_labels) == {
        'parameters': ['mutbuf', 'mutbuf', 'u64', 'u64'],
        'instructions': ['r0:u64 = const() {"value":56}', 'r1:u64 = int.add.wrap(p3,p2)',
                         'r2:u64 = call(p1,r0,r1) {"function":"f38"}',
                         'r3:u64 = const() {"value":0}', 'ret(r3)']}
    assert set(old_blocks) == set(matching) | {'b11'}
    assert set(new_blocks) == set(matching.values()) | {'b11', 'b14', 'b15'}
    assert len(old_blocks) == 16 and len(new_blocks) == 18
    for name in ('f25', 'f38', 'f39'):
        assert function(old_hia, name) == function(new_hia, name)
    extractor_path = PRIOR / 'extract_byte_primitives.py'
    assert pin(extractor_path.read_bytes())['git_blob'] == '7dc3880cb196002cbd97d6778b235457369fb255'
    spec = importlib.util.spec_from_file_location('fixed_source_data_extractor', extractor_path)
    reader = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(reader)
    cursor_put = reader.extract(new_hia, 'f38', 'candidateCursorPut32', True)
    cursor_get = reader.extract(new_hia, 'f39', 'candidateCursorGet32', False)
    historical_source = (PRIOR / 'source/formal/HiaEmitterPrimitivesSource.lean').read_text()
    get_body = historical_source[historical_source.index('def actualGet32 '):historical_source.index('\nend HiaEmitterPrimitives')]
    assert cursor_get['lean_definition'].strip() == get_body.strip().replace('actualGet32', 'candidateCursorGet32', 1)
    loop_definition = '''def candidateByteLoop (length cursor count : Nat) :
    Nat → Memory → Nat → Nat → Option (Memory × Nat × Nat)
  | 0, _, _, _ => none
  | fuel + 1, memory, word, index =>
    if index < count then do
      let memory' ← checkedStore memory length (((cursor + index) % modulus) % modulus)
        (BitVec.ofNat 8 word)
      candidateByteLoop length cursor count fuel memory' (word / 256) ((index + 1) % modulus)
    else some (memory, word, index)

def candidateWordStore (memory : Memory) (length cursor word : Nat) : Option Memory :=
  let address := cursor % modulus
  if address ≤ length ∧ 8 ≤ length - address then some (store8 memory address word) else none
'''
    header = '''import HiaEmitterState

namespace HiaEmitterPrimitives
open HiaInitializationPrefix HiaPrivateHeaderWord32 HiaF127Machine HiaF127LittleEndian
set_option maxRecDepth 8192
set_option maxHeartbeats 200000

/- Bound to 24fecafeee44f6ab6af1826b016d9765e94792fc and parent 352d4edc.
The f38/f39 statements are mechanically extracted in full. The f45 loop and
word-store branch are checked finite source shapes under the opcode contract.
None for unavailable bytes is mathematical; it does not assert runtime
uninitialized-memory detection or failure rollback. -/
'''
    generated = header + cursor_put['lean_definition'] + '\n' + cursor_get['lean_definition'] + '\n' + loop_definition + '\nend HiaEmitterPrimitives\n'
    target = ROOT / 'source/formal/HiaEmitterWordStoreSource.lean'
    target.parent.mkdir(parents=True, exist_ok=True)
    assert not target.exists()
    target.write_text(generated)
    runtime_rows = json.loads(read_paths[1].read_bytes())
    runtime = {row['path']: row['structured']['content'].encode() for row in runtime_rows}
    for row in runtime_rows:
        assert pin(runtime[row['path']])['git_blob'] == row['structured']['sha']
    interpreter = runtime['hepta/hia_program_runtime.py'].decode()
    catalog = runtime['hepta/hia_opcodes.py'].decode()
    assert '"buffer.store.u64.le": "little"' in catalog
    assert 'if index > extent or 8 > extent - index:' in interpreter
    assert 'owner.data[index:index + 8] = args[2].to_bytes(8, WORD_STORES[op])' in interpreter
    after = {str(path): {**pin(path.read_bytes()), 'physical': stamp(path)} for path in read_paths}
    assert before == after
    result = {'schema': 'hepta.emit-word-store.source-binding.v1', 'passed': True,
              'parent_commit': PARENT, 'candidate_commit': CANDIDATE,
              'source_files': [{'revision': revision, 'path': path, **pin(data)}
                               for (revision, path), data in raw_sources.items()],
              'candidate_generator_only_two_line_insertion': True,
              'all_other_hia_functions_and_metadata_byte_identical': True,
              'parent_blocks': len(old_blocks), 'candidate_blocks': len(new_blocks),
              'alpha_identical_blocks': matched, 'changed_dispatch_parent': left,
              'changed_dispatch_candidate': right,
              'new_eight_guard': normalize(new_blocks['b14'], new_labels),
              'new_word_store': normalize(new_blocks['b15'], new_labels),
              'source_functions': {'parent_f45': old_f, 'candidate_f45': new_f,
                                   'candidate_f25': function(new_hia, 'f25'),
                                   'candidate_generator_emit_bytes': high_function[0]},
              'extracted_helpers': [cursor_put, cursor_get],
              'loop_lean_definition': loop_definition, 'generated_lean': pin(target.read_bytes()),
              'opcode_sources': [{'path': path, **pin(data)} for path, data in runtime.items()],
              'before': before, 'after': after, 'new_hia_or_native_calls': 0,
              'source_reader_formally_verified': False, 'full_compiler_refinement_proved': False,
              'elapsed_ns': time.monotonic_ns() - started}
    (ROOT / 'SOURCE_BINDING.json').write_text(json.dumps(result, indent=2, sort_keys=True) + '\n')
    (ROOT / 'GENERATOR.diff').write_text(''.join(difflib.unified_diff(old_generator.splitlines(True),
        new_generator.splitlines(True), fromfile=PARENT + '/' + GENERATOR, tofile=CANDIDATE + '/' + GENERATOR)))
    (ROOT / 'F45.diff').write_text(''.join(difflib.unified_diff(old_f.splitlines(True), new_f.splitlines(True),
        fromfile=PARENT + '/f45', tofile=CANDIDATE + '/f45')))
    print(json.dumps({'passed': True, 'matched_blocks': len(matched),
                      'generated_lean': result['generated_lean'], 'elapsed_ns': result['elapsed_ns']}))


if __name__ == '__main__':
    main()
