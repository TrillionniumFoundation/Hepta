"""Authenticated build and differential tests of the native byte-graph compiler."""
import argparse
from hashlib import sha256
import json
import operator
from pathlib import Path
from struct import pack, unpack_from
import sys
import tempfile

HERE = Path(__file__).resolve().parent
BASE = 'experiments/hia_worker_public_f0'
GRAPH = 'bf793f82458ada2f66d6c5dcde32e1ac8f9c7f79fa56fd622385bec6c0657ff5'
ENVELOPE = 'af421537fcd2f92332bfa93dfbf363e7e82bd1cae3fae8ca0689554c61033919'
LINK = '8d37329bd185965e270d4e6c6cd714d3b43edfc5a166beac776288cf22ef9961'
ORACLE = '6639538864b50c149aa0432b23f8c63858a1402f032ca6bbc1fcab1ab0a624ed'
EMULATE = 'dde361b5e540852ea443a3d27748ecf216a48574b40ffbf490b316473a99cfd2'
REBUILD = '683950da69bf3853a1c93e7791718c12029de0040e42c43405264aead22d2a64'
REPORT = 'f16d4829b756b2e3bd4df84ae3fe671daf03670d283e46ce2dc753fdea820ea9'
SOURCES = {
    'lower': '598fa149b6efdadd7f435d76fea5bd508ccb27affff627552f7a04f966097351',
    'emit': '03f48e8be378345107b75e36e3acd9d63929b777adae6c042d914541c9d8a1f0',
    'pack': '62bce3b19e3aa910b611919a660105f8891f0c63c2716ff3a8ee1b0fa5284264',
}
COMPONENTS = {
    'graph': 'ebf7483f861bd5e8985894c0f08f23b9013b95d06ae2e3bd2864443953ba5842',
    'admission': 'f4141e33a2d7016cbe839b712999924b01b4784e8701b716592a5ff0e6a780ea',
    'lower': 'c656c3a1e8a8becc06009a32a83dc82a6568d5e683d6c1adedb9f30f8fe7032b',
    'emit': '7a4070fc95035900ae425b1a45de5335f3f0aa91767eef8cb9ef758339b0faa3',
}
TOOLS = {
    'wire': 'b2a1e081373c3cd69ee6ec4aef830c14737f9a69ddc43799a4655cc992cb25f2',
    'a64': 'cc419e00762ff7561cc431f14a31b460f8fd17584144be6d8d47821f606f0c2a',
}
FLAT = '79f5d4f40f9a4f7aaf133b7919b00d99dd7f7d4638c4c76336933be9b21cc95d'
PACK = 'cf86e7414feeace6755944090a122096f20f2eeed6c237f4da51236811410abe'


def digest(raw):
    return sha256(raw).hexdigest()


def check(condition, reason):
    if not condition:
        raise ValueError(reason)


def read(path, approved):
    raw = path.read_bytes()
    check(digest(raw) == approved, 'identity mismatch '+path.name)
    return raw


def changed(raw, at):
    data = bytearray(raw)
    data[at] ^= 1
    return bytes(data)


def build(root, seed, work, *, controls=True):
    """Verify each executable before its first use, including the two linked tools."""
    base = root/BASE
    arm = base/'byte_arm64'
    direct = arm/'direct'
    read(base/'byte_graphs/graphs.py', GRAPH)
    read(HERE/'envelope.py', ENVELOPE)
    read(arm/'link.py', LINK)
    sys.path[:0] = [str(root), str(HERE), str(arm), str(direct), str(base/'byte_graphs')]
    import graphs
    import envelope
    check(graphs.HERE == base/'byte_graphs' and Path(envelope.__file__).parent == HERE,
          'incorrect checkout')
    q, model, native, legacy = graphs.setup(root)
    old, v, previous = native.setup(root)
    from hepta.hia_program_selfhost import _read
    from tools.generate_hia_core_admission_cli import MAGIC
    from tools.qualify_hia_selfhost_cli import inspect_executable
    check(seed.resolve(strict=True) == seed, 'expected canonical absolute seed')
    retained = _read(seed, 1 << 20).raw
    old.validate_seed(retained, root)

    def start(raw):
        return native.call(work, retained, old.SEED, raw)

    prior, graph, composer_source, roster = graphs.sources(root, q, native, v)
    files, _ = native.assemble_tools(work, start(composer_source), roster,
                                     previous['source_sha256'], controls=False)
    bundle = b''.join([prior['entry.hepta.inc'], files['assembly_core_frontend'],
                       prior['policy.hepta.inc'], graph['graph.hepta.inc']])
    check(digest(bundle) == graphs.BUNDLE, 'graph composition')
    joined = native.call(work, start(graph['join.hepta']), graphs.JOINER, bundle)
    check(digest(joined) == graphs.PROGRAM, 'graph source')
    texts = {k: read((direct if k == 'emit' else HERE)/(k+'.hepta'), h) for k, h in SOURCES.items()}
    parts = [start(text) for text in (joined, files['core_admission'], texts['lower'], texts['emit'])]
    check(list(map(digest, parts)) == list(COMPONENTS.values()), 'native stages')
    inspect_executable(parts[3])
    # Compile the same function bodies in library mode to verify the ABI split.
    flat_emit = start(texts['emit'].replace(b'selfhost_exec', b'byte_arm_image', 1))
    check(parts[3][542:] == flat_emit, 'backend body')
    packing = start(texts['pack'])
    check(digest(packing) == FLAT, 'packer body')
    adapter = start(files['adapter'])
    pins = {**v.FLAT, **v.EXTRA, **old.IMAGES}
    packer = native.call(work, adapter, pins['adapter'], pack('<QQ', MAGIC, len(packing))+packing)
    q.check_filter(packing, packer)
    check(digest(packer) == PACK, 'packer identity')
    results, rejected = {}, 0
    for count, role in enumerate(TOOLS, 3):
        raw = b''.join(parts[:count])
        linked = native.call(work, packer, PACK, raw)
        check(digest(linked) == TOOLS[role], 'compiler identity '+role)
        inspect_executable(linked)
        check(linked == envelope.expected((parts[:3]+[flat_emit])[:count]), 'compiler layout '+role)
        results[role] = linked
        if controls:
            wrong = [raw[:-1], raw+b'\x00', parts[1]+parts[0]+b''.join(parts[2:count])]
            cursor = 0
            for body in parts[:count]:
                wrong.append(changed(raw, cursor+len(body)//2))
                cursor += len(body)
            for item in wrong:
                native.call(work, packer, PACK, item, refusal=True)
                rejected += 1
    return results, (native, graphs, q, model), {
        'seed': old.SEED, 'graph_source': graphs.PROGRAM, 'sources': SOURCES,
        'parts': {k: [digest(body), len(body)] for k, body in zip(COMPONENTS, parts, strict=True)},
        'packer': [PACK, len(packer)], 'pack_refusals': rejected,
        'tools': {k: [digest(v), len(v)] for k, v in results.items()}}


def run(tools, native, work, role, source, *, refuse=False):
    return native.call(work, tools[role], TOOLS[role], source, refusal=refuse)


def observe_image(backend, obj, answers, count):
    # Only fixed test cases, never --check-stdin. Emulated write/exit hooks
    # check x0, callee-saved registers and SP on every return.
    calls = {192: 256}
    for pos in range(256, len(obj), 4):
        word, = unpack_from('<I', obj, pos)
        if word >> 26 == 37:
            target = pos+4*(word & 0x3ffffff)
            check(pos < target < len(obj), 'call outside body')
            check(unpack_from('<II', obj, target) == (0xd10203ff, 0xf9003ffe), 'callee entry')
            calls[pos] = target
    check(len(calls) == count+1, 'call count')
    for short in (False, True):
        backend.observe(obj, answers, calls, short)


def variations(source):
    result = {}
    for i in range(12):
        low = i*18+3
        high = low+i+1
        doc = source.replace(b'"value":57', b'"value":'+str(high).encode())
        doc = doc.replace(b'"value":48', b'"value":'+str(low).encode())
        if i % 2:
            doc = doc.replace(b'int.sub.wrap', b'bit.xor')
        expected = bytes((x ^ low if i % 2 else x-low) if low <= x <= high else 255 for x in range(256))
        result['class_'+str(i)] = (doc, expected)
    return result


def lower(tools, context, work, source, *, emulator=None, expected=None):
    from hepta.hia_agent_assembly import assemble_program
    import reference
    native, _, _, model = context
    # Both filters see only the original source, including for short wires.
    wire = run(tools, native, work, 'wire', source)
    image = run(tools, native, work, 'a64', source)
    unit = assemble_program(source)
    check(wire == reference.encode(unit), 'wire differs from independently verified Core')
    check(image == reference.emit(wire), 'AArch64 image differs')
    limits = model.bounds(unit)
    values, ticks = model.domain(unit, limits)
    if expected is not None:
        check(values == expected, 'independent mathematical definition')
    if emulator is not None:
        observe_image(emulator, image, values, limits['call_sites'])
    row = {'source': digest(source), 'core': unit.sha256, 'wire': digest(wire),
           'records': len(wire)//12, 'image': digest(image), 'bytes': len(image),
           'domain': digest(values), 'vm_ticks': ticks, 'call_sites': limits['call_sites'],
           'emulated': emulator is not None}
    return row, wire


def qualify(root, seed, work, external):
    tools, context, meta = build(root, seed, work, controls=external is None)
    native, graphs, q, model = context
    arm = root/BASE/'byte_arm64'
    read(arm/'direct/reference.py', ORACLE)
    if external is not None:
        check(56 < len(external) <= 4096, 'source length')
        row, _ = lower(tools, context, work, external)
        return {'schema': 'hia.arm64.source-check.v1', 'status': 'PASS', 'case': row,
                'compiler': TOOLS['a64'], 'artifact_returned': False}
    read(arm/'emulate.py', EMULATE)
    read(arm/'direct/rebuild.py', REBUILD)
    read(arm/'direct/test_reference.py', '8c3a2b15e927f37f04235068db95f597ee26e9e9fa27a6d5142bb4f8bae564d3')
    inventory = json.loads(read(arm/'direct/rebuild.json', REPORT))['cases']
    import emulate
    import rebuild
    import test_reference
    prior, graph = q.corpus(), graphs.examples(q)
    cases = rebuild.examples(q)
    check(cases.keys() == inventory.keys() and len(cases) == 62, 'reviewed corpus')
    formulas = {**q.independent_examples(), **model.functions()}
    outputs = {k: bytes(map(fn, range(256))) for k, fn in formulas.items()}
    outputs['asymmetric'] = bytes([7])+bytes(range(1, 256))
    outputs['max_rows'] = bytes(reversed(range(256)))
    for i in range(32):
        predicate = (operator.lt, operator.le, operator.eq, operator.ne, operator.gt, operator.ge)[i%6]
        low, other = (37*i+11) % 256, (71*i+4) % 256
        outputs[f'edge_{i:02}'] = bytes(x if predicate(x, low) else other for x in range(256))
    rows, operations = {}, set()
    for name, source in sorted(cases.items()):
        row, wire = lower(tools, context, work, source, emulator=emulate, expected=outputs[name])
        if name == 'max_rows':
            check(len(wire) == 1728 and wire[-12:] == bytes((22, 27))+bytes(10), 'full extent')
            check(row['vm_ticks'] == [1240, 1240], 'maximum invocation bound')
        record = {k: row[k] for k in ('bytes', 'core', 'image', 'records', 'source', 'wire')}
        record.update(outputs=row['domain'], ticks=row['vm_ticks'], calls=row['call_sites']+1)
        check(record == inventory[name], 'standalone comparison '+name)
        rows[name] = row
        operations.update(wire[::12])
    check(operations == set(range(1, 25)), 'incomplete operation coverage')
    extra = variations(cases['classify'])
    typed = test_reference.EXAMPLE.replace(b'  branch pred', b'''  flag:bool = const() {"value":true}
  on:bool = compare.eq(pred,flag)
  choice:bool = select(on,pred,on)
  branch choice''')
    extra['boolean'] = (typed, outputs['asymmetric'])
    extra['square_max'] = (read(graphs.HERE/'check-only.hepta',
                                '02de7bc2192659e14577cb1becc3bb304fd958f205e20f7930d7047d391b5c82'),
                           bytes(max(i, i*i % 256) for i in range(256)))
    variants = {}
    for name, (text, expected) in sorted(extra.items()):
        row, wire = lower(tools, context, work, text, emulator=emulate, expected=expected)
        variants[name] = row
    for key in ['source', 'core', 'wire', 'image']:
        distinct = {row[key] for row in [*rows.values(), *variants.values()]}
        check(len(distinct) == len(rows)+len(variants), 'duplicate '+key)
    refused = {}
    for label, controls in [('single', q.controls(prior)), ('graph', model.controls(graph))]:
        for caseset in controls:
            for name, raw in caseset.items():
                for role in TOOLS:
                    run(tools, native, work, role, raw, refuse=True)
                refused[label+'/'+name] = digest(raw)
    check(len(refused) == 77, 'negative coverage')
    return {'schema': 'hia.arm64.direct-front.v1', 'status': 'PASS', 'build': meta,
            'standalone_report': REPORT, 'cases': rows, 'variants': variants, 'opcodes': sorted(operations),
            'refused_by_each': refused, 'distinct_input_pairs': (len(rows)+len(variants))*256,
            'emulated_write_sizes': [256, 255], 'host': 'linux-x86_64', 'target': 'linux-aarch64',
            'hardware_execution': False, 'source_to_image_python': False, 'host_build_driver': True,
            'semantic_proof': False, 'whole_language': False, 'release_qualified': False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--approve-compiler-selftest', action='store_true', required=True)
    parser.add_argument('--check-stdin', action='store_true')
    parser.add_argument('root', type=Path)
    parser.add_argument('seed', type=Path)
    args = parser.parse_args()
    check(sys.flags.isolated and sys.flags.dont_write_bytecode and not sys.flags.optimize, 'use -I -B')
    external = sys.stdin.buffer.read(4097) if args.check_stdin else None
    try:
        with tempfile.TemporaryDirectory(prefix='hia-direct-arm-') as work:
            result = qualify(args.root.resolve(strict=True), args.seed, work, external)
    except ValueError:
        if args.check_stdin:
            raise SystemExit(2) from None
        raise
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
