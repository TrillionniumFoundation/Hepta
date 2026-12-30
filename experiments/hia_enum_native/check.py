"""Compare generic enum and record lowering with the host verifier and earlier emitter."""
import argparse
from itertools import chain
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from batch import APP, INVENTORY, LIMITS, digest, load_shorten, pinned, require
import enum_cases

BASE = 'e64c467afc2c6d5db314a717fcf384bbc95070a266891d7d1a9dab3875517710'
PRODUCTS = 'aa344642001795c28ea30f08aad61dcff35d7d657d8e75ce2eef74ce9c92f304'
SOURCES = '51fd1d6346e2eca7ebe4075b6a1eb9af10079d93ba1bed52a246e0d8fd2400c2'


def manifest(name, pin):
    return dict(line.split()[::-1] for line in pinned(HERE / name, pin).decode().splitlines())


def validate(args):
    pinned(args.allocator / 'check_link.py', 'c496a036697d98c9a258ac78171a2997eb2edb58a146ed08fd6dfa7d2884f74e')
    pinned(args.allocator / 'limits.py', LIMITS)
    pinned(args.records / 'cases.py', '56e7dceffa11ea6171d8e4a9e86de7a48c00e1eeab049fb18b5af90a23723fac')
    pinned(args.records / 'readback.py', '1e26ca02b2e8183501831f9463db315596698a360dd02aad864b2538c4da2bb3')
    pinned(args.baseline, BASE)
    for name, pin in manifest('sources.sha256', SOURCES).items():
        pinned(args.build / name, pin)
    products = manifest('products.sha256', PRODUCTS)
    for name, pin in products.items():
        for gen in ('g1','g2','g3'):
            pinned(args.build / gen / name, pin)
    from readback import readback

    class CurrentFiles:
        # Same ten-kernel linker protocol. Redirect the executable name only.
        def __truediv__(self, name):
            return args.build / 'g3' / ('hia-nominal' if name == 'hia-records' else name)

    report = readback(CurrentFiles())
    return dict(report, generations=3, baseline_sha256=BASE,
                products_per_generation=len(products), pipeline_sha256=APP)


def replay(args):
    from hepta.hia_program import verify_program, HIAProgramRejected
    from hepta.hia_agent_assembly import assemble_program
    report = validate(args)
    from limits import limited
    import cases as record_cases
    app = args.build / 'g3/hia-nominal'
    pinned(app, APP)
    inv = json.loads(pinned(args.inventory, INVENTORY))['products']
    items = {Path(r['path']).stem:r for r in inv if r['profile'].startswith('hepta.hia.composite.')}
    sources = {key:pinned(args.root / r['path'], r['source_sha256']) for key,r in items.items()}
    originals = ['partial_record','stored_loan_record','generic_owned_enum']
    partial, stored, enum = (sources[n] for n in originals)
    shorten = load_shorten(args.shorten)
    accepted, rejected, excluded = [], {}, []
    seen = set()

    def invoke(packet, status=0, tool=app):
        child = limited(tool, packet, build=True, mib=128)
        require(child.returncode == status and bool(child.stdout) == (status == 0) and not child.stderr,
                (tool.name, digest(packet), child.returncode, status, len(child.stdout)))
        return child.stdout

    source = (args.build / 'lower.hepta').read_bytes()
    short, _ = shorten(source)
    require(assemble_program(source).canonical_bytes == assemble_program(short).canonical_bytes,
            'kernel spelling disagreement')
    expected = (args.build / 'g3/records.raw').read_bytes()
    require(invoke(source) == invoke(short) == expected, 'self-rebuild mismatch')
    report['source'] = dict(v1=digest(source), v2=digest(short), result=digest(expected))
    for tag in [b'HBC0', b'HBC1']:
        invoke(tag+enum, 2, args.baseline)

    fixtures = chain(record_cases.positives(partial, stored), enum_cases.positives(enum))
    for label, raw in fixtures:
        require(digest(raw) not in seen, 'repeated test '+label)
        seen.add(digest(raw))
        core = invoke(b'HBC0'+raw)
        obj = invoke(b'HBC1'+raw)
        expected = verify_program(json.loads(raw)).canonical_bytes
        require(verify_program(raw).canonical_bytes == expected == core, 'different Core '+label)
        require(verify_program(core).canonical_bytes == core, 'not canonical '+label)
        baseline = invoke(b'HBJ1'+expected, tool=args.baseline)
        require(baseline == obj and obj[16:20] == b'\1\0>\0', 'different object '+label)
        for key in originals:
            if raw == sources[key]:
                require(digest(core) == items[key]['payload_sha256'] and digest(obj) == items[key]['sha256'],
                        'historical result mismatch')
        accepted.append(dict(name=label, source=digest(raw), core=digest(core), core_bytes=len(core),
                             object=digest(obj), object_bytes=len(obj)))

    for suite, tests in [('record',record_cases.negatives(partial,stored)), ('enum',enum_cases.negatives(enum))]:
        rejected[suite] = {}
        for label, raw in tests:
            require(digest(raw) not in seen, 'repeated rejection '+label)
            seen.add(digest(raw))
            try:
                verify_program(raw)
            except HIAProgramRejected as err:
                rejected[suite][label] = err.code
            else:
                raise ValueError('unexpected host acceptance: '+label)
            for tag in (b'HBC0',b'HBC1'):
                invoke(tag+raw, 2)
    extra = [
        ('seven-fields', record_cases.wire(record_cases.synthetic(7, 1, 5))),
        ('over-128-KiB', partial+b' '*(131073-len(partial))),
        ('six-variants', enum_cases.wire(enum_cases.make([('T',),(),(),(),(),()],0,'u8',direct=True))),
        ('six-payload-slots', enum_cases.wire(enum_cases.make([('T',)*6,()],1,'bool',direct=True)))]
    for name, raw in [(n,b) for n,b in sources.items() if n not in originals] + extra:
        verify_program(raw)
        code = 3 if name == 'over-128-KiB' else 2
        for tag in (b'HBC0',b'HBC1'):
            invoke(tag+raw, code)
        excluded.append(dict(name=name,status=code))
    for prefix in (b'',b'HBJ1',b'HBC2',b'HBC0HBJ1',b'HBC1HBR1'):
        invoke(prefix+enum, 2)
    require(len(accepted) == 68 and len(excluded) == 6 and
            [len(rejected[k]) for k in ('record','enum')] == [31,22], 'wrong corpus size')
    return dict(report, matched=accepted, matched_cores=len({r['core'] for r in accepted}),
                rejected=rejected, unsupported=excluded, wrong_route_tests=5,
                sample_objects_executed=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('root','allocator','records','inventory','build','baseline','shorten'):
        parser.add_argument('--'+key, required=True, type=lambda s:Path(s).resolve(strict=True))
    args = parser.parse_args()
    sys.path[:0] = [str(args.root),str(args.allocator),str(args.records)]
    print(json.dumps(replay(args), indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
