"""Run only pinned Linux x86-64 fixtures, each in its own limited child."""
import argparse
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import signal
import struct
import sys
import tempfile
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from check_link import check, parts, verify
from limits import limited

SEED = '763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60'
INVENTORY = 'f0829d5cbc20382ce5e8597b04e1d25438cfc44092940a5ce4fd6210713f38f1'
PINS = {
    'emit.hepta': '2736edbffba8b1b4a92ecdc9217492e165cc447e585112ac28dbffdabbfb1494',
    'size.hepta': '3b54236e10b9fd5fda442a870fe8973e441c611f7b22f1d3531836a69123398d',
    'elf_static_linker.hepta': '39ce26a2f3e0e1c00f7cd1ffb99bb86c874ea58ea56ae58c8a779258b9ce905f',
    'native_filter_packer.hepta': '63ec799f8b427e089c2a66bc345c1ca1ed6b022c12e6af5bfebd6953d66b4c2d',
    'emit': 'fde4b4df73f4481cce3b4e24d989503ded73da02469098cb31dbd8f656f83c31',
    'size.o': 'a303460630f168e3e8b0262457864486f212f303e4644b8b90a8696c21b239e8',
    'link.raw': '86b554f693c3d04092b5940529d2be2bd3d2f2b24e30b8085ac96476955d7dca',
    'packer': '058b877342228bed3e83196e96d1929f0b04ef5df61a477b25cf923a6eef4763',
    'link': '9de2acc3a30306bc7f359893ef42d880ff569bce70130129b5db1eab640eaff4',
    'alloc.o': '6eed00d4fa4a41a37824d4d862dfaf37a43b2ccee60a81aa479f17a55add8463',
}
CAP = 16 << 20
MASK = (1 << 64) - 1


def digest(data):
    return sha256(data).hexdigest()


def words(*values):
    return struct.pack('<' + 'Q' * len(values), *values)


def pinned(raw, name):
    check(digest(raw) == PINS[name], 'unexpected ' + name)
    return raw


def save(path, raw):
    with path.open('xb') as out:
        out.write(raw)
    path.chmod(0o500)
    return path


def tool(path, data, status=0):
    result = limited(path, data, build=True, mib=128)
    check(result.returncode == status and not result.stderr and bool(result.stdout) == (status == 0),
          f'{path.name}: unexpected status/output, exit {result.returncode}')
    return result.stdout


def probe(name, args, expected, repetitions=1):
    label = name.encode('ascii')
    check(len(args) <= 5, 'outside test ABI')
    return (b'HIAALC01' + words(2, repetitions, expected, len(label), *args, *([0] * (5-len(args))))
            + label)


def frame(objects):
    return b'HIALNK01' + words(len(objects), 9, 0) + b'hia_probe' + b''.join(
        words(len(obj)) + obj for obj in objects)


def build(root, compiler, folder):
    seed = compiler.read_bytes()
    check(digest(seed) == SEED, 'unknown seed')
    seed = save(folder / 'seed', seed)
    lib = root / 'examples/hia_bootstrap'
    emit = pinned((HERE / 'emit.hepta').read_bytes(), 'emit.hepta')
    policy = pinned((HERE / 'size.hepta').read_bytes(), 'size.hepta')
    linker = pinned((lib / 'elf_static_linker.hepta').read_bytes(), 'elf_static_linker.hepta')
    packer = pinned((lib / 'native_filter_packer.hepta').read_bytes(), 'native_filter_packer.hepta')
    packer = packer.replace(b' native_filter_packer\n', b' selfhost_exec\n', 1)
    executable = save(folder / 'emit', pinned(tool(seed, emit), 'emit'))
    size = pinned(tool(seed, policy), 'size.o')
    alloc = pinned(tool(executable, b'HIAALC01' + words(1)), 'alloc.o')
    raw = pinned(tool(seed, linker), 'link.raw')
    pack = save(folder / 'packer', pinned(tool(seed, packer), 'packer'))
    cli = pinned(tool(pack, b'HIAFLT01' + words(len(raw)) + raw), 'link')
    link = save(folder / 'link', cli)
    # Both sets of extra definitions and their references are explicit.
    check(set(parts(alloc)[1]) == {'calloc', 'free'} and
          [n for _, n in parts(alloc)[2]] == ['hia_alloc_size', 'hia_alloc_check'] and
          set(parts(size)[1]) == {'hia_alloc_size', 'hia_alloc_check'} and not parts(size)[2],
          'unexpected allocator symbols')
    for bad in (b'', b'HIAALC01' + words(0), b'HIAALC01' + words(1, 0),
                probe('x', [], 0, 0), probe('x', [], 0, 513), probe('!', [], 1)):
        tool(executable, bad, 2)
    return executable, link, alloc, size


def arguments(name, params):
    if name in ('copy_offset', 'move_bytes'):
        return [8, 1, 2, 3, 1]
    if name in ('c_view_index_signed', 'c_view_index_unsigned'):
        return [1, 1, 5]
    if params and name in ('mutable_reborrow', 'shared_siblings'):
        return [4, 1, 37]
    return [dict(bool=True, usize=4, u8=37, u32=3, u64=1, i64=1)[p['type']] for p in params]


def replay(root, inventory, objects, compiler, folder):
    sys.path.insert(1, str(root))
    from hepta.hia_program import verify_program
    from hepta.hia_program_runtime import HIAProgramTrap, execute_program
    from hepta.hia_agent_assembly import assemble_program

    raw = inventory.read_bytes()
    check(digest(raw) == INVENTORY, 'need the exact independently emitted object inventory')
    rows = [r for r in json.loads(raw)['products'] if r['imports']]
    check(len(rows) == 38, 'unexpected number of allocated programs')
    policy = assemble_program(pinned((HERE / 'size.hepta').read_bytes(), 'size.hepta'))
    assemble_program(pinned((HERE / 'emit.hepta').read_bytes(), 'emit.hepta'))
    emit, link, alloc, size = build(root, compiler, folder)
    products = []
    controls = []
    totals = Counter()
    lifecycle = None

    def run(request, dependencies, expected_status=0, mib=48):
        caller = tool(emit, request)
        modules = [caller, *dependencies]
        binary = tool(link, frame(modules))
        relocations = verify(modules, binary)
        executable = save(folder / ('case-' + str(totals['executions'])), binary)
        result = limited(executable, mib=mib)
        check(not result.stdout and not result.stderr and result.returncode == expected_status,
              f'child returned {result.returncode}, expected {expected_status} for {request!r}')
        totals['executions'] += 1
        totals['readback_calls'] += relocations
        return {'caller_sha256': digest(caller), 'elf_sha256': digest(binary), 'exit': result.returncode,
                'bytes': len(binary), 'relocations_checked': relocations}

    for row in rows:
        src = (root / row['path']).read_bytes()
        check(digest(src) == row['source_sha256'], 'changed original fixture')
        obj = (objects / (digest(row['path'].encode()) + '.o')).read_bytes()
        check(digest(obj) == row['sha256'] and len(obj) == row['bytes'], 'unrecognized fixture object')
        _, names, calls = parts(obj)
        check(set(names) == set(row['exports']) and {n for _, n in calls} == {'calloc', 'free'},
              'unexpected fixture interface')
        original = verify_program(json.loads(src))
        promoted = original.as_dict()
        if promoted['schema'] not in ('hepta.hia.program.v8', 'hepta.hia.program.v9'):
            promoted['schema'] = 'hepta.hia.program.v8'
        check(digest(verify_program(promoted).canonical_bytes) == row['core_sha256'],
              'fixture Core differs from the object inventory')
        cases = []
        for name in row['exports']:
            fn = next(f for f in promoted['functions'] if f['name'] == name)
            args = arguments(name, fn['params'])
            case = {'name': name, 'arguments': args}
            if name == 'lifecycle':
                lifecycle = obj
            try:
                outcome = execute_program(original, name, args, max_steps=100000)
            except HIAProgramTrap as exc:
                check(name == 'chain_empty_head' and exc.code == 'bounds', 'unexpected reference trap')
                case.update(vm_trap=exc.code, **run(probe(name, args, 0), [obj, alloc, size], -signal.SIGILL))
                totals['expected_traps'] += 1
            else:
                value = outcome['result']
                check(type(value) in (bool, int) and 0 <= value <= MASK, 'outside result profile')
                case.update(expected=value, **run(probe(name, args, value), [obj, alloc, size]))
                totals['matched_scalar_results'] += 1
            cases.append(case)
        products.append({'source': row['path'], 'object_sha256': digest(obj),
                         'allocator_callsites': dict(Counter(name for _, name in calls)), 'cases': cases})
    check(lifecycle is not None and totals['matched_scalar_results'] == 68 and totals['expected_traps'] == 1,
          'fixture coverage changed')

    # Isolate controls from fixture counts. No code modification or arbitrary caller input.
    first = tool(emit, probe('lifecycle', [4], 1))
    for modules in ([first, lifecycle], [first, lifecycle, alloc], [first, lifecycle, alloc, alloc, size]):
        tool(link, frame(modules), 2)
    for n, expected, mib, repeats in ((0, True, 48, 1), (CAP + 1, False, 48, 1),
                                      (CAP, False, 12, 1), (CAP, True, 48, 8)):
        controls.append(dict(kind='lifecycle', size=n, as_mib=mib, repeats=repeats, expected=expected,
                             **run(probe('lifecycle', [n], expected, repeats),
                                   [lifecycle, alloc, size], mib=mib)))
    controls.append(dict(kind='wrong_high_result', **run(probe('lifecycle', [4], 257),
                                                        [lifecycle, alloc, size], 1)))
    for a, b, loops in ((0, 1, 2), (1, 0, 2), (1, 1, 32), (3, 4097, 17), (1, CAP, 4),
                        (4, 524288, 64), (1, CAP+1, 1), (65536, 65536, 1), (MASK, 2, 1), (2, MASK, 1)):
        controls.append(dict(kind='direct', count=a, width=b, repeats=loops,
                             **run(b'HIAALC01' + words(3, loops, a, b), [alloc, size])))
    for name, pairs in (
        ('hia_alloc_size', [(0, 1), (1, 0), (1, 1), (1, CAP), (CAP, 1), (3, 4097),
                            (CAP, CAP), (MASK, 2), (2, MASK)]),
        ('hia_alloc_check', [(16, MASK-16), (17, MASK-17), (17, MASK-16), (CAP+16, MASK-CAP-16),
                             (CAP+17, MASK-CAP-17), (MASK, 0)])):
        for a, b in pairs:
            expect = ((a*b + 16 if 0 < a*b <= CAP else 0) if name == 'hia_alloc_size' else
                      (a if 16 < a <= CAP + 16 and a + b == MASK else 0))
            check(execute_program(policy, name, [a, b])['result'] == expect, 'invalid size policy')
            controls.append(dict(kind=name, args=[a, b], expected=expect,
                                 **run(probe(name, [a, b], expect), [size])))

    report = {'schema': 'hepta.hia.x64-allocator-replay.v1', 'seed_sha256': SEED,
              'input_inventory_sha256': INVENTORY, 'tools': PINS, 'counts': dict(totals),
              'objects': len(products), 'links_without_libc': True, 'host_driver': True,
              'per_allocation_payload_limit': CAP, 'rejected_builder_frames': 6, 'rejected_links': 3,
              'fixtures': products, 'controls': controls}
    return report, {'alloc.o': alloc, 'size.o': size, 'hia-link': link.read_bytes(), 'hia-alloc': emit.read_bytes()}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ('root', 'seed', 'inventory', 'objects', 'out'):
        cli.add_argument('--' + key, type=Path, required=True)
    args = cli.parse_args()
    check(sys.platform == 'linux' and platform.machine() == 'x86_64', 'requires Linux x86-64')
    check(not args.out.exists() and not args.out.is_symlink(), 'choose a fresh output directory')
    with tempfile.TemporaryDirectory(dir=args.out.absolute().parent) as tmp, patch.dict(os.environ, {}, clear=True):
        report, artifacts = replay(args.root.resolve(), args.inventory, args.objects, args.seed, Path(tmp))
        args.out.mkdir(mode=0o700)
        for name, raw in artifacts.items():
            path = args.out / name
            path.write_bytes(raw)
            if name.startswith('hia-'):
                path.chmod(0o500)
        (args.out / 'report.json').write_text(json.dumps(report, indent=2, sort_keys=True) + '\n')
    print(report['counts'])


if __name__ == '__main__':
    main()
