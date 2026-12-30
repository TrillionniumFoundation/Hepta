"""Verify the single-process HIA assembler, its dispatch and its two admission paths."""
import argparse
from collections import Counter
import json
from pathlib import Path
import struct
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from batch import APP, INVENTORY, LIMITS, digest, frame, load_shorten, pinned, require
from readback import readback

MIB = 1 << 20
RENAMES = {'admit4': 'admit', 'emit': 'shared'}
PRODUCTS = '03ab6a43d8a2fe72dcb7d0c6cbc9a16ac8ca46fa4718f2f952ff167b428bc1d9'
SOURCES = '483f34d3bb292db921fd45b70ce7d150c64942dd6d7fb919de0b2eb527f33b15'
REFERENCE = '0615662ba6be2044f84c3ab8f341adfdd27fe1d6b64060ac488ef0fc632785c9'
V6 = 'cbf168034e91f6f50acdc38c074d7285bd8682824c2093d2ba8803a8289775a1'


def manifest(path, expected):
    rows = pinned(HERE / path, expected).decode().splitlines()
    return dict(line.split()[::-1] for line in rows)


def validate(args):
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program_runtime import _Machine, _Owner, _View
    folder = args.build / 'g3'
    pinned(args.allocator / 'check_link.py', 'c496a036697d98c9a258ac78171a2997eb2edb58a146ed08fd6dfa7d2884f74e')
    pinned(args.allocator / 'limits.py', LIMITS)
    for name, expected in manifest('sources.sha256', SOURCES).items():
        pinned(args.build / name, expected)
    products = manifest('products.sha256', PRODUCTS)
    for name, expected in products.items():
        for stage in ('g1', 'g2', 'g3'):
            pinned(args.build / stage / name, expected)
    reference = manifest('reference.sha256', REFERENCE)
    for name, expected in reference.items():
        cli = pinned(args.reference / name, expected)
        kernel = folder / (RENAMES.get(name, name)+'.raw')
        require(cli[542:] == kernel.read_bytes(), 'different native text for ' + name)
    app = pinned(folder / 'hia-all', APP)
    report = readback(folder)
    # Check the complete entry object using the hosted Core interpreter.
    checked = assemble_program((args.build / 'pack.hepta').read_bytes())
    machine = _Machine(checked, 4_000_000, 1 << 20, None, 64)
    request = b'HIAXKL02' + bytes(8)
    roots = [_Owner(-1, bytearray(request)), _Owner(-2, bytearray(8208)), _Owner(-3, bytearray(4096))]
    result, = machine.invoke(machine.functions['f0'], [_View(r, i > 0) for i, r in enumerate(roots)])
    expected = (folder / 'start.o').read_bytes()
    require(result == len(expected) and roots[1].data[:result] == expected, 'disagrees with interpreter')
    return dict(report, interpreted_start=digest(expected), generations=3,
                products_per_generation=len(products), split_tools_matched=len(reference),
                pipeline_sha256=digest(app))


def replay(args):
    from hepta.hia_program import verify_program
    from hepta.hia_agent_assembly import assemble_program
    report = validate(args)
    from limits import limited
    shorten = load_shorten(args.shorten)
    items = json.loads(pinned(args.inventory, INVENTORY))['products']
    tool = args.build / 'g3/hia-all'
    counts, phases, rejection = Counter(), Counter(), {}
    fingerprints = []
    controls = {}

    def run(path, data):
        r = limited(path, data, build=True, mib=128)
        require(r.returncode in (0, 2, 3) and not r.stderr and (not r.returncode or not r.stdout),
                (path, r.returncode))
        return r.returncode, r.stdout

    def invoke(name, data):
        code, out = run(args.reference / name, data)
        require(code == 0 and bool(out) == (name not in ('admit', 'admit4')), (name, code, len(out)))
        phases[name] += 1
        return out

    def compare(name, route, packet, expected, pin=None):
        code, got = run(tool, packet)
        require(code == 0 and got and got == expected and (not pin or digest(got) == pin),
                ('mismatch', name, route, code, len(got)))
        counts[route] += 1
        fingerprints.append([name, digest(packet), digest(got)])
        return got

    def reject(name, packet, status=2):
        require(run(tool, packet) == (status, b''), 'wrong rejection '+name)
        rejection[name] = status

    for row in items:
        key = row['path']
        raw = pinned(args.root / key, row['source_sha256'])
        client, *mode = row['command']
        envelope = frame(mode)
        prefix = b''
        if client == 'hia-json-core':
            prefix = b'HBJ1'
            core = verify_program(json.loads(raw))
            group = 'primitive-json'
            if row['profile'].startswith('hepta.hia.composite.'):
                reject('unlowered-'+Path(key).stem, prefix+envelope+raw)
                raw = pinned(args.nominal / (Path(key).stem+'.core.json'), row['payload_sha256'])
                require(raw == core.canonical_bytes, 'pre-lowered payload mismatch')
                group = 'prelowered-json'
            require(digest(raw) == row['payload_sha256'], key)
            invoke('admit4', raw)
            changed = invoke('version', raw)
            invoke('admit4', changed)
            doc = core.as_dict()
            schema = 'hepta.hia.program.v9' if doc['schema'].endswith('.v9') else 'hepta.hia.program.v8'
            require(changed == raw.replace(doc['schema'].encode(), schema.encode()), 'unexpected version change')
            core = verify_program(dict(doc, schema=schema))
            require(('exports' in doc) == (not envelope), 'incorrect export mode')
            asm = invoke('render-flat' if envelope else 'render', changed)
        else:
            require(client == 'hia-x64' and row['profile'] == 'assembly_v2', 'unexpected source form')
            group, asm = 'original-v2', raw
            core = assemble_program(raw)
        normalized = invoke('normalize', asm)
        require(assemble_program(normalized).canonical_bytes == core.canonical_bytes and
                core.sha256 == row['core_sha256'], 'split Core mismatch')
        expected = invoke('emit', envelope + normalized)
        require(len(expected) == row['bytes'], key)
        compare(key, group, prefix + envelope + raw, expected, row['sha256'])

    v6 = json.loads(pinned(args.v6, V6))['programs']
    for row in v6:
        name = row['name']
        raw = pinned(args.root / 'benchmarks/hia_upstream_factorial' / name, row['v1_sha256'])
        short, _ = shorten(raw)
        require(digest(short) == row['v2_sha256'], name)
        for text in (raw, short):
            original = invoke('frontend', text)
            transformed = invoke('gate', original)
            require(transformed == original[:30]+b'8'+original[31:] and original[30:31] == b'6',
                    'unexpected v6 gate result')
            invoke('admit', transformed)
            assembly = invoke('render', transformed)
            expected = invoke('emit', assembly)
            require(len(expected) == row['native_bytes'], name)
            compare(name, 'v6', b'HBV1'+text, expected, row['native_v1_v2_same_sha256'])

    def pair(name, raw, envelope, expected_hash):
        short, _ = shorten(raw)
        outputs = []
        for spelling in (raw, short):
            expected = invoke('emit', envelope + invoke('normalize', spelling))
            outputs.append(compare(name, 'text', envelope+spelling, expected, expected_hash))
        require(outputs[0] == outputs[1], name)

    pair('pack', (args.build / 'pack.hepta').read_bytes(), b'',
         digest((args.build / 'g3/pack').read_bytes()))
    pair('setup', (args.root / 'examples/hia_bootstrap/mcp_service_setup.hepta').read_bytes(), b'HBR1',
         'c2c7dc196fda0af44159c0331087d3f5acbf6a8913773a1d58b66d023a77b1b8')
    pair('scan', (args.root / 'benchmarks/hia_source_scan/scan.hepta').read_bytes(),
         frame(['exports','1048576','count_lf,count_starts']),
         'b54fdd8edbfdbab5d145f6bc76bddee93b69345fab338c98a89b23aa6486b824')

    counter = (args.root / 'examples/hia_program/counter.hepta').read_bytes()
    floor = (args.root / 'benchmarks/hia_upstream_factorial/floor_reference.hepta').read_bytes()
    text = (args.root / 'experiments/hia_portable_assembly/example.hepta').read_bytes()
    exports = frame(['exports','8','increment'])
    external = b'HBJ1' + exports
    exact = external + counter
    exact += b' ' * (MIB-len(exact))
    code, plain = run(tool, external + counter)
    require(code == 0 and len(plain) == 808 and run(tool, exact) == (0, plain), 'exact framed limit')
    controls['exact_input_bytes'] = len(exact)
    reject('size', exact+b' ', 3)
    for label, packet in [
        ('empty', b''), ('unknown', b'HBX1'+text), ('wrong-marker', b'HBJ2'+counter),
        ('no-json-header', counter), ('no-v6-header', floor), ('v6-as-json', external+floor),
        ('json-as-v6', b'HBV1'+counter), ('text-as-json', b'HBJ1'+text),
        ('nested', b'HBJ1'+external+counter), ('bounded-json', b'HBJ1HBR1'+counter),
        ('missing-json', external), ('missing-v6', b'HBV1'), ('missing-exports', b'HBJ1'+counter),
        ('bad-name', b'HBJ1'+frame(['exports','8','other'])+counter),
        ('bad-extent', b'HBJ1'+frame(['exports','0','increment'])+counter),
        ('unknown-schema', external+counter.replace(b'program.v1', b'program.v0')),
        ('duplicate', external+b'{"schema":"hepta.hia.program.v1",'+counter[1:]),
        ('invalid-literal', external+counter.replace(b'"value": 1', b'"value": -1')),
        ('escape', external+counter.replace(b'"counter"', br'"c\u006funter"')),
        ('wrong-v6-schema', b'HBV1'+floor.replace(b'program.v6', b'program.v8')),
        ('wrong-v6-entry', b'HBV1'+floor.replace(b'target', b'other')),
        ('wrong-v6-signature', b'HBV1'+floor.replace(b'arg230:i32', b'arg230:i64')),
        ('wrong-v6-operation', b'HBV1'+floor.replace(b'int.sub.checked', b'int.mul.checked')),
        ('v6-ssa', b'HBV1'+floor.replace(b'ret(result)', b'ret(unbound)')),
        ('v6-effects', b'HBV1'+floor.replace(b'effects(trap)', b'effects()')),
        ('bad-text', text.replace(b'int.add.wrap', b'unrecognized')),
        ('invalid-utf8', text+b'\xff'), ('unknown-text-version', text.replace(b'asm.v2', b'asm.v3'))]:
        reject(label, packet)
    require(counts == {'primitive-json':51, 'prelowered-json':5, 'original-v2':5, 'v6':8, 'text':6},
            'missing test coverage')
    controls['refused'] = rejection
    controls['no_refusal_output'] = True
    return dict(report, comparisons=counts, control_results=controls, split_invocations=phases,
                comparison_sha256=digest(json.dumps(fingerprints, separators=(',',':')).encode()),
                sample_products_executed=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ['root', 'allocator', 'build', 'shorten', 'inventory', 'v6', 'nominal', 'reference']:
        parser.add_argument('--'+arg, required=True, type=lambda s: Path(s).resolve(strict=True))
    args = parser.parse_args()
    sys.path[:0] = [str(args.root), str(args.allocator)]
    print(json.dumps(replay(args), indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
