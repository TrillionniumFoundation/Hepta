"""Cross-check record lowering without executing any sample object."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from batch import APP, INVENTORY, LIMITS, digest, load_shorten, pinned, require
from cases import positives, negatives, synthetic, wire
from readback import readback

BASE = '21b29fee067e4f9b6d88c1f8a52c8a2396fcc11919a80e11f541aaa3832d1cdc'
PRODUCTS = 'd6d90afe9e4643b3ef2720b6a37c3ff9c3fbf0829508233175698cec86a46e36'
SOURCES = '8fb4fc26b6c04e06b8079b9ab2b090e8167ae1003ec45effdbb9647c9cc54c1b'


def manifest(name, pin):
    return dict(line.split()[::-1] for line in pinned(HERE / name, pin).decode().splitlines())


def validate(args):
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program_runtime import _Machine, _Owner, _View
    pinned(args.allocator / 'check_link.py', 'c496a036697d98c9a258ac78171a2997eb2edb58a146ed08fd6dfa7d2884f74e')
    pinned(args.allocator / 'limits.py', LIMITS)
    pinned(args.baseline, BASE)
    for name, pin in manifest('sources.sha256', SOURCES).items():
        pinned(args.build / name, pin)
    products = manifest('products.sha256', PRODUCTS)
    for name, pin in products.items():
        for gen in ('g1','g2','g3'):
            pinned(args.build / gen / name, pin)
    directory = args.build / 'g3'
    pinned(directory / 'hia-records', APP)
    report = readback(directory)
    # Check the generated object against interpretation of the HIA packer.
    checked = assemble_program((args.build / 'pack.hepta').read_bytes())
    machine = _Machine(checked, 4_000_000, 1 << 20, None, 64)
    data = b'HIAXKL03'+bytes(8)
    roots = [_Owner(-1, bytearray(data)), _Owner(-2, bytearray(8208)), _Owner(-3, bytearray(4096))]
    result, = machine.invoke(machine.functions['f0'], [_View(r, i > 0) for i, r in enumerate(roots)])
    expected = (directory / 'start.o').read_bytes()
    require(result == len(expected) and roots[1].data[:result] == expected, 'start not reproducible')
    return dict(report, start_sha256=digest(expected), generations=3, baseline_sha256=BASE,
                products_per_generation=len(products), pipeline_sha256=APP)


def replay(args):
    from hepta.hia_program import verify_program, HIAProgramRejected
    from hepta.hia_agent_assembly import assemble_program
    report = validate(args)
    from limits import limited
    tool = args.build / 'g3/hia-records'
    inv = json.loads(pinned(args.inventory, INVENTORY))['products']
    items = {Path(r['path']).stem:r for r in inv if r['profile'].startswith('hepta.hia.composite.')}
    sources = {key:pinned(args.root / r['path'], r['source_sha256']) for key,r in items.items()}
    records = ['partial_record', 'stored_loan_record']
    seeds = [sources[n] for n in records]
    shorten = load_shorten(args.shorten)
    spelling, accepted, rejected, excluded = [], [], {}, []
    seen = set()

    def invoke(packet, status=0, app=tool):
        result = limited(app, packet, build=True, mib=128)
        require(result.returncode == status and bool(result.stdout) == (status == 0) and not result.stderr,
                (app.name, digest(packet), result.returncode, status, len(result.stdout)))
        return result.stdout

    for name, product in [('lower','records.raw'),('pack','pack')]:
        raw = (args.build / (name+'.hepta')).read_bytes()
        short, _ = shorten(raw)
        a = assemble_program(raw)
        require(a.canonical_bytes == assemble_program(short).canonical_bytes, name)
        expected = (args.build / 'g3' / product).read_bytes()
        require(invoke(raw) == invoke(short) == expected, 'rebuild mismatch '+name)
        spelling.append(dict(kernel=name, v1=digest(raw), v2=digest(short), output=digest(expected)))

    for label, raw in positives(*seeds):
        require(digest(raw) not in seen, 'repeated source '+label)
        seen.add(digest(raw))
        # Native candidate receives the original JSON bytes only.
        actual = invoke(b'HBC0'+raw)
        obj = invoke(b'HBC1'+raw)
        expected = verify_program(json.loads(raw)).canonical_bytes
        require(verify_program(raw).canonical_bytes == expected == actual, 'different Core for '+label)
        require(verify_program(actual).canonical_bytes == actual, 'not canonical')
        baseline = invoke(b'HBJ1'+expected, app=args.baseline)
        require(baseline == obj and obj[16:20] == b'\1\0>\0', 'different ELF for '+label)
        if raw in seeds:
            row = items[records[seeds.index(raw)]]
            require(digest(actual) == row['payload_sha256'] and digest(obj) == row['sha256'],
                    'historical result mismatch')
        accepted.append(dict(name=label, input_sha256=digest(raw), core_sha256=digest(actual),
                             core_bytes=len(actual), object_sha256=digest(obj), object_bytes=len(obj)))

    for label, raw in negatives(*seeds):
        require(digest(raw) not in seen, 'repeated negative control '+label)
        seen.add(digest(raw))
        try:
            verify_program(raw)
        except HIAProgramRejected as error:
            rejected[label] = error.code
        else:
            raise ValueError('invalid control was host-accepted '+label)
        for route in (b'HBC0', b'HBC1'):
            invoke(route+raw, 2)

    for label, raw in [(key,data) for key,data in sources.items() if key not in records] + [
            ('seven-fields', wire(synthetic(7, 1, 5))),
            ('over-128-KiB', seeds[0]+b' '*(131073-len(seeds[0])))]:
        verify_program(raw)
        code = 3 if label == 'over-128-KiB' else 2
        for route in (b'HBC0', b'HBC1'):
            invoke(route+raw, code)
        excluded.append(dict(name=label, native_status=code))
    for prefix in (b'', b'HBJ1', b'HBC2', b'HBC0HBJ1', b'HBC1HBR1'):
        invoke(prefix+seeds[0], 2)
    require(len(items) == 5 and len(accepted) == 33 and len(excluded) == 5, 'incomplete cases')
    return dict(report, matched=accepted, matched_core_count=len({x['core_sha256'] for x in accepted}),
                rejected=rejected, unsupported=excluded, wrong_route_tests=5,
                native_source_rebuilds=spelling, sample_objects_executed=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ('root','allocator','inventory','build','baseline','shorten'):
        parser.add_argument('--'+arg, required=True, type=lambda s:Path(s).resolve(strict=True))
    args = parser.parse_args()
    sys.path[:0] = [str(args.root), str(args.allocator)]
    print(json.dumps(replay(args), indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
