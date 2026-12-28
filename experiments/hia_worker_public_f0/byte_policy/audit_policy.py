"""Differential test for bounded HIA source edits. Separate from replay.sh."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import struct
import sys
import tempfile

HERE = Path(__file__).resolve().parent
REGISTRY = 'fbe518bd3d96636ce4a3eba744778c8d13c3d8475cc2dc2d8e0e037e9397a123'
PREVIOUS = '1adbb60c4a644319a7fa333c0d406a0117acc00cda67cbcab2537dcb62acbcf6'
RULES = {
    'window': lambda value, reg: 1 <= value <= 65535,
    'filter': lambda value, reg: reg == 2 or value < 15,
    'ten': lambda value, reg: (255 < value < 65536 or reg == 1) and value != 255,
}


def require(test, message):
    if not test:
        raise ValueError(message)


def digest(data):
    return sha256(data).hexdigest()


def checked_layout(a, b, reverse):
    parts = sorted([a, b], key=digest, reverse=reverse)
    return b''.join(bytes(16) + part for part in parts)


def source(base, rule):
    p = base.index(b'  branch compact narrow(')
    k = rule.count(b'\n') - 1
    decision = f'  picked:bool = bool.and(compact,p{k})\n  branch picked'.encode()
    return base[:p] + rule + decision + base[p+16:]


def bind(old, subject, slots):
    before = old.replace(b'470350', str(len(subject)).encode())
    for i, word in enumerate(struct.unpack('<4Q', sha256(subject).digest())):
        block = rb'(  m2' + str(i).encode() + rb':u64 = const\(\) \{"value":)[0-9]+'
        before = re.sub(block, rb'\g<1>' + str(word).encode(), before)
    for at in slots:
        before = before[:at] + b'10000000000' + before[at+11:]
    before = before.replace(b'366770', str(len(before)).encode())
    result = before
    for i, word in zip(slots, struct.unpack('<8I', sha256(before).digest())):
        result = result[:i] + str(10**10 + word).encode() + result[i+11:]
    return before, result


def unlisted_rules():
    for i in range(256):
        choices = ['lt', 'le', 'eq', 'ne', 'ge', 'gt']
        a, b = choices[i % 6], choices[(i // 6) % 6]
        value = [0, 2**31, 2**32-1][i] if i < 3 else (i * 65537 + 891) % (2**32)
        mode = 'or' if i % 2 else 'and'
        text = (f'  p0:u64 = const() {{"value":{value}}}\n'
                f'  p1:bool = compare.{a}(literal,p0)\n'
                f'  p2:u64 = const() {{"value":{i % 8}}}\n'
                f'  p3:bool = compare.{b}(v88,p2)\n'
                f'  p4:bool = bool.{mode}(p1,p3)\n')
        if i % 3:
            text += '  p5:bool = bool.and(p4,p1)\n'
        if i % 5:
            k = 6 if i % 3 else 5
            text += f'  p{k}:bool = bool.or(p{k-1},p3)\n'
        yield text.encode()


def decisions(audit, work, prior, modified, choose):
    # Compare the compact backend and the policy backend on exactly the same
    # text. Only a denied MOV r32,imm32 can become MOVABS r64,imm64.
    left, right = bytearray(prior[:542]), bytearray(modified[:542])
    for x in (left, right):
        x[96:112] = bytes(16)
    require(left == right, 'changed wrapper')
    original, left_targets = audit.disassemble(work, prior)
    result, right_targets = audit.disassemble(work, modified)
    require(len(original) == len(result), 'instruction count')
    counts = Counter(instructions=len(result))
    for (x, before), (y, after) in zip(original, result):
        op = before.split()[0]
        if op.startswith('j') or op == 'call':
            require(after.split()[0] == op and len(x) == len(y), 'branch opcode')
            i, j = int(before.split()[1], 16), int(after.split()[1], 16)
            require(left_targets[i] == right_targets[j], 'branch destination')
            counts['branches'] += 1
        elif len(x) == 5 and 184 <= x[0] <= 191:
            value, register = int.from_bytes(x[1:], 'little'), x[0] - 184
            keep = choose(value, register)
            expected = x if keep else b'\x48' + x + bytes(4)
            require(y == expected, f'wrong MOV for r{register}, {value}, found {y.hex()}')
            counts['kept' if keep else 'expanded'] += 1
        else:
            require(x == y, 'unexpected instruction difference')
    require(len(prior) + counts['expanded']*5 == len(modified), 'length accounting')
    return counts


def audit_sources(work, root, seedpath):
    base = root / 'experiments/hia_worker_public_f0'
    previous = base / 'byte_evolve'
    fixed_path = base / 'byte_handoff'
    require(digest((previous / 'audit.py').read_bytes()) == PREVIOUS, 'prior comparator')
    table = (HERE / 'evolve.inc').read_bytes()
    require(digest(table) == REGISTRY, 'approval table')
    rows = re.findall(r'\{"(\w+)", "[^"]*", "([a-f0-9]{64})", [A-Z]+, (\d+)\}', table.decode())
    pins = {key: (sha, int(size)) for key, sha, size in rows}
    require(len(rows) == len(pins) == 254, 'registry width')
    sys.path[:0] = [str(previous), str(fixed_path), str(root)]
    import audit
    require(digest((fixed_path / 'fixed.py').read_bytes()) == audit.DRIVER, 'fixed driver')
    import fixed
    from hepta.hia_agent_assembly import assemble_program, render_assembly
    g, q, model, native, _, old, _, _, _ = fixed.load(root)
    images = {}

    def validate(key, payload):
        require((digest(payload), len(payload)) == pins[key], 'unapproved ' + key)
        return payload

    def call(key, doc, refusal=False):
        return native.call(work, images[key], pins[key][0], doc, refusal=refusal)

    def build(compiler, key, doc):
        images[key] = validate(key, call(compiler, doc))

    images['seed'] = validate('seed', seedpath.read_bytes())
    old.validate_seed(images['seed'], root)
    checked = q.inputs()
    boot = root / 'examples/hia_bootstrap'

    def profile(key, path):
        head, rest = (boot / (path + '.hepta')).read_bytes().split(b'\n', 1)
        return validate(key, head.rsplit(b' ', 1)[0] + b' selfhost_exec\n' + rest)

    classic = profile('classic_src', 'selfhost')
    x = classic.index(b'block b10(', classic.index(b'fn f17('))
    y = classic.index(b'block b12(', x)
    first = validate('unsigned_src', classic[:x] + (previous / 'load.hepta.inc').read_bytes() + classic[y:])
    x = first.index(b'block wide(', x)
    y = first.index(b'block b12(', x)
    compact = validate('compact_src', first[:x] + (previous / 'signed.hepta.inc').read_bytes() + first[y:])
    build('seed', 'direct', compact)
    build('direct', 'compact', compact)
    join = validate('join_src', (g.HERE / 'join.hepta').read_bytes())
    build('compact', 'joiner', join)
    source_parts = [checked['entry.hepta.inc'], (boot / 'assembly_core_frontend.hepta').read_bytes(),
                    checked['policy.hepta.inc'], (g.HERE / 'graph.hepta.inc').read_bytes()]
    graph = validate('graph_src', call('joiner', validate('graph_material', b''.join(source_parts))))
    m, n = graph.index(b'fn f0('), graph.index(b'fn f1(')
    gate = validate('front_src', (previous / 'entry.hepta.inc').read_bytes() + graph[n:] +
                    graph[m:n].replace(b'fn f0(', b'fn f66(', 1) +
                    (fixed_path / 'identity.hepta.inc').read_bytes().replace(b'366771', b'366770'))
    for name in ('checked', 'apply', 'stamp', 'bind', 'anchor'):
        path = HERE / ('policy.hepta' if name == 'checked' else name + '.hepta')
        build('seed', name, validate(name + '_src', path.read_bytes()))

    def edit(rule, reverse):
        fragment = call('checked', rule)
        revised = call('apply', checked_layout(compact, fragment, reverse))
        require(revised == source(compact, rule), 'edited source')
        stamp = call('stamp', revised)
        expected = sha256(revised).digest() + struct.pack('<Q', len(revised)) + b'HIA_PRED' + bytes(16)
        require(stamp == expected, 'backend identity')
        candidate = call('bind', checked_layout(gate, stamp, reverse))
        updated = call('anchor', candidate)
        require((candidate, updated) == bind(gate, revised, fixed.SLOTS), 'source binding')
        return revised, updated

    corpus = {**g.examples(q), **q.corpus()}
    formulas = {**model.functions(), **q.independent_examples()}
    domain = bytes(range(256))
    require(len(corpus) == 28 and corpus.keys() == formulas.keys(), 'example set')
    summary = {}
    for name, choose in RULES.items():
        p = name + '_'
        rule = validate(p + 'rule', (HERE / 'policies' / (name + '.hepta.inc')).read_bytes())
        revised, updated = edit(rule, False)
        validate(p + 'text', revised)
        validate(p + 'gate', updated)
        build('seed', p + 'bootstrap', revised)
        build(p + 'bootstrap', p + 'backend', revised)
        stats = Counter()
        components = [('backend', revised), ('front', updated), ('core', profile('core_src', 'core_admission')),
                      ('json', profile('json_src', 'core_json_frontend'))]
        for role, doc in components:
            assemble_program(doc)
            baseline = call('compact', doc)
            output = validate(p + role, call(p + 'backend', doc))
            stats.update(decisions(audit, work, baseline, output, choose))
        user = Counter()
        for key, doc in corpus.items():
            checked_user = assemble_program(checked['loop.hepta.inc'] + doc.split(b'\n', 1)[1])
            assembly = render_assembly(checked_user.as_dict()).encode()
            key_image = p + 'sample_' + key
            build(p + 'backend', key_image, assembly)
            user.update(decisions(audit, work, call('compact', assembly), images[key_image], choose))
            expected = validate('result_' + key, bytes(map(formulas[key], domain)))
            require(call(key_image, domain) == expected, 'user result')
        summary[name] = {'members': stats, 'programs': user, 'backend_bytes': len(images[p + 'backend'])}

    # Only the previously approved editor tools run on unlisted texts. No
    # fresh compiler, machine image or execution permission is derived here.
    negative = sorted((HERE / 'invalid').glob('*.txt'))
    require(len(negative) == 17, 'negative roster')
    for path in negative:
        call('checked', path.read_bytes(), True)
    aggregate, unseen = sha256(), 0
    for i, text in enumerate(unlisted_rules()):
        require(digest(text) not in {v[0] for v in pins.values()}, 'rule in compiled set')
        fragment = call('checked', text)
        require(source(compact, text) == compact.replace(b'  branch compact', fragment, 1), 'fragment')
        aggregate.update(sha256(fragment).digest())
        call('checked', text.replace(b'p0:', b'p9:', 1), True)
        if i % 29 == 0:
            revised, new_front = edit(text, bool(i & 32))
            assemble_program(revised)
            assemble_program(new_front)
            aggregate.update(sha256(revised + new_front).digest())
            unseen += 1
    return {'details': summary, 'programs': len(corpus)*len(RULES),
            'domain_pairs': len(corpus)*len(RULES)*len(domain), 'new_fragments': i + 1,
            'new_source_pairs': unseen, 'rejected': len(negative) + i + 1, 'aggregate': aggregate.hexdigest()}


if __name__ == '__main__':
    if len(sys.argv) != 4 or sys.argv[1] != '--approve-compiler-selftest':
        raise SystemExit(2)
    with tempfile.TemporaryDirectory(prefix='hia-policy-') as tmp:
        print(json.dumps(audit_sources(Path(tmp), Path(sys.argv[2]), Path(sys.argv[3])), sort_keys=True))
