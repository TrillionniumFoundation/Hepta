"""Independent, stdlib-only source/finite-table review; no HIA/native execution."""
from __future__ import annotations

import ast
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OBJECT = 'tools/generate_hia_verified_simd_sse2_object.py'
CHECK = 'tools/generate_hia_verified_simd_sse2_check.py'
PROOF = 'tools/generate_hia_supplied_safe_core_proof.py'
EXPECTED = {
    OBJECT: ('a1360ff5e58ff992ea254e37b00c07a068f691ae', '13cd4f3bd618a31d81ee9289e0134a71f2f56561e5bc5e5ba46126796f628faf'),
    CHECK: ('8c636ce6b2b92f733ee44dfeb1692bdbc3811e1d', '0f637a555df73e0df75a96dd0daa175d34dc415d7bdafcda1f7c0f7c25e2330d'),
    PROOF: ('c6ca9d64076f016500139cf6d9d4fde0db4c8802', 'd47772513915470e696acb00775a909663f00778e1f20f13295ff3ff65d93d06'),
}


def git_blob(raw):
    return hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()


def assignment(source, name):
    for node in ast.parse(source).body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name) and node.targets[0].id == name:
            return ast.literal_eval(node.value)
    raise AssertionError(name)


def load_functions(source, names, values):
    # Compile only independently selected, pure table/role functions. No imports,
    # document()/program(), parser, VM, compiler, loader or generated ELF is run.
    nodes = [n for n in ast.parse(source).body if isinstance(n, ast.FunctionDef) and n.name in names]
    assert {n.name for n in nodes} == set(names)
    for node in nodes:
        assert not any(isinstance(n, (ast.Import, ast.ImportFrom)) for n in ast.walk(node))
        node.returns = None
        for arg in node.args.args:
            arg.annotation = None
    namespace = dict(values)
    exec(compile(ast.fix_missing_locations(ast.Module(nodes, [])), '<pure-source-review>', 'exec'), namespace)
    return namespace


raws = {}
pins = {}
for relative, (blob, digest) in EXPECTED.items():
    raws[relative] = {}
    pins[relative] = {}
    for version in ('old', 'new'):
        raw = (ROOT / version / relative).read_bytes()
        raws[relative][version] = raw.decode('utf-8')
        ast.parse(raw)
        pins[relative][version] = {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(), 'git_blob': git_blob(raw)}
    assert pins[relative]['new']['sha256'] == digest
    assert pins[relative]['new']['git_blob'] == blob

old_check, new_check = (raws[CHECK][version] for version in ('old', 'new'))
assert assignment(old_check, 'POLICY') == assignment(new_check, 'POLICY')
ops = assignment(new_check, 'OPS')
labels = ('admitted', 'bulk', 'postbulk', 'vector', 'horizontal', 'tail', 'return', 'abort')
values = {'NAMES': {name: i + 1 for i, name in enumerate(ops)}, 'LABELS': {name: i for i, name in enumerate(labels)}}
old_schedule = load_functions(old_check, ['schedule'], values)['schedule']
new_schedule = load_functions(new_check, ['schedule'], values)['schedule']
grammar_rows = []
for shape in (1, 2, 3):
    retained = old_schedule(shape)
    current_default = new_schedule(shape)
    current_four = new_schedule(shape, 4)
    one = new_schedule(shape, 1)
    assert retained == current_default == current_four
    old_wire = bytes(v for row in retained for v in row)
    one_wire = bytes(v for row in one for v in row)
    assert not any(row[0] == values['NAMES']['mark'] and row[1] in (values['LABELS']['bulk'], values['LABELS']['postbulk']) for row in one)
    assert sum(row[0] == values['NAMES']['load128'] for row in one) == 1
    assert sum(row[0] == values['NAMES']['load8'] for row in one) == 1
    assert sum(row[0] == values['NAMES']['call'] for row in one) == 1
    assert sum(row[0] == values['NAMES']['ud2'] for row in one) == 1
    grammar_rows.append({'shape': shape, 'legacy_rows': len(retained), 'one_rows': len(one),
                         'legacy_wire_sha256': hashlib.sha256(old_wire).hexdigest(),
                         'one_wire_sha256': hashlib.sha256(one_wire).hexdigest(),
                         'legacy_default_and_explicit_four_equal': True})

rejected = []
for shape, unroll in ((True, 1), (1, True), (1, 1.0), (0, 1), (4, 1), (1, 0), (1, 2), (1, 8), (1, 257)):
    try:
        new_schedule(shape, unroll)
    except ValueError:
        rejected.append([shape, unroll])
    else:
        raise AssertionError(('nonclosed schedule', shape, unroll))

old_proof = assignment(raws[PROOF]['old'], 'SOURCE')
new_proof = assignment(raws[PROOF]['new'], 'SOURCE')
slots = {name: assignment(raws[PROOF]['new'], name) for name in ('SIMD_ISA_SLOT', 'SIMD_KIND_SLOT', 'SIMD_UNROLL_SLOT')}
role_values = {**slots, 'get': lambda w, at: w.get(at, 0), 'choose': lambda cond, yes, no: yes if cond else no}
old_role = load_functions(old_proof, ('following_data_role', 'next_simd_ordinal'), role_values)['next_simd_ordinal']
new_role = load_functions(new_proof, ('following_data_role', 'next_simd_ordinal'), role_values)['next_simd_ordinal']


def sequence(function, isa, shape, unroll):
    state = {slots['SIMD_ISA_SLOT']: isa, slots['SIMD_KIND_SLOT']: shape, slots['SIMD_UNROLL_SLOT']: unroll}
    result, current = [], 1
    while current:
        assert current not in result and len(result) < 48
        result.append(current)
        current = function(state, current)
    return result


roles = []
for isa in (1, 2, 3):
    for shape in (1, 2, 3):
        retained = sequence(old_role, isa, shape, 4)
        assert retained == sequence(new_role, isa, shape, 4)
        roles.append({'isa': isa, 'shape': shape, 'unroll': 4, 'roles': retained, 'legacy_equal': True})
for shape in (1, 2, 3):
    current = sequence(new_role, 1, shape, 1)
    expected = [1, 2, 3, 5, 6, 31, 32, 43, 52, 53] if shape == 3 else [1, 2, 3, 5, 6, 31, 32, 43, 47, 52]
    assert current == expected
    roles.append({'isa': 1, 'shape': shape, 'unroll': 1, 'roles': current,
                  'omitted_roles': sorted(set(sequence(old_role, 1, shape, 4)) - set(current))})

unchanged = {}
for relative in (OBJECT, PROOF):
    old_functions = {n.name: ast.dump(n, include_attributes=False) for n in ast.parse(assignment(raws[relative]['old'], 'SOURCE')).body}
    new_functions = {n.name: ast.dump(n, include_attributes=False) for n in ast.parse(assignment(raws[relative]['new'], 'SOURCE')).body}
    assert old_functions.keys() == new_functions.keys()
    unchanged[relative] = {'same': sorted(name for name in old_functions if old_functions[name] == new_functions[name]),
                           'changed': sorted(name for name in old_functions if old_functions[name] != new_functions[name])}
assert assignment(raws[OBJECT]['old'], 'OBJECT_LAYOUT') == assignment(raws[OBJECT]['new'], 'OBJECT_LAYOUT')
for name in ('copy_guards', 'reduce_scalar', 'chunk', 'address', 'advance', 'label', 'jcc', 'jump', 'fixup', 'append'):
    assert name in unchanged[OBJECT]['same']
for name in ('bind_export', 'digest_inputs', 'digest_text', 'start_simd_induction', 'simd_immediate', 'simd_interval_obligation', 'simd_endpoint_obligation', 'send_simd_induction', 'receive_simd_induction', 'received_simd_circuit', 'following_data_role', 'dispatch'):
    assert name in unchanged[PROOF]['same']

for relative in raws:
    for version in ('old', 'new'):
        assert (ROOT / version / relative).read_text() == raws[relative][version]

report = {'schema': 'hepta.hia.simd-u1-three-author-source-review.v1', 'passed': True,
          'scope': 'three immutable Python authors; independent AST and finite table/role projections only',
          'product_compiler_calls': 0, 'HIA_VM_calls': 0, 'native_calls': 0, 'models': 0,
          'whole_pipeline_qualified': False, 'pins': pins, 'raw_checker_policy_unchanged': True,
          'object_layout_unchanged': True, 'grammar_rows': grammar_rows,
          'schedule_type_and_domain_refusals': rejected, 'role_sequences': roles,
          'ast_function_comparison': unchanged, 'source_unchanged': True,
          'outstanding': ['new machine-data projection/induction query interpretation',
                          'new receipt reader/assembly/CLI complete source binding',
                          'normal author/compiler/link/final proof execution and original negative controls']}
(ROOT / 'PURE-REVIEW.json').write_text(json.dumps(report, sort_keys=True, indent=2) + '\n')
print(json.dumps({'passed': True, 'legacy_grammar_shapes': 3, 'legacy_role_domains': 9,
                  'one_vector_role_domains': 3, 'typed_schedule_refusals': len(rejected),
                  'report_bytes': (ROOT / 'PURE-REVIEW.json').stat().st_size,
                  'report_sha256': hashlib.sha256((ROOT / 'PURE-REVIEW.json').read_bytes()).hexdigest(),
                  'native_calls': 0}, sort_keys=True))
