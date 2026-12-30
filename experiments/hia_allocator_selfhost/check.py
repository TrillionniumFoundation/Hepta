"""Cold replay of 61 pinned original inputs and all 93 exports. Linux x86-64."""
import argparse
from collections import Counter
import gc
from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
import platform
import signal
import struct
import sys
import tempfile
from types import SimpleNamespace
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
EMIT = 'e154b06b5d39d833f5160de7f08c1b6c94e40cbcfffb6bf0d9115260ae8aae77'
PRODUCTS = 'a394a0a2e57ec824aff309aa6a348e252d5426d2624783354d742b045fe4065c'
SOURCES = 'd8c6740eb183b936a82c67ff7ce33bebf912322da4b0d5f8ff261642ea9817b9'


def require(ok, why):
    if not ok:
        raise ValueError(why)


def digest(data):
    return sha256(data).hexdigest()


def pinned(path, expected):
    raw = path.read_bytes()
    require(digest(raw) == expected, 'unexpected identity for ' + str(path))
    return raw


def load_module(name, path, expected):
    pinned(path, expected)
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def check_tools(folder):
    for manifest, pin in [('sources.sha256', SOURCES), ('products.sha256', PRODUCTS)]:
        for line in pinned(HERE / manifest, pin).decode('ascii').splitlines():
            expected, name = line.split()
            pinned(folder / name, expected)
            if name.startswith('g3/'):
                for generation in ('g1', 'g2'):
                    pinned(folder / generation / name[3:], expected)
    for name in ('hia-alloc', 'packer'):
        old = (folder / 'compact' / name).read_bytes()
        current = (folder / 'g3' / name).read_bytes()
        changes = [(i, a, b) for i, (a, b) in enumerate(zip(old, current, strict=True)) if a != b]
        require(changes == [(244, 48, 80), (387, 16, 48)], 'unexpected startup difference')


def lower_nominal(root, nominal, emitter, scratch, helper, program):
    # Derive an explicit new in-memory tool binding. Preserve all original
    # input, kernel-source and executable pins. Do not issue a legacy receipt.
    suite = load_module('nominal', nominal / 'replay.py',
                        'a037a0d938209e7e0788288a29f92882798733afbbe093a2437199f8ed447a6e')
    reference = json.loads(pinned(nominal / 'pins.json',
        '2f43425ddcc934339c4de8a8b08850493996caaea34f95f118b7a84a2b60a3b8'))
    binding = dict(reference, seed_sha256=EMIT)
    pins = {r['source_sha256'] for r in reference['kernels'].values()}

    def compile_only(argv, **opts):
        require(argv == [scratch / 'seed'] and digest(opts['input']) in pins,
                'unexpected native tool request')
        pinned(argv[0], EMIT)
        r = helper.limited(argv[0], opts['input'], build=True, mib=128)
        r.check_returncode()
        return r

    # Keep compiler subprocesses in the same restricted profile as the other tools.
    with patch.object(suite, 'subprocess', SimpleNamespace(run=compile_only)):
        env = suite.build(root, emitter, scratch, binding)
    found, coverage = {}, set()
    with suite.native(scratch, binding, env, program) as (codecs, counts):
        for key, expected in reference['fixtures'].items():
            counts.clear()
            structured, core, _ = codecs.lower(pinned(root / key, expected))
            found[key] = (structured, core)
            coverage.update(counts)
            gc.collect()
    require(coverage == set(binding['kernels']) and len(coverage) == 16, 'nominal tool coverage')
    return found


def frontend(helper, folder, row, raw, nominal):
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program import verify_program
    front = folder / 'front'
    key = row['path']
    if row['profile'] == 'assembly_v2':
        reference = assemble_program(raw)
        expected = reference
        payload = source = raw
    else:
        reference = verify_program(json.loads(raw))
        payload = raw
        if key in nominal:
            structured, payload = nominal[key]
            require(structured == reference.structured_bytes and payload == reference.canonical_bytes,
                    'nominal output differs from reference')
        original = reference.as_dict()
        version = 'hepta.hia.program.v9' if original['schema'].endswith('.v9') else 'hepta.hia.program.v8'
        expected = verify_program(dict(original, schema=version))
        changed = helper.tool(front / 'version', payload)
        require(changed == payload.replace(original['schema'].encode(), version.encode()), 'extra changes')
        for wire in (payload, changed):
            status = helper.limited(front / 'admit4', wire, build=True, mib=128)
            require(status.returncode == 0 and status.stdout == status.stderr == b'', 'admission failed')
        renderer = 'render' if 'exports' in original else 'render-flat'
        source = helper.tool(front / renderer, changed)
    require(digest(payload) == row['payload_sha256'] and expected.sha256 == row['core_sha256'],
            'unexpected document or version')
    assembly = helper.tool(front / 'normalize', source)
    require(assemble_program(assembly).canonical_bytes == expected.canonical_bytes, 'rendering mismatch')
    if 'exports' not in expected.as_dict():
        names = ','.join(row['exports']).encode('ascii')
        assembly = b'HBE1' + struct.pack('<I', 1 << 20) + b'exports(' + names + b')\n' + assembly
    obj = helper.tool(folder / 'g3/emit', assembly)
    require(digest(obj) == row['sha256'] and len(obj) == row['bytes'], 'object differs for ' + key)
    _, definitions, calls = helper.parts(obj)
    require(set(definitions) == set(row['exports']) and {k for _, k in calls} == set(row['imports']),
            'different symbol table')
    return obj, reference


def byte_case(ref, fn, args):
    # Same privileged borrowed-VM convention as tools/hia_selfhost_traps.py.
    # The public scalar VM interface cannot create external views.
    from hepta.hia_program_runtime import _Machine, _Owner, _View
    initial = bytes.fromhex('31af3200fef70266')
    machine = _Machine(ref, 10000, 1 << 20, None, 32)
    owner = _Owner(-1, bytearray(initial))
    values = machine.invoke(fn, [_View(owner, fn['name'] == 'update_byte'), *args])
    require(owner.active and len(values) == 1 and len(owner.data) == 8, 'unexpected buffer lifetime')
    expected = bytes(owner.data)
    abi = [int.from_bytes(initial, 'little'), int.from_bytes(expected, 'little'),
           *args, *([0] * (3-len(args)))]
    return abi, {'input': initial.hex(), 'output': expected.hex(), 'expected': values[0],
                 'arguments': args}


def run(root, allocator, folder, nominal, inventory, scratch):
    from hepta import hia_program
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program_runtime import execute_program, HIAProgramTrap

    pinned(allocator / 'check_link.py', 'c496a036697d98c9a258ac78171a2997eb2edb58a146ed08fd6dfa7d2884f74e')
    pinned(allocator / 'limits.py', 'f44e1ad2bca8dc41041061dc075e94f9d4421b20d329438b5b9df031eb6d0c26')
    helper = load_module('allocator', allocator / 'replay.py',
                         '466f061d74b975d8164448a51738cb7e9b4092ecf39c71fe890f2009d31de000')
    check_tools(folder)
    data = json.loads(pinned(inventory, helper.INVENTORY))
    old = json.loads(pinned(allocator / 'report.json',
        '4776a0e345a38375e9ee78d8b380ad4972e9d9f32bd45173ad039ecf88d5ec5f'))
    prior = {(r['source'], c['name']): c for r in old['fixtures'] for c in r['cases']}
    for source in ('size', 'emit', 'borrowed'):
        assemble_program((folder / (source + '.hepta')).read_bytes())
    tools = folder / 'g3'
    payloads = lower_nominal(root, nominal, tools / 'emit', scratch, helper, hia_program)
    require(len(payloads) == 5, 'nominal input count')
    support = [(tools / name).read_bytes() for name in ('alloc.o', 'size.o')]
    totals, rows, controls = Counter(), [], []

    def perform(obj, parts, caller_name, packet, expected=0):
        probe = helper.tool(tools / caller_name, packet)
        inputs = [probe, obj, *parts]
        binary = helper.tool(tools / 'hia-link', helper.frame(inputs))
        calls = helper.verify(inputs, binary)
        path = helper.save(scratch / ('case-' + str(totals['runs'])), binary)
        response = helper.limited(path)
        require(response.returncode == expected and response.stdout == response.stderr == b'',
                f'probe exit {response.returncode} for {packet!r}')
        totals['runs'] += 1
        totals['callsites_read_back'] += calls
        return dict(exit=response.returncode, caller_sha256=digest(probe), elf_sha256=digest(binary),
                    bytes=len(binary), relocations_checked=calls)

    for row in data['products']:
        key = row['path']
        obj, ref = frontend(helper, folder, row, pinned(root / key, row['source_sha256']), payloads)
        functions = {f['name']: f for f in ref.as_dict()['functions']}
        parts = support if row['imports'] else []
        totals['allocation_objects' if parts else 'other_objects'] += 1
        cases = []
        for name in row['exports']:
            totals['exports'] += 1
            fn = functions[name]
            case = {'name': name}
            if name in ('read_byte', 'update_byte'):
                require(not parts, 'borrowed allocation profile unexpected')
                args = [4] if name == 'read_byte' else [5, 23, True]
                abi, observed = byte_case(ref, fn, args)
                case.update(observed, **perform(obj, [], 'hia-borrowed', helper.probe(name, abi, observed['expected'])))
                totals['borrowed_matches'] += 1
                if name == 'update_byte':
                    for args in ([5, 23, False], [8, 23, True]):
                        abi, observed = byte_case(ref, fn, args)
                        controls.append(dict(case='inactive_or_outside', **observed,
                            **perform(obj, [], 'hia-borrowed', helper.probe(name, abi, observed['expected']))))
                    abi[1] ^= 1
                    controls.append(dict(case='wrong_output_byte',
                        **perform(obj, [], 'hia-borrowed', helper.probe(name, abi, observed['expected']), 1)))
            else:
                args = helper.arguments(name, fn['params'])
                case['arguments'] = args
                try:
                    outcome = execute_program(ref, name, args, max_steps=100000)
                except HIAProgramTrap as exc:
                    require(name == 'chain_empty_head' and exc.code == 'bounds', 'unexpected reference trap')
                    case.update(vm_trap=exc.code, **perform(obj, parts, 'hia-alloc',
                                                           helper.probe(name, args, 0), -signal.SIGILL))
                    totals['expected_traps'] += 1
                else:
                    scalar = outcome['result']
                    require(type(scalar) in (bool, int) and 0 <= scalar <= helper.MASK, 'outside result profile')
                    case.update(expected=scalar, **perform(obj, parts, 'hia-alloc',
                                                          helper.probe(name, args, scalar)))
                    totals['scalar_matches'] += 1
            if parts:
                require(prior.pop((key, name)) == case, 'allocator execution differs from compact reference')
                totals['prior_matches'] += 1
            cases.append(case)
        rows.append(dict(source=key, object_sha256=digest(obj), cases=cases))
    require(len(rows) == 61 and totals['exports'] == 93 and not prior and
            totals['scalar_matches'] == 90 and totals['borrowed_matches'] == 2 and
            totals['expected_traps'] == 1 and totals['runs'] == 96, 'coverage changed')
    return {'schema': 'hepta.hia.allocator-selfhost.v1', 'compiler_sha256': EMIT, 'generations': 3,
            'source_manifest_sha256': SOURCES, 'product_manifest_sha256': PRODUCTS,
            'reference_inventory_sha256': helper.INVENTORY, 'nominal_images_unchanged': 16,
            'host_protocol_adapters': True, 'startup_offsets_changed': [244, 387],
            'counts': dict(totals), 'cases': rows, 'controls': controls}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    for k in ('root', 'allocator', 'build', 'nominal', 'inventory'):
        cli.add_argument('--' + k, type=Path, required=True)
    options = cli.parse_args()
    require(sys.platform == 'linux' and platform.machine() == 'x86_64', 'Linux x86-64 required')
    root, folder = options.root.resolve(), options.build.resolve()
    sys.path.insert(0, str(root))
    with tempfile.TemporaryDirectory(dir=folder.parent) as tmp, patch.dict(os.environ, {}, clear=True):
        result = run(root, options.allocator.resolve(), folder, options.nominal.resolve(),
                     options.inventory.resolve(), Path(tmp))
    print(json.dumps(result, sort_keys=True, indent=2))


if __name__ == '__main__':
    main()
