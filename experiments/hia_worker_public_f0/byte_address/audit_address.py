"""Independent x86 displacement, branch, source binding and native-output tests."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import struct
import sys
import tempfile

HERE = Path(__file__).resolve().parent
REGISTRY = '5babb3e8732f4a841f99455159da7f39d4f4843cccfc736b68c8ac4f369f09e2'
POLICY = 'a1f7ab097b4bf213b2bd96a2b302e31f81ba2d1fd154650ebb9d370fac8df239'
RULES = {
    'dense': lambda opcode, reg, base, disp: True,
    'frame': lambda opcode, reg, base, disp: base == 5 and abs(disp) <= 64,
    'select': lambda opcode, reg, base, disp: opcode in (139, 141) or reg == 0,
}
PROBES = {
    'dense': ('e6e80173ca67fef0716d3b1c645d1e783ef20471f56a2673d26585eac1db85e6',
              'bb5123abba70b8ef8bbe31e6f2c070b4204e1c5cdee74e97d8d1f23cf60a90a6'),
    'frame': ('ed47e3939f87278da0a29a4d0ff779b215ad16bcf12d300ef307ea950390a327',
              '978d1eff197cf56deb9414262fafa241eb5beb3b9d80033e664ab9fe034a002c'),
    'select': ('adb1a146e350258ba9701274999e1415a24f1b85b74b554e08e347a77949ad14',
               'd9a3ee4fbd94688a8cf1a2acbf049ffca88b12c5f40d161e10bfb53ba4388b7e'),
}


def require(test, message):
    if not test:
        raise ValueError(message)


def digest(data):
    return sha256(data).hexdigest()


def packet(parts, reverse):
    return b''.join(bytes(16) + part for part in sorted(parts, key=digest, reverse=reverse))


def reference(base, memory, rule):
    before = base.index(b'fn f20(')
    after = base.index(b'fn f21(', before)
    k = rule.count(b'\n') - 1
    decision = f'  picked:bool = bool.and(compact,p{k})\n  branch picked'.encode()
    body = memory.replace(b'  branch compact', rule + decision, 1)
    return base[:before] + body + base[after:]


def encode(choose, opcode, reg, base, disp):
    require(opcode in (137, 139, 141) and reg < 8 and base in (0, 1, 2, 3, 5, 6, 7), 'address class')
    mod = 2
    tail = struct.pack('<i', disp)
    if -128 <= disp <= 127 and choose(opcode, reg, base, disp):
        mod = 0 if not disp and base != 5 else 1
        tail = b'' if mod == 0 else struct.pack('<b', disp)
    return bytes((72, opcode, (mod << 6) | (reg << 3) | base)) + tail


def probe(native, work, seed, seed_pin, revised, name):
    body = revised[revised.index(b'fn f20('):revised.index(b'fn f21(')]
    body = body.replace(b'fn f20(', b'fn f1(').replace(b'"f25"', b'"f2"').replace(b'"f24"', b'"f3"')
    doc = (HERE/'probe.hepta.inc').read_bytes() + body + (HERE/'writers.hepta.inc').read_bytes()
    source_pin, pin = PROBES[name]
    require(digest(doc) == source_pin, 'changed encoding probe')
    app = native.call(work, seed, seed_pin, doc)
    require(digest(app) == pin, 'changed probe image')
    disps = [-2**31, -65536, -256, -129, *range(-128, 128), 128, 255, 65535, 2**31-1]
    counts = Counter()
    for opcode in (137, 139, 141):
        data = bytearray()
        expected = bytearray()
        for reg in range(8):
            for base in (0, 1, 2, 3, 5, 6, 7):
                for disp in disps:
                    enc = encode(RULES[name], opcode, reg, base, disp)
                    data.extend(struct.pack('<QQQq', opcode, reg, base, disp))
                    expected.extend(enc)
                    counts[{7: 'disp32', 4: 'disp8', 3: 'no_disp'}[len(enc)]] += 1
        # The result consists only of test data. It is never executed.
        require(native.call(work, app, pin, bytes(data)) == expected, 'address encoding sweep')
    native.call(work, app, pin, bytes(data[:-1]), refusal=True)
    return counts


def compare(audit, work, prior, updated, choose):
    a, b = bytearray(prior[:542]), bytearray(updated[:542])
    for header in (a, b):
        header[96:112] = bytes(16)
    require(a == b, 'changed executable wrapper')
    left, origins = audit.disassemble(work, prior)
    right, destinations = audit.disassemble(work, updated)
    require(len(left) == len(right), 'instruction count')
    stats = Counter(instructions=len(left), before=len(prior), after=len(updated))
    for (x, old), (y, new) in zip(left, right):
        op = old.split()[0]
        if op.startswith('j') or op == 'call':
            require(new.split()[0] == op and len(x) == len(y), 'branch opcode')
            i, j = int(old.split()[1], 16), int(new.split()[1], 16)
            require(origins[i] == destinations[j], 'branch target')
            stats['branches'] += 1
            if x != y:
                stats['relocated'] += 1
        elif len(x) == 7 and x[0] == 72 and x[1] in (137, 139, 141) and x[2] >> 6 == 2:
            base, reg = x[2] & 7, (x[2] >> 3) & 7
            disp = int.from_bytes(x[3:], 'little', signed=True)
            expected = encode(choose, x[1], reg, base, disp)
            require(y == expected, f'address divergence {old} {x.hex()} -> {y.hex()}')
            stats[{7: 'disp32', 4: 'disp8', 3: 'no_disp'}[len(y)]] += 1
        else:
            require(x == y, f'unexpected instruction change {old}')
    require(len(prior) - len(updated) == 3*stats['disp8'] + 4*stats['no_disp'], 'byte accounting')
    return stats


def audit_sources(work, root, seedpath):
    base = root / 'experiments/hia_worker_public_f0'
    policy_dir = base / 'byte_policy'
    previous = base / 'byte_evolve'
    fixed_path = base / 'byte_handoff'
    require(digest((policy_dir/'audit_policy.py').read_bytes()) == POLICY, 'upstream source oracle')
    sys.path[:0] = [str(policy_dir), str(previous), str(fixed_path), str(root)]
    import audit_policy
    require(digest((previous/'audit.py').read_bytes()) == audit_policy.PREVIOUS, 'prior comparator')
    import audit
    require(digest((fixed_path/'fixed.py').read_bytes()) == audit.DRIVER, 'prior seed loader')
    import fixed
    from hepta.hia_agent_assembly import assemble_program, render_assembly
    g, q, model, native, _, old, _, _, _ = fixed.load(root)
    table = (HERE/'evolve.inc').read_bytes()
    require(digest(table) == REGISTRY, 'approval catalog')
    rows = re.findall(r'\{"(\w+)", "[^"]*", "([a-f0-9]{64})", [A-Z]+, (\d+)\}', table.decode())
    pins = {k: (h, int(n)) for k, h, n in rows}
    require(len(rows) == len(pins) == 254, 'catalog width')
    images = {}

    def validate(key, data):
        require((digest(data), len(data)) == pins[key], 'unapproved ' + key)
        return data

    def call(key, doc, refusal=False):
        return native.call(work, images[key], pins[key][0], doc, refusal=refusal)

    def build(compiler, key, doc):
        images[key] = validate(key, call(compiler, doc))

    images['seed'] = validate('seed', seedpath.read_bytes())
    old.validate_seed(images['seed'], root)
    checked = q.inputs()
    boot = root / 'examples/hia_bootstrap'

    def profile(key, path):
        head, rest = (boot/(path + '.hepta')).read_bytes().split(b'\n', 1)
        return validate(key, head.rsplit(b' ', 1)[0] + b' selfhost_exec\n' + rest)

    classic = profile('classic_src', 'selfhost')
    x = classic.index(b'block b10(', classic.index(b'fn f17('))
    y = classic.index(b'block b12(', x)
    first = validate('unsigned_src', classic[:x] + (previous/'load.hepta.inc').read_bytes() + classic[y:])
    x = first.index(b'block wide(', x)
    y = first.index(b'block b12(', x)
    compact = validate('compact_src', first[:x] + (previous/'signed.hepta.inc').read_bytes() + first[y:])
    build('seed', 'direct', compact)
    build('direct', 'compact', compact)
    build('compact', 'joiner', validate('join_src', (g.HERE/'join.hepta').read_bytes()))
    parts = [checked['entry.hepta.inc'], (boot/'assembly_core_frontend.hepta').read_bytes(),
             checked['policy.hepta.inc'], (g.HERE/'graph.hepta.inc').read_bytes()]
    graph = validate('graph_src', call('joiner', validate('graph_material', b''.join(parts))))
    m, n = graph.index(b'fn f0('), graph.index(b'fn f1(')
    gate = validate('front_src', (previous/'entry.hepta.inc').read_bytes() + graph[n:] +
                    graph[m:n].replace(b'fn f0(', b'fn f66(', 1) +
                    (fixed_path/'identity.hepta.inc').read_bytes().replace(b'366771', b'366770'))
    for key in ('checked', 'apply', 'stamp', 'bind', 'anchor'):
        folder = policy_dir if key == 'anchor' else HERE
        path = folder/('policy.hepta' if key == 'checked' else key + '.hepta')
        build('seed', key, validate(key + '_src', path.read_bytes()))
    memory = validate('address_src', (HERE/'address.hepta.inc').read_bytes())

    def edit(rule, reverse):
        fragment = call('checked', rule)
        revised = call('apply', packet([compact, fragment, memory], reverse))
        require(revised == reference(compact, memory, rule), 'backend text')
        stamp = call('stamp', revised)
        expected = sha256(revised).digest() + struct.pack('<Q', len(revised)) + b'HIA_PRED' + bytes(16)
        require(stamp == expected, 'backend identity')
        normalized = call('bind', packet([gate, stamp], reverse))
        updated = call('anchor', normalized)
        require((normalized, updated) == audit_policy.bind(gate, revised, fixed.SLOTS), 'gate identity')
        return revised, updated

    corpus = {**g.examples(q), **q.corpus()}
    formulas = {**model.functions(), **q.independent_examples()}
    require(len(corpus) == 28 and corpus.keys() == formulas.keys(), 'program roster')
    domain = bytes(range(256))
    summary = {}
    completed = 0
    for name, choose in RULES.items():
        p = name + '_'
        rule = validate(p + 'rule', (HERE/'policies'/(name + '.hepta.inc')).read_bytes())
        revised, updated = edit(rule, False)
        validate(p + 'text', revised)
        validate(p + 'gate', updated)
        isolated = probe(native, work, images['seed'], old.SEED, revised, name)
        build('seed', p + 'bootstrap', revised)
        build(p + 'bootstrap', p + 'backend', revised)
        stats = Counter()
        components = [('backend', revised), ('front', updated), ('core', profile('core_src', 'core_admission')),
                      ('json', profile('json_src', 'core_json_frontend'))]
        for role, doc in components:
            assemble_program(doc)
            baseline = call('compact', doc)
            result = validate(p + role, call(p + 'backend', doc))
            stats.update(compare(audit, work, baseline, result, choose))
        programs = Counter()
        for label, doc in corpus.items():
            checked_user = assemble_program(checked['loop.hepta.inc'] + doc.split(b'\n', 1)[1])
            assembly = render_assembly(checked_user.as_dict()).encode()
            key = p + 'sample_' + label
            build(p + 'backend', key, assembly)
            programs.update(compare(audit, work, call('compact', assembly), images[key], choose))
            expected = validate('result_' + label, bytes(map(formulas[label], domain)))
            require(call(key, domain) == expected, 'incorrect user execution')
            completed += 1
        summary[name] = {'members': stats, 'programs': programs, 'probes': isolated}

    negative = sorted((HERE/'invalid').glob('*.txt'))
    require(len(negative) == 17, 'invalid input roster')
    for path in negative:
        call('checked', path.read_bytes(), True)
    unseen = 0
    aggregate = sha256()
    for i, sample in enumerate(audit_policy.unlisted_rules()):
        text = sample.replace(b'literal', b'opcode' if i % 2 else b'magnitude')
        text = text.replace(b'v88', b'reg' if i % 3 else b'base')
        require(digest(text) not in {pin for pin, _ in pins.values()}, 'expected new expression')
        piece = call('checked', text)
        require(memory.replace(b'  branch compact', piece, 1) ==
                reference(compact, memory, text)[compact.index(b'fn f20('):-(len(compact)-compact.index(b'fn f21('))],
                'new policy text')
        aggregate.update(sha256(piece).digest())
        call('checked', text.replace(b'p0:', b'p9:', 1), True)
        if i % 29 == 0:
            candidate, front = edit(text, bool(i % 2))
            assemble_program(candidate)
            assemble_program(front)
            aggregate.update(sha256(candidate + front).digest())
            unseen += 1
    require(completed == len(corpus)*len(RULES), 'incomplete execution')
    return {'details': summary, 'programs': completed, 'domain_pairs': completed*len(domain),
            'new_fragments': i + 1,
            'new_source_pairs': unseen, 'parser_rejections': len(negative) + i + 1,
            'probe_rejections': len(RULES), 'aggregate': aggregate.hexdigest()}


if __name__ == '__main__':
    if len(sys.argv) != 4 or sys.argv[1] != '--approve-compiler-selftest':
        raise SystemExit(2)
    with tempfile.TemporaryDirectory(prefix='hia-address-') as tmp:
        print(json.dumps(audit_sources(Path(tmp), Path(sys.argv[2]), Path(sys.argv[3])), sort_keys=True))
