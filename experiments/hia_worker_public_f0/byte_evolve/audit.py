"""Separate differential oracle, outside the native replay. Requires GNU objdump."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
REGISTRY = 'b6fb5d083edfe39af6977e86b925613a59879d18e541077b9cf52a1957e83169'
DRIVER = 'b524133b4f8cbc1e21b4adaa48cb8c42de5ab026f606e6be68d4d6d882760acf'


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return sha256(data).hexdigest()


def disassemble(work, executable):
    from tools.qualify_hia_selfhost_cli import inspect_executable
    inspect_executable(executable)
    path = work / 'body.bin'
    path.write_bytes(executable[542:])
    try:
        lines = subprocess.check_output([
            '/usr/bin/objdump', '-D', '-b', 'binary', '-m', 'i386:x86-64', '-Mintel',
            '--insn-width=16', str(path)], text=True, env={'LC_ALL': 'C'}).splitlines()
    finally:
        path.unlink()
    rows, addresses = [], {}
    at = 0
    for line in lines:
        fields = line.split('\t')
        if len(fields) != 3:
            continue
        pos, raw, operation = fields
        data = bytes.fromhex(raw)
        require(data and int(pos.rstrip(':'), 16) == at and '(bad)' not in operation, 'instruction gap')
        addresses[at] = len(rows)
        rows.append((data, operation))
        at += len(data)
    require(at == len(executable) - 542 and at > 0, 'missing body')
    return rows, addresses


def compare(work, before, after, signed):
    a, b = bytearray(before[:542]), bytearray(after[:542])
    for x in (a, b):
        x[96:112] = bytes(16)
    require(a == b, 'wrapper changed beyond PT_LOAD extents')
    old, targets = disassemble(work, before)
    new, destinations = disassemble(work, after)
    count = Counter(instructions=len(old))
    require(len(old) == len(new), 'instruction count')
    for (x, base), (y, candidate) in zip(old, new):
        op = base.split()[0]
        if op.startswith('j') or op == 'call':
            require(candidate.split()[0] == op and len(x) == len(y), 'changed transfer')
            lhs, rhs = int(base.split()[1], 16), int(candidate.split()[1], 16)
            require(targets[lhs] == destinations[rhs], 'changed branch destination')
            count['branches'] += 1
            if x != y:
                count['relocated'] += 1
        elif x != y:
            require(len(x) == 10 and x[0] == 0x48 and 184 <= x[1] <= 191, 'non-MOV change')
            value = int.from_bytes(x[2:], 'little')
            if len(y) == 5:
                require(value < 2**32 and y == x[1:6], 'wrong zero extension or register')
                count['zero_extend'] += 1
            else:
                require(signed and value >= 2**64 - 2**31 and
                        y == bytes([72, 199, 192 + x[1] - 184]) + x[2:6], 'wrong signed move')
                count['sign_extend'] += 1
    require(len(after) + 5*count['zero_extend'] + 3*count['sign_extend'] == len(before), 'byte delta')
    return count


def audit(work, root, path):
    previous = root / 'experiments/hia_worker_public_f0/byte_handoff'
    require(digest((previous / 'fixed.py').read_bytes()) == DRIVER, 'prior driver')
    table = (HERE / 'evolve.inc').read_bytes()
    require(digest(table) == REGISTRY, 'registry')
    rows = re.findall(r'\{"(\w+)", "[^"]*", "([a-f0-9]{64})", [A-Z]+, (\d+)\}', table.decode())
    pins = {key: (sha, int(size)) for key, sha, size in rows}
    require(len(rows) == len(pins) == 150, 'slot count')
    sys.path[:0] = [str(previous), str(root)]
    import fixed
    from hepta.hia_agent_assembly import assemble_program, render_assembly
    g, q, model, native, earlier, old, _, _, report = fixed.load(root)

    def pin(k, payload):
        require((digest(payload), len(payload)) == pins[k], 'different ' + k)
        return payload

    seed = pin('seed', path.read_bytes())
    old.validate_seed(seed, root)
    original = pin('original', (root / 'examples/hia_bootstrap/selfhost.hepta').read_bytes())
    first = pin('classic_src', original.replace(b' selfhost\n', b' selfhost_exec\n', 1))
    x = first.index(b'block b10(', first.index(b'fn f17('))
    y = first.index(b'block b12(', x)
    patch = pin('u32_patch', (HERE / 'load.hepta.inc').read_bytes())
    second = pin('unsigned_src', first[:x] + patch + first[y:])
    x, y = second.index(b'block wide(', x), second.index(b'block b12(', x)
    patch = pin('s32_patch', (HERE / 'signed.hepta.inc').read_bytes())
    third = pin('compact_src', second[:x] + patch + second[y:])
    sources = [first, second, third]
    for text in sources:
        assemble_program(text)

    def call(tool, name, data):
        return native.call(work, tool, pins[name][0], data)

    machines = [seed]
    results = {}
    for source, stage, final in zip([second, third], ['bridge', 'direct'], ['unsigned', 'compact']):
        initial = pin(stage, call(seed, 'seed', source))
        stable = pin(final, call(initial, stage, source))
        require(call(stable, final, source) == stable, 'self reproduction')
        results[final] = compare(work, initial, stable, final == 'compact')
        machines.append(stable)
    compact = machines[-1]
    for k, text, reference, current in [
            ('rollback', first, 'classic', 'reverse_c'),
            ('earlier', second, 'bridge', 'reverse_u'),
            ('planner', pin('jobs_src', (HERE / 'jobs.hepta').read_bytes()), 'planner', 'planner2'),
            ('editor', pin('editor_src', (HERE / 'editor.hepta').read_bytes()), 'editor', 'editor2')]:
        baseline = pin(reference, call(seed, 'seed', text))
        latest = pin(current, call(compact, 'compact', text))
        results[k] = compare(work, baseline, latest, True)

    # Issue *identical* S2 source text through both the retained seed and the
    # upgraded backend. The previous complete compiler had different inputs.
    from tools.generate_hia_core_workspace_pipeline import template
    boot = root / 'examples/hia_bootstrap'
    checked = q.inputs()
    joiner = call(seed, 'seed', pin('join_src', (g.HERE / 'join.hepta').read_bytes()))
    parts = [checked['entry.hepta.inc'], pin('parser', (boot / 'assembly_core_frontend.hepta').read_bytes()),
             checked['policy.hepta.inc'], pin('graph_extension', (g.HERE / 'graph.hepta.inc').read_bytes())]
    old_front = pin('graph_src', native.call(work, joiner, g.JOINER, pin('graph_material', b''.join(parts))))
    start, end = old_front.index(b'fn f0('), old_front.index(b'fn f1(')
    entry = pin('own_entry', (HERE / 'entry.hepta.inc').read_bytes())
    identity = pin('identity_src', (previous / 'identity.hepta.inc').read_bytes())
    front = pin('front_src', entry + old_front[end:] +
                old_front[start:end].replace(b'fn f0(', b'fn f66(', 1) + identity.replace(b'366771', b'366770'))
    normalized, embedded = bytearray(front), bytearray()
    for at in fixed.SLOTS:
        embedded.extend((int(front[at:at+11]) - 10**10).to_bytes(4, 'little'))
        normalized[at:at+11] = b'10000000000'
    require(digest(normalized) == embedded.hex(), 'self identity')

    def profile(key, path):
        header, rest = (boot / (path + '.hepta')).read_bytes().split(b'\n', 1)
        return pin(key, header.rsplit(b' ', 1)[0] + b' selfhost_exec\n' + rest)

    unmodified = len(template()[0])
    sections = []
    for name, doc, baseline_hash in [
            ('front', front, '878c872cd34004b6ec5e94156d8f922f036e74b879af79d56ba7407652181699'),
            ('core', profile('core_src', 'core_admission'), fixed.MEMBERS['core_admission']),
            ('json_front', profile('json_src', 'core_json_frontend'), fixed.MEMBERS['core_json_frontend']),
            ('compact', third, pins['direct'][0])]:
        baseline = call(seed, 'seed', doc)
        require(digest(baseline) == baseline_hash, 'unexpected same-source baseline')
        upgraded = pin(name, call(compact, 'compact', doc))
        if name != 'compact':
            results[name] = compare(work, baseline, upgraded, True)
        unmodified += len(baseline) - 542
        sections.append(upgraded[542:])
    header, holes = template()
    linked = bytearray(header + b''.join(sections))
    for at in [96, 104]:
        linked[at:at+8] = len(linked).to_bytes(8, 'little')
    start = len(header)
    for name, section in zip(('workspace', 'admission', 'frontend', 'compiler'), sections):
        pos = holes[name]
        linked[pos:pos+4] = (start-pos-4).to_bytes(4, 'little', signed=True)
        start += len(section)
    for at in (526, 713):
        require(linked[at] == 1, 'reference executable framing')
        linked[at] = 2
    pin('combined', bytes(linked))

    boundary = pin('boundary_src', (HERE / 'boundary.hepta').read_bytes())
    numbers = [0, 1, 255, 256, 32768, 65535, 2**31-1, 2**31, 2**32-2, 2**32-1, 2**32,
               2**32+1, 2**63-1, 2**63, 2**64-2**31-1, 2**64-2**31, 2**64-2**31+1, 2**64-2, 2**64-1]
    expected = pin('literals', b''.join(k.to_bytes(8, 'little') for k in numbers))
    test_images = []
    for engine, label in zip(machines, ['classic', 'unsigned', 'compact']):
        key = 'test_' + label
        image = pin(key, call(engine, label, boundary))
        require(call(image, key, boundary) == expected, 'literal values')
        if test_images:
            results[key] = compare(work, test_images[0], image, label == 'compact')
        test_images.append(image)

    # These disassembly-only counterexamples never enter a native call.
    before, last = test_images[0], test_images[-1]
    controls = []
    for name, pattern, byte_index, why in [
            ('register', b'\x48\xc7\xc2\x00\x00\x00\x80', 2, 'wrong signed move'),
            ('value', b'\x48\xc7\xc2\x00\x00\x00\x80', 3, 'wrong signed move'),
            ('call', b'\xe8\x09\x00\x00\x00', 1, 'changed branch destination')]:
        mutant = bytearray(last)
        mutant[last.index(pattern, 542) + byte_index] ^= 1
        try:
            compare(work, before, bytes(mutant), True)
        except ValueError as error:
            require(str(error) == why, 'different rejection ' + name)
            controls.append(name)
        else:
            raise ValueError('missed change ' + name)

    previous_matrix = {**report['qualification']['new_matrix'], **earlier['qualification']['matrix']}
    examples = {**g.examples(q), **q.corpus()}
    functions = {**model.functions(), **q.independent_examples()}
    require(functions.keys() == examples.keys() == previous_matrix.keys(), 'example set')
    loop = q.inputs()['loop.hepta.inc']
    domain = pin('domain', bytes(range(256)))
    total = Counter()
    for key, example in examples.items():
        pin('example_' + key, example)
        checked = assemble_program(loop + example.split(b'\n', 1)[1])
        rendered = render_assembly(checked.as_dict()).encode()
        before = call(seed, 'seed', rendered)
        require([digest(before), len(before)] == previous_matrix[key][4:6], 'previous example ' + key)
        image = pin('exe_' + key, call(compact, 'compact', rendered))
        expected = pin('result_' + key, bytes(map(functions[key], domain)))
        require(call(image, 'exe_' + key, domain) == expected, 'wrong user result ' + key)
        total.update(compare(work, before, image, True))
    results['examples'] = total
    return {'same_source_bytes': [unmodified, len(linked)], 'comparisons': results,
            'cases': len(examples), 'values': len(domain)*len(examples), 'rejected': controls}


if __name__ == '__main__':
    if len(sys.argv) != 4 or sys.argv[1] != '--approve-compiler-selftest':
        raise SystemExit(2)
    with tempfile.TemporaryDirectory(prefix='hia-mov-') as directory:
        print(json.dumps(audit(Path(directory), Path(sys.argv[2]), Path(sys.argv[3])), sort_keys=True))
