"""Mechanically bind the complete actual VM tick rewrite as inert source data.

This finite parser/translator is an explicit trusted bridge, not a proved HIA
parser, general interpreter or compiler-refinement theorem. It imports no HIA,
generator, runtime, native observer or project code. Slow helper regions remain
arbitrary shared effects in Lean, preserving failure memory and exact fallback.
"""
import ast
import difflib
import hashlib
import json
from pathlib import Path
import re
import stat
import time

ROOT = Path(__file__).resolve().parent
CANDIDATE = '87218f9b3833de3ace1f6dbd36f798fb3fcdfa8d'
PARENT = '352d4edc034859c31fc18eb33c47b36e7d79ee65'
PINS = {
    ('parent', 'examples/hia_bootstrap/cold_reference_word/owned_reference.hepta'): '12f85a8f0e116956876244387427faa49390a04f',
    ('parent', 'examples/hia_bootstrap/cold_reference_word/cold_export_reference_vm.hepta'): '8ddc30f0d80eab1f351060bda898a8eea977552f',
    ('candidate', 'examples/hia_bootstrap/cold_reference_tick/owned_reference.hepta'): '6c440061b602bfa681bd5ee347b418f328cdceaf',
    ('candidate', 'examples/hia_bootstrap/cold_reference_tick/cold_export_reference_vm.hepta'): '6d3ba22988718ad4383ce4640e62516bf7be0ffd',
    ('candidate', 'tools/hia_reference_tick_access.py'): 'c98217b279f632c1abe23793aeb7d1bf7ee8a0b4',
    ('candidate', 'hepta/hia_program_runtime.py'): '54a54bc2268877202063c9a063c7ede7f116dba7',
    ('candidate', 'hepta/hia_opcodes.py'): 'd707bf40cd234920954d5adf9fa1ec8069e8c731',
}
FIELDS = ('dev', 'ino', 'mode', 'nlink', 'uid', 'gid', 'size', 'mtime_ns', 'ctime_ns')
captured = {}


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def take(path):
    assert path.is_absolute() and all(not p.is_symlink() for p in (path, *path.parents))
    a = path.lstat()
    assert stat.S_ISREG(a.st_mode) and a.st_nlink == 1
    raw = path.read_bytes()
    b = path.lstat()
    stamp = lambda s: [getattr(s, 'st_' + key) for key in FIELDS]
    assert stamp(a) == stamp(b) and len(raw) == b.st_size
    row = {'path': str(path), **pin(raw), 'physical': stamp(b)}
    assert str(path) not in captured or captured[str(path)] == row
    captured[str(path)] = row
    return raw


def canonical(value):
    return (json.dumps(value, sort_keys=True, indent=2) + '\n').encode()


def functions(text):
    found = re.findall(r'^(fn (f[0-9]+)\(.*?^end\n)', text, re.M | re.S)
    assert [name for _, name in found] == ['f' + str(i) for i in range(86)]
    return {name: body for body, name in found}


def blocks(text):
    found = re.findall(r'^block (b[0-9]+)\(([^\n]*)\)\n(.*?)(?=^block |^end\n)', text, re.M | re.S)
    result = {}
    for name, params, body in found:
        assert name not in result
        parameters = [value.split(':') for value in params.split(',')] if params else []
        assert all(len(value) == 2 for value in parameters)
        lines = body.splitlines()
        ops = []
        for line in lines[:-1]:
            m = re.fullmatch(r'  (?:(\w+):(\w+)|(_)) = ([a-z0-9.]+)\(([^)]*)\)(?: (\{.*\}))?', line)
            assert m, (name, line)
            ops.append({'name': m[1], 'type': m[2], 'op': m[4],
                        'args': m[5].split(',') if m[5] else [],
                        'attrs': json.loads(m[6]) if m[6] else {}, 'source': line})
        result[name] = {'parameters': parameters, 'ops': ops, 'term': lines[-1].strip()}
    assert result and len(result) == len(found)
    return result


def normalized(block):
    variables = {name: 'p' + str(i) for i, (name, _) in enumerate(block['parameters'])}
    ops = []
    for op in block['ops']:
        args = [variables[name] for name in op['args']]
        out = None
        if op['name'] is not None:
            assert op['name'] not in variables
            out = 'r' + str(len(variables) - len(block['parameters']))
            variables[op['name']] = out
        ops.append({'out': out, 'type': op['type'], 'op': op['op'], 'args': args, 'attrs': op['attrs']})
    term = re.sub(r'\b(?:v[0-9]+|reference_[a-z_]+)\b', lambda m: variables[m[0]], block['term'])
    return {'parameters': [typ for _, typ in block['parameters']], 'ops': ops, 'term': term}


def expression(op, env):
    args = [env[name] for name in op['args']]
    if op['op'] == 'const':
        assert op['type'] in ('u64', 'usize') and set(op['attrs']) == {'value'}
        return ('nat', op['attrs']['value'])
    if op['op'] == 'buffer.len':
        assert len(args) == 1 and not op['attrs'] and op['type'] == 'usize'
        return ('length', args[0])
    if op['op'] == 'int.cast':
        assert len(args) == 1 and op['attrs'] == {'mode': 'wrap'} and op['type'] in ('u64', 'usize')
        return ('wrap', args[0])
    if op['op'] == 'int.sub.wrap':
        assert len(args) == 2 and not op['attrs'] and op['type'] == 'u64'
        return ('sub64', *args)
    comparisons = {'compare.eq': '=', 'compare.le': '≤', 'compare.ge': '≥'}
    assert op['op'] in comparisons and len(args) == 2 and not op['attrs'] and op['type'] == 'bool'
    return ('compare', comparisons[op['op']], *args)


def rendered(expr):
    kind, *args = expr
    if kind in ('name', 'nat'):
        return str(args[0])
    if kind == 'bool':
        return 'true' if args[0] else 'false'
    if kind == 'length':
        return rendered(args[0]) + '.length'
    if kind == 'wrap':
        return '(' + rendered(args[0]) + ' % modulus)'
    if kind == 'sub64':
        return '(sub64 ' + rendered(args[0]) + ' ' + rendered(args[1]) + ')'
    if kind == 'compare':
        return '(decide (' + rendered(args[1]) + ' ' + args[0] + ' ' + rendered(args[2]) + '))'
    if kind == 'and':
        return '(' + rendered(args[0]) + ' && ' + rendered(args[1]) + ')'
    if kind == 'if':
        return '(if ' + rendered(args[0]) + ' then ' + rendered(args[1]) + ' else ' + rendered(args[2]) + ')'
    raise AssertionError(expr)


def guard(region, fast, slow):
    visits = []

    def run(name, values, truths, path):
        assert name not in path, 'guard must be an acyclic finite CFG'
        block = region[name]
        assert len(values) == len(block['parameters'])
        if name == fast:
            visits.append({'path': path + [name], 'outcome': True})
            return ('bool', True)
        if name == slow:
            visits.append({'path': path + [name], 'outcome': False})
            return ('bool', False)
        env = {key: val for (key, _), val in zip(block['parameters'], values, strict=True)}
        for op in block['ops']:
            assert op['name'] is not None and op['name'] not in env
            env[op['name']] = expression(op, env)
        jump = re.fullmatch(r'jump (b[0-9]+)\(([^)]*)\)', block['term'])
        if jump:
            return run(jump[1], [env[x] for x in jump[2].split(',')], truths, path + [name])
        branch = re.fullmatch(r'branch (\w+) (b[0-9]+)\(([^)]*)\) (b[0-9]+)\(([^)]*)\)', block['term'])
        assert branch, block['term']
        condition = env[branch[1]]
        destinations = [(branch[2], [env[x] for x in branch[3].split(',')]),
                        (branch[4], [env[x] for x in branch[5].split(',')])]
        if condition in truths:
            target, args = destinations[0 if truths[condition] else 1]
            return run(target, args, truths, path + [name])
        yes = run(*destinations[0], {**truths, condition: True}, path + [name])
        no = run(*destinations[1], {**truths, condition: False}, path + [name])
        if yes == no:
            return yes
        if yes == ('bool', True) and no == ('bool', False):
            return condition
        if no == ('bool', False):
            return ('and', condition, yes)
        return ('if', condition, yes, no)

    params = region['b0']['parameters']
    value = run('b0', [('name', name) for name, _ in params], {}, [])
    return {'parameters': params, 'expression': value, 'lean_expression': rendered(value), 'paths': visits}


TYPES = {'readbuf': 'View', 'mutbuf': 'View', 'u64': 'Nat', 'usize': 'Nat', 'bool': 'Bool'}


def signature(params):
    return ' '.join('(' + name + ' : ' + TYPES[typ] + ')' for name, typ in params)


def translate(name, block, with_slow=False):
    rows, statements = [], []
    known = {p for p, _ in block['parameters']}
    calls = {'f81': 'actualUint', 'f82': 'actualGet', 'f83': 'actualWrite', 'f84': 'actualPut'}
    for op in block['ops']:
        args, attrs = op['args'], op['attrs']
        assert set(args) <= known
        opcode = op['op']
        effect = False
        if opcode == 'const':
            assert set(attrs) == {'value'} and op['type'] in ('u64', 'usize')
            value = str(attrs['value'])
        elif opcode == 'int.cast':
            assert attrs == {'mode': 'wrap'} and op['type'] in ('u64', 'usize')
            value = args[0] + ' % modulus'
        elif opcode == 'int.add.wrap':
            assert not attrs and op['type'] == 'u64'
            value = '(' + args[0] + ' + ' + args[1] + ') % modulus'
        elif opcode == 'compare.gt':
            assert not attrs and op['type'] == 'bool'
            value = 'decide (' + args[0] + ' > ' + args[1] + ')'
        elif opcode == 'select':
            assert not attrs and op['type'] == 'u64'
            value = 'if ' + args[0] + ' then ' + args[1] + ' else ' + args[2]
        elif opcode == 'call':
            assert with_slow and set(attrs) == {'function'} and attrs['function'] in calls
            value = calls[attrs['function']] + ' slow ' + ' '.join(args)
            effect = True
        elif opcode == 'buffer.load.u64.le':
            assert not attrs and op['type'] == 'u64' and len(args) == 2
            value = 'loadWord ' + ' '.join(args)
            effect = True
        elif opcode == 'buffer.store.u64.le':
            assert not attrs and op['name'] is None and len(args) == 3
            value = 'storeWord ' + ' '.join(args)
            effect = True
        else:
            raise AssertionError(op)
        out = op['name'] if op['name'] is not None else '_'
        assert op['name'] is None or op['name'] not in known
        if op['name'] is not None:
            known.add(op['name'])
        statement = '  let ' + out + (' ← ' if effect else ' : ' + TYPES[op['type']] + ' := ') + value
        statements.append(statement)
        rows.append({'source': op['source'], 'lean': statement})
    term = re.fullmatch(r'ret\((\w+)\)', block['term'])
    assert term and term[1] in known
    statements.append('  pure ' + term[1])
    rows.append({'source': block['term'], 'lean': statements[-1]})
    header = 'def ' + name + (' (slow : SlowHelpers)' if with_slow else '') + ' ' + signature(block['parameters']) + ' : Action Nat := do'
    return header + '\n' + '\n'.join(statements) + '\n', rows


def main():
    started = time.monotonic_ns()
    take(Path(__file__).resolve())
    sources = {}
    for row in json.loads(take(ROOT / 'PUBLIC_SOURCES_RAW.json')):
        key = row['revision'], row['path']
        assert key in PINS and key not in sources
        response = row['response']
        assert not response['isError']
        value = response['structuredContent']
        raw = value['content'].encode()
        assert value['encoding'] == 'utf-8' and value['sha'] == pin(raw)['git_blob'] == PINS[key]
        assert row['ref'] == (PARENT if row['revision'] == 'parent' else CANDIDATE)
        assert take(ROOT / 'inputs' / row['revision'] / row['path']) == raw
        sources[key] = raw
    assert set(sources) == set(PINS)
    meta = json.loads(json.loads(take(ROOT / 'PUBLIC_CANDIDATE_COMMIT.json'))['structuredContent']['content'])
    assert meta['sha'] == CANDIDATE and [r['sha'] for r in meta['parents']] == [PARENT]
    helper = sources['candidate', 'tools/hia_reference_tick_access.py'].decode()
    literals = {}
    for node in ast.parse(helper).body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            name = node.targets[0].id
            if name in ('TARGET', 'ORIGINAL', 'GUARD', 'PROFILES'):
                literals[name] = ast.literal_eval(node.value)
    assert literals['TARGET'] == 'f37' and set(literals['PROFILES']) == {'owned', 'export-30m'}
    profiles = []
    common_old = common_new = None
    for profile, spec in literals['PROFILES'].items():
        old = sources['parent', spec['parent']]
        new = sources['candidate', spec['output']]
        assert len(old) == spec['bytes'] and pin(old)['sha256'] == spec['sha256']
        old_text, new_text = old.decode(), new.decode()
        old_functions, new_functions = functions(old_text), functions(new_text)
        changed = [name for name in old_functions if old_functions[name] != new_functions[name]]
        assert changed == ['f37']
        assert old_text.splitlines()[0].startswith('hia-asm.v1 hepta.hia.program.v9 ')
        assert new_text.splitlines()[0] == 'hia-asm.v1 hepta.hia.program.v9 ' + spec['module']
        assert old_text.split('\n', 1)[1].replace(old_functions['f37'], '<f37>') == new_text.split('\n', 1)[1].replace(new_functions['f37'], '<f37>')
        if common_old is None:
            common_old, common_new = old_functions, new_functions
        else:
            for name in ('f37', 'f81', 'f82', 'f83', 'f84'):
                assert old_functions[name] == common_old[name] and new_functions[name] == common_new[name]
        profiles.append({'profile': profile, 'parent': pin(old), 'candidate': pin(new),
                         'functions': 86, 'unchanged_functions': 85, 'changed_function': 'f37',
                         'module_header_only_other_difference': True})
    old_tick, new_tick = blocks(common_old['f37']), blocks(common_new['f37'])
    assert set(old_tick) == {'b0'} and set(new_tick) == {'b0', 'b1', 'b2', 'b3', 'b4'}
    assert normalized(old_tick['b0']) == normalized(new_tick['b4'])
    regions = {name: blocks(common_new[name]) for name in ('f81', 'f82', 'f83', 'f84')}
    assert set(regions['f84']) == {'b0'}
    guards = {
        'actualUintGuard': guard(regions['f81'], 'b5', 'b6'),
        'actualGetGuard': guard(regions['f82'], 'b3', 'b4'),
        'actualWriteGuard': guard(regions['f83'], 'b5', 'b6'),
        'candidateTickGuard': guard(new_tick, 'b3', 'b4'),
    }
    definitions = ['import HiaReferenceTickContract\n\nnamespace HiaReferenceTick\nopen HiaF127Machine\n']
    maps = {}
    for name, value in guards.items():
        definitions.append('def ' + name + ' ' + signature(value['parameters']) + ' : Bool :=\n  ' + value['lean_expression'] + '\n')
    for name, fn, block in (('actualUintFast', 'f81', 'b5'), ('actualGetFast', 'f82', 'b3'), ('actualWriteFast', 'f83', 'b5')):
        definition, rows = translate(name, regions[fn][block])
        definitions.append(definition)
        maps[name] = {'function': fn, 'block': block, 'statements': rows}
    definitions.extend([
        'def actualUint (slow : SlowHelpers) (v0 : View) (v1 v2 : Nat) : Action Nat :=\n  if actualUintGuard v0 v1 v2 then actualUintFast v0 v1 else slow.uint v0 v1 v2\n',
        'def actualGet (slow : SlowHelpers) (v0 : View) (v1 : Nat) : Action Nat :=\n  if actualGetGuard v0 v1 then actualGetFast v0 v1 else slow.get v0 v1\n',
        'def actualWrite (slow : SlowHelpers) (v0 : View) (v1 v2 v3 : Nat) : Action Nat :=\n  if actualWriteGuard v0 v1 v2 v3 then actualWriteFast v0 v1 v2 else slow.put v0 v1 v2 v3\n',
    ])
    for name, block, slow in (('actualPut', regions['f84']['b0'], True),
                              ('originalTick', old_tick['b0'], True),
                              ('candidateTickFast', new_tick['b3'], False),
                              ('candidateTickFallback', new_tick['b4'], True)):
        definition, rows = translate(name, block, slow)
        definitions.append(definition)
        maps[name] = {'statements': rows}
    definitions.append('def candidateTick (slow : SlowHelpers) (v0 v1 : View) : Action Nat :=\n  if candidateTickGuard v0 v1 then candidateTickFast v0 v1 else candidateTickFallback slow v0 v1\n')
    definitions.append('end HiaReferenceTick\n')
    generated = '\n'.join(definitions).encode()
    generated_path = ROOT / 'source/formal/HiaReferenceTickSource.lean'
    with generated_path.open('xb') as f:
        f.write(generated)
    assert take(generated_path) == generated
    contracts = take(ROOT / 'source/formal/HiaReferenceTickContract.lean')
    runtime = sources['candidate', 'hepta/hia_program_runtime.py'].decode()
    opcodes = sources['candidate', 'hepta/hia_opcodes.py'].decode()
    for expected in ('if index > extent or 8 > extent - index:',
                     'int.from_bytes(owner.data[index:index + 8], WORD_LOADS[op])',
                     'owner.data[index:index + 8] = args[2].to_bytes(8, WORD_STORES[op])',
                     'value &= (1 << width) - 1',
                     '"compare.gt": a > b', 'result = [args[1] if args[0] else args[2]]'):
        assert expected in runtime
    for expected in ('"isize": 64, "usize": 64', '"buffer.load.u64.le": "little"',
                     '"buffer.store.u64.le": "little"'):
        assert expected in opcodes
    function_sources = {name: {'parent': common_old[name], 'candidate': common_new[name],
                              'parent_pin': pin(common_old[name].encode()),
                              'candidate_pin': pin(common_new[name].encode())}
                        for name in ('f37', 'f81', 'f82', 'f83', 'f84')}
    before = dict(captured)
    for path in before:
        take(Path(path))
    assert before == captured
    report = {
        'schema': 'hepta.reference-tick-actual-source-binding.v1', 'passed': True,
        'candidate': CANDIDATE, 'parent': PARENT, 'profiles': profiles,
        'complete_function_sources': function_sources,
        'full_original_tick_equals_candidate_fallback_after_alpha_rename': True,
        'normalized_fallback': normalized(old_tick['b0']),
        'guard_paths_and_generated_expressions': guards,
        'typed_instruction_to_lean_statement_maps': maps,
        'helper_author_literals': literals,
        'generated_lean_source': {'path': str(generated_path), **pin(generated)},
        'explicit_opcode_contract': pin(contracts),
        'slow_helper_regions_are_arbitrary_shared_effects': True,
        'shared_memory_views_may_alias_in_mathematical_model': True,
        'external_live_valid_authorized_view_condition': True,
        'length_type_limit': 'usize/u64: lengths < 2^64',
        'counter_update': '(read counter + 1) modulo 2^64',
        'limit_read_occurs_after_counter_store': True,
        'machine_or_evaluator_budget_equivalence_claimed': False,
        'intermediate_trace_or_concurrent_equivalence_claimed': False,
        'compiler_refinement_claimed': False, 'native_execution': False,
        'reader_and_opcode_bridge_formally_verified': False,
        'complete_input_graph_before': before, 'complete_input_graph_after': dict(captured),
        'inputs_unchanged': True, 'elapsed_ns': time.monotonic_ns() - started,
    }
    with (ROOT / 'SOURCE_BINDING.json').open('xb') as f:
        f.write(canonical(report))
    with (ROOT / 'F37.diff').open('x') as f:
        f.write(''.join(difflib.unified_diff(common_old['f37'].splitlines(True), common_new['f37'].splitlines(True), fromfile=PARENT + ':f37', tofile=CANDIDATE + ':f37')))
    print(json.dumps({'passed': True, 'profiles': len(profiles), 'input_files': len(before),
                      'generated_source': pin(generated), 'product_calls': 0}, sort_keys=True))


if __name__ == '__main__':
    main()
